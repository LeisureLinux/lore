---
title: "Debian 14 Forky 冻结时间表：3 月工具链、4 月软冻、5 月硬冻"
date: 2026-12-15
slug: debian-14-forky-freeze-dates
category: 技术/解读
author: FreeLAMP.com
description: "解读 Debian 14 Forky 冻结时间表（Phoronix 2026-12-15，发布团队 Emilio Pozuelo Monfort 代表 Debian release team 在邮件列表公布）：沿用 Debian 13 Trixie 节奏但希望更早发布。四个里程碑——2027-03-15 过渡与工具链冻结（不再开新 transition、toolchain 包改动需预批、禁止大改动，迁移仍是标准 2/5/10 天）；2027-04-15 软冻结（只收小而定向的修复、所有包迁移延迟提到至少 10 天、新包与离开 testing 的包不得再进、禁止增删/重命名二进制包）；2027-05-15 硬冻结（key 包与无 autopkgtest 的包按 full freeze 处理需 unblock，有 autopkgtest 的非 key 包仍按软冻但延迟提到 20 天）；TBA 完整冻结（只在临近发布启动，提前至少 14 天公告，所有包需人工审核才进 testing）。Debian 14.0 stable 预计 2027 年下半年。"
published: true
---

# Debian 14 Forky 冻结时间表：3 月工具链、4 月软冻、5 月硬冻

