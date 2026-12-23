"""Turn the speaker's checked Excel sheets into data/kamus.csv.

Every file speaker/kata_kuala_*.xlsx is read (sheet "Kata"). Run it again after each new batch.
Nothing here is guessed: the speaker's answers are copied, and every doubtful row is flagged.
The speaker speaks Kuala only, so "hulu" or "both" is never decided from this speaker's answers.
"""
import glob
import pandas as pd

DIALEK_OK = {"kuala", "hulu", "both"}
FOLLOWUP = "penutur Kuala, jawaban lanjutan lewat pemilik proyek 2026-12-10 dan 2026-12-14"

# Corrections from the speaker's follow-up answers, relayed by the project owner.
# "contoh_tidak_dikenal" = the word in the Hulu example sentence that the speaker did not know.
# Rows with that field filled must not show their Hulu example in the bot.
OVERRIDES = {
    "asa":    {"indonesia": "rasa", "dialek": "kuala", "verified": "yes",
               "catatan": "Penutur: asa lebih ke arah 'rasa' (hasa ulun lain pang = rasaku lain pang). Tebakan awal 'satu' salah."},
    "aku":    {"indonesia": "aku / saya", "dialek": "bukan kuala", "verified": "yes",
               "catatan": "Penutur: bukan bentuk Kuala. Pakai ulun (sopan) atau unda (kasar/ramah, ke orang yang sudah dikenal, mis. teman)."},
    "ka":     {"indonesia": "ke", "dialek": "kuala", "verified": "yes", "contoh_tidak_dikenal": "ahtrit",
               "catatan": "Dipakai di Kuala."},
    "handak": {"indonesia": "mau", "dialek": "kuala", "verified": "yes", "contoh_tidak_dikenal": "awal",
               "catatan": "Dipakai di Kuala."},
    "haja":   {"indonesia": "saja", "dialek": "kuala", "verified": "yes", "contoh_tidak_dikenal": "andi",
               "catatan": "Kadang 'aja', kadang 'haja'; keduanya benar dan dipakai di Kuala."},
    "kami":   {"indonesia": "kami", "dialek": "kuala", "verified": "yes", "contoh_tidak_dikenal": "baandup",
               "catatan": "Sama dengan bahasa Indonesia; dipakai di Kuala."},
    "pada":   {"indonesia": "pada / dari", "dialek": "kuala", "verified": "yes", "contoh_tidak_dikenal": "tacakah",
               "catatan": "Dipakai di Kuala."},
    "tadi":   {"indonesia": "tadi", "dialek": "kuala", "verified": "yes", "contoh_tidak_dikenal": "bakuling",
               "catatan": "Kata Indonesia yang dipakai bercampur dengan Kuala."},
    "katuju": {"indonesia": "suka", "dialek": "kuala", "verified": "yes", "contoh_tidak_dikenal": "mambanjur",
               "catatan": "Dipakai di Kuala."},
    "rumah":  {"dialek": "kuala", "verified": "yes",
               "catatan": "Penutur: kata Indonesia, tidak ada kata Banjar lain atau sama saja."},
    "banar":  {"catatan": "Penutur: artinya bisa 'sekali' atau 'benar', tergantung kata yang dipakai."},
    # second follow-up (2026-12-14), relayed by the project owner
    "jangan": {"indonesia": "jangan", "dialek": "kuala", "verified": "yes",
               "catatan": "Penutur: kata Indonesia; boleh dipakai di Kuala maupun di tempat lain."},
    "mama":   {"indonesia": "mama / ibu (panggilan anak)", "dialek": "kuala", "verified": "yes", "contoh_tidak_dikenal": "maarun",
               "catatan": "Penutur: sebagian anak memanggil ibu 'mama'; orang Banjar yang kental memakai 'uma'."},
    "nintu":  {"contoh_tidak_dikenal": "andi", "perlu_cek": "no",
               "catatan": "Penutur belum yakin dengan 'nintu'. Bentuk yang dikenal penutur untuk 'itu': ngitu / ngintu."},
    # third round (2026-12-22): the owner (a native Kuala speaker) answered directly
    "bajalan": {"catatan": "Penutur: kadang diucapkan 'bejalan' (pengaruh bahasa Indonesia)."},
    "nitu":   {"catatan": "Penutur: 'nitu' sama dengan 'ngitu' / 'ngintu' (itu)."},
    "ngini":  {"catatan": "Penutur: 'ng' ditambahkan di depan, seperti 'ngitu' dari 'itu'."},
    "uma":    {"catatan": "Penutur: panggilan anak untuk ibu; 'mama' juga dipakai."},
    "lalu":   {"contoh_kuala": "nyaman lalu",
                "catatan": "Penutur: dipakai setelah kata sifat, mis. 'nyaman lalu' = enak sekali."},
    # fourth round (2026-12-24)
    "situ":   {"catatan": "Penutur: kadang dipakai untuk menunjuk orang (seperti 'kamu'), dan bisa terdengar kasar. Kata ini juga ada di bahasa Jawa; menurut ingatan penutur, kemungkinan dibawa lewat orang Jawa dulu (belum dipastikan). Dipakai juga di Hulu."},
    "pas":    {"catatan": "Penutur: bisa berarti 'saat', atau sama seperti 'pas' dalam bahasa Indonesia, tergantung kalimat."},
    "nyaman": {"indonesia": "enak / nyaman"},
}

