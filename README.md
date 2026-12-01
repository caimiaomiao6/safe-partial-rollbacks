# Safe Partial Rollback from Compressed Checkpoint Logs

Code and experimental results accompanying the manuscript by **Siyuan Qiu and Jianfeng Xu**.

The current manuscript uses the [complete artifact](GitHub-upload/artifacts/ic-2026-11-27/). Start with the commands below. Scripts at the repository root belong to an earlier manuscript; the current artifact includes the earlier checks that remain relevant.

## Quick start

Use Python 3.11 or later, with assertions enabled. Run these commands in a terminal.

```sh
git clone https://github.com/caimiaomiao6/safe-partial-rollbacks.git
cd safe-partial-rollbacks/GitHub-upload/artifacts/ic-2026-11-27
python verify_finite_results.py
python nonuniform_rollback.py --check nonuniform-results.json
```

These checks use only the Python standard library. They verify 20 saved codebooks on all 527,794 represented input blocks and 80 saved rate intervals. Downloading and extracting the repository ZIP is also sufficient; open a terminal in `GitHub-upload/artifacts/ic-2026-11-27/` before running the two Python commands. Do not use `python -O`, which disables assertions.

## Repository layout

```text
README.md
GitHub-upload/
    README.md
    artifacts/
        ic-2026-11-27/
            README.txt
            README-symbolic.txt
            SHA256SUMS.json
            *.py
            requirements-symbolic.txt
            finite-results/
            symbolic-results/
            workflow-graphs/
            figures/
            ...
```

`GitHub-upload` is the existing upload directory. All commands below assume that the working directory is `GitHub-upload/artifacts/ic-2026-11-27/`, as in the quick start.

## Find a result

| Material | Files and instructions |
| --- | --- |
| Finite codebooks and coding results | [finite-results/](GitHub-upload/artifacts/ic-2026-11-27/finite-results/), checked by `verify_finite_results.py` |
| Balanced allocation | [balanced-results.json](GitHub-upload/artifacts/ic-2026-11-27/balanced-results.json), with `check_balanced_profiles.py` and `check_balanced_codebooks.py` |
| Symbolic decoding | [README-symbolic.txt](GitHub-upload/artifacts/ic-2026-11-27/README-symbolic.txt) and [symbolic-results/](GitHub-upload/artifacts/ic-2026-11-27/symbolic-results/) |
| Workflow dependency graphs | [workflow-graphs/](GitHub-upload/artifacts/ic-2026-11-27/workflow-graphs/), including source attribution and the upstream license |
| Nonuniform rate certificates | [nonuniform-results.json](GitHub-upload/artifacts/ic-2026-11-27/nonuniform-results.json), checked by `nonuniform_rollback.py --check` |
| Figure sources | [figures/](GitHub-upload/artifacts/ic-2026-11-27/figures/); `Fig3-source.tex` produces Figure A.1 |
| Full reproduction commands and manuscript mapping | [README.txt](GitHub-upload/artifacts/ic-2026-11-27/README.txt) |

The symbolic checker needs the pinned Z3 package.

```sh
python -m pip install -r requirements-symbolic.txt
python verify_symbolic_results.py
```

After dependency installation, the saved-result checks run offline. Regenerating the nonuniform numerical candidates additionally needs NumPy, tested with version 2.3.5. The two detailed README files distinguish checking saved results from generating new results and timings.

## Experimental scope

The finite-code and rate experiments use generated event orders, checkpoint sets and probability laws. The symbolic experiments use six attributed dependency graphs from public WfInstances records, with generated checkpoints and observations. All required input files are included. These experiments check abstract undo-command safety; they do not execute application recovery or extract real compressed logs.

The results were recorded on 23 November 2026 and packaged on 27 November 2026. The documentation was corrected on 1 December 2026 without changing programs or experimental results. Timing measurements can differ across machines. Finite checks support the implementations on the stated instances and do not replace the mathematical proofs.

## Earlier materials and provenance

The root-level Python scripts, result files and `README.txt` are retained from an earlier manuscript. Their section and figure numbers belong to that version. Use the complete artifact linked above to reproduce the current manuscript. The [earlier root README](https://github.com/caimiaomiao6/safe-partial-rollbacks/blob/0d447990f1b4fd6a3ea0790bbdb23fc5ee1ca123/README.md) remains available in the repository history.

The supplementary README records the deposited snapshot. [SHA256SUMS.json](GitHub-upload/artifacts/ic-2026-11-27/SHA256SUMS.json) records the hashes of the 65 content files in the current artifact directory; its README entry is updated with this documentation correction. The original snapshot remains available in the repository history.
