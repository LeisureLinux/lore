---
title: "Swarmholler：1186 万条书目，塞进 1.71 GiB 离线搜"
date: 2026-12-23
slug: swarmholler-offline-anna-search
category: 技术/工具
author: FreeLAMP.com
original_source: "一手核对：GitHub [emberian/swarmholler](https://github.com/emberian/swarmholler)（Python，创建于 2026-12-16）README/GUIDE.md；[Project-ELYX/ATor](https://github.com/Project-ELYX/ATor) README 与在线看板；GitHub API 仓库元数据（star/fork/commit/issue）；issue #1/#4/#5 及评论；HN 讨论 [50954980](https://news.ycombinator.com/item?id=50954980)；Mastodon @boud 的提交频率统计。背景报道见 Tom's Hardware（Joel Loynds，2026-12-22）。"
description: "Anna's Archive 于 2026-12-16 被关停后，开发者 emberian 在 GitHub 上放出 Swarmholler——一个把书目 dump 导入本地 SQLite + FTS5、完全离线搜索的书与论文搜索引擎。首次构建产出 11,861,671 条记录、1.71 GiB 数据库（构建期需约 11 GiB 空间，含 4.5 GB 元数据下载）。它不只做索引：选定文件后能查哪条 torrent 含它、按 infohash 校验清单、只取需要的那几个分片、再用目录里的 MD5 核对结果；有 DOI 的论文还能走 OpenAlex 找开放获取 PDF。但 README 自己就把最大的坑写在标题里：一篇 200 KB 的 BMJ 论文藏在 639 MB 的 ZIP 里，而那个 ZIP 又在一个覆盖十万条记录的 torrent 里——要拿 200 KB 得先下几百兆再扔掉。配套的 ATor 看板则在做另一件事：追踪 swarm 健康度，README 记录 25,386 条 torrent、1.67 亿文件，其中 86% 的 torrent 做种者不超过 5 人。本文还记录了这个项目绕不开的争议——作者账号在 Mastodon 上被指出 12 月提交量异常（8,314 次提交分布在 28 个仓库），以及 Swarmholler 自身没有 LICENSE 文件、也没有披露 AI 辅助情况。"
published: true
---

# Swarmholler：1186 万条书目，塞进 1.71 GiB 离线搜

