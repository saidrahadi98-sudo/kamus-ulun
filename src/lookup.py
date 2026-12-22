"""Look up a Banjarnese (Kuala) word in data/kamus.csv.

find(word)           -> a dict: {"status": "found" | "suggest" | "not_found", ...}
format_answer(result) -> the text the bot will show

The dictionary only gives meanings that a Kuala speaker has checked (verified = yes).
"""
import difflib
import re
from pathlib import Path

import pandas as pd

KAMUS_PATH = Path(__file__).resolve().parent.parent / "data" / "kamus.csv"

# Spelling variants that the speaker confirmed (haja is sometimes written aja).
VARIANTS = {"aja": "haja", "bejalan": "bajalan"}

_kamus = None


def load():
    """Read kamus.csv once and keep it in memory."""
    global _kamus
    if _kamus is None:
        _kamus = pd.read_csv(KAMUS_PATH, dtype=str, encoding="utf-8-sig").fillna("")
    return _kamus


def normalize(word):
    """Lowercase and remove spaces and punctuation around the word."""
    return re.sub(r"[^a-z']", "", word.lower().strip())


def find(word):
    kamus = load()
    w = normalize(word)
    if not w:
        return {"status": "empty", "word": word, "entries": [], "suggestions": []}

    for candidate in (w, VARIANTS.get(w)):
        if candidate:
            rows = kamus[kamus["banjar"] == candidate]
            if len(rows):
                return {"status": "found", "word": w, "entries": rows.to_dict("records"), "suggestions": []}

    # not found: suggest similar words (typos), at most 3
    close = difflib.get_close_matches(w, list(kamus["banjar"]), n=3, cutoff=0.8)
    status = "suggest" if close else "not_found"
    return {"status": status, "word": w, "entries": [], "suggestions": close}


def _example(e):
    """Pick one example sentence.

    - If the speaker wrote a Kuala sentence, use it only when it really contains this word.
      (The speaker often rewrote the whole Hulu sentence, and the new one may not use the word.)
    - If the speaker did not write one, use the Hulu example, but only when the speaker knew every word in it.
    """
    if e["contoh_kuala"]:
        tokens = re.findall(r"[a-z']+", e["contoh_kuala"].lower())
        return f"Contoh (Kuala): {e['contoh_kuala']}" if e["banjar"] in tokens else ""
    if e["contoh_hulu"] and not e["contoh_tidak_dikenal"]:
        return f"Contoh (dari data dialek Hulu): {e['contoh_hulu']} = {e['contoh_indonesia']}"
    return ""


def format_answer(result):
    if result["status"] == "empty":
        return "Tulis satu kata Banjar yang ingin dicari."
    if result["status"] == "not_found":
        return (f"Kata **{result['word']}** belum ada di kamus ini. "
                "Kamus ini hanya berisi kata yang sudah dicek penutur Kuala, jadi saya tidak menebak.")
    if result["status"] == "suggest":
        parts = []
        for s in result["suggestions"]:
            k = load()
            ents = k[k["banjar"] == s]
            arti = ents.iloc[0]["indonesia"] if len(ents) else ""
            parts.append(f"**{s}** ({arti})" if arti else f"**{s}**")
        options = ", ".join(parts)
        return f"Kata **{result['word']}** belum ada di kamus ini. Maksudmu: {options}? (Ini hanya tebakan ejaan, belum tentu artinya sama.)"

    parts = []
    for e in result["entries"]:
        if e["verified"] != "yes":
            line = (f"**{e['banjar']}** ada di data, tetapi artinya belum diverifikasi penutur Kuala, "
                    "jadi saya tidak menampilkannya.")
            if e["catatan"]:
                line += f"\nCatatan: {e['catatan']}"
            parts.append(line)
            continue
        if e["dialek"] == "indonesia":
            line = f"**{e['banjar']}** adalah kata bahasa Indonesia ({e['indonesia']}), bukan kata khas Banjar (menurut penutur Kuala)."
            if e["catatan"] and not e["catatan"].startswith("Penutur: kata bahasa Indonesia"):
                line += f"\nCatatan: {e['catatan']}"
            parts.append(line)
            continue
        if e["dialek"] == "bukan kuala":
            line = f"**{e['banjar']}** ({e['indonesia']}) bukan bentuk Kuala."
        else:
            line = f"**{e['banjar']}** = {e['indonesia']} (Kuala, terverifikasi)"
        if e["catatan"]:
            line += f"\nCatatan: {e['catatan']}"
        ex = _example(e)
        if ex:
            line += f"\n{ex}"
        parts.append(line)
    return "\n\n".join(parts)


if __name__ == "__main__":
    print("Kamus Ulun. Ketik satu kata, Enter untuk mencari. Kosongkan lalu Enter untuk keluar.")
    try:
        while True:
            text = input("\nKata: ").strip()
            if not text:
                break
            print(format_answer(find(text)))
    except (KeyboardInterrupt, EOFError):
        print("\nSampai jumpa.")