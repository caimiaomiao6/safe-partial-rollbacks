Safe Partial Rollback from Compressed Checkpoint Logs
Siyuan Qiu and Jianfeng Xu
Prepared for Information and Computation, 27 November 2026 (results recorded 23 November 2026)
Corresponding author: Jianfeng Xu, Shanghai Jiao Tong University, xujf@sjtu.edu.cn

SYMBOLIC DECODING (SECTION 3; EVALUATION IN SECTION 9, TABLE 3)
Use Python 3.11+ without -O. From the extracted supplementary directory:
  python -m pip install -r requirements-symbolic.txt
  python verify_symbolic_results.py
After dependency installation, this check needs no network access.
Z3 is a third-party dependency; its binaries are not bundled in this archive.
Pinned distribution: z3-solver 4.15.4.0 (reports engine version 4.15.4).
The symbolic implementation is a reference application of standard backbone
queries, not a new backbone algorithm or a general-purpose solver benchmark.

Regenerate all cases and measure fresh times:
  python run_symbolic_experiments.py --out reproduced-symbolic
  python verify_symbolic_results.py reproduced-symbolic/results.json
Timing values and enumeration termination can vary across machines. Correct
bounds and generated instance contents should agree. Do not expect JSON files
containing fresh timing observations to be byte-identical to the deposited file.
The default is three repetitions per symbolic instance, a 256-model or one-second
enumeration budget, and a 30-second per-query symbolic timeout. The two timing
budgets are not the same. No speedup is inferred from capped enumeration.
The literal graph-only baseline avoids the solver and returns the same result.

INPUTS AND SEEDS
The six workflow-graphs/*.json files retain task IDs and every declared parent
edge from selected public WfInstances records. Source repository:
  https://github.com/wfcommons/WfInstances
Fixed commit:
  e1600aa63731fb3fcdfeee2f1eee7b30a5036378
Each file includes the original URL, Git blob SHA, commit and extraction rule.
The upstream LGPL-3.0 license is preserved in workflow-graphs/UPSTREAM-LICENSE.txt.
Citation: Coleman et al., WfCommons, Future Generation Computer Systems 128,
16-27 (2022), https://doi.org/10.1016/j.future.2021.09.043.
Optional verification against the upstream raw JSON (requires network access):
  python check_workflow_sources.py
The normal offline checker verifies the deposited graph SHA256 per result.

The selected instances are two sizes each of Montage, Epigenomics and Seismology,
with 41 to 501 task vertices. They were selected to broaden dependency structures,
not sampled randomly or chosen to define maximum solver capacity. All runtime,
machine and file-size attributes in the source records are omitted. Checkpoints
and observations are generated, not measurements of compressed recovery logs.

Graphs are sorted lexicographically by filename. For graph index gi and setting
index ci, the seed is 20261123 + 100*gi + ci. Settings cross checkpoint fractions
(0.25,0.5,0.75) with observation fractions (0.25,0.5,0.75), in that nested order.
Each setting generates a fresh random topological prefix (floor(v*fraction)
events) and uniformly samples floor(v*retention) observation indices, minimum 1.
Three log modes give 27 cells per graph, hence 162 total:
  literal: unit observations only;
  correlated: also up to eight pairs of unobserved variables, constrained by
    equality or inequality matching the generated checkpoint (two clauses each);
  clausal: units plus 2*u random three-variable clauses, where u is the number of
    unobserved variables. An unsatisfied clause has its first literal flipped.
Thus the generated checkpoint always satisfies the formula. The first two modes
are 2-CNF; the third also has three-literal clauses. Generated formulas may be easy
for SAT solvers and do not represent arbitrary industrial Boolean constraints.

RECORDED RESULTS AND CHECKS
symbolic-results/results.json supplies all clauses, checkpoint sets, V, U, K,
commands, seeds, graph hashes, timing repetitions and enumeration status.
All 162 symbolic decodings completed; 156 had nonempty certificates.
Enumeration completed on 44 cells; 79 reached its time limit and 39 its model cap.
An incomplete candidate sample is never accepted as an exact decoder result.
The V-only ablation failed on 104 cells. Each has a saved compatible checkpoint
that makes its proposed sequence illegal. The checker verifies those witnesses.
None of these failures is a failure of the sound decoder.

A separate existential SMT query checks absence or a present edge successor
outside K. The query was unsatisfiable for every computed certificate. This
shares Z3 with the builder and is not an independently checked proof certificate.
The small audit additionally uses a Python truth-table oracle, independently
of Z3, on 576 generated cells over 48 DAGs of at most six vertices. It verifies
448 nonempty cells, rejects 128 inconsistent ones, checks 695 residual prefixes,
and enumerates 880 common words on orders of at most five vertices. These finite
checks supplement, and do not replace, the mathematical proofs.

TIMING AND LIMITATIONS
The deposited run used Python 3.12.14, Z3 4.15.4 and Windows 11. Full platform
metadata is in results.json. Symbolic timings include formula construction,
solving and certificate extraction on an already loaded graph. They exclude
file I/O, validation and actual inverse actions. Three repeats of one instance
are not independent workload samples. The largest per-instance median was
0.146448 seconds. Graph-only literal medians by graph were 0.010-0.071 ms.
The tests establish abstract command safety on these dependency structures;
they do not measure database recovery, operational reversibility, or compressed
bit rates for workflow checkpoints. Encoding/decoding codebooks are a separate
fork experiment described in README.txt.
