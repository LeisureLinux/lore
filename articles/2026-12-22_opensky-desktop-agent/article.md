---
title: "Opensky：Skydive 的开源替代，8 天 7000 星"
date: 2026-12-22
slug: opensky-desktop-agent
category: 技术/解读
author: FreeLAMP.com
description: "Opensky 是 OpenAI Skydive 的开源替代（MIT）：用语音或文字控制桌面，macOS / Windows / Linux 三平台，0.9.9 版（2026-12-21）。2026-12-14 建仓，8 天 7099 星、1024 forks。可选 ChatGPT 订阅登录、本地模型（Qwen3-VL 2B + Whisper，1.9GB 一次下载，离线可用）、API key（OpenAI/Google/OpenRouter/Vercel/DeepSeek/TrustedRouter）、或自己的 Ollama/LM Studio/vLLM 服务器。核心命令（scroll/click/type/label/screenshot/record）本地执行不调模型；「scroll down」实测中位 266ms，零截图零模型调用。Gemini Live 流式对话到首个动作请求 1.31s；本地 Qwen3-VL 2B 指控件 1.14s（7/7 命中）。安全设计：发送/购买/删除/移动/录制前先确认，付费和删除必须点按或按键；有 Stop 键。"
published: true
---

# Opensky：Skydive 的开源替代，8 天 7000 星

