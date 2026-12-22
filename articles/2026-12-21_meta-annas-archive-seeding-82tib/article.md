---
title: "Meta 被诉：2000 台 AWS 服务器给 Anna's Archive 种了 82 TiB 盗版书"
date: 2026-12-21
slug: meta-annas-archive-seeding-82tib
category: 技术/解读
author: FreeLAMP.com
description: "2026-12-16/17 作者在加州北区联邦法院提交简易判决动议：Meta 2022-10 到 2024-06 用 BitTorrent 从 LibGen 和 Anna's Archive 下载盗版书训练 Llama，同时默认开启上传（seeding），专家估算上传约 82 TiB（下载 333 TiB），高峰期使用 2000+ AWS 服务器。Anna's Archive 同周因法律执法关闭。2025-06 Chhabria 法官裁定训练 Llama 是合理使用，但 seeding 是否构成独立侵权未决。Meta 辩称上传是 BitTorrent 协议的固有特性、是合理使用下载的附属行为。OpenAI 的对比：同样下载但没开上传。Meta 回应截止 2027-01-12，听证 2027-02-25。"
published: true
---

# Meta 被诉：2000 台 AWS 服务器给 Anna's Archive 种了 82 TiB 盗版书

> 原文：[Tom's Hardware 报道](https://www.tomshardware.com/tech-industry/artificial-intelligence/meta-allegedly-seeded-82-tib-of-pirated-books-via-annas-archive-in-largest-known-piracy-operation-lawsuit-claims-2-000-aws-servers-ran-torrents-for-21-months)（Joel Loynds，2026-12-21）。一手核对 [TorrentFreak 详细拆解](https://torrentfreak.com/meta-answered-annas-archives-call-for-seeders-rightsholders-say/)、[The Benchmarque 数据整理](https://thebenchmarque.com/articles/2026-12-21-meta-annas-archive-82-tib-seeding-lawsuit-llama-fair-use-audit)、[MLQ.ai 汇总](https://mlq.ai/news/authors-say-meta-uploaded-82-tib-of-pirated-books-while-torrenting-for-ai/)。

2026 年 12 月 16-17 日，作者和出版商在加州北区联邦法院提交了简易判决动议，指控 Meta 在训练 Llama 时**不只是下载了盗版书，还通过 BitTorrent 把书种回了 Anna's Archive 的 swarm**。专家估算 Meta 上传了约 **82 TiB**（约 90 TB），下载了 333 TiB，高峰期使用了 **2000+ AWS 服务器**，持续 **21 个月**（2022-10 到 2024-06）。

## 背景：训练已判合理使用，seeding 没判

2025 年 6 月，Chhabria 法官在 Kadrey v. Meta 中裁定：**Meta 用盗版书训练 Llama 是合理使用**（transformative use）。但法官**没有裁定** Meta 在 torrent 过程中是否非法分发了这些书——这个问题被留给了后续审理。

这次动议就是针对这个未决问题。

## 三个动议

| 案号 | 提交日期 | 原告 | 核心指控 | 诉求 |
|------|---------|------|---------|------|
| Kadrey v. Meta (Doc 897) | 12-16 | 作者（Silverman、Coates 等 49 本书） | 782 份副本在 Meta 的 BitTorrent 共享中 | 分发责任 + 重新审视下载裁定 |
| Chicken Soup et al. (Doc 195) | 12-16 | 出版商（含 Carreyrou 的 Cambronne） | 82 TiB 上传 / 333 TiB 下载 / 2000+ AWS | 裁定上传不适用合理使用 |
| Entrepreneur Media (Doc 207) | 12-17 | 商业出版商（424 本书） | Llama 3 后页面浏览 9M+ → 3.8M | 裁定训练本身不是合理使用 |

## 82 TiB 这个数字怎么来的

**原告专家估算**，不是 Meta 承认的、也不是法庭认定的。

- 82 TiB 上传 / 333 TiB 下载
- 上传/下载比 ≈ 0.25（每下 4 字节传回 1 字节）
- 作者方称：Anna's Archive 的记录显示 Meta 在开始 torrent 前就出现在 9707 个 torrent 中的 9224 个（95%）的 seeder 列表里
- 出版商方称：精确上传量「是审判的问题，但发生这件事没有争议」

**技术细节：** BitTorrent 客户端默认行为是边下载边上传（piece 交换）。Meta 的工程师用的是**默认设置**——没有关闭上传。Meta 辩称这是 BitTorrent 协议的固有特性，不是主动分发。

**关键对比：** 出版商指出「Meta 用的每个程序都能不上传就下载，Meta 的竞争对手 OpenAI 做到了不上传就下载」。

## Anna's Archive 同周关闭

动议提交的同一天（12-16 前后），Anna's Archive 宣布**永久关闭**。运营者说他们被锁出了自己的服务器，看起来是法律执法行动。

Anna's Archive 之前向 AI 公司出售其盗版书库的访问权限，收费 **20 万美元/公司**（据 @ednewtonrex 在 Bluesky 上的说法）。

## Meta 的抗辩

Meta 之前的立场（2026 年初提出）：
1. 上传是「part-and-parcel」（不可分割的附属行为）——合理使用下载的附属部分
2. BitTorrent 用户之间互相上传是协议设计，任何 sharing 都是「inherent characteristic of the BitTorrent protocol」
3. Anna's Archive 是唯一能批量获取这些数据集的方式

**出版商的回应：** 上传是可选的。OpenAI 做到了不上传就下载。如果 Meta 的工程师只是没关默认设置，那是一个有代价的选择。

## 法律前沿

**目前没有法院裁定过** AI 公司是否可以因 seeding 盗版书而被追责。这个案子如果走到审判，会是第一个。

作者还请求法官**重新审视** 2025 年的下载裁定，引用了最高法院的 Warhol 判决和第三巡回法院最近的 Thomson Reuters v. ROSS 判决，认为「transformative use」的论证不成立。

## 时间线

- **2022-10**：Meta 开始从 LibGen / Anna's Archive torrent 盗版书
- **2024-06**：停止（约 21 个月）
- **2025-06**：Chhabria 裁定训练 Llama 是合理使用
- **2026-12-16**：作者动议 + Anna's Archive 关闭
- **2026-12-17**：出版商动议
- **2027-01-12**：Meta 回应截止
- **2027-02-25**：听证

## 对 AI 行业的信号

**数据获取的合规边界在收窄。** 以前「下载盗版数据训练 AI」可以用合理使用挡一下；现在「下载 + 默认上传」被拆成两个独立的法律行为，下载是合理使用，上传不是。

**基础设施规模是量刑因素。** 2000 台 AWS 服务器不是个人 torrent 机器的量级。这个规模让「无意的协议副作用」这个抗辩很难成立。

**Anna's Archive 的商业模式已经死了。** 20 万美元/公司卖盗版书库的生意，在 AI 公司被诉后没有存活空间。影子图书馆向 AI 行业出售数据的灰色产业链正在被执法行动和法律压力同时挤压。

## 参考

- [Tom's Hardware: Meta allegedly seeded 82 TB](https://www.tomshardware.com/tech-industry/artificial-intelligence/meta-allegedly-seeded-82-tib-of-pirated-books-via-annas-archive-in-largest-known-piracy-operation-lawsuit-claims-2-000-aws-servers-ran-torrents-for-21-months)
- [TorrentFreak: Meta answered Anna's Archive's call for seeders](https://torrentfreak.com/meta-answered-annas-archives-call-for-seeders-rightsholders-say/)
- [The Benchmarque: Meta Seeded 82 TiB](https://thebenchmarque.com/articles/2026-12-21-meta-annas-archive-82-tib-seeding-lawsuit-llama-fair-use-audit)
- [MLQ.ai: Authors say Meta uploaded 82 TiB](https://mlq.ai/news/authors-say-meta-uploaded-82-tib-of-pirated-books-while-torrenting-for-ai/)
- [TechSpot: Meta accused of torrenting 82TB](https://www.techspot.com/news/115056-meta-accused-torrenting-82tb-pirated-books-what-call.html)
- [Kadrey v. Meta, No. 3:23-cv-03417 (N.D. Cal.)](https://www.courtlistener.com/docket/74416428/)
