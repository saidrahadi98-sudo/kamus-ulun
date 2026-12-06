import re
import pandas as pd
from collections import Counter

train = pd.read_csv("data/raw/palui_train.csv")
test = pd.read_csv("data/raw/palui_test.csv")
df = pd.concat([train, test], ignore_index=True)
print("train rows:", len(train), "| test rows:", len(test), "| total:", len(df))
print("columns:", list(df.columns))
print("empty cells:", int(df.isna().sum().sum()))

df["n"] = df["banjar"].astype(str).str.split().str.len()
print()
print("words per row:")
print(df["n"].describe().round(1))
print("rows with 12 words or fewer:", int((df["n"] <= 12).sum()))

def count_words(texts):
    c = Counter()
    for t in texts:
        c.update(re.findall(r"[a-z']+", str(t).lower()))
    return c

palui = count_words(df["banjar"])
hulu = count_words(pd.read_csv("data/raw/hulu_clean.csv")["bjn_hulu"])

print()
print("different words in Palui:", len(palui))
print("Palui words seen 5+ times that are NOT in the Hulu file:",
      sum(1 for w, c in palui.items() if c >= 5 and w not in hulu))
print()
print("top 30 of those words:")
new = [(c, w) for w, c in palui.items() if c >= 5 and w not in hulu]
for c, w in sorted(new, reverse=True)[:30]:
    print(c, w)

print()
print("5 short sample rows:")
for _, r in df[df["n"] <= 12].sample(5, random_state=1).iterrows():
    print("-", r["banjar"], "=>", r["indo"])