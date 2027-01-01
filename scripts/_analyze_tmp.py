import sys, csv, glob, re, collections
files = glob.glob(r"C:\rizky\TJ-AI\datasets\raw\*.csv")
rows = {}
for f in files:
    with open(f, encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            rows[r["tweet_id"]] = r
print("files:", len(files), "unique tweets:", len(rows))
dates = collections.Counter(r["tanggal"][:7] for r in rows.values())
print("months:", dict(sorted(dates.items())))
akun = collections.Counter(r["akun"] for r in rows.values())
print("top akun:", akun.most_common(10))
tag = collections.Counter()
for r in rows.values():
    for h in re.findall(r"#(\w+)", r["teks"]):
        tag[h.lower()] += 1
print("top tagar:", tag.most_common(15))
vocab = ["telat","terlambat","molor","gangguan","halte","koridor","penuh","padat","sesak","macet","rusak","mogok","bagus","nyaman","rute","pengalihan","tarif","ac ","kotor","kecewa","baik","lancar","terima kasih","keren","mantap","lrt","mikrotrans","infotransjakarta"]
low = {k: r["teks"].lower() for k, r in rows.items()}
for w in vocab:
    print(f"  {w!r}: {sum(1 for t in low.values() if w in t)}")
