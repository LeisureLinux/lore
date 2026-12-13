---
title: "WSM 让 Mac 应用跑在 Windows 上：像 WSL 但装的是 macOS 系统"
date: 2026-12-11
slug: wsm-macos-apps-on-windows
category: 技术/解读
author: FreeLAMP.com
description: "解读 TechRepublic 2026-12-11 报道与 GitHub 一手资料：独立开发者（GitHub 账号 mxhm11cr，化名 Leminos）发布 WSM（Windows Subsystem for macOS），像 WSL 一样在后台跑一个虚拟化的 macOS 26 Tahoe，把受支持的 Mac 应用以独立窗口呈现在 Windows 桌面。仓库 2026-12-02 建、首版 0.2.0 同日发布，截至 12-11 约 7228 stars、467 forks、65 issues、Apache 2.0；最新 0.2.7（12-10）。原理：x64 上用 Windows Hypervisor Platform（WHPX）做硬件辅助虚拟化，虚拟 GPU 提供 Metal 支持与 GPU 加速；后台服务捕获 macOS 应用窗口、把内容和输入转发到独立 Windows 窗口，不用每次打开 macOS 桌面；集成任务栏图标/开始菜单快捷方式/共享剪贴板/文件拖放/Windows 磁盘通过 ~/Windows 暴露，运行时空闲暂停。类比：WSL1 是系统调用翻译层、WSL2 在轻量 VM 里跑真 Linux 内核，WSM 走 WSL2 路线跑真 x86-64 macOS；Windows on Arm 靠 x64 模拟、软件模拟明显更慢。要求：Windows 10 21H2+ 或 Win11 x64（Arm64 走模拟）、固件开硬件虚拟化与 WHPX、至少 6GB RAM、Vulkan GPU、推荐 SSD（干净 Tahoe 运行时约 20GB）；Xcode（不含模拟器）至少 8GB RAM、给 macOS 约 4GB；iOS 模拟器至少 16GB RAM、给 macOS 至少 8GB、建议 6+ vCPU。0.2.6 称约 60fps 串流、约 30ms 输入到画面；0.2.7 加实验性 macOS 27、修复卡在 42%/ARM 启动/AMD 黑屏，并支持 iPhone/iPad 自连 macOS。演示过 Xcode、iOS Simulator、Safari、Logic Pro、GarageBand；38 个内置 macOS 应用。关键限制：Apple macOS Tahoe 许可的虚拟化权限只适用于合格 Apple 品牌计算机，普通 Windows PC 不在其列；安装器未数字签名；标准 Tahoe 是 x86-64，Apple 芯片专属应用跑不了；AMD/ARM64 实体验证有限；发布构建/签名等严肃场景不可依赖。判断：技术上有意思，但它把「Windows 上跑 Mac 应用」从 hack 做成产品化体验，真正的坎不是技术是许可与信任。"
published: true
---

12 月 11 日，TechRepublic 报道了一个有点「贴脸」的项目：**Windows Subsystem for macOS（WSM）**——名字直接蹭微软的 WSL，副标题写着「Like WSL — but for macOS apps」。

一个独立开发者（GitHub 账号 `mxhm11cr`，化名 Leminos）让 Mac 应用跑在 Windows 上，而且不是整个 macOS 桌面截图，是**每个应用一个独立窗口**，和 Windows 程序并排。

## 一、仓库与现状

先把一手数据摆出来：

- GitHub 仓库 `mxhm11cr/WSM` 于 **2026-12-02** 建立，首版 **0.2.0** 同日发布；
- 截至 12 月 11 日约 **7,228 stars、467 forks、65 个 open issue**，**Apache 2.0** 许可；
- 最新 **0.2.7**（12 月 10 日）；
- 项目 README 自己写明：**仍在开发、尚未稳定、不是成品**。

注意媒体把开发者写成 "Leminos"——这是他的化名，GitHub 上的实际账号是 mxhm11cr。这个细节不重要，但说明「独立开发者一个人搞出来的东西」是真的：contributor 列表里 mxhm11cr 之外只有零星一两次提交。

## 二、它和 WSL 像在哪

这个类比是理解 WSM 的钥匙：

- **WSL1**：把 Linux 系统调用翻译成 Windows 操作，是 API 翻译层；
- **WSL2**：在轻量虚拟机里跑**真正的 Linux 内核**——名字还叫 subsystem，实际已经是 VM；
- **WSM**：走 WSL2 路线——在后台跑一个**真正的 x86-64 macOS 26 Tahoe**（Apple 最后一代 x86-64 macOS），不是模拟层。

在支持的 x64 PC 上，WSM 用 **Windows Hypervisor Platform（WHPX）**做硬件辅助虚拟化，通过虚拟 GPU 提供 Metal 支持与图形加速。

真正巧妙的是窗口处理：WSM 的后台服务**捕获 macOS 应用的单个窗口**，把内容和输入转发到独立的 Windows 窗口——你不用每次打开整个 macOS 桌面。于是 Mac 应用可以：

