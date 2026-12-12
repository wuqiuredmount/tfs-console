# -*- coding: utf-8 -*-
"""tfs-console 公开库查询工具（只依赖标准库）。

    python tools/query.py volumes
    python tools/query.py term mehrwert
    python tools/query.py top --n 40
    python tools/query.py compare MEGA2-2/5 MEGA2-2/10
    python tools/query.py export mehrwert --out mehrwert.csv
"""
import argparse
import csv
import math
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "tfs-public.sqlite")

NORM = {"werth": "wert", "werths": "werts", "werthe": "werte", "waare": "ware",
        "waaren": "ware", "theil": "teil", "theils": "teils", "thun": "tun",
        "thut": "tut", "oekonomie": "ökonomie", "process": "prozess",
        "processe": "prozesse", "prozeß": "prozess", "eigenthum": "eigentum",
        "eigenthümer": "eigentümer", "nothwendig": "notwendig",
        "nöthig": "nötig", "hülfe": "hilfe"}
SUFFIX = (("werths", "werts"), ("werth", "wert"), ("theils", "teils"),
          ("theil", "teil"), ("thums", "tums"), ("thum", "tum"), ("niss", "nis"))


def norm(s):
    t = (s or "").strip().lower().replace("ß", "ss")
    t = NORM.get(t, t)
    for a, b in SUFFIX:
        if t.endswith(a):
            return t[:-len(a)] + b
    return t


def terms(c):
    return {r[0]: {"id": r[0], "title": r[1], "part": r[2], "y0": r[3], "y1": r[4],
                   "lang": r[5], "body": r[6] or 0}
            for r in c.execute("""SELECT v.id, v.title, v.part, v.year_from, v.year_to,
                                         v.lang, d.body_tokens
                                  FROM volume v LEFT JOIN doc_stats d ON d.vol_id=v.id""")}


def cmd_volumes(c, a):
    print(f"{'卷':<16}{'部':>3}{'年代':>12}{'正文词次':>12}  标题")
    for v in terms(c).values():
        print(f"{v['id']:<16}{v['part']:>3}{str(v['y0'] or '?')+'-'+str(v['y1'] or '?'):>12}"
              f"{v['body']:>12}  {v['title']}")


def cmd_term(c, a):
    key = norm(a.term)
    per = c.execute("SELECT vol_id, n FROM term_freq WHERE term=? ORDER BY n DESC", (key,)).fetchall()
    if not per:
        print(f"『{a.term}』（归一化 {key}）无记录。相近词形：")
        for w, n in c.execute("""SELECT term, SUM(n) n FROM term_freq WHERE term LIKE ?
                                 GROUP BY term ORDER BY n DESC LIMIT 12""", (key + "%",)):
            print(f"  {w:<28}{n:>8}")
        return
    vs = terms(c)
    total = sum(n for _, n in per)
    print(f"『{a.term}』→ {key}：正文 {total} 次，命中 {len(per)} 卷")
    print(f"{'卷':<16}{'次数':>8}{'每万词':>10}  标题")
    for vid, n in per[:a.top]:
        v = vs.get(vid, {})
        print(f"{vid:<16}{n:>8}{n / max(v.get('body', 1), 1) * 10000:>10.1f}  {v.get('title', '')[:40]}")


def cmd_top(c, a):
    rows = c.execute("""SELECT term, SUM(n) n, COUNT(DISTINCT vol_id) df FROM term_freq
                        GROUP BY term ORDER BY n DESC LIMIT ?""", (a.n,)).fetchall()
    print(f"{'词形':<30}{'频次':>10}{'卷数':>6}")
    for w, n, df in rows:
        print(f"{w:<30}{n:>10}{df:>6}")


def keyness(c, a_id, b_id, n=30):
    vs = terms(c)
    na = max(vs[a_id]["body"], 1)
    nb = max(vs[b_id]["body"], 1)
    fa = {r[0]: r[1] for r in c.execute(
        "SELECT term, SUM(n) FROM term_freq WHERE vol_id=? GROUP BY term", (a_id,))}
    fb = {r[0]: r[1] for r in c.execute(
        "SELECT term, SUM(n) FROM term_freq WHERE vol_id=? GROUP BY term", (b_id,))}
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
        res.append((g, ca / na * 1e4, cb / nb * 1e4, w))
    res.sort(reverse=True)
    print(f"{a_id}（正文 {na} 词）↔ {b_id}（正文 {nb} 词）  G² 关键性")
    print(f"\n{'A 偏高':<26}{'G²':>9}{'每万词':>9}")
    for g, ra, rb, w in [x for x in res if x[1] > x[2]][:n]:
        print(f"{w:<26}{g:>9.1f}{ra:>9.1f}")
    print(f"\n{'B 偏高':<26}{'G²':>9}{'每万词':>9}")
    for g, ra, rb, w in [x for x in res if x[2] > x[1]][:n]:
        print(f"{w:<26}{g:>9.1f}{rb:>9.1f}")


def cmd_export(c, a):
    key = norm(a.term)
    vs = terms(c)
    rows = c.execute("SELECT vol_id, n FROM term_freq WHERE term=? ORDER BY n DESC", (key,)).fetchall()
    total = sum(n for _, n in rows)
    out = a.out or f"freq_{key}.csv"
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["vol_id", "part", "year_from", "year_to", "title", "n", "body_tokens", "per10k", "share"])
        for vid, n in rows:
            v = vs.get(vid, {})
            w.writerow([vid, v.get("part"), v.get("y0"), v.get("y1"), v.get("title"), n,
                        v.get("body", 0), round(n / max(v.get("body", 1), 1) * 1e4, 2),
                        round(n / total * 100, 2) if total else 0])
    print(f"写出 {out}（{len(rows)} 卷，合计 {total} 次）")


def main():
    ap = argparse.ArgumentParser(description="tfs-console 公开统计库查询")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("volumes").set_defaults(f=cmd_volumes)
    p = sub.add_parser("term"); p.add_argument("term"); p.add_argument("--top", type=int, default=30)
    p.set_defaults(f=cmd_term)
    p = sub.add_parser("top"); p.add_argument("--n", type=int, default=40); p.set_defaults(f=cmd_top)
    p = sub.add_parser("compare"); p.add_argument("a"); p.add_argument("b"); p.add_argument("-n", type=int, default=30)
    p.set_defaults(f=lambda c, x: keyness(c, x.a, x.b, x.n))
    p = sub.add_parser("export"); p.add_argument("term"); p.add_argument("--out"); p.set_defaults(f=cmd_export)
    a = ap.parse_args()
    if not os.path.exists(DB):
        raise SystemExit("找不到 data/tfs-public.sqlite，请先运行 tools/build_public_db.py")
    c = sqlite3.connect(DB)
    a.f(c, a)
    c.close()


if __name__ == "__main__":
    main()