# New entries the speaker gave in the follow-up.
ADDITIONS = [
    {"banjar": "unda", "indonesia": "saya / aku", "dialek": "kuala", "verified": "yes",
     "catatan": "Penutur: kasar/ramah, dipakai ke orang yang sudah dikenal (mis. teman). Bentuk sopan: ulun."},
    {"banjar": "ngitu", "indonesia": "itu", "dialek": "kuala", "verified": "yes",
     "catatan": "Penutur: kadang dipakai dalam percakapan akrab dengan orang yang dikenal (mis. teman). Bentuk lain: ngintu."},
    {"banjar": "bungas", "indonesia": "cantik", "dialek": "kuala", "verified": "yes",
     "catatan": "Salah satu kata untuk 'cantik'; sinonim: bengkeng, langkar."},
    {"banjar": "bengkeng", "indonesia": "cantik", "dialek": "kuala", "verified": "yes",
     "catatan": "Salah satu kata untuk 'cantik'; sinonim: bungas, langkar."},
    {"banjar": "langkar", "indonesia": "cantik", "dialek": "kuala", "verified": "yes",
     "catatan": "Salah satu kata untuk 'cantik'; sinonim: bungas, bengkeng."},
    {"banjar": "badahuluan", "indonesia": "duluan", "dialek": "kuala", "verified": "yes",
     "catatan": "Penutur: mis. 'ulun badahuluan' = saya duluan. Kata 'hulu' sendiri tidak berarti 'dulu'.",
     "source": "penutur Kuala (pemilik proyek), 2026-12-24"},
    {"banjar": "pabila", "indonesia": "jika / kapan", "dialek": "tidak tahu", "verified": "no",
     "catatan": "", "catatan_penutur": "mungkin berarti 'jika / kapan', belum pasti",
     "source": "penutur Kuala (pemilik proyek), 2026-12-24"},
]

def clean(v):
    v = "" if pd.isna(v) else str(v).strip()
    return "" if v in {"-", "nan"} else v

rows = []
for path in sorted(glob.glob("speaker/kata_kuala_*.xlsx")):
    sheet = pd.read_excel(path, sheet_name="Kata", dtype=str).fillna("")
    fname = path.replace("\\", "/").split("/")[-1]
    for _, r in sheet.iterrows():
        word = clean(r["banjar"]).lower()
        if not word:
            continue
        ab = clean(r["arti_benar"]).lower()
        dialek_raw = clean(r["dialek"]).lower()
        form = clean(r["bentuk_kuala"])
        note = clean(r["catatan"])
        if not (ab or dialek_raw or form or note):   # the speaker has not answered this word yet
            continue

        fix = clean(r["arti_yang_benar"]) if "arti_yang_benar" in sheet.columns else ""
        if "contoh_kuala" in sheet.columns:          # newer sheets have their own column for Kuala examples
            contoh_kuala, bentuk = clean(r["contoh_kuala"]), form
        else:                                        # batch 1: the speaker wrote sentences in "bentuk_kuala"
            contoh_kuala = form if len(form.split()) >= 2 else ""
            bentuk = form if len(form.split()) == 1 else ""
        unknown = clean(r["contoh_tidak_dikenal"]) if "contoh_tidak_dikenal" in sheet.columns else ""

        if dialek_raw in DIALEK_OK:
            dialek = dialek_raw
        elif dialek_raw == "indonesia":      # speaker: an Indonesian word, used in Kuala speech
            dialek = "indonesia"
        else:
            dialek = "tidak tahu"

        # the meaning is the checked draft, or the speaker's short correction (4 words at most)
        if ab == "ya":
            indonesia = clean(r["saran_arti_AI"])
        elif ab in {"tidak", "ragu"} and fix and len(fix.split()) <= 4:
            indonesia = fix
        else:
            indonesia = ""
        verified = "yes" if (indonesia and dialek in {"kuala", "both", "indonesia"}) else "no"

        row = {
            "banjar": word, "indonesia": indonesia, "dialek": dialek, "verified": verified,
            "bentuk_kuala": bentuk, "contoh_kuala": contoh_kuala,
            "contoh_hulu": clean(r["contoh_banjar"]), "contoh_indonesia": clean(r["contoh_indonesia"]),
            "contoh_tidak_dikenal": unknown, "catatan": "", "catatan_penutur": note, "perlu_cek": "",
            "source": "Hulu corpus (Mendeley, CC BY 4.0) + speaker check: " + fname,
        }
        if word in OVERRIDES:
            row.update(OVERRIDES[word])
            row["source"] += " + " + FOLLOWUP
        row["perlu_cek"] = row.get("perlu_cek") or ("no" if row["verified"] == "yes" else "yes")
        rows.append(row)

for a in ADDITIONS:
    row = {"bentuk_kuala": "", "contoh_kuala": "", "contoh_hulu": "", "contoh_indonesia": "",
           "contoh_tidak_dikenal": "", "perlu_cek": "no", "source": FOLLOWUP}
    row.update(a)
    rows.append(row)

df = pd.DataFrame(rows).drop_duplicates(subset="banjar", keep="last")
cols = ["banjar", "indonesia", "dialek", "verified", "bentuk_kuala", "contoh_kuala", "contoh_hulu",
        "contoh_indonesia", "contoh_tidak_dikenal", "catatan", "catatan_penutur", "perlu_cek", "source"]
df[cols].to_csv("data/kamus.csv", index=False, encoding="utf-8-sig")

print("words:", len(df))
print("verified:", int((df["verified"] == "yes").sum()))
print("need a second look:", int((df["perlu_cek"] == "yes").sum()))
print("dialect:", df["dialek"].value_counts().to_dict())
print()
print("words still to ask the speaker about:")
for _, r in df[df["perlu_cek"] == "yes"].iterrows():
    print("-", r["banjar"], "|", r["catatan"][:100])