Safe Partial Rollback from Compressed Checkpoint Logs
Siyuan Qiu and Jianfeng Xu
Artifact revision: 27 November 2026 (results recorded 23 November 2026)
Target journal: Information and Computation
Corresponding author: Jianfeng Xu, Shanghai Jiao Tong University
Email: xujf@sjtu.edu.cn
Supplementary file: Supplementary-code-and-results.zip

This archive is self-contained. No dataset download or network access is needed.
The finite-code and rate inputs are generated event orders, checkpoint sets and
probability laws. The symbolic experiments also use six attributed public workflow
dependency graphs with generated checkpoints and observations. They do not run
application recovery or extract real compressed logs. See README-symbolic.txt.
Use Python 3.11+ with assertions enabled (do not use python -O). The earlier finite-code and numerical verification
scripts use only the standard library. The new symbolic checker requires the
pinned Z3 package in requirements-symbolic.txt. Regenerating the older nonuniform
numerical candidates also needs NumPy (tested with 2.3.5).

QUICK CHECK
New symbolic-decoder cases and reproduction steps are in README-symbolic.txt.
Extract the complete archive, open a terminal in this directory, then run:
  python verify_finite_results.py
  python nonuniform_rollback.py --check nonuniform-results.json
The first checks 20 saved codes and all 527,794 represented input blocks.
The second checks 80 saved rate intervals using exact rational arithmetic and
outward logarithm enclosures. A successful check is a finite computational
validation, not a substitute for the mathematical proofs.

BALANCED ALLOCATION (SECTION 7; EVALUATION IN SECTION 9)
  python check_balanced_profiles.py --output reproduced-balanced.json
  python check_balanced_codebooks.py
The first compares all 6,370 exhaustive cases and 400 seeded larger cases with
the independent DP, and checks nine larger parameter-only instances. Compare
discrete results with balanced-results.json; elapsed times may differ.
The second rebuilds every saved code with the balanced optimizer, verifies
byte-identical JSON, reloads it and simulates undo on all 527,794 input blocks.
These scripts need only the standard library. No large codebook is constructed
for the nine large-profile cases, and the chain of length 10^100 is represented
only by its integer length. The large exact volumes use hexadecimal strings.
To choose the balanced optimizer when building a small code:
  python finite_block_rollback.py --w 4 --k 2 --b 0 --n 4 --target 4 --profile-method balanced --output custom-code.json
API: construct(w,k,b,n,target,profile_method='balanced'). The default 'dp' is
retained to reproduce the original experiment protocol. Either method optimizes
rectangle volume, not minimum codebook cardinality. Equal-volume ties can have
different maximizing profiles; the balanced routine chooses the largest full
coordinate count and emits full modes before decreasing proper depths.

FINITE-BLOCK CONSTRUCTION (SECTION 7; EVALUATION IN SECTION 9, TABLE 2)
  python run_finite_blocks.py --out reproduced-finite
  python verify_finite_results.py reproduced-finite
The saved artifacts use the reference integer dynamic program to maximize
rectangle volume. The balanced optimizer of Theorem 9 produces the same
artifacts in these 20 cases; it removes the DP grid over the target depth. It then uses greedy
covering with a deterministic lexicographic tie order. Both zero depth and
full-depth endpoints are included. The optimizer does not find a globally
minimum integral cover; the saved example w=4,k=2,b=0,n=2,T=2 uses 8 greedy
messages, although a different profile uses 6 and a better same-profile cover
uses 7. They all require 3 fixed-length logical bits.

finite-results/results.json records model parameters, the selected profile,
covered universe, maximum rectangle size, codebook cardinality, bit counts,
baseline counts, serialized file size, timing, Python version and platform.
Each code-*.json contains the public codebook and encoder lookup table.
Check one artifact independently:
  python finite_block_rollback.py --check finite-results/code-w4-k2-b0-n6-T6.json
Build a new small code:
  python finite_block_rollback.py --w 4 --k 2 --b 0 --n 4 --target 4 --output custom-code.json

API example (run in this directory):
  from pathlib import Path
  from finite_block_rollback import ForkCode
  code = ForkCode.load(Path('finite-results/code-w4-k2-b0-n6-T6.json'))
  payload = code.encode((0, 1, 2, 3, 4, 5))
  commands = code.decode(payload)
Checkpoint ranks use lexicographic k-subsets of range(w). The ith returned
sequence applies to checkpoint i. Worker IDs are 0,...,w-1, and chain IDs
w,...,w+b-1 increase in causal order. Full output undoes workers first and then
chain events in decreasing order. Encoder inputs are already checkpoint ranks;
the code assumes that inverse actions and arguments are available separately.

