"""Kamus Ulun - sentence explainer, part 1 (no AI model yet).

explain(text)          -> a dict with one entry per word and the counts
format_explanation(r)  -> the text the bot / terminal shows

Every meaning comes from data/kamus.csv. A word that is not verified is listed
as "belum ada di kamus" and is never guessed.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.lookup import find  # noqa: E402


def tokenize(text):
    return re.findall(r"[a-z']+", text.lower())


def explain(text):
    words = []
    for tok in tokenize(text):
        res = find(tok)
        verified = [e for e in res["entries"] if e["verified"] == "yes"] if res["status"] == "found" else []
        if verified:
            e = verified[0]
            words.append({"kata": tok, "status": "dikenal", "arti": e["indonesia"], "dialek": e["dialek"]})
        elif res["status"] == "found":
            words.append({"kata": tok, "status": "belum_diverifikasi", "arti": "", "dialek": ""})
        else:
            words.append({"kata": tok, "status": "tidak_ada", "arti": "", "dialek": ""})
    known = sum(1 for w in words if w["status"] == "dikenal")
    return {"text": text, "words": words, "known": known, "total": len(words)}


def format_explanation(r):
    if r["total"] == 0:
        return "Tulis satu kalimat Banjar dulu."
    lines = ["**Kata per kata:**"]
    for w in r["words"]:
        if w["status"] == "dikenal":
            note = " (kata Indonesia)" if w["dialek"] == "indonesia" else ""
            lines.append(f"- {w['kata']} = {w['arti']}{note}")
        elif w["status"] == "belum_diverifikasi":
            lines.append(f"- {w['kata']} = (ada di data, belum diverifikasi)")
        else:
            lines.append(f"- {w['kata']} = (belum ada di kamus)")
    lines.append("")
    lines.append(f"Kamus mengenal {r['known']} dari {r['total']} kata.")
    if r["known"] == r["total"]:
        gloss = " ".join(w["arti"] for w in r["words"] if not w["arti"].startswith("("))
        lines.append(f"Terjemahan kasar (kata per kata): {gloss}")
        lines.append("Ini terjemahan harfiah, susunan kalimatnya mungkin belum alami.")
    else:
        lines.append("Karena ada kata yang belum dikenal, saya tidak membuat terjemahan lengkap.")
    return "\n".join(lines)


if __name__ == "__main__":
    print("Kamus Ulun - penjelas kalimat. Ketik satu kalimat, Enter untuk mencari. Kosongkan lalu Enter untuk keluar.")
    try:
        while True:
            text = input("\nKalimat: ").strip()
            if not text:
                break
            print(format_explanation(explain(text)))
    except (KeyboardInterrupt, EOFError):
        print("\nSampai jumpa.")