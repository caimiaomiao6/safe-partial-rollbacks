"""Measure reuse of a deposited small-block code on reproducible inputs.

This is a Python reference-code timing, not a database benchmark. Inputs
are generated before timing. Report both logical and byte-padded payload.
"""
from pathlib import Path
from math import comb
import json
import platform
import random
import time

from finite_block_rollback import ForkCode


def main():
    directory = Path("finite-results")
    rng = random.Random(20261123)
    count = 100000
    rows = []
    for n in (2, 4, 6):
        name = f"code-w4-k2-b0-n{n}-T{n}.json"
        code = ForkCode.load(directory / name)
        inputs = [tuple(rng.randrange(comb(code.w, code.k)) for _ in range(n)) for _ in range(count)]
        start = time.perf_counter()
        payloads = [code.encode(ranks) for ranks in inputs]
        encoding_seconds = time.perf_counter()-start
        start = time.perf_counter()
        decoded = [code.decode(payload) for payload in payloads]
        decoding_seconds = time.perf_counter()-start
        # Additional sampled-stream check. Exhaustive causal execution for
        # each whole code is performed by verify_finite_results.py.
        states = code.states
        for ranks, commands in zip(inputs, decoded):
            assert sum(map(len, commands)) >= code.target
            for rank, seq in zip(ranks, commands):
                assert len(seq) == len(set(seq)) and set(seq) <= set(states[rank])
        rows.append(dict(artifact=name, chunks=count, checkpoints=count*n,
                         logical_bits=count*code.bits,
                         padded_bytes=sum(map(len,payloads)),
                         encoding_seconds=encoding_seconds,
                         decoding_seconds=decoding_seconds,
                         code_json_bytes=(directory/name).stat().st_size))
    out = dict(seed=20261123, python=platform.python_version(),
               platform=platform.platform(), timing="one run; excludes input generation, file loading and checking",
               cases=rows)
    (directory/"chunk-benchmark.json").write_text(json.dumps(out,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(out,indent=2))


if __name__ == "__main__":
    main()
