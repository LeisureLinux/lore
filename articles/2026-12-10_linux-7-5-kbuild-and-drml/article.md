---
title: "Linux 内核 7.5：Kbuild 四刀提速，drm/log 支持 HiDPI"
date: 2026-12-10
slug: linux-7-5-kbuild-drml
category: 技术/解读
author: FreeLAMP.com
original_source: "Phoronix 两篇报道（Michael Larabel，2026-12-10）：《Linux 7.5 To Land More Patches For Speeding Up The Kernel Build Process》与《Linux DRM Kernel Boot Logger Client Being Improved In Linux 7.5》；一手核对 kbuild.git kbuild-for-next 分支的 patch series（Lorenzo Stoakes，Arm）。"
description: "解读两条 12 月 10 日 Phoronix 报道。①Kbuild：Lorenzo Stoakes（Arm）又向 kbuild.git 的 kbuild-for-next 排了 4 个补丁，目标 Linux 7.5：(a) 对象列表/composite object 状态每对象计算一次并缓存，Threadripper 9980X 上默认配置约 -2%；(b) 缓存 section relocation mismatch 状态，默认配置约 -2%，allmodconfig 最高 -13%；(c) 模块描述符以汇编（*.mod.S）而非 C（*.mod.c）输出，no-op allmodconfig 最高提速 82%，clean 构建 11–15%；(d) 批量做模块 finalization，no-op 构建最高 -38%，clean 构建 2–4%。这是 10-21 那篇 21 补丁系列（allmodconfig -36%、no-op -90%）的续篇——7.4 先合入一批，7.5 继续。②drm/log：内核日志渲染器（不依赖 fbcon/VT 直接走 DRM）在 7.5 获得 HiDPI 自动整数缩放（默认目标约 120x50 字符，可用 scale 模块参数覆盖），QR 码生成性能改善；同一 drm-misc-next PR 还带来 Panthor 驱动对 Arm Mali v15 的支持，AMDXDNA 驱动获得 AMD 下一代 NPU 的 AIE4 挂死上下文恢复。"
published: true
---

# Linux 内核 7.5：Kbuild 四刀提速，drm/log 支持 HiDPI

