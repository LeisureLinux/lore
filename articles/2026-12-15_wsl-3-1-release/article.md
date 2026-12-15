---
title: "WSL 3.1 发布：WSLC 加固、内存大页实验与一轮 bug 收割"
date: 2026-12-15
slug: wsl-3-1-release
category: 技术/解读
author: FreeLAMP.com
description: "解读 WSL 3.1.0（2026-12-11 周五发布，3.0.5→3.1.0 共 132 个 PR）：内核 6.18.64.2、.NET 10.0.15、archlinux 2026.12.01.184269、AzureLinux-4 正式加入官方镜像清单、两位新贡献者。三条主线：WSL2 的 memoryPageSize 实验（small/medium/large 三档，medium 用 HCS 默认 2 MiB 背页、fault-cluster 丢失、order 9，wsl --shutdown 后生效，Windows 构建缺 VID partition-teardown 修复时自动回退 medium）；WSLC 的容器化深化（Docker image events 进 wslc events 支持 text/JSON 输出、过滤、历史回放，保留 actions/actor IDs/attributes/time——PR #42116；guest 启动前配置 localhost 解析、启动诊断区分 hosts 写失败/Docker 提前退出/readiness 超时——PR #42140，关闭 #42104；on-failure 与 unless-stopped 重启策略——PR #42218；持久化 per-container state 与 RestartCount——PR #42071；HCS 后端抽象 IVirtualMachineBackend 与 WSLC 复用——PR #42031/#42191；WinRT 回调上下文重构）；以及服务级安全加固（Arbitrary Code Guard 服务级开启、debug shell named pipe 随机名防 hijack、RegisterDeviceHost PID 校验、SYSTEM+ 完整性级别视为 elevated、VHD ACL 正确设置）。bug 收割方面 DnsResolver 被连续四个 PR 打掉（race/ordering/UAF），p9file/slim_registry_watcher/UtilGetEnvironmentVariable/ProcessDnsRequest 也都有 use-after-free 修复，以及 stdin relay 转圈、WSLENV UNC 截断、wslpath 修复等。判断：3.1.0 不是新特性大改版，而是把 WSL 从「Linux 子系统」往「Linux 子系统 + WSL2 容器基础设施」推进的收割版；内存大页实验不宜默认开。"
published: true
---

12 月 11 日周五，Microsoft 发布了 **WSL 3.1.0**。Phoronix 的评价一句话：

> WSL 3.1 is very heavy on bug fixes

3.0.5（2026 年 11 月 3 日）到 3.1.0，隔了 38 天，中间的 132 个 pull request 里大多是 bug 修复与健壮性收割。但如果只把它当一次例行修复版本，就错过了背后三条值得单独读的线：WSL2 的**内存大页实验**、**WSLC/容器化的深化**、以及**服务级安全加固**。

## 本文看点

| # | 要点 |
|---|------|
| 1 | memoryPageSize 实验：small / medium / large 三档，medium 自动用 HCS 默认 2 MiB 背页 |
| 2 | WSLC 三件套：Docker image events、localhost 加固、重启策略与持久化状态 |
| 3 | 服务级安全：Arbitrary Code Guard、随机 named pipe、elevation 判定收紧 |
| 4 | 这版的 bug 收割样子：DnsResolver 连环打掉、四个 use-after-free |

---

## 一、先看数据：三十八天、132 个 PR

3.0.x 系列节奏很密——3.0.2（2026-10-05）、3.0.3（10-09）、3.0.4（10-20）、3.0.5（11-03），间隔 4 到 14 天。3.1.0 跳出节奏，多了一个实验性配置和一个真正的特性族，间隔拉到 38 天：

- 内核 6.18.64.2（#42491，带 `hv_unfair_spinlocks` 命令行选项，默认关）；
- .NET runtime 10.0.14 → 10.0.15（#42177、#42277）；
- archlinux 2026.12.01.184269（#42404）；Leap 16.1 与 Tumbleweed v20261103.0（#42155）；
- AzureLinux-4 加进官方镜像清单（#41120，11-09 合并，之后被重命名为 AzureLinux-4，#42217）；
- 两位新贡献者：@afscrome（#42206）、@mfrw（#41120）；
- 132 个 PR 中绝大多数是 bug 修复与健壮性收割，以及一批小特性。

## 二、一条真正的新实验：WSL2 内存大页

