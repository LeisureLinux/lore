---
title: "Linux 7.3 定为 LTS：维护到 2028 年 10 月，但不是最新那个"
date: 2026-12-23
slug: linux-7-3-lts-confirmed
category: 内核/发行版
author: FreeLAMP.com
original_source: "一手核对：Phoronix（Michael Larabel，2026-12-22）；kernel.org releases 页当前 longterm 表；Greg Kroah-Hartman 2026-02-25 提交 d04587da（bump the longterm EOL dates）；kernel.org releases FAQ「What is the next longterm release going to be?」；Phoronix 2026-12-01 Linux 5.10/5.15 LTS EOL 报道含 Greg 的 CVE 计数提交说明。"
description: "Greg Kroah-Hartman 在 2026-12-22 提交把 Linux 7.3 标记为 2026 年的 LTS 内核，而不是刚在 2026-12-20 发布的 Linux 7.4。这个选择反直觉——惯例是挑当年最后一个稳定版，而 7.4 比 7.3 新两个 minor。kernel.org 当前 longterm 表里 7.3 的 projected EOL 是 2028 年 10 月，发布日期 2026-10-18，维护者是 Greg Kroah-Hartman 与 Sasha Levin。文章梳理了完整的 LTS 谱系（7.3 / 6.18 / 6.12 / 6.6 / 6.1，5.10 与 5.15 已于 2026-12-01 EOL），以及 Greg 在 2026-02-25 那次「bump the longterm EOL dates」提交里把 6.6/6.12/6.18 的支持期整体延长的事实。还有一件容易被忽略的事：Greg 在 EOL 5.10/5.15 时给出的理由不是「时间到了」，而是 CVE 计数——5.10.276 有 2366 个未修复 CVE，5.15.227 有 2264 个。这解释了为什么 LTS 选择权在 Greg 手上、以及为什么「挑最新的」不是默认规则：kernel.org FAQ 明说选 LTS 要看重大新特性、商业发行版需求、设备厂商需求、维护者工作量与可用性。"
published: true
---

# Linux 7.3 定为 LTS：维护到 2028 年 10 月，但不是最新那个

