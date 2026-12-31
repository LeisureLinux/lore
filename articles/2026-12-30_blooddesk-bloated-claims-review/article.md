---
title: "BloodDesk：4 天 45 个版本，README 跑在代码前面"
date: 2026-12-30
slug: blooddesk-bloated-claims-review
category: 开源/远程桌面
author: FreeLAMP.com
original_source: "一手核对：仓库 [Dafenxz0/blooddesk](https://github.com/Dafenxz0/blooddesk)（MIT，2026-12-26 创建）README 与 SKILL.md；GitHub API（45 个 release 的时间分布、资产大小、contributors）；issue #2「Code review of BloodDesk v0.9.1」（maddada，2026-12-28，含语言构成、README 声明 vs 实现对照表与作者回应）；issue #14「What I still miss when moving from RustDesk」（RazorCMV，2026-12-29）；血统来源 [anomalyco/blood](https://github.com/anomalyco/blood) 与 [blood-lang.org](https://blood-lang.org)（'cryptography and TLS are unaudited. do not use them in production.'）；我自己 clone 仓库统计了当前 HEAD 的语言构成。"
description: "BloodDesk 是 2026-12-26 创建的 MIT 远程桌面（AnyDesk/RustDesk 替代），4 天内发了 45 个 release（v0.1.0→v3.4.11），695 star；用 Blood（anomalyco/blood，2026-12-12 才创建，官网明写 pre-alpha、crypto 与 TLS 未审计、不要用于生产）+ C11 + Java 写成，Windows exe 1.46 MB、Android APK 0.18 MB。但我 clone 当前 HEAD 统计：非测试源码中 Blood 13,859 行（32.8%）、C11 20,111 行（47.6%）、Java 8,248 行（19.5%）——「用 Blood 重写」大约三分之一，性能关键的抓屏/GPU 编码/窗口层是 C。issue #2 的第三方代码审查（针对 v0.9.1）指出当时多项 README 声明是 stub：hbbs+hbbr 中继只回一个 token、文件传输只打日志、'pkg/verify 29/29' 只有 1 条测了独立 6 相 SessionState 模型、'5,464 FPS' 是内存里 diff 近乎空白合成帧、Windows GUI 还会拉起 cloudflared.exe 并起三个进程、CI 前 19 次全挂、二进制无签名；同时确认其 Media Foundation GPU H.264 编码器与 149 KB 纯 Java Android 查看器是真的，并把安全发现私下报告。作者第二天发 v1.1.0 补上 E2EE（X25519+HKDF-SHA256+AES-256-GCM）、挑战应答、暴力破解锁定、CI 构建产物，此后 v3.x 补齐中继桥接、双向文件、剪贴板、--view-only 与接管。"
published: true
---

# BloodDesk：4 天 45 个版本，README 跑在代码前面

