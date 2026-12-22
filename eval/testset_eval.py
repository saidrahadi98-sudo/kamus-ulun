"""Build the test CSVs from the speaker's sheet and measure the dictionary on them.

Usage (from the project folder):   python eval\\testset_eval.py baseline

Reads   speaker/test_kuala.xlsx
Writes  data/test_words.csv, data/test_sentences.csv
        eval/results/lookup_<label>_words.csv    one row per test word
        eval/results/lookup_<label>_summary.csv  the numbers of this run

RULE: the test words and sentences must never be added to kamus.csv.
"""
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.lookup import find  # noqa: E402

label = sys.argv[1] if len(sys.argv) > 1 else "baseline"
(ROOT / "eval" / "results").mkdir(parents=True, exist_ok=True)
XLSX = ROOT / "speaker" / "test_kuala.xlsx"
STOP = {"dengan", "yang", "di", "ke", "dari", "untuk", "dan", "atau", "ber", "me"}


def clean(v):
    return "" if pd.isna(v) else str(v).strip()


def words_of(text):
    return set(re.findall(r"[a-z']+", text.lower())) - STOP


def stem(w):          # very rough: lets "mengambil" and "ambil" count as the same word
    return re.sub(r"^(meng|men|mem|me|ber|di|ter)", "", w)


# ---------- 1. build the test CSVs
kata = pd.read_excel(XLSX, sheet_name="Kata", dtype=str)
kata = pd.DataFrame({"kata": kata["kata_kuala"].map(clean).str.lower(),
                     "arti_indonesia": kata["arti_indonesia"].map(clean),
                     "catatan": kata["catatan"].map(clean)})
kata = kata[kata["kata"] != ""].reset_index(drop=True)
kata.to_csv(ROOT / "data" / "test_words.csv", index=False, encoding="utf-8-sig")

kal = pd.read_excel(XLSX, sheet_name="Kalimat", dtype=str)
kal = pd.DataFrame({"kalimat": kal["kalimat_kuala"].map(clean),
                    "arti_indonesia": kal["arti_indonesia"].map(clean),
                    "register": kal["register"].map(clean),
                    "catatan": kal["catatan"].map(clean)})
kal = kal[kal["kalimat"] != ""].reset_index(drop=True)
norm = lambda s: re.sub(r"[^a-z ]", "", s.lower()).strip()
kal["sama_dengan_artinya"] = [("yes" if norm(a) == norm(b) else "no") for a, b in zip(kal["kalimat"], kal["arti_indonesia"])]
kal.to_csv(ROOT / "data" / "test_sentences.csv", index=False, encoding="utf-8-sig")
print(f"test words: {len(kata)} | test sentences: {len(kal)}")
same = kal[kal["sama_dengan_artinya"] == "yes"]
if len(same):
    print("sentences whose meaning is identical to the Kuala text (check these with the speaker):")
    for i, r in same.iterrows():
        print(f"  row {i + 1}: {r['kalimat']}")

# ---------- 2. single-word lookup
rows = []
for _, r in kata.iterrows():
    res = find(r["kata"])
    entries = res["entries"]
    verified = [e for e in entries if e["verified"] == "yes"]
    if verified:
        status = "found_verified"
        given = " / ".join(e["indonesia"] for e in verified)
        want = {stem(w) for w in words_of(r["arti_indonesia"])}
        have = {stem(w) for w in words_of(given)}
        meaning = "same" if want & have else "CHECK"
    elif entries:
        status, given, meaning = "found_unverified", "", ""
    elif res["status"] == "suggest":
        status, given, meaning = "suggestion_only", "maybe: " + ", ".join(res["suggestions"]), ""
    else:
        status, given, meaning = "not_found", "", ""
    rows.append({"kata": r["kata"], "arti_penutur": r["arti_indonesia"], "status": status,
                 "arti_kamus": given, "arti_cocok": meaning})
wd = pd.DataFrame(rows)
wd.to_csv(ROOT / "eval" / "results" / f"lookup_{label}_words.csv", index=False, encoding="utf-8-sig")

n = len(wd)
n_hit = int((wd["status"] == "found_verified").sum())
n_sug = int((wd["status"] == "suggestion_only").sum())
n_miss = int((wd["status"] == "not_found").sum())
n_unv = int((wd["status"] == "found_unverified").sum())
print()
print(f"WORDS ({n})")
print(f"  answered with a verified meaning: {n_hit} ({n_hit / n:.0%})")
print(f"  found but not verified:           {n_unv}")
print(f"  only a spelling suggestion:       {n_sug}")
print(f"  not in the dictionary:            {n_miss}")
print("  per word:")
for _, r in wd.iterrows():
    extra = f" -> {r['arti_kamus']}" if r["arti_kamus"] else ""
    flag = "  <- CHECK the meaning" if r["arti_cocok"] == "CHECK" else ""
    print(f"   {r['kata']:<12} {r['status']:<16} (speaker: {r['arti_penutur']}){extra}{flag}")

# ---------- 3. sentences: how many words does the dictionary know?
tot = cov = full = 0
for s in kal["kalimat"]:
    toks = re.findall(r"[a-z']+", s.lower())
    ok = [find(t)["status"] == "found" and any(e["verified"] == "yes" for e in find(t)["entries"]) for t in toks]
    tot += len(toks); cov += sum(ok); full += all(ok)
print()

def corpus_counts(path, columns):
    path = ROOT / path
    if not path.exists():
        return None
    df = pd.read_csv(path, dtype=str).fillna("")
    c = {}
    for col in columns:
        for line in df[col]:
            for t in re.findall(r"[a-z']+", line.lower()):
                c[t] = c.get(t, 0) + 1
    return c

hulu = corpus_counts("data/raw/hulu_clean.csv", ["bjn_hulu"])
palui = corpus_counts("data/raw/palui_train.csv", ["banjar"])
in_hulu = in_palui = None
print()
if hulu is not None and palui is not None:
    in_hulu = sum(1 for w in wd["kata"] if hulu.get(w, 0) > 0)
    in_palui = sum(1 for w in wd["kata"] if palui.get(w, 0) > 0)
    print(f"CORPUS CHECK: {in_hulu} of {n} test words occur at least once in the Hulu text, {in_palui} in Palui")
else:
    print("CORPUS CHECK skipped (data/raw files not found)")

pd.DataFrame([{
    "label": label, "words_in_hulu_text": in_hulu, "words_in_palui_text": in_palui, "words": n, "word_hit_verified": n_hit, "word_hit_rate": round(n_hit / n, 3),
    "word_unverified": n_unv, "word_suggestion_only": n_sug, "word_not_found": n_miss,
    "sentences": len(kal), "sentence_token_coverage": round(cov / tot, 3), "sentences_fully_covered": full,
}]).to_csv(ROOT / "eval" / "results" / f"lookup_{label}_summary.csv", index=False)
print(f"\nsaved eval/results/lookup_{label}_words.csv and lookup_{label}_summary.csv")