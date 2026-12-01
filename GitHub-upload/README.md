# Current reproduction materials

The complete artifact for **Safe Partial Rollback from Compressed Checkpoint Logs**, by Siyuan Qiu and Jianfeng Xu, is in [artifacts/ic-2026-11-27/](artifacts/ic-2026-11-27/).

See the [repository homepage](../README.md) for installation and quick checks, the [full reproduction guide](artifacts/ic-2026-11-27/README.txt) for commands and manuscript mapping, and the [symbolic guide](artifacts/ic-2026-11-27/README-symbolic.txt) for Z3 and workflow inputs.

After cloning the repository, enter the complete path before running the checks.

```sh
cd safe-partial-rollbacks/GitHub-upload/artifacts/ic-2026-11-27
python verify_finite_results.py
python nonuniform_rollback.py --check nonuniform-results.json
```

The scripts at the repository root are historical. The current artifact contains the checks required by the current manuscript.