- 在 Windows 任务栏有自己图标、开始菜单/桌面快捷方式；
- 与 Windows 共享剪贴板、拖放文件；
- Windows 磁盘通过 `~/Windows` 暴露在 macOS 里；
- 运行时空闲时暂停、需要时恢复。

演示截图里有 **Xcode、iOS Simulator、Safari、Logic Pro、GarageBand**；系统自带 38 个 macOS 应用（Finder、系统设置、终端、活动监视器、磁盘工具、备忘录、预览等）。

## 三、跑起来的门槛不低

这不是下载即用的小工具，硬件要求写得明明白白：

| 场景 | 要求 |
|------|------|
| 基本使用 | Windows 10 21H2+ 或 Win11（Intel/AMD x64）；6 GB RAM；固件开启硬件虚拟化、WHPX 可用；Vulkan GPU；推荐 SSD |
| Xcode（不含模拟器） | PC 至少 8 GB RAM，给 macOS 约 4 GB |
| iOS 模拟器 | PC 至少 16 GB RAM，给 macOS 至少 8 GB，建议 6+ 虚拟 CPU |

干净的 Tahoe 运行时在开发者测试中约占 **20 GB**，还要给安装文件和应用留空间。**Windows on Arm 也能跑，但靠 x64 模拟，软件模拟明显更慢**；开发者说物理 AMD 和 Arm64 PC 上的验证有限。

性能方面，0.2.6 声称约 **60 fps** 应用窗口串流、约 **30 ms** 输入到画面响应——这是开发者测量，不是第三方基准。

版本更新也很快：0.2.7 加了**实验性 macOS 27**（开发者说在一台 Nvidia 机器上完整测过）、修复安装卡在 42%、Arm 上不启动、AMD 显卡黑屏，并支持 iPhone/iPad 自行连接 macOS 做设备调试。Tahoe 仍是标准配置。

## 四、真正的坎：许可与安全

文章最有价值的部分，是它没被技术 demo 冲昏头，而是指出两个硬约束。

**第一，Apple 的许可。** Apple macOS Tahoe 的虚拟化权限**只适用于合格的 Apple 品牌计算机**——在一台普通 Windows PC 上通过 WSM 运行 macOS，不在许可允许范围内。这意味着：

- 个人玩一玩是一回事；
- 企业把 WSM 当成「少买几台 Mac」的方案，法律风险是实打实的。

**第二，IT 治理。** 安装器**未数字签名**；WSM 会共享剪贴板、把 Windows 磁盘暴露给 macOS guest——这些都得拿去和公司的软件审批、数据处理策略对照。如果你的团队需要可靠的发布构建或签名环境，**批准的云 Mac** 才是正路；如果日常测试依赖真机或外设，本地留一台 Mac。

还有个容易忽略的点：**标准 Tahoe 运行时是 x86-64 的，Apple 芯片专属的应用跑不了**。你的 iOS 项目如果依赖 Apple silicon 独有行为，WSM 帮不上。

TechRepublic 给的务实建议是：从「你需要 Xcode 做什么」出发，在合规环境里把一次成功测试定义清楚——打开代表性项目、构建、在目标模拟器里运行、物理设备调试单独验证。**开发者的 demo 展示了 Xcode 和模拟器在跑，但你的项目还得自己过这些检查。**

## 五、判断

WSM 技术上确实有意思——它把「在 Windows 上跑 Mac 应用」从极客 hack 做成了接近产品的体验（独立窗口、任务栏集成、共享剪贴板、60fps 串流，这些细节说明作者是认真做交互的）。一周内七千多 star 也说明了需求的真实存在：不想为偶尔用 Xcode 买 Mac 的开发者太多了。

但它成立与否，决定性因素不在技术：

- **许可**是悬在头顶的剑——Apple 的虚拟化条款明摆着，商业采用的合法路径很窄；
- **信任**是第二道坎——未签名安装器、跨系统剪贴板和磁盘共享，对企业 IT 是天然的红灯；
- **成熟度**是第三道——0.2.x、65 个未关 issue、AMD/ARM 验证有限，离「依赖它做发布构建」还远。

我的建议：**把它当成「要不要买 Mac」决策里的一个参考项，而不是替代品**。偶尔用 Xcode，可以先算算合规云 Mac 的按量成本 vs 共享一台实体 Mac；真要做严肃的 iOS 开发，Apple 硬件和合规环境仍然绕不开。

WSM 证明了技术可行性，但「能做」和「能合规地用在生产里」之间，隔着一整个 Apple 的法务部门。

## 参考链接

- GitHub 仓库：https://github.com/mxhm11cr/WSM
- TechRepublic 报道：https://www.techrepublic.com/article/news-windows-subsystem-macos-apps/
- The Register 报道：https://www.theregister.com/os-platforms/2026/12/09/windows-subsystem-for-macos-a-cheeky-new-way-to-run-mac-apps-on-windows/
