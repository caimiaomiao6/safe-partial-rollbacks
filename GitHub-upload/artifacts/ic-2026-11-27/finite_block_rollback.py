"""Deterministic finite-block codes for fork checkpoints (Python 3.10+).

Worker IDs are 0,...,w-1; chain IDs are w,...,w+b-1 in causal order.
All codebooks and the state enumeration are public. No source probabilities
enter this zero-excess, block-total-depth construction. Preprocessing is
exponential in block length: this is a small-block reference implementation.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, product
from math import comb, prod
import json
from pathlib import Path


def validate(w: int, k: int, b: int, n: int, target: int) -> None:
    if not (w > k >= 2 and b >= 0 and n >= 1 and 0 <= target <= n * (b + k)):
        raise ValueError("Require w>k>=2, b>=0, n>=1, 0<=target<=n*(b+k).")


def optimal_profile(w: int, k: int, b: int, n: int, target: int):
    """Maximize rectangle cardinality with total depth >= target, exactly.

    DP entries are integers; zero denotes infeasibility. Ascending mode
    order, with the first maximizer retained, specifies the tie breaking.
    Returns (profile, cardinality). This is pseudopolynomial in target.
    """
    validate(w, k, b, n, target)
    modes = tuple(range(k)) + (b + k,)
    sizes = {j: comb(w - j, k - j) if j < k else 1 for j in modes}
    previous = [1] + [0] * target
    history = []
    for _ in range(n):
        current = [0] * (target + 1)
        choices = [0] * (target + 1)
        for t in range(target + 1):
            for j in modes:
                value = sizes[j] * previous[max(0, t - j)]
                if value > current[t]:
                    current[t], choices[t] = value, j
        history.append(choices)
        previous = current
    t, reverse_profile = target, []
    for choices in reversed(history):
        j = choices[t]
        reverse_profile.append(j)
        t = max(0, t - j)
    assert t == 0 and previous[target] > 0
    return tuple(reversed(reverse_profile)), previous[target]


def bits_for_messages(messages: int) -> int:
    if messages < 1:
        raise ValueError("At least one message is required.")
    return (messages - 1).bit_length()


def volume_lower_bits(universe: int, capacity: int) -> int:
    return bits_for_messages((universe + capacity - 1) // capacity)


def unrank(rank: int, base: int, n: int) -> tuple[int, ...]:
    if not 0 <= rank < base**n:
        raise ValueError("Input block rank out of range.")
    digits = [0] * n
    for i in range(n - 1, -1, -1):
        rank, digits[i] = divmod(rank, base)
    return tuple(digits)


@dataclass
class ForkCode:
    w: int
    k: int
    b: int
    n: int
    target: int
    profile: tuple[int, ...]
    capacity: int
    # Each coordinate stores a sorted worker subset. A k-subset means full
    # disclosure and also authorizes the entire prerequisite chain.
    codebook: list[tuple[tuple[int, ...], ...]]
    encoder: list[int]

    @property
    def states(self):
        return tuple(combinations(range(self.w), self.k))

    @property
    def bits(self):
        return bits_for_messages(len(self.codebook))

    def encode(self, ranks: tuple[int, ...]) -> bytes:
        base = comb(self.w, self.k)
        if len(ranks) != self.n or any(not 0 <= a < base for a in ranks):
            raise ValueError("Expected n ranks in the public checkpoint enumeration.")
        rank = 0
        for a in ranks:
            rank = rank * base + a
        return self.encoder[rank].to_bytes((self.bits + 7) // 8, "big")

    def decode(self, payload: bytes):
        if len(payload) != (self.bits + 7) // 8:
            raise ValueError("Incorrect payload length.")
        index = int.from_bytes(payload, "big")
        if index >= len(self.codebook):
            raise ValueError("Unused message index or nonzero padding bits.")
        commands = []
        for workers in self.codebook[index]:
            sequence = list(workers)
            if len(workers) == self.k:
                sequence.extend(range(self.w + self.b - 1, self.w - 1, -1))
            commands.append(tuple(sequence))
        return tuple(commands)

    def save(self, path: Path) -> None:
        data = dict(format="fork-code-v1", w=self.w, k=self.k, b=self.b,
                    n=self.n, target=self.target, profile=self.profile,
                    capacity=str(self.capacity), codebook=self.codebook,
                    encoder=self.encoder)
        path.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: Path):
        d = json.loads(path.read_text(encoding="utf-8"))
        if d.pop("format") != "fork-code-v1":
            raise ValueError("Unsupported code format.")
        d["capacity"] = int(d["capacity"])
        d["profile"] = tuple(d["profile"])
        d["codebook"] = [tuple(tuple(f) for f in row) for row in d["codebook"]]
        validate(*(d[key] for key in ("w", "k", "b", "n", "target")))
        return cls(**d)


def construct(w: int, k: int, b: int, n: int, target: int, profile_method: str = 'dp') -> ForkCode:
    if profile_method == 'dp':
        profile, capacity = optimal_profile(w, k, b, n, target)
    elif profile_method == 'balanced':
        from balanced_profile import balanced_profile
        profile, capacity, _ = balanced_profile(w, k, b, n, target)
    else:
        raise ValueError("profile_method must be 'dp' or 'balanced'.")
    states = tuple(combinations(range(w), k))
    state_sets = [frozenset(s) for s in states]
    base, universe = len(states), len(states)**n
    all_bits = (1 << universe) - 1
    choices, masks = [], []
    for i, j in enumerate(profile):
        certs = tuple(combinations(range(w), j if j < k else k))
        choices.append(certs)
        stride = base ** (n - i - 1)
        period = base * stride
        repetitions = all_bits // ((1 << period) - 1)
        one_run = (1 << stride) - 1
        coordinate_masks = []
        for cert in certs:
            subset = frozenset(cert)
            pattern = 0
            for a, checkpoint in enumerate(state_sets):
                if subset <= checkpoint:
                    pattern |= one_run << (a * stride)
            coordinate_masks.append(pattern * repetitions)
        masks.append(coordinate_masks)
    candidates = []
    for indices in product(*(range(len(c)) for c in choices)):
        rectangle = all_bits
        for i, j in enumerate(indices):
            rectangle &= masks[i][j]
        assert rectangle.bit_count() == capacity
        candidates.append((indices, rectangle))
    uncovered, selected, encoder = all_bits, [], [-1] * universe
    while uncovered:
        best_gain, best_index = -1, -1
        for c, (_, rectangle) in enumerate(candidates):
            gain = (uncovered & rectangle).bit_count()
            if gain > best_gain:
                best_gain, best_index = gain, c
        assert best_gain > 0
        indices, rectangle = candidates[best_index]
        fresh = uncovered & rectangle
        msg = len(selected)
        selected.append(tuple(choices[i][j] for i, j in enumerate(indices)))
        while fresh:
            low = fresh & -fresh
            encoder[low.bit_length() - 1] = msg
            fresh ^= low
        uncovered &= ~rectangle
    return ForkCode(w, k, b, n, target, profile, capacity, selected, encoder)


def check_exhaustively(code: ForkCode) -> int:
    """Independent command simulation, including actual byte round trips.

    Does not trust rectangle bitsets: for each input it deletes events one
    at a time, checking membership and all causal successors explicitly.
    """
    w, k, b, n = code.w, code.k, code.b, code.n
    states = code.states
    universe = len(states)**n
    assert len(code.encoder) == universe
    expected_profile, capacity = optimal_profile(w, k, b, n, code.target)
    assert code.capacity == capacity
    assert all(j in (*range(k), b+k) for j in code.profile)
    assert len(code.profile) == n and sum(code.profile) >= code.target
    assert prod(comb(w-j,k-j) if j < k else 1 for j in code.profile) == capacity
    assert all(len(row) == n for row in code.codebook)
    for row in code.codebook:
        for j, workers in zip(code.profile, row):
            assert tuple(sorted(set(workers))) == workers
            assert all(0 <= a < w for a in workers)
            assert len(workers) == (j if j < k else k)
    for rank in range(universe):
        ranks = unrank(rank, len(states), n)
        assert 0 <= code.encoder[rank] < len(code.codebook)
        decoded = code.decode(code.encode(ranks))
        assert sum(map(len, decoded)) == sum(code.profile) >= code.target
        for state_rank, commands in zip(ranks, decoded):
            present = set(states[state_rank]) | set(range(w, w + b))
            for event in commands:
                assert event in present
                # Workers have no successors. A chain event precedes all
                # workers and all chain events with a greater identifier.
                if event >= w:
                    assert not any(v < w or v > event for v in present if v != event)
                present.remove(event)
    # Unused and padded indices must be rejected, including zero-bit codes.
    bad = len(code.codebook)
    byte_count = (code.bits + 7) // 8
    if bad < 1 << (8 * byte_count):
        try:
            code.decode(bad.to_bytes(byte_count, "big"))
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid message accepted.")
    return universe


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, help="Exhaustively validate a saved code.")
    parser.add_argument("--output", type=Path, default=Path("fork-code.json"))
    parser.add_argument("--w", type=int, default=4)
    parser.add_argument("--k", type=int, default=2)
    parser.add_argument("--b", type=int, default=0)
    parser.add_argument("--n", type=int, default=4)
    parser.add_argument("--target", type=int, default=4)
    parser.add_argument("--profile-method", choices=["dp", "balanced"], default="dp")
    args = parser.parse_args()
    code = ForkCode.load(args.check) if args.check else construct(args.w, args.k, args.b, args.n, args.target, profile_method=args.profile_method)
    checked = check_exhaustively(code)
    if not args.check:
        code.save(args.output)
    print(json.dumps(dict(messages=len(code.codebook), logical_bits=code.bits,
                         profile=code.profile, inputs_checked=checked)))
