import re
import pandas as pd
from collections import Counter

N = 300   # how many words to put on the list

df = pd.read_csv("data/raw/hulu_clean.csv").drop_duplicates()
df["bjn_hulu"] = df["bjn_hulu"].str.replace('"', "", regex=False)
df["id"] = df["id"].str.replace('"', "", regex=False)

counts = Counter()
best = {}   # word -> (words in sentence, banjar sentence, indonesian sentence)
for banjar, indo in zip(df["bjn_hulu"], df["id"]):
    tokens = re.findall(r"[a-z']+", banjar.lower())
    counts.update(tokens)
    for w in set(tokens):
        # prefer a short example, but with at least 3 words so it shows how the word is used
        if len(tokens) >= 3 and (w not in best or len(tokens) < best[w][0]):
            best[w] = (len(tokens), banjar, indo)

rows = []
for w, c in counts.most_common(N):
    n, b, i = best.get(w, (0, "", ""))
    rows.append({
        "banjar": w,
        "count": c,
        "contoh_banjar": b,
        "contoh_indonesia": i,
        "indonesia": "",       # speaker: meaning in Indonesian
        "bentuk_kuala": "",    # speaker: the Kuala form, if it differs
        "dialek": "",          # speaker: kuala / hulu / both
        "catatan": "",         # speaker: any note
    })

pd.DataFrame(rows).to_csv("data/candidates_kuala.csv", index=False, encoding="utf-8-sig")
print("saved", len(rows), "words to data/candidates_kuala.csv")