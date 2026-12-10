---
title: "Olo Desktop：BeOS 风格 Linux 桌面，AI 能读每个窗口"
date: 2026-12-09
slug: olo-desktop-beos-rust
category: 技术/解读
author: FreeLAMP.com
description: "解读 2026-12-09 登上 Hacker News 首页（342 分、166 评论）的开源项目 Olo Desktop（GitHub benmyles/olo，截至 12-10 约 118 stars、6 forks、MIT、近 3000 commits，开发者 Ben Myles）：一个「BeOS 精神」的 Linux 桌面，Wayland 窗口服务器 + 24 个原生应用（README 写 25）全部用 Rust 写在同一套共享 kit 上（olo-app/olo-interface/olo-kit 三层，渲染器源自 Zed GPUI 的 fork，另用 Smithay）。设计沿袭 BeOS：黄色活动窗口标签、每窗口自带菜单栏、Deskbar、Tracker 空间文件夹与 Quick Look、七种平铺布局、五种外观 23 套配色、⌘Space 命令面板（本地小模型排序）、原地升级保持窗口打开。架构核心：looper（每窗口一个带队列的线程，无轮询）+ view（状态只在自己的 message 改、无需锁）+ 保留显示树与 display 线程 + worker 跑超过一帧的工作，口号「消息进、状态改、invalidate、元素出」，把锁、回调、定时轮询、帧循环视为待消除的 bug。性能数据来自发布构建并提交在 commit log：空闲日历 10 秒 4→0 帧、空闲 Agent Screen CPU 1.9%→0.1%、未变图表重绘 200→0/10 秒、5K 全屏窗口 GPU 内存 244→44 MiB、命令面板空闲 3.9%→~0（36873 个监视目录）；120Hz 帧预算 8.3ms。AI 是另一半主线：每个窗口暴露带名称与屏幕坐标的控件树，agent 用 CLI 按名字读取和点击（olo-screen tree/click），能在网页文本、GTK/Qt 窗口上读作结构、每次动作返回更新后屏幕状态；Agent Screens 给每个 agent 独立会话总线与 Chrome profile 的桌面、不动用户指针、可录制历史导出 MP4（现已支持 AT-SPI）；Agent Armada 在本机或远程 Linux 主机上跑 Claude Code/Codex/Antigravity/Pi 的持久多 agent 树，走 CNSA 2.0 后量子 QUIC，恢复前校验会话 ID、/fork 默认只读，另有 Token Pool 跨订阅共用额度、项目 Vault 用 XChaCha20-Poly1305 加密并不在 transcript 暴露密码。安装：Fedora 44/45 Workstation x86_64、home 目录 9GiB、需 3D 显卡（不像 GNOME 回退软件渲染），与 GNOME 并存、登出即可切回；beta 软件，主要在 ThinkPad P1 Gen 9 上开发测试，无 arm64 安装包（需源码构建）；Agent Armada 有独立 AppImage 可跑在任意 Linux Wayland 桌面。HN 讨论聚焦黄色标签怀旧、AI 辅助开发的安全性质疑（作者回应「只是 Fedora 上的桌面环境，不是重写 OS」）、Arch/AUR 移植与 Debian 包诉求。判断：它把「窗口是可寻址控件树」做成桌面一等公民，是 2026 年 agent 时代桌面设计的一次激进实验。"
published: true
---

12 月 9 日，一个叫 **Olo Desktop** 的项目登上 Hacker News 首页（342 分、166 条评论）。它做的事很难用一句话概括：用 Rust 从 Wayland 窗口服务器一路写到二十多个原生应用，外观是 1990 年代的 BeOS，内核却是为 2026 年的 AI 编程 agent 设计的。

仓库是 `benmyles/olo`（截至 12 月 10 日约 **118 stars、6 forks**，MIT 许可，近 3000 次提交）。开发者 Ben Myles 在 HN 上自述：一开始只是「自己想要一个这样的桌面，因为不满意其他 Linux 桌面选择」，现在它是他的日常主力机，缺什么就让 agent 补什么。

## 一、先把 BeOS 那部分说清楚

Olo 不是 BeOS 的复刻，也不是一个主题包。它是跑在 Fedora 上的完整 Wayland 桌面，但把 BeOS 当年几个关键界面决定拿了回来：

- **黄色标签**：每个窗口标题放在顶边标签上，活动窗口为黄色，其余灰色；双击标签把窗口卷成一条；
- **每个窗口自带菜单栏**：不像 GNOME 的全局顶栏，命令就在它作用的窗口上方；
- **Deskbar**：右上角常驻，放 Olo 菜单、带日程的时钟、托盘、实时仪表和每个工作区的窗口；
- **Tracker**：空间化文件夹——每个文件夹记住自己的视图，就像一个真实的桌面；内置 Quick Look 可以直接看图片、PDF、视频、文档、表格和压缩包；
- **命令面板**（⌘Space）：搜应用、当前窗口的菜单命令、单项设置、已开窗口、agent 通道、密码、日程和计算器结果，由一个在本机训练的小模型按你的选择排序。

