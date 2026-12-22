"""Kamus Ulun - sentence explainer, part 2 (AI wording, with a guard).

translate(text) -> dict with the word breakdown (from explain.py) plus an
                   optional natural Indonesian sentence written by an AI model.

Rules:
- The AI is only called when EVERY word is verified in kamus.csv.
- The AI only gets the verified meanings and must use only those.
- A guard checks the answer. If it contains too many words that are not in the
  meanings, it is thrown away and the rough word-by-word version is shown.
"""
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.explain import explain, format_explanation  # noqa: E402

load_dotenv()

# Small words that may appear in a natural Indonesian sentence without being a dictionary meaning.
FUNCTION_WORDS = {
    "yang", "di", "ke", "dan", "dengan", "untuk", "itu", "ini", "ada", "akan", "sedang", "sudah",
    "dari", "pada", "juga", "saja", "lah", "kah", "nya", "ku", "mu", "adalah", "atau", "agar", "se",
}
MAX_EXTRA_WORDS = 1


def words_of(text):
    return re.findall(r"[a-z']+", text.lower())


def meanings_text(r):
    return "\n".join(f"- {w['kata']} = {w['arti']}" for w in r["words"])


def build_prompt(r):
    return (
        "Kamu membantu kamus bahasa Banjar dialek Kuala.\n"
        f"Kalimat Banjar: {r['text']}\n"
        "Arti tiap kata (sudah diverifikasi penutur asli):\n"
        f"{meanings_text(r)}\n\n"
        "Tugas: tulis SATU kalimat bahasa Indonesia yang wajar dan alami dari kalimat itu.\n"
        "Aturan:\n"
        "- Pakai hanya arti kata di daftar. Jangan menambah makna atau informasi baru.\n"
        "- Jika satu kata punya beberapa arti (dipisah '/'), pilih yang paling cocok.\n"
        "- Jangan menjelaskan apa-apa. Tulis kalimatnya saja."
    )


def guard(answer, r):
    """Return (ok, extra_words). ok is False if the answer has too many words we cannot trace."""
    allowed = set(FUNCTION_WORDS)
    for w in r["words"]:
        allowed.update(words_of(w["arti"]))
    extra = [t for t in words_of(answer) if t not in allowed]
    return len(extra) <= MAX_EXTRA_WORDS, extra


def call_llm(prompt):
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    resp = client.models.generate_content(
        model=os.environ["GEMINI_MODEL"],
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0),
    )
    return (resp.text or "").strip().splitlines()[0].strip() if resp.text else ""


def translate(text, llm=call_llm):
    r = explain(text)
    r["ai"] = ""
    r["ai_note"] = ""
    if r["total"] == 0 or r["known"] < r["total"]:
        return r  # unknown words: no AI, no guessing
    try:
        answer = llm(build_prompt(r))
    except Exception as e:  # missing key, rate limit, no internet ...
        r["ai_note"] = f"Penerjemah AI sedang tidak tersedia ({type(e).__name__})."
        return r
    ok, extra = guard(answer, r)
    if answer and ok:
        r["ai"] = answer
    else:
        r["ai_note"] = "Jawaban AI ditolak karena memuat kata yang tidak ada di kamus: " + ", ".join(extra) if answer else "AI tidak memberi jawaban."
    return r


def format_translation(r):
    out = format_explanation(r)
    if r.get("ai"):
        out += f"\n\n**Terjemahan alami (ditulis AI dari arti kata di atas):**\n{r['ai']}"
    elif r.get("ai_note"):
        out += f"\n\n{r['ai_note']}"
    return out


if __name__ == "__main__":
    print("Kamus Ulun - penerjemah kalimat. Ketik satu kalimat, Enter untuk mencari. Kosongkan lalu Enter untuk keluar.")
    try:
        while True:
            text = input("\nKalimat: ").strip()
            if not text:
                break
            print(format_translation(translate(text)))
    except (KeyboardInterrupt, EOFError):
        print("\nSampai jumpa.")