Logical fixed-length payload is ceil(log2(message count)). The byte API pads to
ceil(logical_bits/8) bytes and rejects invalid indices and nonzero leading
padding. It is not a variable-length compressor. State ranking, chunk length,
parameters and the codebook are shared. Codebook cost is reported as JSON file
bytes, not hidden inside the payload metric. JSON size is not peak process RAM.
Preprocessing and the explicit encoder table grow exponentially in block
length. Use small blocks: this is an executable reference construction, not a
large-scale database recovery system. Its guarantee is total depth on each
block; some coordinates may receive no undo.

CHUNK REUSE
  python benchmark_chunks.py
This uses the saved length-2, length-4 and length-6 codes on 100,000 seeded chunks
each (seed 20261123). It writes finite-results/chunk-benchmark.json. Timings
exclude input generation, loading and validation. They measure Python table
lookup and command production, not the execution of inverse database actions.
Reproduced timings may differ; discrete codes, bit counts and checks should not.

EARLIER SEMANTIC AND NUMERICAL CHECKS
Sections 2, 3, 6 and 8; check details in Appendix B:
  python verify_rollback.py
  python audit_rollback.py
The first output is recorded in verification-results.txt. The second matches
audit-results.json excluding article_metadata. Its two-state nonuniform example
uses probabilities (0.9,0.1) and disclosure probability 0.1.

Section 3:
  python check_decoder.py
Checks 104,794 nonempty cells on naturally labelled orders of at most four events.

Sections 4 and 5; dual certificate in Appendix A:
  python check_foundations.py
Checks 526 two-coordinate cells, including 468 nonrectangular cells, and an
exact dual certificate for the nontransitive uniform example.

Section 6:
  python check_tangent.py
Checks 6,325 exact fork vertex comparisons and a chain of length 10^100.
Appendix A:
  python check_fork_slope.py
Checks 84 initial-slope calculations.
  python nonuniform_rollback.py --check nonuniform-results.json
  python nonuniform_rollback.py --output reproduced-nonuniform.json
  python nonuniform_rollback.py --check reproduced-nonuniform.json
Only the candidate regeneration command requires NumPy. Trial counts and
channel counts have denominator 10^14; interval endpoints are in trillionths
of a bit. The tilt field is 2^beta. Rows are keyed by alpha and depth g. The
three source masks rAB, rAC, rBC use bits 0,...,3 for r,A,B,C. Numerical candidate
searches can differ between platforms; the final rational certificate check
must pass. The saved metadata is editorial; the numerical witnesses are
unchanged from the earlier package.

MANUSCRIPT MAPPING
Section 7 constructs finite codes; Section 8 studies the per-checkpoint
guarantee; Section 9 evaluates decoding and coding, and Section 10 concludes. The paper uses no numbered subsections.
Appendix A treats nonuniform sources, Appendix B gives additional checks and
chunk-reuse measurements, and Appendix C collects notation.
Table 1 lists fork vertices; Table 2 is generated from finite-results/results.json;
Table 3 gives workflow decoding results, Table A.1 the nonuniform comparison,
and Table C.1 the notation table.
Figure 1 is the two-checkpoint diagram; Figure 2 compares mean and per-checkpoint
guarantees; Figure A.1 plots the 80 certified nonuniform rate intervals.
Editable TikZ sources are Fig1-source.tex, Fig2-source.tex and Fig3-source.tex
in the companion LaTeX-source.zip archive, at the top directory level.
The public artifact also supplies these sources in its figures/ directory.

PROVENANCE AND LIMITATIONS
The complete artifact is published in the following directory:
https://github.com/caimiaomiao6/safe-partial-rollbacks/tree/main/GitHub-upload/artifacts/ic-2026-11-27
The supplementary README records the deposited snapshot. The manuscript links
to the project repository. Documentation paths were corrected on 1 December
2026 without changing programs or experimental results. SHA256SUMS.json has
been updated for this README; all other content hashes are unchanged.
This artifact contains the finite-block, balanced-allocation and symbolic-decoder
additions as well as the earlier checks. The historical root files are preserved;
their section numbers follow an earlier manuscript. No DOI is claimed.
OpenAI Codex assisted with arguments, code and writing. New results require
the authors' own review and approval before submission. No experimental
success rate or acceptance guarantee is inferred from the finite checks.