#42110（benhillis，2026-12-03 合并）加了一个实验性的 `.wslconfig` 选项 **`memoryPageSize`**。这是本版唯一一条用户可见的新配置，值得细看。

三档语义：

| 值 | 行为 |
|------|------|
| `small` | 现行行为：small backing page、fault-cluster shift 4、page-reporting order 5 |
| `medium` | 显式省略 `BackingPageSize` → HCS 默认 2 MiB 背页、丢失 fault-cluster、page-reporting order 9 |
| `large` | 预留，当前版本会被拒绝（和其他无效值一样警告） |

几个细节：

- 改动限于 **config 解析和 WslCoreVm**，不碰其他路径；
- 生效需要 `wsl --shutdown` —— 这是 HCS 启动用的参数，不热重启；
- Windows 构建缺少 VID partition-teardown 修复时，`IsSmallPageMemorySupported()` 返回 `false`，自动回退到 `medium`；
- 只有**显式设置 small** 时才会警告 —— 也就是说，默认配置不会弹任何提示，而是默默用 HCS 默认行为。

为什么要做这个实验：大页能减少 TLB miss 和 page-table 开销，对内存密集型负载（数据库、编译器、大虚拟机）有潜在收益。`medium` 用 HCS 默认 2 MiB 背页，但丢了 fault-cluster（小页按 cluster 簇批量 faultin，大页的访问粒度变粗了）——**这是一笔有代价的权衡，不是 free win**。

建议：想试可以试，但不要默认开。`wsl --shutdown` 后再观察内存占用和启动时间。配置解析层的代码还限于 WslCoreVm，其他地方没有跟进，说明这个实验还没走到「默认」这一步。

## 三、WSLC 的深化：图像事件、localhost 加固、重启策略

这是本版真正值得关注的工程线。WSLC（Windows Subsystem for Linux Containers）是微软把 Docker 容器跑在 WSL2 VM 里的方向，与 WSL 2/3 并肩的基础设施。

**1. Docker image events 进 wslc events**（#42116，10-30 合并）

`wslc events` 现在支持 Docker image events——text/JSON 输出、过滤、历史回放，**保留 Docker 的 actions、actor IDs、attributes、time**。管道是 `DockerEventTracker → WSLCSession → event store`，不新增一套存储。这等于把容器运行时的可观测性从「只看到容器」拓宽到「能看到镜像生命周期」。

**2. localhost 解析加固 + 启动诊断**（#42140，11-03 合并，关闭 #42104）

修改 guest 在 Docker 启动前**就配置好 localhost 解析**，本地主机名查找不再依赖外部 DNS。启动诊断现在区分三种不同失败模式：guest hosts 文件写失败、Docker 提前退出、readiness 超时——并且**不再把这些失败归因于 DNS**，除非有支撑证据。这是个体验和运维细节，但它直接影响排障效率。

**3. on-failure 与 unless-stopped 重启策略**（#42218，12-02 合并）

WSLC 容器新增两档重启策略：`on-failure`（失败时重启）和 `unless-stopped`（除非显式停止）。

**4. 持久化 per-container 状态与重启计数**（#42071，11-11 合并）

新增可变的 per-container 状态，持久化到**容器内的** `/var/lib/docker/containers/<container-id>/wslc-state.json`，随容器生命周期保存。第一消费者是重启计数：每次重启策略触发的重启都递增计数，并作为 `RestartCount` 暴露在顶层 `inspect` 输出里。

**5. HCS 后端抽象与 WSLC 复用**（#42031，11-06 合并；#42191）

`WslCoreVm` 此前同时处理了 guest 启动和底层计算系统配置（设备、资源生命周期）。这次把后者拆到 `IVirtualMachineBackend`，`HcsVirtualMachineBackend` 提供 HCS 实现——**让 VM 实现可替换，而不必重复 WSL 的启动与 guest 管理逻辑**。这是底层重构，不是用户可见的特性，但 WSLC 的后续工作（共享实现提到 common 包，PR #42154）都建立在这个抽象之上。

**6. WinRT 回调上下文重构**（#42305）

WSLC SDK 的 WinRT wrapper 之前会把 `ProcessOutputMode::Event` 回调发给错误的 `Process`——如果另一个 process 已经被释放，回调会拿到悬挂指针。现在上下文重构好了，多个共享同一 `ProcessSettings` 的 Process 不再串台。