> 一手核对：[Dafenxz0/blooddesk](https://github.com/Dafenxz0/blooddesk)（MIT）、[issue #2 的第三方代码审查](https://github.com/Dafenxz0/blooddesk/issues/2)（maddada，v0.9.1，2026-12-28）、[issue #14 的 RustDesk 差距清单](https://github.com/Dafenxz0/blooddesk/issues/14)（RazorCMV，12-29）、[blood-lang.org](https://blood-lang.org)。**语言构成是我自己 clone 仓库数的**。

**先说数字，因为它们本身就说明了一切：**

| 项 | 值 |
|---|---|
| 创建 | **2026-12-26 23:14** |
| 到今天 | **4 天** |
| **release 数** | **45 个**（v0.1.0 → v3.4.11） |
| 单日最多 | **12-28 发了 16 个**；**12-30 发了 11 个**（v3.4.7→v3.4.11 是**五个小时内**） |
| Star | **695**，fork 33，open issue 59 |
| 许可 | MIT |
| 产物 | Windows exe **1.46 MB**、Linux deb **0.62 MB**、Android APK **0.18 MB**、macOS dmg 4.54 MB |

**它是一个用 Blood 语言写的 AnyDesk / RustDesk 替代品。**

## 一、Blood 是什么语言

**`anomalyco/blood`——2026-12-12 才创建的仓库（30,804 star），官网 [blood-lang.org](https://blood-lang.org) 的自我介绍：**

> 「a stupidly fast language for building anything. memory-safe with typed effects and built-in verification. no garbage collector. includes a native UI library. **early pre-alpha. cryptography and TLS are unaudited. do not use them in production.**」
>
> **中文**：一个为「构建任何东西」而生、快得离谱的语言；内存安全、带类型效应与内建验证；**没有垃圾回收器**；**自带原生 UI 库**；**早期 pre-alpha**；**密码学与 TLS 未经审计，不要用于生产**。

**这句话后面会反复用到。**

## 二、README 的声明有多激进

BloodDesk 的 README 一上来就是一张巨大的性能表：

- **1.36 MiB** 单二进制（CLI 版 1.28 MiB）
- **纯 Blood 实现的完整的 WebRTC 栈**：DTLS 1.2 + SRTP-GCM、ICE-Lite、STUN、TWCC、**2D FlexFEC-03**、**零依赖**（不用 libwebrtc / pion / OpenSSL / libsrtp）
- **零拷贝 VRAM GPU 编码**：`2.9 ms @ 3440×1440`，DXGI → `ID3D11VideoProcessor` → NVENC/QSV/AMF，支持 H.265 / 10-bit HDR10 / H.264
- 原生 GPU 查看器 **120 FPS**、`<1 ms` 解码
- **BloodHTTP 1,455 MiB/s**
- 空闲 **0.30 MB RSS**；Win32 GUI 6.77 MB RSS（对比 TailRemote 55.2 MB）
- 185 KB 纯 Java Android APK（无 Gradle、无 AndroidX）
- 与 TailRemote 的对照 benchmark（240 ms 丢包 WAN 场景 59.9 fps vs 33.5 fps …）
- **"formal pkg/verify proofs"**

**如果这些都是真的，那它 4 天走完了别人几年的路。**

## 三、于是有人来对账了

**issue #2，一位叫 maddada 的人（2026-12-28）做了一份静态代码审查，对象是 v0.9.1（commit `24a22d2`）。** 他**没跑任何二进制**，只读代码 + 看 CI 日志，而且**把几处安全发现压下没公开**（「在发布中的二进制仍在线时，我不想把安全发现发在公开 issue 里」）。

### 他数的语言构成（当时的 commit）

| 语言 | 占比 |
|---|---|
| Java（Android 客户端） | **36.3%** |
| Blood | **33.3%** |
| 纯 C11（Windows 图形/GPU/窗口层） | **25.1%** |
| 内嵌 HTML/CSS/JS | 5.3% |

**「用 Blood 写」在当时只有三分之一；速度关键的 Windows 图形/GPU/窗口层是手写 C11，Android 客户端是纯 Java。**

### 他的「README 声明 vs 实际代码」对照表（节选）

| README 说 | 当时实际 |
|---|---|
| 统一 hbbs+hbbr 中继服务器 | **stub**：`blooddesk server` 收一个 TCP 包、回一个 token、关连接；不转发任何帧、不做打洞，`blooddesk host` 也从没连过它 |
| 文件传输 | **stub**：收到 `FileOffer` 只把文件名打到 stderr，`FileChunk`/`FileAck` 没实现 |
| **「已形式化证明（pkg/verify 29/29）」** | **范围很窄**：29 条测试全过，但**只有 1 条**（`session_tests.blood`）用了 `pkg/verify`，且验证的只是一个独立的 6 相 `SessionState` 状态机模型 |
| 5,464 FPS 变更块速度 | **内存里 diff 一个几乎空白的合成帧**，不算采集也不算网络；CI 实测 1% 变化时 1,124–2,717 FPS，25% 滚动时 101–237 FPS |
| 1.54 MiB exe / 5.1 MB 内存 | 大小属实；但**Windows GUI 启动还会拉起 `cloudflared.exe`（约 35 MB 的 Go 二进制）并起三个进程** |
| — | CI 第 1–19 次运行**全挂**，第 20 次才过；发布二进制**手动上传、无签名、无 CI 溯源** |

### 同时他也确认了「真的东西」

- **`native/h264_win32.c` 的 Media Foundation GPU H.264 编码器是真的**（这是这份审查里被点名夸为「对一个两天大的项目确实 impressive」的部分）
- **Windows GDI 抓屏回退是真的**
- **149 KB（148,811 字节）的纯 Java Android 查看器是真的**——无 Gradle / 无 AndroidX，**把 ZXing 剥到只剩 98 个类**，有 `MediaCodec` H.264 硬解、丢帧、浮动虚拟鼠标

## 四、作者的反应：这才是这 4 天里最值得看的部分

**issue #2 发在 12-28。作者的回应是「谢谢你写这么详细、也谢谢你负责任地处理安全问题」，然后第二天就发了 v1.1.0，把清单几乎全清了：**

| 审查提出的问题 | v1.1.0 里做的 |
|---|---|
| 明文认证 | **改为每会话 256 位 `AuthChallenge` + SHA-256 挑战应答**，旧明文认证被拒 |
| 没有帧级加密 | **X25519（RFC 7748）+ HKDF-SHA256 + AES-256-GCM**，每帧带单调防重放（即使走 Cloudflare 隧道也是双加密） |
| 暴力破解 | **跨连接失败锁定**（3 次失败 → 30 秒起）；`BCryptGenRandom` 作 CSPRNG；PIN 走环境变量不进命令行参数 |
| 中继是 stub | **`blooddesk server` 实现双向 socket 桥接**（`RelayReady` 配对） |
| 文件传输是 stub | `FileOffer`/`FileChunk`/`FileAck` 端到端，沙箱到 `Downloads/BloodDesk/`，文件名净化，64 MiB 上限 |
| 多显示器 | Windows 上实时枚举显示器 + DXGI 输出切换 |
| 音频 | WASAPI loopback（24 kHz 单声道 IMA-ADPCM） |
| 剪贴板 | 自动 PC→客户端文本同步（跳过密码管理器的剪贴板格式） |
| CI / 发布 | **Windows / Linux / Android 三个产物改为 GitHub Actions 直接构建上传**；`BdkSelfTest`（含 X25519 测试向量与 GCM 重放/篡改检查）进 CI |
| 语言 | 8 种（EN/ES/FR/DE/PT/IT/JA/ZH），按系统 locale 自动 |

**而且他还顺手把 macOS 查看器做了（182 KB 单文件）。**

**issue #14 是另一份「从 RustDesk 迁过来还差什么」的清单（12-29）**，作者当天连发两版（v3.3.4、v3.4.0）把五条全补上：**双向文件 + 文件夹上传、`Ctrl+V` 真的能粘你的文本、`--view-only`/`--no-keyboard`/`--no-clipboard`/`--no-files` 服务端强制、认证后的会话接管**。

**我 grep 了当前 HEAD 的 `src/net.blood`：确实有 `RelayReady`、`bridge_relay_pair`、`ActiveBridge`、`MAX_RELAY_BRIDGES`——中继桥接已经不是 stub 了。**

## 五、我自己数的当前状态

**clone 仓库后统计（HEAD，去掉测试与基准）：**

| 语言 | 行数 | 占比 |
|---|---|---|
| **纯 C11**（`native/*.c`） | **20,111** | **47.6%** |
| **Blood**（`src/*.blood`，不含 `_tests`/bench） | **13,859** | **32.8%** |
| **Java**（`android/src`） | **8,248** | **19.5%** |
| 合计 | **42,218** | — |

**也就是说：到 v3.4.11 为止，最大的那块仍然是 C。**「用 Blood 写远程桌面」这句话，准确说法是「**核心协议栈与业务逻辑用 Blood，平台层（抓屏/GPU 编码/窗口/音频）用 C11，移动端用 Java**」——**这本身没什么可指摘的**（GPU 与平台 API 本来就是 C 的天下），**但 README 的第一印象不是这个比例。**

（顺带：仓库体积 54 MB 里，**约 27 MB 是宣传素材**——promo-video、promo-hyperframes、gif、mp4、mp3。）

## 六、有几个信号是正面的，得说清楚

**这个项目不是「扔个 README 就跑」的货。** 至少有四点在开源项目里算好习惯：

1. **有外部审查，而且作者接受并逐条回**——issue #2 那种对照表是很少见的公开审计。
2. **审查者把安全发现私下报告**，作者**开了 GitHub Private Vulnerability Reporting**。
3. **现在 README 自己加了警告**：**Blood 是早期 pre-alpha 且 crypto 未经审计，请在可信网络里、或用强密码的无人值守模式使用。**
4. **CI 从「19 次全挂」到「构建并上传三个平台的产物 + 自测进 CI」**，这个过程只用了两天。

## 七、我的判断

**BloodDesk 是「AI 时代开源速度」的一个活样本：4 天 45 个 release、一天 16 个版本、README 跑在代码前面、外部审查进来之后几小时内补齐。**

**但它不是「可以拿去替代 RustDesk 的安全方案」，理由和速度无关：**

**1. 它自己实现了一整条密码栈，而它用的语言官方说「crypto 和 TLS 未审计，不要用于生产」。** DTLS 1.2、SRTP-GCM、TWICE、SRTP、TFEC、TLS 1.3、X25519、AES-GCM——**这些在成熟栈里都是被审计了十几年的代码**。**现在它们由一周前才 pre-alpha 的语言写成，作者是个 4 天前才开始这个项目的人，应用场景是「远程控制你的整台电脑」。** **这是最不该「先上线再修」的品类。**

**2. 「README 声明 vs 实际」的距离，在当时是量级级的。** 这一点 issue #2 已经证明——**而一个会写出「已形式化证明」实际只有 1/29 条测试用了模型检查的 README，其性能数字也需要打折看**（作者自己的测试 vs 独立复核，差距在 5,464 FPS 与 101–237 FPS 之间）。

**3. 但「快」本身不是罪，问题在于你把什么暴露出去。** 想试的话：**在可信局域网、虚拟机或一次性账号里玩**，**别把它开在公网给生产机用**；**要看懂代码**再决定，别只看 README 那张表。

**4. 这条对数字本身有个说法**：**「4 天 45 个版本」既可能是「工程奇观」，也可能是「AI 驱动的发布机器」**——**两者都是真的**。**看这类项目，别数 release 数，数它被外部审查过几次、以及作者改了多少。**

## 参考

- [Dafenxz0/blooddesk](https://github.com/Dafenxz0/blooddesk)（MIT，2026-12-26 创建；README 与 `SKILL.md`）
- [issue #2：Code review of BloodDesk v0.9.1（commit 24a22d2）](https://github.com/Dafenxz0/blooddesk/issues/2)（maddada，2026-12-28，含语言构成、声明对照表、作者回应）
- [issue #14：What I still miss when moving from RustDesk](https://github.com/Dafenxz0/blooddesk/issues/14)（RazorCMV，2026-12-29）
- [anomalyco/blood](https://github.com/anomalyco/blood)（2026-12-12 创建）与 [blood-lang.org](https://blood-lang.org)（"early pre-alpha. cryptography and TLS are unaudited. do not use them in production."）
- 我自己 clone 仓库统计的语言行数（HEAD，非测试：C 20,111 / Blood 13,859 / Java 8,248）
