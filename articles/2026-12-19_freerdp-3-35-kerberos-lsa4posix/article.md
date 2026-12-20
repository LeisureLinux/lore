---
title: "FreeRDP 3.35：Kerberos 认证守护进程上线，远程桌面补齐企业认证"
date: 2026-12-19
slug: freerdp-3-35-kerberos-lsa4posix
category: 技术/解读
author: FreeLAMP.com
description: "解读 FreeRDP 3.35.0（2026-12-18 发布，Linuxiac 12-19 报道，一手核对 GitHub Release）：核心新特性是可选的 lsa4posix 守护进程——一个 per-user 的 LSA 守护进程，通过 Kerberos 处理重定向的认证请求（rdpear / RDP 凭据保护 Remote Credential Guard），支持第二跳 NTLM 并带凭据缓存；构建默认关闭（WITH_LSA4POSIX=OFF），另有默认开启的进程内回退（WITH_RDPEAR_INPROC_FALLBACK=ON）；同时修了 kerberos.c 里带独立 Realm tag 的 KERB-TGT-REQUEST 解析 bug。新通道：rdaccess（NVDA 屏幕阅读器语音/盲文中继，无障碍里程碑）、rdeci（Core Input）、rdpemsc（鼠标光标）。性能：多项编码/解码热点优化、RFX 批处理线程化 tile 编码、SSE2 delta/plane 解码、NV12 直接解码、H264 重构、OpenCL strided YUV。其他：Wayland tiling compositor 下 RemoteApp 窗口处理完善、Windows 剪贴板文件复制、RD Gateway 在 broker redirect 时复用连接、RDGUDP 客户端、shadow server 多显示器拓扑+帧率限制、代理加固、加密书签备份恢复。判断：LSA 守护进程让 Linux 远程桌面真正进入企业 Kerberos 认证体系，是这版的标志性变化。"
published: true
---

# FreeRDP 3.35：Kerberos 认证守护进程上线，远程桌面补齐企业认证

