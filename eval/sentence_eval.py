"""Kamus Ulun - sentence-level evaluation.

Run:  python eval\\sentence_eval.py <label>          (no AI calls, free, repeatable)
      python eval\\sentence_eval.py <label> --ai     (also asks the AI for fully known sentences)

Reads data/test_sentences.csv (written by the Kuala speaker, never added to kamus.csv).
Measures, for every test sentence:
  - how many of its words the dictionary knows (full / partial / none)
  - for the known words: does their dictionary meaning show up in the speaker's own Indonesian meaning?
  - the honesty rule: the AI is called ONLY for fully known sentences
Saves eval/results/sentences_<label>.csv and sentences_<label>_summary.csv
"""
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.translate import translate, call_llm  # noqa: E402

label = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "run"
use_ai = "--ai" in sys.argv

ts = pd.read_csv(ROOT / "data" / "test_sentences.csv", dtype=str, encoding="utf-8-sig").fillna("")


def toks(text):
    return re.findall(r"[a-z']+", text.lower())


def meaning_in_reference(meaning, ref_tokens):
    """True if some word of the dictionary meaning (or a close form of it) occurs in the speaker's meaning.
    Rough on purpose: a synonym (e.g. 'mau' vs 'ingin') counts as a miss, so check the list by hand."""
    for m in toks(re.sub(r"\(.*?\)", "", meaning)):
        if m in ref_tokens:
            return True
        if len(m) >= 4:
            stem = m[:5]
            if any(r.startswith(stem) for r in ref_tokens):
                return True
    return False


calls = {"n": 0}


def counting_llm(prompt):          # offline stand-in: counts how often the AI WOULD be called
    calls["n"] += 1
    return ""


llm = call_llm if use_ai else counting_llm
rows = []
for _, s in ts.iterrows():
    r = translate(s["kalimat"], llm=llm)
    ref = toks(s["arti_indonesia"])
    known_w = [w for w in r["words"] if w["status"] == "dikenal"]
    agree = sum(1 for w in known_w if meaning_in_reference(w["arti"], ref))
    frac = r["known"] / r["total"] if r["total"] else 0
    group = "full" if r["known"] == r["total"] and r["total"] else ("partial" if frac >= 0.5 else "mostly_unknown")
    rows.append({
        "kalimat": s["kalimat"], "arti_penutur": s["arti_indonesia"], "identik": s["sama_dengan_artinya"],
        "kata": r["total"], "dikenal": r["known"], "coverage": round(frac, 2), "group": group,
        "arti_cocok": agree, "arti_dicek": len(known_w),
        "tidak_dikenal": " ".join(w["kata"] for w in r["words"] if w["status"] != "dikenal"),
        "ai": r.get("ai", ""), "ai_note": r.get("ai_note", ""),
    })
df = pd.DataFrame(rows)
(ROOT / "eval" / "results").mkdir(parents=True, exist_ok=True)
df.to_csv(ROOT / "eval" / "results" / f"sentences_{label}.csv", index=False, encoding="utf-8-sig")

n = len(df)
full = int((df["group"] == "full").sum())
part = int((df["group"] == "partial").sum())
low = int((df["group"] == "mostly_unknown").sum())
tot_w, known_w = int(df["kata"].sum()), int(df["dikenal"].sum())
chk, ok = int(df["arti_dicek"].sum()), int(df["arti_cocok"].sum())
ai_calls = int((df["group"] == "full").sum()) if use_ai else calls["n"]
print(f"\nSENTENCES ({n}), label: {label}")
print(f"  every word known (full):        {full} ({full / n:.0%})")
print(f"  half or more known (partial):   {part} ({part / n:.0%})")
print(f"  mostly unknown:                 {low} ({low / n:.0%})")
print(f"  words known: {known_w} of {tot_w} ({known_w / tot_w:.0%})")
print(f"  known words whose meaning shows up in your own meaning: {ok} of {chk} ({ok / chk:.0%})")
print(f"  AI called {ai_calls} time(s); sentences with an unknown word: {n - full} -> AI calls for them: {ai_calls - full if ai_calls > full else 0}")
print("\n  sentences where a known word's meaning did NOT show up (check by hand):")
for _, x in df[df["arti_cocok"] < df["arti_dicek"]].iterrows():
    print(f"   - {x['kalimat']}  |  your meaning: {x['arti_penutur']}")
if use_ai:
    print("\n  AI sentences for fully known sentences:")
    for _, x in df[df["group"] == "full"].iterrows():
        print(f"   - {x['kalimat']}\n       yours: {x['arti_penutur']}\n       AI:    {x['ai'] or x['ai_note']}")

pd.DataFrame([{
    "label": label, "sentences": n, "full": full, "partial": part, "mostly_unknown": low,
    "words": tot_w, "words_known": known_w, "known_word_meaning_agrees": ok, "known_word_meaning_checked": chk,
}]).to_csv(ROOT / "eval" / "results" / f"sentences_{label}_summary.csv", index=False)
print(f"\nsaved eval/results/sentences_{label}.csv and sentences_{label}_summary.csv")