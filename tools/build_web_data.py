# -*- coding: utf-8 -*-
"""从公开库生成前端补充数据（版本比对 keyness）。

    python tools/build_web_data.py

产出 web/compare.js：window.TFS_COMPARE = {pairKey: {na, nb, topA, topB}}
"""
import itertools
import json
import math
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "tfs-public.sqlite")
OUT = os.path.join(ROOT, "web", "compare.js")

EDITIONS = ["MEGA2-2/5", "MEGA2-2/6", "MEGA2-2/7", "MEGA2-2/8", "MEGA2-2/9", "MEGA2-2/10"]


def keyness(con, na, nb, a, b, n=30):
    fa = {r[0]: r[1] for r in con.execute(
        "SELECT term, SUM(n) FROM term_freq WHERE vol_id=? GROUP BY term", (a,))}
    fb = {r[0]: r[1] for r in con.execute(
        "SELECT term, SUM(n) FROM term_freq WHERE vol_id=? GROUP BY term", (b,))}
    res = []
    for w in set(fa) | set(fb):
        ca, cb = fa.get(w, 0), fb.get(w, 0)
        if ca + cb < 4:
            continue
        ea = na * (ca + cb) / (na + nb)
        eb = nb * (ca + cb) / (na + nb)
        g = 2 * ((ca * math.log(ca / ea) if ca else 0) + (cb * math.log(cb / eb) if cb else 0))
        if ca == 0:
            g = 2 * cb * math.log(cb / eb)
        if cb == 0:
            g = 2 * ca * math.log(ca / ea)
        res.append((g, ca / na * 10000, cb / nb * 10000, w))
    res.sort(reverse=True)
    top_a = [{"w": w, "g2": round(g, 1), "per10k": round(ra, 1)} for g, ra, rb, w in res if ra > rb][:n]
    top_b = [{"w": w, "g2": round(g, 1), "per10k": round(rb, 1)} for g, ra, rb, w in res if rb > ra][:n]
    return {"na": na, "nb": nb, "topA": top_a, "topB": top_b}


def main():
    con = sqlite3.connect(DB)
    tokens = {r[0]: max(r[1] or 0, 1) for r in con.execute("SELECT vol_id, body_tokens FROM doc_stats")}
    out = {}
    for a, b in itertools.permutations(EDITIONS, 2):
        out["%s|%s" % (a, b)] = keyness(con, tokens.get(a, 1), tokens.get(b, 1), a, b)
    con.close()
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("window.TFS_COMPARE=")
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    print("写出 %s（%d 对比较，%.1f KB）" % (
        os.path.relpath(OUT, ROOT), len(out), os.path.getsize(OUT) / 1024))


if __name__ == "__main__":
    main()
