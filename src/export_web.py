"""Kamus Ulun - export the dictionary for the website.

Run:  python src/export_web.py
Reads data/kamus.csv and writes docs/kamus.json (the website reads this file).

Privacy/honesty rule: for words that are NOT verified, the meaning is left empty,
so a draft meaning can never be seen in the page source.
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.lookup import VARIANTS  # noqa: E402

KEEP = ["banjar", "indonesia", "dialek", "verified", "contoh_kuala", "contoh_hulu",
        "contoh_indonesia", "contoh_tidak_dikenal", "catatan"]

df = pd.read_csv(ROOT / "data" / "kamus.csv", dtype=str, encoding="utf-8-sig").fillna("")
rows = []
for _, r in df.iterrows():
    row = {k: r[k] for k in KEEP}
    if row["verified"] != "yes":
        row["indonesia"] = ""
        row["contoh_hulu"] = row["contoh_indonesia"] = ""
    rows.append(row)

out = ROOT / "docs"
out.mkdir(exist_ok=True)
(out / "kamus.json").write_text(
    json.dumps({"variants": VARIANTS, "words": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"wrote docs/kamus.json: {len(rows)} words, {sum(1 for r in rows if r['verified'] == 'yes')} verified")
