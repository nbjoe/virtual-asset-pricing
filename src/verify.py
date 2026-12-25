"""Verify uncompressed data integrity and compare all regenerated tables."""
import gzip
import hashlib
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
for row in pd.read_csv(ROOT / "data/manifest.csv").itertuples():
    with gzip.open(ROOT / "data" / row.file, "rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != row.sha256_uncompressed:
        raise ValueError(f"Data mismatch: {row.file}")

for reference in sorted((ROOT / "results").glob("*.csv")):
    actual = pd.read_csv(ROOT / "output" / reference.name)
    expected = pd.read_csv(reference)
    pd.testing.assert_frame_equal(
        actual, expected, check_dtype=False, rtol=1e-8, atol=1e-10
    )
    print(f"{reference.name}: {len(actual):,} rows OK")
