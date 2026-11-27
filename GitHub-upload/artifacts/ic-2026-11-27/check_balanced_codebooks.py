"""Rebuild all twenty saved codes using the balanced optimizer, then simulate undo.

The original artifacts are read-only. No external dependencies are required.
Run with assertions enabled: python check_balanced_codebooks.py
"""
from pathlib import Path
import tempfile
from finite_block_rollback import ForkCode, construct, check_exhaustively

root=Path(__file__).resolve().parent
count=inputs=0
with tempfile.TemporaryDirectory() as temp:
    for original in sorted((root/'finite-results').glob('code-*.json')):
        old=ForkCode.load(original)
        new=construct(old.w,old.k,old.b,old.n,old.target,profile_method='balanced')
        target=Path(temp)/original.name
        new.save(target)
        assert target.read_bytes()==original.read_bytes(), original.name
        inputs+=check_exhaustively(ForkCode.load(target))
        count+=1
assert count==20 and inputs==527794
print(f'Balanced optimizer rebuilt {count} byte-identical code artifacts; '
      f'executable round trips checked on {inputs} input blocks.')
