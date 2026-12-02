---
title: "FreeRDP 3.34 加入实验性 AV2/HEVC，AI 扫描报告多到要排队"
date: 2026-11-30
slug: freerdp-3-34-av2-hevc-ai-security
category: 技术/解读
author: FreeLAMP.com
original_source: "Phoronix 报道（Michael Larabel，2026-11-30）＋ 一手核对 FreeRDP GitHub 3.34.0 Release 页面与新 CMake 选项列表。"
description: "解读 FreeRDP 3.34.0 大版本：实验性 AV2 与 HEVC/H.265 编解码支持（AV2 默认关闭、WITH_GFX_AV2 开启，此前已有实验性 AV1）、shadow server 支持 Wayland 上的 GNOME Mutter/Windows/macOS、实验性服务端 UDP、SDL 客户端调试叠加层、iOS 动态分辨率等。最特别的是安全部分：FreeRDP 直接注册了 Anthropic 的 oss-scanner，修了一堆它发现的问题，发布说明称 AI 生成的安全报告海量到还在去重、CVE 将在随后几天公布。给出全部新 CMake 选项与背景定性。"
published: true
---

11 月 30 日，跨平台开源 RDP 实现 **FreeRDP** 发布 **3.34.0**，是一次"major feature & bugfix release"。Phoronix 当天报道，我核对了 GitHub Release 原文。

## 一、编解码：AV2 和 HEVC 都来了

最抢眼的是两个实验性编解码支持：

- **AV2**：是的，新的 AV2 编码刚出来，FreeRDP 就已经实验性支持了。默认关闭，需要 CMake 选项 `WITH_GFX_AV2` 打开；
- **HEVC / H.265**：终于支持了，Phoronix 用了"nice as well seeing it finally supporting"的措辞——用户等了很久。

此前在 2026 年年初，FreeRDP 才引入实验性 AV1 支持。现在 AV1/AV2/HEVC 三条线一起推进，还包括：

- `codec,av1` 用 Apple VideoToolbox 解码；
- `codec,av2` 多线程与 row-mt 解码、减少参考帧 MV 的编码；
- 客户端 `/gfx` 现在只提供选定的 AV 编解码器。

## 二、shadow server：把现有桌面共享出去

FreeRDP 的 **shadow server**（把正在使用的桌面通过 RDP 共享出去）这次扩展明显：

- 新增 **Mutter 后端**——可以在 Wayland 上的 GNOME 会话里共享桌面（分 4 个 PR 实现：基础、布局/锁定键/光标/虚拟显示器、声音锁/每客户端指针/损伤安全网、桌面跟随客户端尺寸）；
- 同时支持 **Windows** 和 **macOS**；
- Windows 子系统补了剪贴板（cliprdr）桥、声音独立线程、DXGI 设备在设备丢失后重建等；
- 新 CMake 选项 `WITH_SHADOW_MUTTER`（默认 OFF）控制 Mutter 后端。

## 三、网络与其他改进

- **实验性服务端 UDP**：`WITH_RDPEUDP_SERVER` 默认 ON（依赖 `WITH_RDPEUDP`）——服务端 UDP multitransport 进入实验阶段；
- **SDL 客户端**：新增 stats/info 调试叠加层（`client,sdl` add a stats and info overlay），多显示器、工作区、拖拽、连接失败、缩放显示等一批修复；
- **iOS 客户端**：动态分辨率与 iPhone Duo 支持；
- **SDL3 音频后端**用于 rdpsnd 和 audin，`WITH_SDL_AUDIO` 默认 OFF；
- 其他还有非阻塞发送队列、智能卡/凭据处理、大量 codec 修复（zgfx、progressive、rfx、nsc、ADPCM 越界等）。

完整的新 CMake 选项：

| 选项 | 默认 | 作用 |
|------|------|------|
| `WITH_SHADOW_MUTTER` | OFF | shadow server 的 Mutter 后端 |
| `WITH_GFX_AV2` | OFF | AV2 编解码 |
| `WITH_RDPEUDP_SERVER` | ON | 服务端 UDP（依赖 `WITH_RDPEUDP`） |
| `WITH_SDL_AUDIO` | OFF | SDL 音频后端 |

## 四、最有时代感的部分：AI 安全报告多到排队

这次发布说明里有一段以前很少见的文字：

> 由于 AI 生成的安全报告数量巨大，我们仍在处理重复项。我们将在接下来几天把它们发布到 GitHub Security Advisories。

而且 FreeRDP 团队明确说：

> 我们已经直接注册了 Anthropic 的 oss-scanner，并处理了它发现的问题。

翻一遍变更列表，`Antropic scanner fixes`、`Antropic2` 到 `Antropic10` 一路排下去——十多个 PR 专门修 AI 扫描发现的问题，涵盖内存释放、越界读、整数溢出、状态重置等典型 C 代码安全债。

这正是我们前面多篇报道的主题在软件项目里的具体落地：

- Linux 内核刚为"往 RC 里塞 4 万行 AI 测试和修复"吵了一架；
- Raspberry Pi OS 因为"AI 每天挖出几十个漏洞"改成每日镜像；
- Cacti 和 NFS2ROOT 都是 AI 辅助挖出的预认证 RCE。

FreeRDP 的处理方式很务实：**与其抱怨报告多，不如把扫描器接进 CI/流程，把重复项整理好，把修复拆成小 PR 合进去**。当然，前提是有一批像 FreeRDP 这样能判断轻重缓急的维护者——这也是 Linus 那条怒斥的潜台词：AI 负责发现问题，人负责判断和排序。

## 五、怎么定性

对普通用户，3.34 是一次内容扎实的常规大更新：编解码追新（AV2/HEVC）、Wayland 共享桌面补齐、服务端 UDP 实验化。

对行业观察者，它更像一个样本：**AI 安全扫描已经从一个"新鲜尝试"变成开源项目日常维护的一部分**，而且规模大到需要专门写一段话解释"为什么 CVE 还没发——我们在去重"。这种"甜蜜的烦恼"，可能是 2026 年开源维护者最典型的日常。

## 参考资料

- Phoronix 报道：https://www.phoronix.com/news/FreeRDP-3.34-Released
- FreeRDP 3.34.0 Release：https://github.com/FreeRDP/FreeRDP/releases/tag/3.34.0
- FreeRDP 安全公告页：https://github.com/FreeRDP/FreeRDP/security/advisories
