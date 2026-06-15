"""
verify_env.py
DTM Team 13 — environment sanity check.

Run this AFTER installing dependencies (see Step 1 in README/CLAUDE.md).
It imports every package the project needs, prints the version of each,
and runs one tiny PyTorch operation + one MLflow call to prove they work
end-to-end (not just that they import).

Usage (with .venv activated):
    python verify_env.py

A green "ALL CHECKS PASSED" line at the end means you can proceed to Step 2.
"""

import sys
import importlib
import traceback


REQUIRED = [
    "torch",
    "torchvision",
    "mlflow",
    "sklearn",        # scikit-learn imports as 'sklearn'
    "matplotlib",
    "numpy",
    "pandas",
    "PIL",            # pillow imports as 'PIL'
]


def check_imports() -> bool:
    print(f"Python: {sys.version.split()[0]}  ({sys.executable})")
    print("-" * 60)
    ok = True
    for pkg in REQUIRED:
        try:
            mod = importlib.import_module(pkg)
            version = getattr(mod, "__version__", "unknown")
            print(f"  OK   {pkg:<14} {version}")
        except Exception as e:
            ok = False
            print(f"  FAIL {pkg:<14} {e}")
    return ok


def check_torch_op() -> bool:
    """Run one tiny tensor operation. Confirms torch is actually usable."""
    try:
        import torch
        x = torch.randn(4, 4)
        y = x @ x.T          # 4x4 matmul
        assert y.shape == (4, 4)
        print(f"  OK   torch matmul produced shape {tuple(y.shape)} on {x.device}")
        return True
    except Exception:
        print("  FAIL torch tensor op:")
        traceback.print_exc()
        return False


def check_mlflow_log() -> bool:
    """Start an MLflow run, log a param + metric, end it. No server needed."""
    try:
        import mlflow
        mlflow.set_experiment("env-verification")
        with mlflow.start_run(run_name="smoke-test"):
            mlflow.log_param("hello", "world")
            mlflow.log_metric("dummy_metric", 0.42)
        print("  OK   mlflow run logged (see ./mlruns/)")
        return True
    except Exception:
        print("  FAIL mlflow logging:")
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("\n=== DTM Team 13 — environment check ===\n")
    a = check_imports()
    print()
    b = check_torch_op()
    c = check_mlflow_log()
    print("\n" + "=" * 60)
    if a and b and c:
        print("ALL CHECKS PASSED — environment is ready for Step 2.")
        sys.exit(0)
    else:
        print("SOME CHECKS FAILED — fix the errors above before continuing.")
        sys.exit(1)
