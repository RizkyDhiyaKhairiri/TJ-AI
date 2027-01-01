# -*- coding: utf-8 -*-
"""Audit cepat response chatbot TJ-AI lewat API lokal."""
import urllib.request
import json

API = "http://localhost:8601/api/chat"


def ask(q):
    data = json.dumps({"question": q}).encode()
    req = urllib.request.Request(
        API, data=data, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


TESTS = [
    ("berapa jumlah tweet kemarin", "kemarin, bukan hari ini"),
    ("berapa jumlah tweet kemaren", "kemaren -> kemarin"),
    ("berapa jumlah tweet hari ini", "hari ini"),
    ("berapa jumlah tweet selama 7 hari", "7 hari terakhir"),
    ("berapa tweet tentang keterlambatan hari ini", "keterlambatan + hari ini"),
    ("tampilkan tweet negatif tentang halte", "TAMPIL negatif halte"),
    ("tagar apa yang paling sering digunakan", "TOP tagar"),
    ("akun mana yang paling sering membahas transjakarta", "TOP akun"),
    ("kelompokkan tweet berdasarkan sentimen", "GROUP sentimen"),
    ("berapa jumlah tweet positif kemarin", "positif + kemarin"),
    ("berapa rata-rata like tweet kemarin", "AVG like kemarin"),
    ("tampilkan tweet tentang keterlambatan minggu ini", "TAMPIL + minggu ini"),
]

for q, label in TESTS:
    d = ask(q)
    print("== %s" % label)
    print("Q : %s" % q)
    print("A : %s" % d["answer"][:110])
    print("intent=%s waktu=%s topik=%s sentimen=%s kolom_top=%s"
          % (d.get("intent"), d.get("waktu", {}).get("tipe"),
             d.get("topik"), d.get("sentimen"), d.get("kolom_top")))
    print()
