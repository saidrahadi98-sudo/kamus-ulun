import re
import pandas as pd
from collections import Counter

path = "data/raw/banjarHulu_Indonesia.csv"
rows, bad = [], []

with open(path, encoding="utf-8-sig") as f:
    next(f)  # skip the header line
    for n, line in enumerate(f, start=2):
        line = line.rstrip("\r\n")
        parts = re.split(r",(?! )", line)   # split only on a comma with no space after it
        if len(parts) == 2:
            rows.append((parts[0].strip(), parts[1].strip()))
        elif line.count(",") == 1:   # a single comma with a space is the separator
            a, b = line.split(",")
            rows.append((a.strip(), b.strip()))
        else:
            bad.append((n, line))

df = pd.DataFrame(rows, columns=["bjn_hulu", "id"])
df.to_csv("data/raw/hulu_clean.csv", index=False)   # data/raw is ignored by Git

print("rows read OK:", len(df))
print("lines the rule could not split:", len(bad))
for n, line in bad[:10]:
    print("  line", n, ":", line)
print("duplicate rows:", int(df.duplicated().sum()))

words = Counter()
for line in df["bjn_hulu"]:
    words.update(re.findall(r"[a-z']+", line.lower()))

print()
print("different words:", len(words))
print("words seen at least 3 times:", sum(1 for c in words.values() if c >= 3))
print("one-word rows:", int((df["bjn_hulu"].str.split().str.len() == 1).sum()))
print()
print("top 40 words:")
for w, c in words.most_common(40):
    print(c, w)