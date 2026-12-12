-- tfs-console 公开统计库结构（SQLite 3）
-- 由 tools/build_public_db.py 从本机私有全库裁剪生成；不含 MEGA2 原文。

PRAGMA journal_mode = OFF;

-- 卷元数据：57 个文献单元（55 卷 MEGA2 + 2 段张一兵序言）
CREATE TABLE volume (
  id             TEXT PRIMARY KEY,   -- 如 MEGA2-2/10、ZYB/01
  part           TEXT,               -- 0 序言 / 1 第I部分 / 2 第II部分 / 4 第IV部分
  part_name      TEXT,
  volume         TEXT,
  book           TEXT,
  title          TEXT,
  type           TEXT,               -- 著作/文章/草稿、摘录/笔记 等
  lang           TEXT,               -- de / fr / en / zh
  year_from      INT,
  year_to        INT,
  pages          INT,                -- PDF 页数
  has_textlayer  INT                 -- 1 原生文字层；0 走 OCR
);

-- 每卷统计
CREATE TABLE doc_stats (
  vol_id       TEXT PRIMARY KEY REFERENCES volume(id),
  part         TEXT,
  tokens       INT,                  -- 全库（含前言/附录/资料卷）
  types        INT,
  years        INT,
  body_tokens  INT                   -- 正文区词次（本库所有词频的分母）
);

-- 正文区词频：词形 × 卷，仅保留 n >= 2
CREATE TABLE term_freq (
  vol_id TEXT REFERENCES volume(id),
  term   TEXT,                       -- 已归一化（小写、ß→ss、Werth→Wert 等）
  n      INT
);
CREATE INDEX ixf ON term_freq(term);
CREATE INDEX ixv ON term_freq(vol_id);

-- 正/负频次：术语 ±100 字符窗口内的否定性引述识别（启发式）
CREATE TABLE term_pol (
  vol_id TEXT REFERENCES volume(id),
  term   TEXT,
  pos    INT,
  neg    INT
);
CREATE INDEX ixp ON term_pol(term);

-- 同页共现（受控词表内）
CREATE TABLE cooc (
  vol_id TEXT REFERENCES volume(id),
  a      TEXT,
  b      TEXT,
  n      INT
);
CREATE INDEX ixc ON cooc(a);

-- 二元组
CREATE TABLE bigram (
  vol_id TEXT REFERENCES volume(id),
  w1     TEXT,
  w2     TEXT,
  n      INT
);

-- 5 年档年代分布
CREATE TABLE term_year (
  year   INT,
  vol_id TEXT,                       -- '*' 表示全库汇总
  term   TEXT,
  n      INT
);

-- 构建信息
CREATE TABLE meta (k TEXT PRIMARY KEY, v TEXT);