> 原文：[Debian 14 Aims To Release Sooner, Sets Initial Freeze Dates](https://www.phoronix.com/news/Debian-14-Freeze-Dates)（Phoronix，Michael Larabel，2026-12-15）。

12 月 15 日，Debian 发布团队通过 Emilio Pozuelo Monfort 在邮件列表公布了下一代 Debian GNU/Linux 14（代号 **Forky**）的初步冻结日期。同时公布的还有正在进行的 Debian 14 艺术图投票。

团队的表态很克制：基本沿用 Debian 13「Trixie」的节奏，**希望这次能发得早一点**。发布目标落在 **2027 年下半年**。

## 一、四个里程碑

Debian 的 freeze 不是一个时间点，而是一串逐步收紧的阶段。Forky 的时间线（`release.debian.org/forky/freeze_policy.html`）如下：

| 阶段 | 日期 | 适用范围 |
|------|------|---------|
| 过渡与工具链冻结 | 2027-03-15 | 全仓库：不再开新 transition、toolchain 包改动需预批 |
| 软冻结 | 2027-04-15 | 全仓库：只收小而定向的修复 |
| 硬冻结 | 2027-05-15 | key 包 + 无 autopkgtest 的包 |
| 完整冻结 | TBA | 全仓库：所有包需人工审核 |

四个日期里前三个已经定死，最后一个（完整冻结）要等发布排期确定后才公布，按政策会在生效前**至少 14 天**预告。

## 二、每个阶段到底收紧了什么

Debian 的冻结机制核心是「testing 迁移规则」——一个包从 unstable 进入 testing 要满足的条件。每个阶段改的就是这套规则。

### 3 月 15 日：过渡与工具链冻结

对维护者提出三条要求：

- **不再开新的 transition**——transition 指一个包的改动引发连锁改动（最常见的是库 transition），需要多个维护者协同，未完成会卡住一堆无关修复；
- **不改 toolchain 包**——(build-)essential 等影响「别的包怎么构建」的包，这类包出 bug 的排查与重建代价极大，改动需先跟发布团队协调（用 BTS 的 unblock bug、标题以 `pre-approval` 开头）；
- **不做大改动或破坏性改动**——需要协调、回归风险高的变更都不合时宜，拿不准就先放 experimental。

这一阶段迁移规则本身没变，仍是标准的 2/5/10 天延迟（按包优先级 high/medium/low）。这些约束**不是自动执行的**，靠维护者自觉——这是 Debian 冻结政策的传统做法。

### 4 月 15 日：软冻结

从这里开始是真正的「冻」：

- **只收小而定向的修复**（small, targeted fixes），由维护者自己判断，没有硬性规则；
- **所有包迁移延迟至少 10 天**——即便有成功的 autopkgtest 也不再加速，给回归留出暴露时间；
- **不在 testing 的包不得再进来**——新包不行，此前被移除（手动或自动移除）的包也不行。软冻开始时不在 Forky 里的包，就不会进这次发布；
- **禁止增删/重命名二进制包**——source 包里加减 binary、在 source 包间移动 binary、重命名 source 或 binary 包都不允许；
- **不要往 unstable 传与 Forky 无关的改动**——否则会给后续修复和依赖/反向依赖制造麻烦。

注意最后一句的潜台词：**4 月中旬之后，你的包在 testing 里的状态基本就定形了**。想让某个大版本更新进 14，窗口在 3 月之前。

### 5 月 15 日：硬冻结（只针对两类包）

硬冻是**分对象**的，这是 Debian 冻结机制里最容易被误读的一点：

- **key 包**（关键包）与**没有 autopkgtest 的包**：按完整冻结对待，任何改动都要发布团队 unblock；
- **有（非平凡）autopkgtest 的非 key 包**：仍按软冻结对待，可以自动迁移，但延迟提高到 **20 天**。

这里体现的是 Debian 的「autopkgtest 奖励机制」：**你为包写了靠谱的自动化测试，发布团队就敢让你在冻结期继续自动修复；没写的，就得逐个申请人工放行**。政策里特别强调「non-trivial」——只做表面检查的 autopkgtest 不算，鼓励维护者给包补覆盖实质功能的测试。

### TBA：完整冻结

只在临近实际发布时启动，所有包进入 testing 都需要发布团队人工审核。这一阶段何时开始，等正式排定发布日期后决定，并提前至少 14 天公告。

## 三、几个值得留意的判断

**第一，「希望更早发布」的量级。** Trixie 的冻结节奏是 3 月中工具链冻、4 月中软冻、5 月中硬冻——Forky 完全照抄。所谓「更早」并不体现在冻结阶段，而更可能体现在**完整冻结到发布的间隔**：Trixie 从硬冻到 stable 发布了不短的时间，团队现在希望压缩这段尾巴。但要说清楚：**完整冻结日期未定，14.0 的精确发布日没人能给**。

**第二，autopkgtest 正在从「加分项」变成「硬通货」。** 看这张政策表就很清楚：有没有非平凡 autopkgtest，直接决定你的包在 5 月 15 日之后是「自动迁移（20 天）」还是「每次改动都要 unblock」。对维护者来说，这是给自己的包补测试的最直接激励——不是道德劝说，是实打实的流程差异。

**第三，对普通用户和下游发行版的影响。** 如果你维护基于 Debian testing 的下游发行版，4 月 15 日之后 testing 的包集合基本封版；5 月 15 日之后 key 包的 API/ABI 不应再有变动。这意味着**依赖 testing 的开发要在这个时间表前做完库 transition**——尤其是 C/C++ 库升级这种牵一发动全身的改动。

## 四、怎么定性

Debian 14 的冻结时间表，是 Debian 这台「发布机器」又一次按既有齿轮运转的证明：透明的阶段划分、明确的迁移规则、autopkgtest 奖励、人工审核兜底。这套机制的细节在 `release.debian.org` 上一字一句写得清清楚楚，本身就是 Debian 可预测性的来源。

对使用方的实际建议只有一句：**如果你的包/项目有东西要赶进 Debian 14，3 月 15 日是真正的技术截止线**——不是软冻的 4 月，也不是硬冻的 5 月。过了 3 月中，新 transition 和 toolchain 改动都不再被接受。

## 参考链接

- Phoronix 原文：https://www.phoronix.com/news/Debian-14-Freeze-Dates
- Forky 冻结政策与时间表（一手）：https://release.debian.org/forky/freeze_policy.html
- 我们此前的 Debian 13 point release 解读：https://freelamp.com/articles/2026-11-17_debian-13-8-point-release-sua-291-1/