> 原文：[saadkamal/opensky](https://github.com/saadkamal/opensky)（MIT，0.9.9 发布于 2026-12-21）。一手核对 [项目主页](https://saadkamal.github.io/opensky/) 和 [README](https://github.com/saadkamal/opensky/blob/main/README.md)。

**Opensky** 是 OpenAI **Skydive** 的开源替代（MIT）：用语音或文字控制你的桌面——打开应用、指按钮、点击、滚动、跨窗口打字。macOS、Windows、Linux 三平台都有。2026-12-14 建仓，**8 天 7099 星、1024 forks**。

## 它对着谁

OpenAI 的 **Skydive** 是 2026 年 12 月推出的 ChatGPT 桌面 agent：

| | Opensky | OpenAI Skydive |
|---|---|---|
| 平台 | macOS / Windows / Linux | macOS 26+ 的 ChatGPT 桌面 App |
| 获取方式 | MIT，免费 | ChatGPT Pro 计划 / Business Premium 席位 |
| 模型 | ChatGPT、Gemini、OpenAI Realtime、OpenRouter、本地模型、任意兼容 API | ChatGPT 里的 OpenAI 模型 |
| 语音与屏幕 | 本地语音识别 + 按需截图，或 Gemini/OpenAI 实时对话 | 语音模式下实时屏幕视频 + 麦克风音频 |

Skydive 的可用性还分地区。所以 Opensky 的卖点很直白：**三平台、免费、模型随便选、可以全本地**。

## 四种接 AI 的方式

安装时的 setup 让你四选一：

| 选择 | 含义 |
|---|---|
| **Use ChatGPT** | 用你的 ChatGPT 账号登录，请求走你的计划额度 |
| **Keep it on this Mac / PC** | 本地跑 Qwen3-VL 2B + 语音识别，**1.9GB 一次下载，之后离线可用** |
| **Use an API key** | 贴 OpenAI / Google / OpenRouter / Vercel / DeepSeek / TrustedRouter 的 key，Opensky 自动认是哪家的 |
| **Connect your own server** | 填 Ollama、MonstarX Studio、LM Studio、vLLM、Azure OpenAI 或任何 OpenAI 兼容 API 的地址 |

**本地模式是这项目最有意思的部分**：1.9GB 下载完之后断网也能用——让它滚动、找按钮、解释屏幕上是什么。

## 本地命令：不调模型的那条路

很多操作根本不需要 AI。Opensky 有一批**本地命令**，输入就执行：

| 输入 | 效果 |
|---|---|
| `open calculator` / `open files` / `open browser` | 打开应用 |
| `scroll down` / `scroll up 400` | 在指针位置滚动 |
| `click` | 在指针位置点击 |
| `type Hello` | 往当前应用打字 |
| `press primary+a` | Mac 上 Cmd+A，Win/Linux 上 Ctrl+A |
| `label Look here` | 在屏幕上显示临时标签 |
| `screenshot` | 截屏到剪贴板 |
| `record 3` | 录 3 秒无声 WebM（1–15 秒） |

这些命令**零截图、零模型调用、不需要 API key**。实测「scroll down」中位 **266ms**（M3 Max + 本地 Whisper + ChatGPT 订阅），20 次全部方向正确，区间 262–271ms。

`label` 命令 20 次中位 **7.7ms**，95 分位 10.1ms。

## 延迟实测（带原始数据）

作者把测试方法和原始数据都放出来了，这在这个品类里不常见：

| 场景 | 中位耗时 |
|---|---|
| 「scroll down」（本地 Whisper，零模型调用） | **266 ms** |
| Gemini 4 Live · 语音结束到首个动作请求 | **1.31 s** |
| Gemini 3.8 Live · OpenRouter | 1.16 s |
| 本地 Qwen3-VL 2B 指控件 | **1.14 s**（7/7 命中） |
| 本地 Gemma 3 4B 指控件 | 1.58 s（1/7 命中） |
| 本地 Qwen3-VL 8B 指控件 | 4.94 s（7/7 命中） |

有个细节很实在：**语音转文字的优化**——Whisper 在等你停顿的时候就开始转写，如果你继续说就把早先的转写丢掉；如果停下来且命令匹配，立刻滚动。这是把「说完再算」变成「边听边算」的做法。

还有「说话时屏幕变了怎么办」的测试：让 Gemini Live 在模拟桌面上标注背景颜色，说到一半把蓝屏切红屏，**8 次运行全部返回红色**。

## 安全设计：什么时候会先问你

这是桌面 agent 最关键的问题——它能替你点任何东西。

**会先问的操作：** 发送、购买、删除、移动、录制之前，Opensky 会**显示它即将做什么**，你按 Allow 或说 Allow。

**更严格的：** 付费和删除**必须点击或按键**（不能只用语音确认）。

**可选模式：** 设置里可以选「只在重要时问」/「每次点击和按键都问」/「从不问」。

**Stop：** 按 Stop 结束当前动作；有全局快捷键的地方按 Esc 停，1 秒内再按一次隐藏 bar。

**另一个设计：** 「Point to the mute button」——让它**指**给你看而不是直接点。本地先检查活动窗口，找到匹配的控件就能直接指，**不用再发一张截图给模型**。

**还有 `show numbers` / `click 2`：** 给活动窗口的控件标号，你说「点 2」再确认预览。这个设计对「不想让它乱点」的人很友好。

## 作者自己写出来的限制

README 里有一段特别诚实的警告：

> 实时对话会在监听期间把你的麦克风和选中的屏幕共享给你的 AI 提供商，**即使你沉默时也是**。

还有 `Settings → Voice` 页面会明确显示「谁在听你说话」，分四种情况：

- **你的电脑**：Mac/Windows 默认，也是自有服务器、DeepSeek、Vercel、TrustedRouter 的唯一方式
- **实时对话**：你的声音会传给那家 AI
- **ChatGPT**：如果「在本机转文字」关了，ChatGPT 收到的是语音片段
- **Linux 上的 OpenRouter**：模型支持语音的话，OpenRouter 和模型提供商会收到语音片段

还有一条：**本机语音识别失败时，语音就停了，Opensky 绝不会把声音偷偷发到别处。**

## 平台差异（Linux 用户注意）

Linux 的支持明显比 Mac/Windows 薄，README 自己列清楚了：

- **Linux 默认没有语音识别**，要自己装 Whisper，或者用实时对话
- **Hyprland / Omarchy**：有专门指南，浮动 bar + 快捷键（`Super + Alt + O`）
- **GNOME on Wayland**：要配 desktop portal，会弹权限对话框
- **niri / Sway**：实验模式，只支持 `scroll` / `screenshot` / `open` / `label`，**键盘命令、语音、模型请求都被禁用**
- **X11**：用 `xdotool`
- Hyprland 上建议只用一块活动显示器

## 其他

- **74 种语言的 README**（包括简体中文），应用界面有英语、韩语、简繁中文
- **自动更新**：每天从 GitHub 检查，130–190MB，退出时装，**绝不自己重启**
- **保存工作流**：把一串本地命令存下来重复执行
- **独立浏览器窗口**：`open browser https://example.org/`，每次点击/替换都要你批
- **技术栈**：Node.js 24 + npm，Electron；语言构成里有 C++、CMake、Lua、PowerShell、Python、Swift（跨平台原生层）
- **构建**：`npm ci --ignore-scripts && npm start`

## 评价

**为什么 8 天 7000 星：** OpenAI 的 Skydive 是 macOS 26 + Pro 订阅独占，而 Opensky 是三平台 + MIT + 模型随便选 + 能全本地。**「免费 + 不被绑死」在这个品类里就是最大的卖点。**

**做得好的：**
1. **本地命令和模型调用分离**——滚动、点击、打字这些基础操作根本不走模型，延迟 266ms，还能离线。
2. **实测数据公开**——延迟、命中率、原始数据、测试方法全放出来，包括自己承认「我的测试和 OpenAI 的测试不是同一个任务，没法比较谁更快」。
3. **安全默认值**——发送/购买/删除前先确认，付费和删除必须按键；「指给我看」而不是直接点；`show numbers` / `click 2`。
4. **诚实的语音隐私说明**——实时对话「即使沉默也在共享麦克风和屏幕」这句话写得很直白，而且 `Settings → Voice` 会告诉你是谁在听。
5. **74 种语言的 README**，中文版有。

**要注意的：**
1. **0.9.9，还是早期**。8 天 7000 星说明热度，也说明**代码还没来得及被大量审视**。
2. **Linux 支持是半成品**——没有内置语音识别，niri/Sway 只能做 4 个操作。
3. **Electron**——内存占用和打包体积（130–190MB 更新）不轻。
4. **桌面 agent 的固有风险**——它能看到你的屏幕、能点击、能打字。安全确认机制做得不错，但**它自己承认实时对话模式下麦克风和屏幕是持续共享的**。
5. **自动更新每天检查**，虽然「绝不自己重启」，但对一个能操作你桌面的软件来说，自动更新通道是个供应链面。

**一句话：** Opensky 把 Skydive 这个「只有 macOS 26 + Pro 订阅才能用」的能力，做成了三平台、MIT、可离线的东西。**它的真正价值不是功能更多，而是「你可以不用 OpenAI 的那套」**——这在这个品类里足够值 7000 星。

## 参考

- [saadkamal/opensky](https://github.com/saadkamal/opensky)（MIT，0.9.9）
- [项目主页](https://saadkamal.github.io/opensky/)
- [OpenAI Skydive 公告](https://openai.com/index/meet-skydive/)
- [OpenAI Skydive 使用指南](https://learn.chatgpt.com/docs/features/skydive)
- [Opensky 安全与隐私文档](https://github.com/saadkamal/opensky/blob/main/SECURITY.md)
- [Opensky 延迟测试方法](https://github.com/saadkamal/opensky/blob/main/docs/latency.md)