再加上七种平铺布局、五种复古外观（Classic / Platinum / BeOS R5 / AmigaOS / Aqua / Flat）和 23 套配色，像素级支持 1×、1.25×、1.5×、1.75×、2× 缩放，不做位图重采样。

这部分是「怀旧」，但怀旧得有理由。HN 上一条高赞评论说得很到位：九十年代桌面软件有一套标准组件、用起来不费劲，后来「桌面软件变成套了皮肤的浏览器里的网页」，事情就走偏了。

## 二、真正有意思的是架构

Olo 的应用层是三层 crate：`olo-app`（looper、handler、messenger、定时器、worker 池，不画图）、`olo-interface`（窗口、view、元素与布局、绘图、显示线程、Wayland 客户端、GPU 渲染）、`olo-kit`（应用实际用的东西：控件、菜单、BeOS 风格外观、agent 树等）。

架构规则来自 BeOS，写成一句话是：**消息进、状态改、`invalidate`、元素出**。

- **looper**：一个带队列的线程，一次取一条消息，没消息就睡——没有轮询、没有 tick。程序有一个，每个窗口也有一个，所以一个窗口忙不会堵住另一个；
- **view**：窗口的一块，有自己的状态、能收到的消息（通常是 enum）和 `body()`。状态只能在该窗口 looper 上的 `message()` 里改，别处碰不到，**因此不需要加锁**；
- **显示树被保留**：`body()` 返回的元素树在帧之间留着，只有 view 说变了才重算，相同的保持、变化的重绘、可能移动的重新布局。每次绘制存成 display list；
- **display 线程**：应用与窗口服务器唯一的连接点，负责从「舞台」状态画帧，滚动和动画在显示速率上跑，不阻塞窗口自己的 looper；
- **超过一帧的活儿交给 worker**，用消息回答结果，looper 永不等待。

项目文档把话说得很硬：如果你在写代码时想加锁、想回调进另一个 view、想用定时器轮询、想写帧循环——「你正要写出这个设计消除的那个 bug，去找消息」。

渲染器最初来自 Zed 的 GPUI（Apache 2.0），现在已是 Olo 自己的 fork（`GPUI itself is gone and won't come back`）；Wayland 合成用 Smithay。

## 三、「不浪费的静止」有数字

官网专门放了一页实测数据，强调全部来自发布构建并记录在 commit log 里，对照的是硬件预算（120Hz 下每帧 8.3ms），而不是跟别的 toolkit 比：

| 指标 | 变化 |
|------|------|
| 空闲日历 10 秒帧数 | 4 → 0（0.0% CPU，0 wakeup/s） |
| 空闲 Agent Screen CPU | 1.9% → 0.1%（wakeup 90/s → 8/s） |
| 未变图表重绘 / 10 秒 | 200 → 0（CPU 8.60% → 0.90%） |
| 5K 全屏窗口 GPU 内存 | 244 → 44 MiB（失焦 30 秒后收缩，切回 1.4–3.1ms 恢复） |
| 空闲命令面板 CPU | 3.9% → ~0（监视 36873 个目录） |

这套「没有变化就不画帧」的设计，配合每窗口 looper 和 worker 线程，是它宣称响应快的主要依据。要提醒一句：这些数字都来自项目自己的测量，官网没有给第三方基准或独立评测。

## 四、每个窗口都能被 AI 读

这是 Olo 与所有传统桌面的分水岭。

每个 Olo 窗口都有一棵**带名字和屏幕坐标的控件树**。官网给的 `olo-screen tree agent` 输出里，一个计算器窗口的每个按钮都是 `Button "7" at 69,134 42x34` 这样的条目，输入框是 `TextInput "Expression" value="1000/120"`。agent 用 CLI 按角色和名字操作：

```text
olo-screen click agent --role Button --name "="
olo-screen tree agent --role TextInput
# TextInput "Expression" value="8.33333333333333" ...
```

几个关键设计：

- **读作结构，不猜像素**：树覆盖 Olo 自己的控件、网页文本与字段，以及 **GTK 和 Qt 窗口**；每次 CLI 动作都返回更新后的屏幕状态，agent 不会拿过期 UI 做决定；
- **不挡你的路**：agent 在一块自己的屏幕上工作，不移动你的指针、不抢你的键盘；所有动作留在屏幕历史里，可以回看或导出 MP4；
- **远程也行**：远程 agent 可以跑软件渲染屏幕，不需要 GPU 或 root；闲置屏幕几乎不占 CPU，agent 标签一关就停；HN 评论里有人提到它现在也走 AT-SPI；
- **Agent Screens**：给每个 agent 一个独立的 Olo 桌面——独立 session bus、独立 Chrome profile，按 ⌘K 可以接管输入再交还；
- **Agent Armada**：在本机或远程 Linux 主机上跑 Claude Code、Codex、Antigravity、Pi 的持久多 agent 树，走 **CNSA 2.0 后量子 QUIC**，每次 resume 前校验对话 ID，`/fork` 默认只读直到你点 Adopt Tree；
- **Token Pool**：把 Claude 和 ChatGPT 订阅混在一起用，优先花最快过期的额度并遵守按模型限制；远程主机即使桌面关着也各自维护池；
- **项目 Vault**：密码和 SSH key 本地 XChaCha20-Poly1305 加密，可选同步 1Password 且逐条确认；agent 可以用这些 key 认证 SSH/Git，或在无头 Agent Screen 里直接输入密码——**密码不会出现在 transcript 里**。

