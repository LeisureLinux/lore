---
title: "runit 三阶段 init 与进程监管：和 systemd、OpenRC 比什么"
date: 2026-10-01
slug: runit-vs-systemd-openrc
category: 技术/解读
author: FreeLAMP.com
description: "介绍 runit 并与 systemd、OpenRC 对比。仓库背景：g-pape/runit 是 runit 作者 Gerrit Pape 官方项目在 GitHub 的上游仓库（官网 smarden.org/runit 指向它），截至 2026-10 约 137 stars、15 forks，许可为自定义（NOASSERTION）；正式版从官网发布（最新 2.3.1，2026-02-15），GitHub 上 next 分支是实验版。2.3.0 把源码移植到 C23（GCC 15 默认）、修 runit 的 CONT 信号处理与 stage 2 被杀后的重启、utmpset 潜在越界读、runsvchdir 支持 RUNSVDIR 环境变量、sv check 行为修正与 LSB 返回码、svlogd 防系统时钟跳动；2.3.1 让 sv 总是写 runsv 控制管道、runsv 的 control 程序以服务 PID 为参数。架构：跨平台 Unix init（Linux/*BSD/macOS/Solaris），可替代 sysvinit，也可只做监管层配合现有 init；程序族包括 runit（PID 1，三阶段）、runit-init（/sbin/init 替代）、sv（控制）、runsvdir（扫描服务目录）、runsvchdir（切换服务目录/运行级）、runsv（单服务监管）、svlogd（日志）、chpst（进程上下文）。三阶段：stage1 跑 /etc/runit/1 做一次性初始化并可开紧急 shell；stage2 跑 /etc/runit/2（通常是 runsvdir）、崩溃会被重启；stage3 关机时跑 /etc/runit/3。设计目标：可靠性与体积小，PID 1 代码尽量少；服务依赖自动解析；runlevel 通过 runsvdir/runsvchdir 处理。服务模型：每个服务一个 service dir（run 脚本 + 可选 finish + 控制 FIFO + 可选 log 服务），runsv 顺序执行 run/finish、延迟重启避免忙循环、把退出码传给清理脚本、区分永久 down/一次性 run/监管退出；关停时先关日志输入再等 logger 结束，顺序明确；这些监管组件也能跑在别的 init 下。对比：systemd 是集成型系统与服务管理器（单元、依赖、socket/路径/D-Bus 激活、journald、logind、networkd、timedated、cgroup 资源控制、并行启动），功能全面但体量与服务密度高、概念多、与 Linux cgroup/D-Bus 强耦合；OpenRC 是 Gentoo 起源的基于依赖的 init 系统，保留 sysvinit 风格脚本、用 rc-update 管理 runlevel 服务、相对简单且与 init 解耦（可作为 systemd 之外的 PID 1 配套），依赖并行可选；runit 是极简的监管套件，用「监督树 + 服务目录 + 前台进程」模型，不追求集成全家桶，跨 Unix、代码小、行为可预测，代价是没有内建依赖/网络/日志聚合等高级能力，要多服务依赖得靠脚本自己表达。选择建议：桌面/通用发行版要开箱即用与生态集成选 systemd；想保留传统脚本、轻量且只需依赖排序选 OpenRC；容器/嵌入式/想让 PID 1 极小、看重崩溃自动重启与可移植监管、或想在现有 init 上叠加监管层选 runit。判断：三者不是「谁替代谁」，而是对「PID 1 该做多少事」的三种回答——systemd 说尽可能多、OpenRC 说管好启动顺序、runit 说只做监管、把其余交出去。"
published: true
---

在 init 系统的讨论里，systemd 和 OpenRC 常被拿来对比。但还有一个更小的选项常年活跃——**runit**。它代表了一种截然不同的思路：**PID 1 尽量少做事，把服务监管做扎实**。

GitHub 上的 `g-pape/runit` 值得先厘清身份：它是 runit 作者 **Gerrit Pape** 的官方项目在 GitHub 的上游仓库（官网 smarden.org/runit 指向它），不是某个下游复制品。截至 2026 年 10 月约 **137 stars、15 forks**，许可为自定义条款。正式版从官网发布（最新 **2.3.1**，2026-02-15），仓库的 `next` 分支是实验版——README 里写得很清楚：「正式版从这里获取；要从 git 构建实验版就 clone `-b next`」。

