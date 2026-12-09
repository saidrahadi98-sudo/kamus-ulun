"""Turn the speaker's checked Excel sheets into data/kamus.csv.

Every file speaker/kata_kuala_*.xlsx is read (sheet "Kata"). Run it again after each new batch.
Nothing here is guessed: the speaker's answers are copied, and every doubtful row is flagged.
"""
import glob
import pandas as pd

DIALEK_OK = {"kuala", "hulu", "both"}

# Manual corrections where the speaker's answer is clear but did not fit the columns.
# Every entry says where it comes from, so it can be checked later.
OVERRIDES = {
    # speaker note: asa is closer to "rasa" (hasa ulun lain pang = rasaku lain pang); my draft "satu" was wrong
    "asa": {"indonesia": "rasa", "verified": "yes"},
}

def clean(v):
    v = "" if pd.isna(v) else str(v).strip()
    return "" if v in {"-", "nan"} else v

rows = []
for path in sorted(glob.glob("speaker/kata_kuala_*.xlsx")):
    sheet = pd.read_excel(path, sheet_name="Kata", dtype=str).fillna("")
    for _, r in sheet.iterrows():
        word = clean(r["banjar"]).lower()
        if not word:
            continue
        ab = clean(r["arti_benar"]).lower()
        dialek_raw = clean(r["dialek"]).lower()
        fix = clean(r["arti_yang_benar"])
        form = clean(r["bentuk_kuala"])
        note = clean(r["catatan"])

        # The speaker wrote corrected example sentences in "bentuk_kuala". Two or more words = a sentence.
        contoh_kuala = form if len(form.split()) >= 2 else ""
        bentuk = form if len(form.split()) == 1 else ""

        if dialek_raw in DIALEK_OK:
            dialek = dialek_raw
        elif dialek_raw == "indonesia":      # speaker: same as Indonesian, no separate Banjarnese word
            dialek = "both"
            note = (note + " | Catatan penutur: sama dengan bahasa Indonesia").strip(" |")
        else:
            dialek = "tidak tahu"

        indonesia = clean(r["saran_arti_AI"]) if ab == "ya" else ""
        verified = "yes" if (ab == "ya" and dialek in {"kuala", "both"}) else "no"
        perlu_cek = "no" if verified == "yes" else "yes"

        row = {
            "banjar": word, "indonesia": indonesia, "dialek": dialek, "verified": verified,
            "bentuk_kuala": bentuk, "contoh_kuala": contoh_kuala,
            "contoh_hulu": clean(r["contoh_banjar"]), "contoh_indonesia": clean(r["contoh_indonesia"]),
            "catatan": note, "perlu_cek": perlu_cek,
            "source": "Hulu corpus (Mendeley, CC BY 4.0) + speaker check: " + path.replace("\\", "/").split("/")[-1],
        }
        if word in OVERRIDES:
            row.update(OVERRIDES[word])
            row["perlu_cek"] = "no" if row["verified"] == "yes" else "yes"
        rows.append(row)

df = pd.DataFrame(rows).drop_duplicates(subset="banjar", keep="last")
df.to_csv("data/kamus.csv", index=False, encoding="utf-8-sig")

print("words:", len(df))
print("verified (meaning checked, Kuala or both):", int((df["verified"] == "yes").sum()))
print("need a second look:", int((df["perlu_cek"] == "yes").sum()))
print("dialect:", df["dialek"].value_counts().to_dict())
print()
print("words to ask the speaker about:")
for _, r in df[df["perlu_cek"] == "yes"].iterrows():
    print("-", r["banjar"], "| dialek:", r["dialek"], "|", r["catatan"][:90])