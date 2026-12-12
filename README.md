# tfs-console · MEGA2 文本学词频统计台

把 MEGA2（Marx-Engels-Gesamtausgabe）第 I / II / IV 部分影印本转成可计量的词频统计库，并配一个可离线运行的浏览器控制台。方法论参照张一兵《回到马克思》第四版序言所标示的文本学路径。

**在线控制台**：https://wuqiuredmount.github.io/tfs-console/web/

> **说明**　控制台未完善，其实用处不大，具体文本词频统计，可使用AI直接进入MEGA2数据库生成自己想要的东西。具体思路可借鉴张一兵老师的《回到马克思》。数据库目前收录文本有限

## 这是什么

- 一套**统计衍生数据**：57 个文献单元、55 卷 MEGA2、55,348 页影印本经过文字层提取 / OCR、分词与计数后的结果
- 一个**零依赖前端**：深色学术台风格，十个面板，读 `web/data.js` 秒开；任意词查询按需加载 13 MB 统计库，在浏览器内用 sql.js 完成
- 一个**可复算的公开库**：`data/tfs-public.sqlite`（42.5 MB，7 张表，595,691 条正文词频）

## 这不是什么

- **不含 MEGA2 原文**。仓库只有计数与元数据，没有 `page.text`、没有全文索引、不提供在线 KWIC
- **不是完整 MEGA2**。只收录手头 55 卷（第 I 部分 25、第 II 部分 17、第 IV 部分 13），并非全集
- **不是张一兵著作的词频库**。库的主体是马恩文本；张一兵文本只收了两段序言（8,311 字符）作方法论参照

## 数据规模

| 项目 | 数值 |
|---|---|
| 文献单元 | 57（55 卷 MEGA2 + 2 段序言） |
| PDF 页数 | 55,348 |
| 全库词次（含前言/附录/资料卷） | 9,616,925 |
| 正文区词次（公开层统计口径） | 6,982,663（72.6%） |
| 正文词频记录（n ≥ 2） | 595,691 行 / 135,651 个词形 |
| 受控术语表 | 105 条（中德对照，五层分类） |

## 数据库结构

公开库 `data/tfs-public.sqlite`：

| 表 | 行数 | 内容 |
|---|---|---|
| `volume` | 57 | 卷号、部分、年代、页数、语种、是否有文字层 |
| `doc_stats` | 57 | 每卷 tokens / types / `body_tokens` |
| `term_freq` | 595,691 | 词形 × 卷 的正文频次（n ≥ 2） |
| `term_pol` | 87,177 | 正/负引述频次（启发式） |
| `cooc` | 22,315 | 同页共现 |
| `bigram` | 17,093 | 二元组 |
| `term_year` | 647 | 5 年档分布 |

建表语句见 [`db/schema.sql`](db/schema.sql)，字段说明见 [`docs/数据字典.md`](docs/数据字典.md)。

## 快速开始

### 1. 浏览控制台

浏览器出于同源策略，不允许 `file://` 页面读取压缩库，因此需要一个静态服务器：

```bash
cd tfs-console
python -m http.server 8000
# 打开 http://127.0.0.1:8000/web/
```

首屏只读 `web/data.js`（585 KB），秒开；第一次在「任意词统计」里查询时才会下载 `data/tfs-public.sqlite.gz`（13.3 MB）并在浏览器内解压、建库，之后不再联网。

### 2. 命令行查库

```bash
python tools/query.py volumes
python tools/query.py term mehrwert
python tools/query.py term Produktionsverhältnisse --top 20
python tools/query.py top --n 50
python tools/query.py compare MEGA2-2/5 MEGA2-2/10
python tools/query.py export mehrwert --out mehrwert.csv
```

### 3. 直接用 SQL

```sql
-- 某词的分卷分布（每万词）
SELECT f.vol_id, f.n, ROUND(f.n * 10000.0 / d.body_tokens, 1) AS per10k
FROM term_freq f JOIN doc_stats d USING(vol_id)
WHERE f.term = 'mehrwert'
ORDER BY per10k DESC;
```

```bash
sqlite3 data/tfs-public.sqlite < your_query.sql
```

## 控制台面板

| 面板 | 数据来源 | 说明 |
|---|---|---|
| 语料总览 | data.js | 层级、年代—体量、TTR、57 卷清单 |
| 词频榜 | data.js | 按层级/年代/最小频次筛 |
| 概念史曲线 | data.js | 5 年档每万词密度 |
| 断裂检测 | data.js | 相邻年代档频次比的对数 |
| 术语索引 | data.js | 105 条中德对照、五层分类、正负频次 |
| 思想构境网络 | data.js | 同页共现力导向图 |
| 版本比对 | compare.js | 《资本论》六个版本的 G² 关键性（预计算） |
| 全文检索 | — | 公开层无原文，仅说明如何接入私有库 |
| 任意词统计 | tfs-public.sqlite.gz + sql.js | 任意德文词形的总量、分部、年代、分卷分布 |
| 数据与下载 | 静态 | SQLite / CSV / 术语表下载与口径 |

## 目录结构

```
tfs-console/
├── data/
│   ├── tfs-public.sqlite      公开统计库（42.5 MB）
│   ├── tfs-public.sqlite.gz   前端按需加载（13.3 MB）
│   ├── terms.json             105 条中德术语表
│   └── exports/术语矩阵.csv    术语 × 卷 每万词矩阵
├── db/schema.sql              建表语句
├── tools/
│   ├── build_public_db.py     从私有全库裁剪公开库
│   ├── build_web_data.py      生成版本比对数据
│   └── query.py               CLI 查询
├── web/
│   ├── index.html             控制台
│   ├── data.js                前端快照（600 词）
│   ├── compare.js             版本比对预计算
│   └── vendor/sql-wasm.js|wasm
└── docs/
    ├── 使用说明.md
    ├── 数据字典.md
    └── 方法论.md
```

## 重建公开库

需要本机私有全库 `tfs.sqlite`（含 55,348 页原文，不随仓库分发）：

```bash
python tools/build_public_db.py --source "/path/to/tfs.sqlite"
python tools/build_web_data.py
```

`build_public_db.py` 只导出计数与元数据，自动剔除 `page.text`、FTS 索引与原文路径。

## 已知限度

- **只统计正文区**：前言、附录、资料卷（约 263 万词次）在私有库中有，公开库不计入默认口径
- **两卷 OCR**：II/2、II/4.1 第 2 册无原生文字层，走 MinerU OCR，德语历史拼写与断行仍有误差
- **跨语种不可直接比**：II/7 法文版、II/9 英文版按德语规则切词
- **无页级数据**：公开层最细到“卷”，无法在线还原页序密度与章节切分
- **未做词形还原**：复合词与派生词分列计数

## 许可与引用

- 代码：[MIT](LICENSE)
- 统计衍生数据：[CC BY-NC 4.0](LICENSE-DATA.md)，仅限研究与教学
- MEGA2 影印本著作权属原出版者（Dietz Verlag / 国际马恩全集编辑委员会），本仓库不包含原文
- 建议引用：wuqiuredmount. *tfs-console: MEGA2 文本学词频统计台*. GitHub, 2026. https://github.com/wuqiuredmount/tfs-console