## 一、runit 的三阶段架构

runit 是跨平台的 Unix init 方案，跑在 GNU/Linux、\*BSD、macOS、Solaris 上，可以替代 sysvinit，也可以**只用它做服务监管、配合现有 init**。

作为 PID 1 的 `runit` 程序，把系统启动分成三个阶段：

- **Stage 1**：运行 `/etc/runit/1`，做一次性的系统初始化。这个脚本对 `/dev/console` 有完全控制，如果初始化失败可以开一个**紧急 shell**；
- **Stage 2**：运行 `/etc/runit/2`，它应该一直跑到系统要停机为止——**如果崩了，runit 会把它重启**。通常这里跑的是 `runsvdir`。这一阶段还可以处理 INT 信号（Linux/i386 上的 Ctrl-Alt-Del）；
- **Stage 3**：收到 halt/reboot 指令，或 stage 2 无错返回后，运行 `/etc/runit/3` 完成关机流程。

整个设计目标写在官网上：**为可靠性和小体积优化，PID 1 里的代码量应该尽量少**。

配套的 `runit-init` 用来替代 `/sbin/init`（`init 0` 停机、`init 6` 重启）；runlevel 通过 `runsvdir` 和 `runsvchdir` 处理；**服务依赖自动解析**。

## 二、程序族与最近的变化

runit 不是一个单体程序，而是一小组各司其职的工具：

| 程序 | 作用 |
|------|------|
| `runit` | PID 1，三阶段启动 |
| `runit-init` | `/sbin/init` 替代 |
| `sv` | 控制服务（start/stop/status/check） |
| `runsvdir` | 扫描服务目录、拉起 runsv |
| `runsvchdir` | 切换服务目录（运行级） |
| `runsv` | 单个服务的监管进程 |
| `svlogd` | 日志服务 |
| `chpst` | 调整进程运行上下文 |

最近两个版本能看出这个项目在「现代化但不变味」：

**2.3.0**（2025-11）：源码移植到 **C23**（GCC 15 的默认版本）；runit 在 fork 子进程前正确清理 CONT 信号处理、stage 2 被信号杀死后真正重启；修了 `utmpset` 的潜在越界读；`runsvchdir` 支持用 `RUNSVDIR` 环境变量覆盖默认目录；`sv check` 行为修正、LSB 模式返回码修正；`svlogd` 防止系统时钟跳动引发问题。

**2.3.1**（2026-02）：文档继续更新、源码适配现代工具链；`sv` 这个历史上「过度优化」的程序现在**总是往 runsv 的控制管道写**，不管服务状态如何；`runsv` 运行 control 程序时，会把**服务的 PID 作为参数**传进去，便于定制控制。

此外还在 `next` 分支推进的改进包括：给 `runsvdir` 加 selfpipe 来同步信号处理与 I/O（SIGCHLD 处理更快）、用缓冲优化 readproctitle 日志、在支持 inotify 的系统上用 inotify 监听服务目录。作者明确表示 selfpipe 而非 signalfd 就够了——「久经考验」。

## 三、服务模型：目录 + 前台进程 + 监督

runit 的服务模型是理解它差异的关键。

每个服务是一个 **service directory**，里面放：

- 一个 `run` 脚本（前台运行服务本身）；
- 可选的 `finish` 脚本（服务退出后清理）；
- 控制 FIFO（`sv` 通过它发指令）；
- 可选的 `log` 服务（配合 `svlogd`）。

`runsv` 作为监管进程，行为被设计得很明确：

- 顺序执行 `run` 和 `finish`；
- **延迟立即重启**，避免服务反复崩溃时形成忙循环；
- 把服务的退出状态传给清理脚本；
- 区分几种状态：永久 down、一次性 run、监管自身退出；
- 关停时先关闭日志的输入，再等待 logger 结束——**关停顺序是显式的**。

这里有个很重要的架构特点：**同一套监管组件可以跑在别的 init 系统之下**。你可以不把 runit 当 PID 1，只在现有的 systemd/SysVinit 环境里用它来监管若干服务——这跟 systemd「不替换 init 就用不了它的核心」是完全不同的定位。

## 四、三家怎么比

这是本文的重点。先说结论：**三者不是「谁替代谁」，而是对「PID 1 该做多少事」的三种回答。**

### systemd：尽可能多