> 一手核对：[GitHub emberian/swarmholler](https://github.com/emberian/swarmholler) README/GUIDE.md、[Project-ELYX/ATor](https://github.com/Project-ELYX/ATor)、issue #1/#4/#5、HN [50954980](https://news.ycombinator.com/item?id=50954980)。

Anna's Archive 在 **2026 年 12 月 16 日**被关停。服务器一停，跟着它一起消失的还有一个能力：**你没法再搜了。**

不是文件没了——文件还在几万个 torrent 里做种。是**索引没了**。

这几天 GitHub 上冒出两个工具在补这个洞。一个负责「还能不能搜到」，一个负责「还能不能下到」。今天说前一个：**Swarmholler**。

## Swarmholler 是什么

一句话：**它是个本地搜索引擎，把书目 dump 导进 SQLite，然后完全离线搜。**

技术栈很朴素：

- **Python 3.11+** + **SQLite FTS5**（全文检索）
- **DuckDB** 在导入阶段读 Parquet
- **aria2** 做 torrent 传输和清单校验
- 没有服务器，没有账号，没有查询上传

首次构建的规模，README 里写得很具体：

| 项 | 数值 |
|---|---|
| 记录数 | **11,861,671** |
| SQLite 数据库 | **1.71 GiB** |
| 构建期需预留空间 | 约 11 GiB |
| 其中 HTTPS 下载的元数据 | 4.5 GB |

起步目录是把 **Z-Library 到 2022 年 8 月的快照**和 **Project Gutenberg** 合起来。之后可以一层层加：LibGen、Sci-Hub DOI 映射（约 1.73 GiB 压缩）、arXiv、IACR ePrint、SciMag，直到把 Anna's Archive 原始的 24 个分片全导进来——那一步要 **约 260 GB 压缩**，还得给 SQLite 索引另留空间。

## 它不只是索引：还能真的把文件下下来

这是 Swarmholler 和「又一个元数据搜索站」的区别。

选定一个文件后，它会：

1. 查哪条 torrent 含这个文件
2. **拿归档的 infohash 校验 torrent 清单**（确认是同一批东西）
3. **只请求需要的那几个分片**，不是整条 torrent
4. 下完之后**用目录里的 MD5 核对结果**
5. 匹配的留下，不匹配的丢掉

有 DOI 的论文还有一条捷径：走 **OpenAlex** 找开放获取 PDF（上限 64 MiB）。这一步会把你的 DOI 告诉 OpenAlex。

README 里那句总结值得抄下来（原文见文首引用）：**目录里的命中记录可以比最后一个做种者活得更久。哈希只能告诉你「你拿到的字节对不对」，它没法让人上线。**

这句话是整个项目的清醒之处，也是下面那个坑的根源。

## 最大的坑：为了 200 KB，先下 639 MB

**README 自己把这个坑写成了一个小节标题：「为什么一篇 200 kB 的论文需要 639 MB 下载？」**

它举的例子是一篇讲吞硬币的 BMJ 论文：

| 层 | 大小 |
|---|---|
| 你要的那个 PDF | **200,751 字节** |
| 它所在的 ZIP（`libgen.scimag44768000-44768999.zip`） | **639,239,745 字节** |
| 那个 ZIP 所在的 torrent | 覆盖 **100,000 条论文 ID** |

流程是：SciMag 索引把 DOI 映射到记录号和 MD5 → Swarmholler 校验 torrent 清单 → 请求那一个 ZIP → 把里面的 PDF 逐个跟预期 MD5 比 → 留下匹配的，扔掉 ZIP。

**作者自己的评价是：「为一张软盘都装得下的论文花这么多带宽。」**

这个 issue 已经有人开了（[#5](https://github.com/emberian/swarmholler/issues/5)，2026-12-21），建议是：**先把 ZIP 的索引部分下下来，按文件名决定实际要哪几个分片。** 因为 ZIP 本身就是随机访问结构——理论上只需要请求相关的那一段。

HN 上也有人指出了同一点。目前还没实现。

## 第二个坑：目录重叠，行数加起来是个「令人印象深刻的错误答案」

**各个集合是有重叠的。** 同一本书可能在 Z-Library 快照里有、在 LibGen 里有、在 SciMag 里也有。你把它们的行数相加，得到的数字会大得离谱——但它数的是**源记录**，不是**不同的作品**。

GUIDE.md 补了一句：记录总数有重叠，它们数的是源记录而不是不同的作品。

想知道自己机器上到底有什么，得看浏览器里的 **Local index coverage**，或者跑 `python3 inventory.py`。

## 第三个坑：December inventory 现在拉不到

这个跟工具本身无关，但会直接卡住新用户。

issue [#1](https://github.com/emberian/swarmholler/issues/1)（2026-12-18）问的就是「Anna's Archive 关了之后还能不能取回文件」。评论里有人试了：

> starter catalog 能用，但 December inventory 现在不行——它试图从 Web Archive 拉 dump，而那个是「temporarily offline」的。
>
> （编辑）Web Archive 现在对 `aa_sync.py` 里引用的 December inventory 文件返回 404。

**所以现状是：起步目录（Z-Library + Gutenberg）能建；想接 Anna's Archive 的完整元数据，得等 Web Archive 那边恢复。**

## ATor：另一个工具管的是「还能不能下到」

Swarmholler 解决搜索，**[ATor](https://project-elyx.github.io/ATor/) 解决可用性**。它是个看板，追踪整个 swarm 的健康度。

它的 README 给了个很硬的数字：**Anna's Archive 的服务器是大部分 swarm 的主要做种者——25,386 条 torrent，覆盖 1.67 亿个文件。** 服务器一停，最危险的那批 torrent 会**悄无声息地死掉**。

它按做种者数量分四档：

| 状态 | 定义 | README 记录数 |
|---|---|---|
| 💀 Dead | 0 做种者 | 6,390 条 / 321 TB |
| 🔴 Critical | 1–2 做种者 | 7,194 条 / 218 TB |
| 🟡 Endangered | 3–5 做种者 | 9,196 条 |
| 🟢 Healthy | >5 做种者 | 2,606 条 |

**README 的结论是：86% 的 swarm 做种者不超过 5 人。**

它还有个 **Bulk Seed Generator**：你告诉它有多少磁盘空间，它挑出最危险的、装得下的那些，给你一批 magnet。

⚠️ **但这里有个坑得说清楚：** ATor 看板页面上所有数字都是占位符（我刚才打开时全是 `—`），数据要靠 GitHub Actions 每 2 小时抓一次 UDP tracker。**README 里那张表是某个时间点的快照，不是实时值**——而且不同来源引用的数字互相不一致（有说 dead 6,893 / critical 3,269 的，也有说 6,390 / 7,194 的）。**看趋势可以，别把单个数字当准数。**

它自己也提醒：**「不要轮换：保留已完成和已死的 torrent，做种者数量可能是假的。」**

## 绕不开的争议：这个项目的代码是谁写的？

Tom's Hardware 的报道标题里专门点了这一条，值得单独说。

**Swarmholler 没有披露 AI 辅助情况。** Mastodon 上有人指出作者账号的提交量异常：用户 emberian 在 2026 年 12 月已经有 **8,314 次提交，分布在 28 个仓库**——那是对方发推之后 10 小时内的 1,100 次提交，**平均每 30 秒一次，很难相信有任何东西被检查过。**

我核对了一下 GitHub API：`emberian` 这个账号有 **534 个公开仓库**，创建于 2011 年，bio 自称是个 Rustacean、住在 lunar.town。而 Swarmholler 是 Python 项目。

HN 上有人转了更直接的观察：作者主页显示他当月在 26 个不同仓库里有 7,220 次提交，「我不觉得这不是 slop」。

**这个争议没法靠技术判断解决。** 但有两件事是确定的：

1. **Swarmholler 仓库里没有 LICENSE 文件**（GitHub API 的 `license` 字段是 `null`）——你想 fork 或二次开发，法律上是没有授权的
2. README 和 GUIDE.md 里**没有任何关于 AI 生成代码的声明**

## 还有几件该知道的事

**它不是官方工具。** README 最后一句写得很清楚：Swarmholler 是与 Anna's Archive 无关联的独立项目。

**BitTorrent 会暴露你的 IP。** GUIDE.md 明说：同 swarm 的 peer 能看到你的 IP 地址和 release infohash，而且客户端在传输过程中也会上传分片。**下载的同时你也在上传。**

**MD5 校验不等于安全。** GUIDE.md 的原话是：MD5 只检查与目录记录的一致性，**不确立作者身份，也不证明文件安全**。

**编码问题。** issue [#4](https://github.com/emberian/swarmholler/issues/4) 报告起步目录里有四对俄语书名/作者名存在可逆的编码损坏。

**项目很新。** 创建于 **2026-12-16**，最后一次 push 是 **2026-12-17**——也就是说，**发布第二天之后就没有提交过**。目前 2,470 star / 279 fork，9 个 open issue。

## 如果你只是想搜本书

最小路径：

```bash
git clone https://github.com/emberian/swarmholler.git
cd swarmholler
python3 -m venv .venv
.venv/bin/python -m pip install duckdb==2.0.1
.venv/bin/python fetch.py
.venv/bin/python build.py          # 约 11 GiB 空间，含 4.5 GB 下载
./swarmholler --author 'Le Guin' --title darkness
./swarmholler --open
```

建完之后**拔网线也能继续搜**。

想先试一下不用建索引：`./swarmholler --doi 10.21105/joss.00024` 会直接问 OpenAlex 要那篇论文的开放获取 PDF。

## 我的判断

**Swarmholler 是个技术上很干净的工具，但它站在一个不该被浪漫化的位置上。**

值得学的地方：**它把限制写在最显眼的地方**。那个「为什么 200 kB 的论文需要 639 MB」的小节标题、那句「目录命中能比最后一个做种者活得更久」、还有「行数相加是个令人印象深刻的错误答案」——**这三句话比任何功能列表都诚实。**

而它没有做的两件事也很明显：**没有 LICENSE，没有 AI 披露**。在一个提交量被公开质疑的项目里，这两条空白会让想认真用它的人犹豫。

**Anna's Archive 停了，但索引和文件是两回事。** Swarmholler 补的是索引那一半；ATor 盯的是文件那一半。两个都还很新，都在等人把剩下的一半做完。

## 参考

- [GitHub emberian/swarmholler](https://github.com/emberian/swarmholler)（Python，Apache? 无 LICENSE）
- [Swarmholler GUIDE.md](https://github.com/emberian/swarmholler/blob/main/GUIDE.md) — 索引构建、检索与取回细节
- [Project-ELYX/ATor](https://github.com/Project-ELYX/ATor) / [在线看板](https://project-elyx.github.io/ATor/)
- [issue #1：Anna's Archive 取回状态](https://github.com/emberian/swarmholler/issues/1)
- [issue #5：优化从 ZIP 里取论文](https://github.com/emberian/swarmholler/issues/5)
- [HN 讨论](https://news.ycombinator.com/item?id=50954980)（369 分）
- Tom's Hardware：New open-source tool revives searching the shuttered Anna's Archive（Joel Loynds，2026-12-22）
