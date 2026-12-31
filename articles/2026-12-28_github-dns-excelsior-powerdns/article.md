---
title: "GitHub 把三层 DNS 收成一层：PowerDNS 加 Azure Blob 复制"
date: 2026-12-28
slug: github-dns-excelsior-powerdns
category: 架构/基础设施
author: FreeLAMP.com
original_source: "一手核对：GitHub Blog 原文 [Re-architecting GitHub's DNS: Building a simpler, more resilient stack](https://github.blog/engineering/architecture-optimization/re-architecting-githubs-dns-building-a-simpler-more-resilient-stack/)（Fabian Aguilar Gomez / @tsusdere，2026-12-28）；Lightning Stream 官方 README（PowerDNS/lightningstream，LMDB ↔ 对象存储、per-record last-modified 合并、eventual consistency）；GitHub 贡献 Azure 后端的两个上游 PR：PowerDNS/simpleblob #114（2025-11-13 提，2026-01-26 合）与 PowerDNS/lightningstream #121（2026-06-04 合），以及 Lightning Stream v1.0.0 发布说明（2026-06-04，作者 ptasker）。"
description: "2026-12-28 GitHub 工程博客：Edge Foundation 团队把内部 DNS 从三套系统（Unbound 递归缓存 → NSD 中间权威 → PowerDNS 隐藏主）重整为代号 Excelsior 的新栈，全部收拢到 PowerDNS 家族——PowerDNS Recursor 替 Unbound，PowerDNS Authoritative 替 NSD 和原 PowerDNS，另加 dnsdist，部署足迹压到每部署一台机器。验证用 dnstap 的影子流量把真实生产查询复制给新栈，旧栈继续回客户端，比较响应差异与延迟。刻意不走 AXFR/IXFR：zone transfer 会保留它想删掉的 primary/secondary 层级，还要传输权限、notify、serial 协调，且看不出哪些 zone 是新的。改为每台 host 跑同一套权威栈、接收同一份复制状态：用 Lightning Stream 把 PowerDNS 的 LMDB 数据库经共享 Azure Blob 容器同步（合入按每条记录 last-modified 取最新，删除带时间戳，最终一致；DNSSEC 密钥随库走），Blob 是协调点不在查询路径上；为此 GitHub 把 Azure 后端贡献给 Simpleblob 并接进 Lightning Stream（两笔上游 PR 已合，2026-06-04 发 v1.0.0）。另自建 Zone Updater：轮询 PowerDNS Authoritative REST API，比对权威 zone 与 recursor 配置，改写 forward-zones 配置并让 recursor 重载，使 zone 数据可达。公网 DNS 仍用 Route 53 + NS1。"
published: true
---

# GitHub 把三层 DNS 收成一层：PowerDNS 加 Azure Blob 复制

