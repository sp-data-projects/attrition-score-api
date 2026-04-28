"""
Build Lambda dependency layer with Linux ARM64 packages.

Usage:
    python scripts/build_layer.py
"""

import shutil
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LAYER_DIR = PROJECT_ROOT / "layer"
PYTHON_DIR = LAYER_DIR / "python"
ZIP_PATH = LAYER_DIR / "layer.zip"

# boto3/botocore are already in the Lambda runtime — don't bundle them.
PACKAGES = [
    "fastapi",
    "mangum",
    "pydantic",
    "pydantic-settings",
    "pydantic-core",
    "xgboost",
    "scikit-learn",
    "pandas",
    "numpy",
    "joblib",
    "structlog",
    "python-jose[cryptography]",
    "starlette",
    "anyio",
    "typing-extensions",
    "annotated-types",
    "sniffio",
    "idna",
    "certifi",
    "six",
    "cffi",
    "pycparser",
    "ecdsa",
    "cryptography",
]

# Don't strip tests from numpy/scipy — they have runtime imports into test modules.
SAFE_TO_STRIP = [
    "*.dist-info",
    "__pycache__",
    "docs",
    "doc",
    "examples",
    "*.pyi",
    "py.typed",
]

STRIP_TEST_DIRS = [
    "fastapi/tests",
    "starlette/tests",
    "pydantic/tests",
    "xgboost/testing",
    "joblib/test",
    "structlog/testing",
    "pandas/tests",
    "sklearn/tests",
    "numpy/tests",
]

# scipy submodules not needed by xgboost/scikit-learn predict path
SCIPY_STRIP = [
    "scipy/io",
    "scipy/spatial",
    "scipy/integrate",
    "scipy/interpolate",
    "scipy/signal",
    "scipy/ndimage",
    "scipy/fft",
    "scipy/cluster",
    "scipy/fftpack",
    "scipy/odr",
    "scipy/datasets",
    "scipy/misc",
    "scipy/constants",
    "scipy/optimize",
    "scipy/stats",
]


def clean() -> None:
    if LAYER_DIR.exists():
        shutil.rmtree(LAYER_DIR)
    PYTHON_DIR.mkdir(parents=True)


def install() -> None:
    print("Installing dependencies for Lambda (linux/arm64)...")
    subprocess.run(
        [
            sys.executable, "-m", "pip", "install",
            "--target", str(PYTHON_DIR),
            "--platform", "manylinux2014_aarch64",
            "--implementation", "cp",
            "--python-version", "3.11",
            "--only-binary=:all:",
            *PACKAGES,
        ],
        check=True,
    )


def strip() -> None:
    print("Stripping unnecessary files...")
    removed = 0
    for pattern in SAFE_TO_STRIP:
        for path in PYTHON_DIR.rglob(pattern):
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
            removed += 1

    for test_dir in STRIP_TEST_DIRS:
        p = PYTHON_DIR / test_dir
        if p.exists():
            shutil.rmtree(p)
            removed += 1

    for scipy_dir in SCIPY_STRIP:
        p = PYTHON_DIR / scipy_dir
        if p.exists():
            shutil.rmtree(p)
            removed += 1

    for so in PYTHON_DIR.rglob("*.so"):
        subprocess.run(["strip", "-S", str(so)], capture_output=True)

    unzipped_mb = sum(f.stat().st_size for f in PYTHON_DIR.rglob("*") if f.is_file()) / (1024 * 1024)
    print(f"Stripped {removed} items — unzipped size: {unzipped_mb:.1f} MB")
    if unzipped_mb > 250:
        print(f"WARNING: {unzipped_mb:.1f} MB exceeds Lambda 250 MB limit!")


def zip_layer() -> None:
    print("Zipping layer...")
    shutil.make_archive(str(ZIP_PATH).removesuffix(".zip"), "zip", str(LAYER_DIR), "python")

    size_mb = ZIP_PATH.stat().st_size / (1024 * 1024)
    print(f"\nLayer built: {ZIP_PATH}")
    print(f"Size: {size_mb:.1f} MB (zipped)")


if __name__ == "__main__":
    clean()
    install()
    strip()
    zip_layer()