12 月 10 日 Phoronix 连发两条 7.5 向的短讯，一条是内核构建、一条是早期启动显示。（Michael Larabel，[Kbuild 报道](https://www.phoronix.com/news/Linux-7.5-Faster-Builds) 与 [drm/log 报道](https://www.phoronix.com/news/Linux-7.5-Better-DRM-Log)。）两件事单独看都不大，但放在一起看，正好是 7.5 合并窗口（月底开）前的两枚信号弹：**AI 辅助挖出来的构建瓶颈还在往主线里灌**，以及**内核早期的"屏幕"开始正视 HiDPI**。

## 一、Kbuild：7.4 那 21 个补丁的续集

**先接上 10 月 21 日那篇的背景**：Lorenzo Stoakes（Arm）在 7.4 里合入了一组 21 个补丁，把内核编译时间砍掉约三分之一（allmodconfig 最高 -36%、no-op 最高 -90%），并且他在 cover letter 里罕见地坦白「LLM 生成大量代码，其中大部分很难看，我逐个审计并重写了」——每个 commit 都带 `Assisted-by` 标签。

这篇报道是**同一作者、同一方向的续集**：7.5 合并窗口前，kbuild.git 的 `kbuild-for-next` 分支新排了 4 个补丁，都是"减少重复计算"的思路：

1. **对象列表 / composite object 状态每对象算一次并缓存**——避免同一个对象被反复计算。Threadripper 9980X 上默认配置约 **-2%**。
2. **缓存 section relocation mismatch 状态**——同一台机器上默认配置约 **-2%**，**allmodconfig 最高 -13%**。
3. **模块描述符以汇编（`*.mod.S`）而非 C（`*.mod.c`）输出**——`no-op` 构建 allmodconfig 最高提速 **82%**，clean 构建 **11–15%**。这是 4 个里数字最猛的一个，思路是"能一次写死的东西就别每次重新走 C 编译"。
4. **批量做模块 finalization**——把上万次小型收尾操作合并成批处理，`no-op` 构建最高 **-38%**，clean 构建 **2–4%**。

**怎么读这组数字**：4 个补丁单独看都是个位数百分比，叠加起来对 no-op 构建的影响是**量级级**的（82% 和 38% 这两个数字来自 no-op 场景，no-op 本身是最"纯"的构建系统开销测量）。对日常开发（defconfig + 增量）影响是几个百分点；对 CI 矩阵（allmodconfig + 重复 no-op 检查）影响显著。

**Phoronix 的收尾一句话值得留**："尤其有助于今天的多核 CPU 把构建并行化"——这批补丁的共同前提是**构建里还有大量可并行但未并行的串行尾巴**，砍掉它们才能喂饱高核数机器。

## 二、drm/log：内核启动时"直接画到屏幕上"的日志渲染器

`drm/log` 是内核里一个容易被忽略的组件：它**不经过 frame-buffer console、不经过虚拟终端（VT）**，直接把内核消息渲染到 DRM 输出上。用途是早期启动（initrd、驱动加载阶段、没有用户态 console 的场景）把内核日志直接"画"到显示设备上。

7.5 里它拿到两项改善：

1. **HiDPI 自动整数缩放**——之前 HiDPI 屏上日志字小得看不清，除非手动指定 `scale` 模块参数。7.5 起，如果用户没指定，drm/log 会**按每块显示**做合理的整数放大，目标是屏幕约 **120×50 字符**的可读密度。想关掉或自定义，`scale=` 参数照旧可用。
2. **QR 码生成性能改善**——drm/log 支持把启动信息以 QR 码形式渲染（用于无键盘环境下扫码拿启动状态），这次优化了生成路径。

**为什么这条值得单独写**：内核启动早期的显示体验，长期是"能用就行"的角落。HiDPI 自动缩放意味着**笔记本（2K/3K 屏）上早期启动日志第一次不再靠肉眼凑**——对做 embedded、做 kiosk、做裸机调试的人，这是直接的可用性提升。

## 三、同一 PR 里另外两条

这条 drm/log 改进是作为 `drm-misc-next` 的一部分送出去的，同一个 pull request 里还有两条值得记一笔：

- **Panthor 驱动加入 Arm Mali v15 硬件支持**——Panthor 是 Arm 新一代 GPU 驱动，Mali v15 是下一代移动 GPU 架构的支持，进主线意味着 Arm 新芯片的 Linux 图形栈提前铺好。
- **AMDXDNA 驱动获得 AIE4 挂死上下文恢复**——AMD 下一代 NPU（AI Engine 4）上，上下文挂死时现在能恢复，而不是整卡重启。这是 **NPU 驱动可靠性**的一条，对跑本地推理的人，挂死恢复比"再快一点"更实际。

## 四、判断

两条短讯合在一起，是 7.5 合并窗口前的**工程化信号**，不是"新特性"信号：

- **Kbuild 续集**说明 7.4 那一轮"AI 找瓶颈、人审计重写"的流程**没有因为一波热点过去就停下**——7.5 继续在同一方向上磨，而且补丁从"大刀阔斧"（kallsyms、mksysmap、pigz）转向"更细的缓存与批处理"，这是典型的第一波红利之后的第二波打磨。
- **drm/log 的 HiDPI**说明内核早期显示这条线开始按"真实硬件"做适配，而不是按"80×25 字符的远古默认值"。

合并窗口月底开。这 4 个 Kbuild 补丁 + drm/log 两项 + Panthor v15 + AMDXDNA AIE4 恢复，都是**已经在 `*-for-next` 排队、等 Linus 拉**的状态——进主线只是时间问题。

## 参考链接

- Phoronix Kbuild 报道：https://www.phoronix.com/news/Linux-7.5-Faster-Builds
- Phoronix drm/log 报道：https://www.phoronix.com/news/Linux-7.5-Better-DRM-Log
- 我们 10-21 的 Kbuild 21 补丁系列解读（AI 写代码 + Assisted-by 之争）：https://freelamp.com/articles/2026-10-21_linux-7-4-kbuild-build-speedup-ai-assisted/
- 我们 09-14 的 7.4 faster builds 早期报道：https://freelamp.com/articles/2026-09-14_linux-74-faster-builds/