> 原文：[FreeRDP 3.35 Adds Kerberos Authentication Daemon, Boosts Performance](https://linuxiac.com/freerdp-3-35-adds-kerberos-authentication-daemon-boosts-performance/)（Linuxiac，Bobby Borisov，2026-12-19）。特性逐条核对 [FreeRDP GitHub Release 3.35.0](https://github.com/FreeRDP/FreeRDP/releases/tag/3.35.0)（2026-12-18，akallabeth）。

FreeRDP 3.35.0 发布了，官方定性是 "major feature and bugfix release"——100 多个 PR。Linuxiac 的标题点出了两个关键词：**Kerberos 认证守护进程**和**性能提升**。

但真正"玩大了"的，是那个叫 **lsa4posix** 的东西。它把 Linux 上的 RDP 客户端，第一次真正接进了企业 Kerberos 认证体系。

## 本文看点

| # | 要点 |
|---|------|
| 1 | lsa4posix：per-user LSA 守护进程，经 Kerberos 处理重定向认证（rdpear），支持第二跳 NTLM + 凭据缓存 |
| 2 | 默认关闭（WITH_LSA4POSIX=OFF），有进程内回退；kerberos.c 修复带 Realm tag 的 TGT 请求解析 |
| 3 | 新通道 rdaccess：NVDA 语音/盲文中继，远程桌面无障碍里程碑 |
| 4 | 编解码全线提速：RFX 线程化、SSE2、NV12 直解、H264 重构、OpenCL |
| 5 | Wayland tiling 的 RemoteApp、网关复用、shadow 多显示器与代理加固 |

## 一、lsa4posix：这版真正的"大招"

先说它解决什么问题。企业的 RDP 环境里有个东西叫 **Remote Credential Guard（凭据保护）**——你的凭据不送到远程主机，认证在客户端侧完成，防止远程主机上的恶意软件偷到你的密码或哈希。当你在远程会话里再去访问**另一个网络资源**（比如文件服务器）时，需要一次"第二跳"认证，这就是 **rdpear**（RDP 相关的一个认证扩展通道）要处理的事。

以前 FreeRDP 在 Linux 上这块是半残的。3.35 加的 **lsa4posix** 是：

- 一个**按用户运行（per-user）的 LSA 守护进程**；
- 通过 **Kerberos 处理重定向过来的认证请求**（rdpear）；
- 支持访问远程会话内额外网络资源时的 **NTLM 认证**（第二跳），并带**凭据缓存**；
- 由 PR #14410 引入（`[winpr,rdpear,lsa4posix] NTLM for the Remote Credential Guard second hop, and a credential cache for the daemon`）。

两个和构建相关的开关要注意：

- **`WITH_LSA4POSIX` 默认 OFF**——守护进程默认不构建，想用得显式打开；
- **`WITH_RDPEAR_INPROC_FALLBACK` 默认 ON**——lsa4posix 没运行时，rdpear 调用在进程内回退处理。

还有一条配套修复：PR #14575 修了 `kerberos.c` 里带**独立 Realm tag 的 KERB-TGT-REQUEST 解析失败**的问题——这类细节正是企业 Kerberos 环境能跑通的关键。

**为什么这件事重要**：它不是加个功能开关，而是把 Linux 远程桌面客户端从"能用密码连上"提升到"能参与企业 Kerberos/Credential Guard 认证链"。对那些必须用 RDP 访问企业内网、又不想把凭据暴露给远程主机的场景，这是从"凑合"到"可用"的跨越。

## 二、无障碍的里程碑：rdaccess 通道

新通道里最值得单独说的是 **rdaccess**：它能把 **NVDA 屏幕阅读器**的**语音和盲文输出**跨远程桌面会话中继。

这意味着视障用户通过 FreeRDP 连远程桌面时，屏幕阅读器的反馈可以跟着会话走——这不是小修小补，而是远程桌面**无障碍能力**的实质性补齐。另两个新通道是 **rdeci**（Core Input 核心输入）和 **rdpemsc**（鼠标光标客户端）。

## 三、性能：编码/解码全线提速

这版的 PR 列表里塞满了性能优化，挑重点：

- **RFX**：批处理、线程化 tile 编码（#14536）；
- **SSE2**：delta 编码（#14591）、plane 解码（#14610）；
- **NV12**：直接解码，不再拆成 I420（#14559），并加了 NV12 图元（#14583）；
- **H264**：编码器/解码器重构（#14565）、AVC444v2 按 32 对齐宽度编码（#14511）；
- **OpenCL**：带步长（strided）YUV 输出用 packed device destinations（#14597）；
- 官方还单列了一句"若干 PR 命中热点、整体提升编解码性能"。

一句话：**画面编码这条链路几乎每个环节都被拧了一遍**。

## 四、客户端、网关与服务端

**客户端**：Windows 下 SDL 客户端和 shadow server 支持剪贴板文件复制；Wayland tiling compositor 的 RemoteApp 窗口处理被大幅完善（#14549、#14553、#14577、#14579 等一串）——包括忽略平铺合成器的最大化状态、按输出缩放定位弹窗、显示器缩放变化时保持窗口尺寸。

**网关**：一个很实用的改进——当连接代理（broker）把会话重定向到另一台主机时，**复用现有 Remote Desktop Gateway 连接**（#14535），不用重新建网关连接；还实现了 **RDGUDP 客户端传输**（UDP over RD Gateway，#14574）和 RDG 认证响应状态记录（#14514）。

**服务端**：shadow server 获得初步的**多显示器拓扑支持**（#14426）和**可配置帧率上限**。

**安全与加固**：代理加固（proxy hardening）、加密书签备份与恢复（#14491，Android 端还做了加固 #14541）、多项 WinPR 与剪贴板的越界/释放后使用修复（如 cliprdr FileContents 范围限制 #14570、位图行边界校验 #14594）。

## 五、怎么定性

把 3.35 放到 FreeRDP 的近几个版本里看，路线很清楚：

- **3.33**：RDP 跑进浏览器（WASM），同时被 AI PR 淹没；
- **3.34**：AV2/HEVC、AI 安全相关；
- **3.35**：**Kerberos 认证守护进程 + 无障碍通道 + 编码性能全线提速**。

这一版的主线不是"又加了几个开关"，而是**补企业认证与可访问性这两块长期短板**——前者让 Linux RDP 客户端进入 Kerberos/Credential Guard 体系，后者让视障用户真正能用。性能提升则是持续工程化的结果。

对使用方的实际建议：

- **需要企业 Kerberos/Credential Guard 环境的**：关注 `WITH_LSA4POSIX`，评估在构建里打开它，并注意进程内回退的默认值；
- **视障用户/无障碍场景**：rdaccess + NVDA 值得专门测；
- **Wayland 平铺桌面用户**：这版对 RemoteApp 的修复值得升级验证；
- **发行版用户**：等各发行版仓库更新到 3.35 即可，不需要自己编译——除非你要开 LSA 守护进程。

一句话：**Linux 远程桌面这一版，把"能连上"往"能进企业、能照顾到每个人"推进了一大步。**

## 参考链接

- Linuxiac 原文：https://linuxiac.com/freerdp-3-35-adds-kerberos-authentication-daemon-boosts-performance/
- FreeRDP GitHub Release 3.35.0：https://github.com/FreeRDP/FreeRDP/releases/tag/3.35.0
- 源码下载：https://pub.freerdp.com/releases/
- 我们此前的 3.33 解读：https://freelamp.com/articles/2026-11-03_freerdp-3-33-wasm-ai-prs/
- 我们此前的 3.34 解读：https://freelamp.com/articles/2026-11-30_freerdp-3-34-av2-hevc-ai-security/