有意思的是，Olo 自己就是这么开发的：作者在 HN 说，遇到 bug 或想要功能就让 agent 修或加。另一位用户评论说自己用 agent 把 Olo 移植到 Arch、修了一个鼠标卡顿问题并提了 PR。

## 五、24 还是 25，以及能不能装

先说个数据上的小坑：**官网首页列了 24 个原生应用，README 写的是「25 个」**，还有 29 个设置面板和通知中心。媒体也注意到这个不一致。文章按官网口径写 24，但你知道两个数字都在流传就行。

这二十多个应用不是凑数的：蓝牙电话配置文件（MAP/PBAP/ANCS/HFP，无需配套手机 App）、纯 Rust 实现的 Telegram MTProto、CalDAV 日历、PDF 填写签名和 OCR、SSH 终端（shell 跑在独立 daemon 里，重载和升级都不杀掉）、用 libgit2 建 worktree 并在标签上显示 PR 检查、按改动块备份的 DiskBackup（FastCDC + zstd + XChaCha20-Poly1305）、直接跟 DNF5 daemon 对话显示 CVE 公告的 OS Updates……全部在进程内用 Rust 实现，共享同一套控件、快捷键和主题。

安装条件比较硬：

- **Fedora Workstation 44 或 45，x86_64**；
- home 目录留 **9 GiB**；
- **必须能 3D 绘图**——Olo 不像 GNOME 那样回退到软件渲染，虚拟机里要配 3D 虚拟 GPU；
- 以普通用户身份运行安装器，别用 root。

它和 GNOME 并存、不改 GNOME，登出时在登录界面选 Olo 即可，后悔了选回 GNOME。升级在 Deskbar 托盘里点，原地安装并重新加载桌面，窗口保持打开。

不用整套桌面的也有单独产物：Agent Armada 可以独立 AppImage 跑在任意 Linux Wayland 桌面上，主机 daemon `olo-armadad` 和 `oa` CLI 有 x86_64 与 arm64 静态版。

限制说清楚：**这是 beta 软件**，主要在 ThinkPad P1 Gen 9 上开发测试（Fedora 44/45），没碰过的硬件上可能出现功能键无效、触摸板没调好、缺显示模式；安装包只有 x86_64，arm64 要源码构建。HN 上有 Debian、AUR、arm64 的诉求，作者的态度是欢迎 fork 和上游 PR。

## 六、判断

Olo 值得关注，不是因为它「长得像 BeOS」——那只是表面——而是它把两件通常分开的事放进了同一个桌面：

**第一，把「窗口是消息驱动的状态机」落实成框架约束。** 每窗口一个 looper、状态只能在自己的消息里改、没有锁、没有轮询、没有帧循环。这套东西 BeOS 三十年前就有，但用 Rust 的类型系统和现代 Wayland/GPU 栈重新实现，还把性能预算写进 commit log，是少见的完整工程化。

**第二，把「窗口是可寻址控件树」做成给 agent 的一等接口。** 现在大家都在给应用加「AI 可读」能力，Olo 的做法是在桌面层统一提供：命名控件 + 坐标 + 按名操作 + 动作后返回新状态 + 独立屏幕不动用户指针。这比给每个应用单独接一套 API 更根本。

当然，风险也直接：**这是一个人主导、agent 辅助快速迭代的 beta 桌面**。HN 上有人直接问「这东西的安全漏洞是不是能开卡车进来」，作者的回应是「没人在这里重写 TCP 或操作系统，这只是 Fedora 44/45 上的桌面环境」。这个回应算不上回答，但至少划清了范围——它不是要取代内核或网络栈。

如果你有台 Fedora 44/45 的机器和 3D 显卡，试它的成本确实低到「登出选一下、不喜欢选回来」。就算最终不用，看一眼那个 `olo-screen tree` 的输出，也会对「面向 agent 的 UI 该长什么样」有具体得多的概念。

## 参考链接

- 项目官网：https://olo-desktop.com/
- GitHub 仓库：https://github.com/benmyles/olo
- 用户手册（Markdown，供 agent 读）：https://github.com/benmyles/olo/blob/main/website/assets/manual.md
- 框架设计文档 Olo Book：https://github.com/benmyles/olo/blob/main/docs/OLO-BOOK.md
- Hacker News 讨论：https://news.ycombinator.com/item?id=50829167