> 一手核对：[Phoronix](https://www.phoronix.com/news/Linux-7.3-LTS-Confirmed)（Michael Larabel，2026-12-22）、[kernel.org releases](https://www.kernel.org/releases.html)、Greg Kroah-Hartman 提交 `d04587da`。

**Linux 7.4 在 2026 年 12 月 20 日发布，赶在了年底之前。**

两天后，Greg Kroah-Hartman 提交了一个 commit，把 **Linux 7.3** 标记为 2026 年的 LTS 内核。

不是 7.4。是 7.3。

## 这个选择反直觉在哪

按惯例，LTS 挑的是**当年最后一个稳定版**。7.4 比 7.3 新一个 minor，而且刚发出来——照理说它才是那个「今年的」。

Greg 之前就已经预告过 7.3 大概率是 LTS，**即便通常的做法是选最后一个**。他这次只是把话说明白了。

Phoronix 的报道里有一句关键：**Greg 此前就 noted Linux 7.3 would likely be the LTS kernel version even with typically opting for the last stable kernel version for the year as the LTS.**

也就是说，**「挑最新的」不是规则，只是一个常见结果。**

## kernel.org 上现在长什么样

我查了 kernel.org 的 releases 页，当前 longterm 表是这样：

| 版本 | 维护者 | 发布 | 预计 EOL |
|---|---|---|---|
| **7.3** | Greg Kroah-Hartman & Sasha Levin | **2026-10-18** | **Oct, 2028** |
| 6.18 | 同上 | 2025-11-30 | Dec, 2028 |
| 6.12 | 同上 | 2024-11-17 | Dec, 2028 |
| 6.6 | 同上 | 2023-10-29 | Dec, 2027 |
| 6.1 | 同上 | 2022-12-11 | Dec, 2027 |

**注意 7.3 的 EOL 是「Oct, 2028」，不是别的行那种「Dec, 2028」。** 它比 6.18 和 6.12 早两个月结束。

Phoronix 的说法是：**Linux 7.3 LTS will be maintained until at least October 2028**，而且跟其他 LTS 一样，**一开始是两年周期；如果支持和采用足够多，可能会像某些 Linux LTS 版本那样延长。**

## 支持期不是固定的：Greg 今年 2 月刚整体延长过一次

这件事容易被忽略，但它解释了「projected EOL」这四个字为什么重要。

**2026-02-25，Greg 提交了一个 commit（`d04587da`），标题是「把 longterm EOL 日期往上推一点，比之前文档写的更长」。** 提交说明里列了当时的现状：5.10 支持 6 年、5.15 支持 5 年、6.6 支持 4 年、6.12 支持 4 年、6.18 至少 3 年。

那次提交把三个版本的支持期整体往后推：

| 版本 | 改前 | 改后 |
|---|---|---|
| 6.18 | Dec, 2027 | **Dec, 2028** |
| 6.12 | Dec, 2026 | **Dec, 2028** |
| 6.6 | Dec, 2026 | **Dec, 2027** |

**所以「LTS 支持几年」不是一个写死的数字，是跟产业界谈出来的结果。** kernel.org FAQ 自己说得很直白：每个新 LTS 通常只有两年预计 EOL，**如果业界兴趣足够多，可以延长**。

## 为什么不是最新的：选 LTS 看什么

kernel.org 的 Releases FAQ 里有一问：**「下一个 longterm release 会是什么？」**

答案是：**Longterm kernels are picked based on various factors -- major new features, popular commercial distribution needs, device manufacturer demand, maintainer workload and availability, etc.**

翻译过来，选 LTS 要看：

- **重大新特性**
- **主流商业发行版的需求**
- **设备厂商的需求**
- **维护者的工作量与可用性**

**「它是最新的」不在这个列表里。**

这就解释了为什么 7.3 而不是 7.4：LTS 要服务的是那些**不能频繁升级内核的部署**——企业服务器、嵌入式设备、工业系统。对这些场景，「新」不是优点，「有足够多的下游在用、有足够多的驱动支持」才是。

## 一个更硬的判据：Greg 用 CVE 计数劝人升级

2026-12-01，Greg 把 **Linux 5.10 和 5.15** 标记为 EOL。

他给的理由不是「时间到了」，而是**未修复 CVE 的数量**。他在提交说明里写了具体数字：

| 版本 | 未修复 CVE 数 |
|---|---|
| **5.10.276** | **2,366** |
| **5.15.227** | **2,264** |

他的原话是：这对这些树来说是段好时光，但人们现在应该转向「现代」版本；而且**这个数字只会随时间增加**。

**这是整件事里最该记住的一点：LTS 的终点不是日历上的某一天，是 CVE 积累到不能接受的那一天。**

一个 LTS 分支停止维护之后，它不会「还能用」——它会开始带着几百上千个未修复漏洞继续跑。

## 如果你在用发行版内核

**上游 EOL 月份不等于你的截止日期。**

绝大多数人跑的是发行版内核（Debian、Ubuntu、RHEL、SUSE……），它们会把自己的修复 backport 进自己的包，有自己独立的生命周期。**kernel.org 的维护者明确说：这些发行版内核不在 kernel.org 上托管，内核开发者无法为它们提供支持。**

还有一层：**CIP（Civil Infrastructure Platform）维护 Super LTS 内核**，支持期至少十年。按 2026 年 8 月 CIP kernel working group 的列表：

| CIP SLTS | 支持到 |
|---|---|
| 4.4 | 2027 |
| 4.19 | 2029 |
| 5.10 | 2031 |
| 6.1 | 2033 |
| 6.12 | 2035 |

**注意 CIP 只支持很窄的硬件和内核配置集。** 但如果你跑的是工业设备，「上游 EOL」跟你的关系可能比想象的小。

## 我的判断

**这条新闻看起来是个日程公告，实际上它回答了一个更实际的问题：如果你的部署需要钉住一个内核三年，钉哪个。**

三个值得记住的点：

1. **LTS 不是「最新的那个」，是「下游最多的那个」。** 7.3 而不是 7.4，是因为选 LTS 的判据里根本没有「新」这一项。
2. **支持期是谈出来的，不是定出来的。** Greg 今年 2 月刚把 6.6/6.12/6.18 整体延长过一轮——「projected EOL」字面意思就是预计。
3. **LTS 的终点用 CVE 数衡量。** Greg 劝人离开 5.10/5.15 时给的是 2,366 和 2,264 这两个数字，不是日期。

**如果你自己在维护长期部署：现在可以开始考虑从 6.1 或 6.6 往 7.3 迁了。** 6.1 和 6.6 都在 2027 年 12 月 EOL，而 7.3 的窗口开到 2028 年 10 月——中间有大约十个月的迁移期。

## 参考

- [Phoronix：Linux 7.3 Confirmed As This Year's LTS Kernel](https://www.phoronix.com/news/Linux-7.3-LTS-Confirmed)（Michael Larabel，2026-12-22）
- [kernel.org releases：当前 longterm 表与 FAQ](https://www.kernel.org/releases.html)
- Greg Kroah-Hartman 提交 `d04587da`（2026-02-25，bump the longterm EOL dates）
- [Phoronix：Linux 5.10 LTS & 5.15 LTS Kernels Reach End Of Life](https://www.phoronix.com/news/Linux-5.10-5.15-LTS-EOL)（2026-12-01，含 CVE 计数）
- [LWN：Support period lengthened for the 6.6, 6.12, and 6.18 kernels](https://lwn.net/Articles/1060271/)