这几件事加在一起，WSL 容器的可观测性、稳定性、容错能力都在明显加厚。

## 四、服务级安全加固

**Arbitrary Code Guard 服务级开启**（#41891，11-17 合并）

第三方工具可以用 `PsSetCreateProcessNotifyRoutine` 在 `wslservice.exe` 设置策略前注入代码。这里的修复逻辑是让 WSL service 在服务级开启 Arbitrary Code Guard——它在最近的 Windows build 上才可用，**仅在安装时开启**；OS 更新后可能缺失，但下次 WSL 更新会补上。这是典型的「防止第三方工具干扰我的服务」场景，而不是面向攻击方的防护。

**随机 named pipe**（#42397）：debug shell named pipe 现在用随机名，防止其他进程劫持这个 pipe。

**其它加固**：

- #42471：`RegisterDeviceHost()` 若 PID 不匹配就拒绝；
- #42468：SYSTEM 及更高的完整性级别视为 `IsTokenElevated` 已提升；
- #42487：把发行版移到另一卷时正确设置了 VHD ACL；
- #42293：检测到 WSL 正在运行时，安装逻辑会先停掉它（而不是无视）；
- #42212：默认不把包发布到 nuget.org —— 虽然这是内部发布流程，但说明微软已经在减少发布物被外泄的风险面。

## 五、这版 bug 修复的样子：DnsResolver 连环被打

WSL 3.1.0 真正收割的部分，是 DnsResolver 和 use-after-free：

- **DnsResolver ordering 与 race condition**（#42138、#42136）：两次独立修复都指向加载 DNS resolver 方法时的顺序与竞态；
- **ProcessDnsRequest use-after-free**（#42139）；
- **p9file use-after-free**（#42176）；
- **slim_registry_watcher use-after-free**（#42119）；
- **UtilGetEnvironmentVariable use-after-free**（#42187）；
- **p9rdr connection target 泄漏**：发行版终止时不再 register connection target；
- **stdin relay 转圈**（#42266）；
- **WSLENV path truncation after UNC unescaping**（#42264）；
- **wslpath 修复**（#42311、#42373）；
- **timesyncd masked**（#42427）——避免时间抖动，这是运维能直接体感的一个。

这种密度说明微软在 WSL 核心路径上做了一次比较认真的审计。`OneBlue`（微软工程师）在 3.1.0 里单独提了 42 个 PR，几乎都是 use-after-free、race、ordering、deadlock、UAF 类的健壮性修复。这不是「漏洞修复」，而是「健壮性基础设施补强」。

## 六、判断

WSL 3.1.0 不是一次功能大改版——没有多少真正"新特性"在它的 release notes 里。但它暴露了 WSL 的三条主线：

- **容器化深化**：WSLC 的 image events、localhost 加固、重启策略、持久化状态、HCS 抽象，全是服务容器生命周期的拼图；
- **WSL2 内存效率**：memoryPageSize 实验属于这条线，但只是个 experimental 选项，不要默认开；
- **健壮性与安全加固**：use-after-free、race、elevation 判定收紧，说明微软在收紧 WSL 的底层基础设施，而不只是堆特性。

对用户，一条实用的建议：**`wsl --update`**。3.x 系列的稳定性和运维可观测性都在加厚，特别是 3.0.x 分支已经从密集迭代转向 3.1.x 主线。memoryPageSize 实验可以试，但别默认开；WSLC 容器如果用起来，注意 on-failure 重启策略和持久化的 `RestartCount` —— 它们是运维 dashboard 的好数据源。

最后说一句：3.0.x 的密集迭代和 3.1.0 的收割版节奏，其实反映了 WSL 的阶段性转变——从「让 Linux 能跑在 Windows 上」到「让 Linux 子系统成为 WSL2 容器与 HCS 基础设施的承载面」。这一版不是终点，但这是这个方向上的一块拼图。

## 参考链接

- Phoronix 原文：https://www.phoronix.com/news/Windows-WSL-3.1-Released
- WSL 3.1.0 release notes：https://github.com/microsoft/WSL/releases/tag/3.1.0
- WSL 3.0.5 vs 3.1.0 changelog：https://github.com/microsoft/WSL/compare/3.0.5...3.1.0
- WSL GitHub 仓库：https://github.com/microsoft/WSL
