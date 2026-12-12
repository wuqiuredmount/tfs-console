# -*- coding: utf-8 -*-
"""从本机私有全库裁剪出可公开分发的统计衍生库。

私有库（默认 ../Text Word Frequency Statistics Project/db/tfs.sqlite）含 MEGA2 原文页，
不进入公开仓库。本脚本只导出计数与元数据：

    python tools/build_public_db.py
    python tools/build_public_db.py --source "D:/path/to/tfs.sqlite"

产出 data/tfs-public.sqlite：
    volume        卷元数据（不含 pdf 路径与 markdown 路径）
    doc_stats     每卷 tokens / types / body_tokens
    term_freq     正文区词频（n >= 2）
    term_pol      正/负频次
    cooc          同页共现
    bigram        二元组
    term_year     5 年档分布
    meta          构建信息与口径
"""
import argparse
import datetime as dt
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_SOURCE = os.path.join(
    os.path.dirname(ROOT), "Text Word Frequency Statistics Project", "db", "tfs.sqlite"
)
OUT = os.path.join(ROOT, "data", "tfs-public.sqlite")

SCHEMA = """
PRAGMA journal_mode=OFF;
CREATE TABLE volume(
  id TEXT PRIMARY KEY, part TEXT, part_name TEXT, volume TEXT, book TEXT,
  title TEXT, type TEXT, lang TEXT, year_from INT, year_to INT,
  pages INT, has_textlayer INT);
CREATE TABLE doc_stats(
  vol_id TEXT PRIMARY KEY, part TEXT, tokens INT, types INT, years INT,
  body_tokens INT);
CREATE TABLE term_freq(vol_id TEXT, term TEXT, n INT);
CREATE TABLE term_pol(vol_id TEXT, term TEXT, pos INT, neg INT);
CREATE TABLE cooc(vol_id TEXT, a TEXT, b TEXT, n INT);
CREATE TABLE bigram(vol_id TEXT, w1 TEXT, w2 TEXT, n INT);
CREATE TABLE term_year(year INT, vol_id TEXT, term TEXT, n INT);
CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT);
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=DEFAULT_SOURCE, help="私有 tfs.sqlite 路径")
    ap.add_argument("--min-n", type=int, default=2, help="词频入库阈值，默认 2")
    a = ap.parse_args()
    if not os.path.exists(a.source):
        sys.exit("找不到私有库：%s" % a.source)
    if os.path.exists(OUT):
        os.remove(OUT)

    src = sqlite3.connect(a.source)
    dst = sqlite3.connect(OUT)
    dst.executescript(SCHEMA)
    dst.execute("ATTACH DATABASE ? AS s", (a.source,))

    dst.execute("""INSERT INTO volume
        SELECT id, part, part_name, volume, book, title, type, lang,
               year_from, year_to, pages, has_textlayer
        FROM s.volume""")
    # 正文区 tokens 由 term_freq 汇总（含全部词形，不受 min-n 影响）
    dst.execute("""INSERT INTO doc_stats
        SELECT d.vol_id, d.part, d.tokens, d.types, d.years,
               COALESCE((SELECT SUM(n) FROM s.term_freq t
                         WHERE t.vol_id=d.vol_id AND t.zone='body'), 0)
        FROM s.doc_stats d""")
    dst.execute("INSERT INTO term_freq SELECT vol_id, term, n FROM s.term_freq "
                "WHERE zone='body' AND n>=?", (a.min_n,))
    dst.execute("INSERT INTO term_pol SELECT * FROM s.term_pol")
    dst.execute("INSERT INTO cooc SELECT * FROM s.cooc")
    dst.execute("INSERT INTO bigram SELECT * FROM s.bigram")
    dst.execute("INSERT INTO term_year SELECT * FROM s.term_year")

    dst.execute("CREATE INDEX ixf ON term_freq(term)")
    dst.execute("CREATE INDEX ixv ON term_freq(vol_id)")
    dst.execute("CREATE INDEX ixp ON term_pol(term)")
    dst.execute("CREATE INDEX ixc ON cooc(a)")
    dst.commit()
    dst.execute("DETACH DATABASE s")

    stats = {
        "schema_version": "1",
        "built_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "generator": "tools/build_public_db.py",
        "scope": "MEGA2 I/II/IV body zone, statistics only, no source text",
        "min_term_freq": str(a.min_n),
    }
    for k, v in stats.items():
        dst.execute("INSERT INTO meta VALUES(?,?)", (k, v))
    dst.commit()
    dst.execute("VACUUM")
    dst.close()
    src.close()

    size = os.path.getsize(OUT) / 1048576
    c = sqlite3.connect(OUT)
    print("写出 %s（%.1f MB）" % (os.path.relpath(OUT, ROOT), size))
    for t in ("volume", "doc_stats", "term_freq", "term_pol", "cooc", "bigram", "term_year"):
        print("  %-10s %d 行" % (t, c.execute('SELECT COUNT(*) FROM "%s"' % t).fetchone()[0]))
    c.close()


if __name__ == "__main__":
    main()