systemd 是**集成型**的系统与服务管理器。它不止是 init：单元（unit）系统、依赖关系、socket/path/D-Bus 激活、journald 日志、logind 会话、networkd 网络、timedated 时间、cgroup 资源控制、并行启动……

**优势**：功能全面、生态成熟、开箱即用，主流发行版的默认选择；依赖与激活机制表达力强，服务并行启动快。

**代价**：体量和服务密度高、概念多；与 Linux 的 cgroup/D-Bus 强耦合，跨平台能力弱（这也是它不可能跑在 \*BSD 上的结构性原因）；「什么都要管」带来的复杂面，是它常年争议的来源。

### OpenRC：管好启动顺序

OpenRC 起源于 Gentoo，是**基于依赖的 init 系统**。它保留 SysVinit 风格的 init 脚本，用 `rc-update` 管理各 runlevel 的服务，依赖可以并行启动。

**优势**：相对简单、脚本直观、与具体 init 解耦（通常配合 sysvinit 作为 PID 1）；对熟悉传统脚本的管理员迁移成本低。

**代价**：不像 systemd 那样提供一整套系统服务；功能边界比 systemd 窄，也没有 runit 那种「每个服务一个监督进程」的强监管模型——它主要解决的是**按顺序把服务起来**。

### runit：只做监管，把其余交出去

**优势**：

- **极小且可预测**：PID 1 只做三阶段，服务监管是独立的小进程，行为容易审计；
- **崩溃自动重启**是内建的一等能力，不是附加配置；
- **跨平台**：Linux、\*BSD、macOS、Solaris；
- **可叠加**：监管组件能跑在别的 init 下，不必替换系统 init；
- **协议化**：服务目录 + 控制 FIFO + 可选的 control 程序，是一个通用的「监管任意前台程序」协议。

**代价**：

- **没有内建的高级能力**：网络配置、日志聚合、会话管理、定时、资源控制都得交给别的组件；
- **复杂依赖要自己表达**：服务依赖「自动解析」在 runit 里相对朴素，多服务的启动顺序和依赖往往要写进脚本；
- **生态小**：没有 systemd 那样的单元生态和工具链，GUI 桌面环境通常不为它做一等适配；
- **发行版集成度低**：多数情况下需要自己配，而非装完即用。

## 五、怎么选

按场景给个务实建议：

- **桌面、通用服务器、要开箱即用和生态集成**：systemd。别跟发行版默认过不去，除非你有明确理由；
- **偏好传统脚本、要轻量、只需依赖排序和 runlevel 管理**：OpenRC，尤其在 Gentoo/Alpine 这类生态里；
- **容器、嵌入式、路由器、想让 PID 1 极小、看重崩溃自动重启与可移植性**：runit。它也是很多容器镜像和嵌入式发行版的选择，正好用得上「监管而不接管」的特性；
- **想在不动系统 init 的前提下给几个关键服务加监督**：runit 的监管组件可以独立使用，这是 systemd 给不了的用法。

## 判断

把三家放在一起看，差异不在「先进 vs 落后」，而在**边界画在哪**。

systemd 把边界画得极大——它认为 init 应该成为整个用户态的基础设施层；OpenRC 把边界画在「启动顺序」——把服务按依赖排好、起来就行；runit 把边界画得极小——**只保证服务活着、崩了重启、关停有序**，其他一概不管。

这没有绝对优劣。系统越复杂、要统一管理的资源越多，systemd 的价值越大；系统越追求可控、可移植、可预测，runit 的哲学越有吸引力。这也是为什么在容器和嵌入式这种「每个字节和每行代码都要问为什么」的场景里，runit 这类极简 init 一直有生命力。

对普通 Linux 用户，了解 runit 的意义不在于马上换掉 systemd，而在于意识到：**PID 1 不是必须长成 systemd 那样**。有人坚持它应该只有几百行代码，把复杂的部分留在用户态——这个立场本身就值得知道。

## 参考链接

- 官方站点：https://smarden.org/runit/
- GitHub 上游仓库：https://github.com/g-pape/runit
- 2.3.0 发布说明：https://github.com/g-pape/runit/releases/tag/v2.3.0
- 2.3.1 发布说明：https://github.com/g-pape/runit/releases/tag/v2.3.1
- runsvdir 改进 PR #40：https://github.com/g-pape/runit/pull/40
