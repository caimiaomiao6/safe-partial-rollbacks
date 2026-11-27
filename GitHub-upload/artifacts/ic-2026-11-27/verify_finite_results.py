"""Verify deposited codebooks and deterministic results without rebuilding them."""
from math import comb, log2, prod
from pathlib import Path
import argparse
import json

from finite_block_rollback import (ForkCode, bits_for_messages,
                                 check_exhaustively, volume_lower_bits)


def verify(directory: Path):
    results = json.loads((directory / "results.json").read_text(encoding="utf-8"))
    checked = 0
    for row in results["cases"]:
        file = directory / row["artifact"]
        code = ForkCode.load(file)
        for name in ("w", "k", "b", "n", "target"):
            assert getattr(code, name) == row[name]
        N = comb(code.w, code.k)
        assert list(code.profile) == row["profile"]
        assert sum(code.profile) == row["actual_depth"]
        assert len(code.codebook) == row["messages"]
        assert code.bits == row["logical_bits"]
        assert str(code.capacity) == row["capacity"]
        assert row["universe"] == N**code.n
        assert row["lower_bits"] == volume_lower_bits(N**code.n, code.capacity)
        assert row["product_bits"] == bits_for_messages(row["product_messages"])
        assert row["endpoint_bits"] == bits_for_messages(N**((code.target+code.b+code.k-1)//(code.b+code.k)))
        assert row["full_bits"] == bits_for_messages(N**code.n)
        assert row["padded_bytes"] == (code.bits+7)//8
        assert row["json_bytes"] == file.stat().st_size
        assert row["candidates"] == prod(comb(code.w, j if j<code.k else code.k) for j in code.profile)
        # Evaluate only numerical illustrations with a small tolerance;
        # discrete quantities and simulation assertions above are exact.
        assert code.n*row["mean_depth_rate"] <= log2(N**code.n/code.capacity)+1e-12
        count = check_exhaustively(code)
        assert count == row["inputs_checked"]
        checked += count
    assert checked == results["total_inputs_checked"]
    print(f"Verified {len(results['cases'])} serialized codes and {checked} input blocks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path("finite-results"))
    verify(parser.parse_args().directory)