> 一手核对：[GitHub Blog 原文](https://github.blog/engineering/architecture-optimization/re-architecting-githubs-dns-building-a-simpler-more-resilient-stack/)（Fabian Aguilar Gomez，2026-12-28）、Lightning Stream README、两笔上游 PR（simpleblob #114、lightningstream #121）。

**一个内网 DNS 查询，以前要穿过三个不同系统；出事的时候，症状长得都一样。** GitHub 的 Edge Foundation 团队把它整个换掉了——项目代号 **Excelsior**（《星际迷航》里的 Excelsior 级星舰）。

## 一、旧架构：不是某一层坏了，是「交接」坏了

GitHub 原来的内部 DNS 是四条腿：

| 角色 | 组件 |
|---|---|
| 递归解析 + 缓存 | **Unbound** |
| 中间权威 nameserver | **NSD** |
| **隐藏主**（权威数据源） | **PowerDNS** |
| 公网权威（另外两个） | **Amazon Route 53** + **NS1** |

**问题不在任何一个组件，在他们之间：**

> 一次失败的解析，**可能来自缓存、中间服务层、权威源，或者连接它们的同步路径**。**症状相似、根因不同**——排障困难，恢复还得同时理解三套系统的行为与配置。

再加上公网那一侧：**Route 53 和 NS1 各自有 API、各自的配置模型、各自的传播行为、各自的监控面**，记录要在两边保持同步，出错时最难查。

## 二、Excelsior：全收进一个产品族

**新栈把内部 DNS 整体标准化到 PowerDNS：**

| 旧 | 新 |
|---|---|
| Unbound | **PowerDNS Recursor** |
| NSD + 旧 PowerDNS 权威层 | **PowerDNS Authoritative Server** |
| —— | 另获 **dnsdist**（PowerDNS 的 DNS-aware 流量管理） |

**收益写得很直白：三套各自运营的系统 → 一个平台；部署足迹压到「每次部署一台机器」。**

## 三、先验证再切：dnstap 影子流量

**这是整篇文章里我最喜欢的一段工程做法。**

> 在把生产流量切过去之前，我们用了 dnstap 的**影子能力**：**复制真实 DNS 查询**，把副本发给新的 PowerDNS 栈，**而客户端仍然由旧栈回答**。

**因为影子响应永远不会回给请求方，可以用真实的生产流量去压新栈而不冒可用性风险。** 于是：

- 比较新旧路径的**响应差异**
- 观察**延迟与资源用量**（真实负载下）

**「在把生产流量切过去之前，我们就有了证据」——这是把「架构迁移」从赌运气变成可测量的标准姿势。**

## 四、为什么不要 AXFR / IXFR：标准做法会把它想删的层级保留下来

**传统 DNS 复制靠 zone transfer（AXFR 全量 / IXFR 增量）。GitHub 明确放弃了这条路：**

> 那会**保留我们正想移除的 primary-and-secondary 层级**。这个模型需要**传输权限、通知（notify）、序列号协调，以及显式知道哪些服务器拥有/消费哪个 zone**；而且**把状态分发绑在了指定权威主机的可用性与连通性上**。**最要命的是可观测性差——我们看不到哪些 zone 是新的。**

**他们的替代方案很简单也很彻底：**

> **每一台 Excelsior 主机都跑同一套权威栈，并接收同一份复制状态。** 主机不需要去找主服务器、也不需要请求传输才能服务某个 zone。**每台机器都独立有用**，正常的状态同步里也就没有那条「特殊用途的传输路径」。

## 五、用 Lightning Stream 把状态推到共享对象存储

**复制层选的是 Lightning Stream**（PowerDNS 的开源工具）：它**通过共享对象存储同步 PowerDNS Authoritative 的 LMDB 数据库**。

**机制（照 Lightning Stream 官方 README 补的）**：

- **检测到本地 LMDB 变化 → 往对象存储写一份快照**
- **发现别的实例写了新快照 → 下载并合并进本地 LMDB**
- **合并按每条记录的 last-modified 时间戳取最新**；**删除的条目会被清掉并打上删除时间戳**
- 因此提供的是**最终一致（eventual consistency）**
- **如果应用的数据 schema 设计得当，可以支持多写入方**——每台机器都能写
- 官方主打场景就是 **PowerDNS Authoritative**，并且**完整支持 DNSSEC 密钥同步**

**GitHub 这边最关键的一个短板：Lightning Stream 原来只支持 S3 兼容存储，而他们要用 Azure Blob。**

**做法是把缺口补到上游，而不是 fork：**

1. **给 Simpleblob**（PowerDNS 的 Go 对象存储抽象库）**贡献 Azure 后端**
2. **再把这个 backend 集成进 Lightning Stream**

**我查了上游记录，这两笔都进去了：**

| PR | 仓库 | 时间 | 状态 |
|---|---|---|---|
| **#114 Adding Azure Blob support** | PowerDNS/simpleblob | 2025-11-13 开 → **2026-01-26 合**（+1046 行） | merged |
| **#121 Add Azure Blob Storage backend** | PowerDNS/lightningstream | **2026-06-04 合**（+353/−28，9 文件） | merged |

**同一天 Lightning Stream 发了 v1.0.0**，发布说明里写得很清楚：「本版的亮点就是 @ptasker 加进 Simpleblob 的 Azure Blob 支持」——**也就是说 GitHub 这边的贡献，直接把 Lightning Stream 推到了 1.0。**

**而且设计边界划得很清楚：**

> **Blob Storage 是持久的协调点，不在 DNS 查询路径上。** 每台主机从**自己的本地数据库**回答查询，**存储临时中断时仍能继续服务**。

**还有一句不写在论文里、但在工程上很实在的理由：把 Azure 支持贡献到上游，也避免了一个永久的内部分支。**

## 六、Zone Updater：让 recursor 知道「本机现在有哪些 zone」

**光复制权威数据库只解决了一半问题。** 递归器还得知道**哪些 zone 本地有**、该把查询发给本地权威服务。

**于是自建了 Zone Updater：**

| 步 | 动作 |
|---|---|
| 1 | **轮询 PowerDNS Authoritative 的 REST API** |
| 2 | 把它**当前可用的权威 zone** 与 **recursor 配置** 做比对，发现新增或移除 |
| 3 | **改写 recursor 的 forward-zones 配置**，把这些 zone 的查询指向**本地**权威服务器 |
| 4 | 让 recursor **重载目标配置**——**不依赖 AXFR/IXFR 去发现和拷贝 zone** |

**分工一句话总结（原文）：`Lightning Stream` 分发 zone 数据；`Zone Updater` 让这些数据在查询路径上可达。**

## 七、我的判断

**这是一篇「减法的工程学」教科书。** 三个点值得记：

**1. 「少一层交接」本身就是可观测性收益。** 旧架构里，一次解析失败可能来自四个地方，**症状一样、根因不同**。**运维的痛苦往往不在单点不可靠，而在「故障域无法区分」。** 把三套系统（+ 两条同步路径）收成「一个产品族 + 一条复制通道」，**省的不只是机器，是排障时你要怀疑的对象数量**。

**2. 放弃 AXFR/IXFR 是个真取舍，值得说清楚代价。** 换来的是**没有主/从层级、没有 notify/serial 协调、没有「谁拥有哪个 zone」的显式配置**；付出的是**自己造了一个同步层**——Lightning Stream 的合并语义（per-record last-modified + 删除墓碑 → **最终一致，秒级**）和 Zone Updater 的路由面，**这两块从此是 GitHub 自己的责任**。标准协议成熟但笨重，自建通道干净但你得自己保证正确。**他们选了后者，并且用 dnstap 影子流量证明了这个选择。**

**3. 上游优先（upstream first）这一笔最值钱。** 一个云厂商要支持自家的对象存储，**最容易的做法是打补丁、内部 fork**。GitHub 的选择是**把 Azure 后端送进 Simpleblob、再送进 Lightning Stream**，结果是**自己拿到了 1.0 版本、也顺手让别人能用 Azure 做 DNSSEC 同步**。**这条比任何架构图都更能说明「开源依赖怎么处」。**

**最后一个细节值得记住**：**Blob Storage 不在查询路径上，但它是协调点。** 这意味着它的故障模式是「**不答不动，但更新停住**」——**查询还在，但新的 zone/密钥变动推不动**。**做多云/对象存储依赖的架构，这个区分（数据面 vs 协调面）必须一开始就说明白。**

## 参考

- [Re-architecting GitHub's DNS: Building a simpler, more resilient stack](https://github.blog/engineering/architecture-optimization/re-architecting-githubs-dns-building-a-simpler-more-resilient-stack/)（Fabian Aguilar Gomez / @tsusdere，2026-12-28）
- [PowerDNS/lightningstream](https://github.com/PowerDNS/lightningstream)：LMDB ↔ 对象存储同步；README 说明 per-record last-modified 合并、删除墓碑、eventual consistency；**v1.0.0（2026-06-04）**
- 上游 PR：[simpleblob #114 Add Azure Blob support](https://github.com/PowerDNS/simpleblob/pull/114)（2026-01-26 合）、[lightningstream #121 Add Azure Blob Storage backend](https://github.com/PowerDNS/lightningstream/pull/121)（2026-06-04 合）
- PowerDNS 组件：**PowerDNS Recursor**、**PowerDNS Authoritative Server**、**dnsdist**
- dnstap：DNS 流量捕获/转发（本文用于影子比对）
