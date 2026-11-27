"""Reproduce finite-block experiments; all test inputs are synthetic.

Python 3.10+, standard library only. Runtime depends on hardware. The full
run exhaustively validates each input, saves public codebooks, and records
logical bit counts separately from byte-padded payload sizes and JSON size.
"""
from itertools import combinations, product
from math import comb, log2, prod
from pathlib import Path
import argparse
import json
import platform
import time

from finite_block_rollback import (ForkCode, bits_for_messages, construct,
                                 check_exhaustively, optimal_profile,
                                 volume_lower_bits)


def check_dp():
    instances = 0
    for w, k in ((3, 2), (4, 2), (4, 3), (5, 3)):
        for b in range(4):
            modes = tuple(range(k)) + (b + k,)
            sizes = {j: comb(w-j, k-j) if j < k else 1 for j in modes}
            for n in range(1, 5):
                profiles = [(sum(p), prod(sizes[j] for j in p)) for p in product(modes, repeat=n)]
                for target in range(n*(b+k)+1):
                    p, cap = optimal_profile(w, k, b, n, target)
                    assert sum(p) >= target
                    assert cap == max(v for depth, v in profiles if depth >= target)
                    assert cap == prod(sizes[j] for j in p)
                    instances += 1
    return instances


def hull_rate(w, k, b, g):
    N = comb(w, k)
    points = [(j, log2(N / comb(w-j, k-j))) for j in range(k)]
    points.append((b+k, log2(N)))
    hull = []
    for p in points:
        while len(hull) >= 2:
            a, c = hull[-2:]
            if (c[1]-a[1])*(p[0]-c[0]) >= (p[1]-c[1])*(c[0]-a[0]):
                hull.pop()
            else:
                break
        hull.append(p)
    for a, c in zip(hull, hull[1:]):
        if a[0] <= g <= c[0]:
            return a[1] + (g-a[0])*(c[1]-a[1])/(c[0]-a[0])
    raise ValueError("Depth out of range.")


def cases():
    # Six block lengths at one fixed model/depth, followed by tests of
    # the endpoint-only, mixed-worker, and larger-worker constructions.
    yield from ((4, 2, 0, n, n) for n in range(1, 7))
    yield from ((4, 2, b, n, n) for b in (1, 3) for n in (2, 4, 6))
    yield from ((6, 3, 0, n, n) for n in (2, 3))
    yield (6, 3, 0, 3, 4)
    yield (6, 3, 0, 3, 5)
    yield (6, 3, 1, 3, 4)
    yield (8, 4, 0, 3, 3)
    yield (4, 2, 3, 3, 0)
    yield (4, 2, 3, 3, 15)


def exact_two_checkpoint_check():
    # All 16 singleton-output rectangles on the K4 example. Any deeper
    # sound output can be replaced by a singleton without losing coverage.
    edges = tuple(combinations(range(4), 2))
    rows = []
    for a, b in product(range(4), repeat=2):
        mask = sum(1 << (i*6+j) for i, e in enumerate(edges) for j, f in enumerate(edges) if a in e and b in f)
        rows.append(mask)
    full = (1 << 36)-1
    for chosen in combinations(rows, 6):
        union = 0
        for mask in chosen:
            union |= mask
        assert union != full
    return 8008


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("finite-results"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    dp_instances = check_dp()
    exact_combinations = exact_two_checkpoint_check()
    rows = []
    coordinate_cache = {}
    for w, k, b, n, target in cases():
        start = time.perf_counter()
        code = construct(w, k, b, n, target)
        construction_seconds = time.perf_counter()-start
        filename = f"code-w{w}-k{k}-b{b}-n{n}-T{target}.json"
        destination = args.out / filename
        code.save(destination)
        # Check the serialized artifact, not just the in-memory builder.
        code = ForkCode.load(destination)
        start = time.perf_counter()
        checked = check_exhaustively(code)
        verification_seconds = time.perf_counter()-start
        N, Q = comb(w, k), 1
        coordinate_messages = 1
        for mode in code.profile:
            key = (w, k, b, mode)
            if key not in coordinate_cache:
                coordinate_cache[key] = len(construct(w, k, b, 1, mode).codebook)
            coordinate_messages *= coordinate_cache[key]
            Q *= comb(w, mode if mode < k else k)
        endpoint_count = (target+b+k-1)//(b+k)
        row = dict(w=w, k=k, b=b, n=n, target=target, profile=code.profile,
                   actual_depth=sum(code.profile), universe=N**n,
                   capacity=str(code.capacity), candidates=Q,
                   messages=len(code.codebook), logical_bits=code.bits,
                   lower_bits=volume_lower_bits(N**n, code.capacity),
                   product_messages=coordinate_messages,
                   product_bits=bits_for_messages(coordinate_messages),
                   endpoint_bits=bits_for_messages(N**endpoint_count),
                   full_bits=bits_for_messages(N**n),
                   mean_depth_rate=hull_rate(w, k, b, target/n),
                   padded_bytes=(code.bits+7)//8,
                   json_bytes=destination.stat().st_size,
                   construction_seconds=construction_seconds,
                   verification_seconds=verification_seconds,
                   inputs_checked=checked, artifact=filename)
        assert row["lower_bits"] <= code.bits
        rows.append(row)
        print(json.dumps(row), flush=True)
    results = dict(format="finite-block-results-v1", python=platform.python_version(),
                   platform=platform.platform(), processor=platform.processor(),
                   clock="time.perf_counter, one run; excludes serialization and verification",
                   dp_bruteforce_instances=dp_instances,
                   exact_K4_six_rectangle_subsets=exact_combinations,
                   total_inputs_checked=sum(r["inputs_checked"] for r in rows),
                   cases=rows)
    (args.out / "results.json").write_text(json.dumps(results, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({k:v for k,v in results.items() if k != "cases"}), flush=True)


if __name__ == "__main__":
    main()
