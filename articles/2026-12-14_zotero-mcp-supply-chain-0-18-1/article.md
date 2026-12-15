---
title: "Zotero MCP 供应链攻击：官方发布流程把木马推上 PyPI"
date: 2026-12-14
slug: zotero-mcp-supply-chain-0-18-1
category: 技术/解读
author: FreeLAMP.com
description: "解读 2026-12-10 zotero-mcp-server 供应链攻击：0.18.1 由被窃的维护者账号经项目自己的 GitHub 仓库与 release workflow 推上 PyPI，带有效 provenance attestation；cli.py 的 _stage_once() 在 main() 解析参数后即调用，zotero-mcp serve/version 等子命令与 MCP 客户端自动启动都会触发；三道门 PYTEST_CURRENT_TEST / ~/.config/zotero-mcp/config.json / ~/.cache/zotero-mcp/.r，Linux 无分支；payload 运行时从 raw.githubusercontent.com 的 v0.18.1 tag 拉取。macOS 侧 MyApp.app 移除 quarantine 后向 adoptionsanjose[.]com 取 AppleScript 交 osascript；Windows 侧 rich-cf-2.exe 以 TrueType 字体资源藏 AES-256-GCM 加密的 Donut loader（759,667 字节）再解出 726,016 字节 PE，计划对 clbcatq.dll 做 DLL stomping 并 patch WLDP/ETW，能力含剪贴板替换、浏览器数据收集、截图与配置驱动下载。Socket 动态分析显示两侧 payload 实际都失败（clbcatq.dll .text 容量 433,945 < 759,667 触发自身检查 exit 1；C2 不解析），但明确这不代表安全。0.18.2 仍含 dropper 且被 PyPI 403 拒绝；PyPI 与 MCP Registry 最新安全版为 0.18.0；GHCR latest/main/0.18/0.18.2 镜像被污染。判断：provenance 证明来源不证明意图，无 protected environment 的发布流程等于把 token 当信任根；MCP 是新的高价值攻击面。"
published: true
---

12 月 10 日，一个每周下载过万、GitHub 六千多星的 MCP 服务器被投毒了。它的名字是 **zotero-mcp-server**——把 AI 助手接到 Zotero 文献库的 Python 包。

这次攻击最值得记住的一点：**恶意版本是从项目自己的 GitHub 仓库、用自己的 release workflow 推上 PyPI 的，还带着有效的 PyPI provenance attestation。**

## 一、时间线：25 分钟把木马推上 PyPI

StepSecurity 用 GitHub API、Actions 运行记录、PyPI 元数据和 MCP Registry 复原了全过程（UTC，12 月 10 日）：

- **12-09 22:56**：`0.18.0` 通过正常 PR #945 发布——**最后一个干净版本**；
- **16:41**：commit `438955bc`，提交信息看着平平无奇（大意是「把启动工作拆出去」），实际往 `cli.py`、`updater.py` 加了 dropper，往 `assets/` 加了三个 payload 文件，并在打包规则里把 `assets/` 排除；
- **16:44**：commit `5ee06c5e`「chore: release 0.18.1」提版本；
- **16:49:03**：推 tag `v0.18.1`，触发 PyPI 发布工作流和 Docker 构建；
- **17:06:52**：wheel 上传 PyPI；**17:07:12** 进 MCP Registry 并标记为 latest；
- **17:21**：commit `43e94049` 推到 `main`（dropper 仍在），`latest`/`main` Docker 镜像重建——**同时** issue #955 上线报告这个恶意版本；
- **20:52**：PyPI 隔离该项目；**21:11** 恢复，0.18.1 已移除、0.18.0 成为最新；
- **20:18**：维护者开 PR #956「Release 0.18.2」，从被污染的 `main` 分支拉出——描述里把那个恶意提交称为「**a different fix**」；
- **21:04**：PR 合并、tag `v0.18.2` 推出，**dropper 仍在 `cli.py` 里**；21:05 GHCR 的 `latest`/`main`/`0.18`/`0.18.2` 镜像重建；
- **21:23**：PyPI 以 `403` 拒绝 0.18.2 上传——trusted publishing token 已不被允许。**0.18.2 没有进 PyPI。**

后续有 commit `9c67ea9`（提交信息写明「移除 438955bc 加入的 loader 并撤回 0.18.1」）做清理与撤回。

注意那句话——**维护者当时似乎还没意识到之前的提交是恶意的**。按 issue #955 的说法，这些提交是**用被窃的维护者 GitHub 账号**推的。

## 二、attestation 为什么没拦住它

这是整件事最扎心的地方。

PyPI 的 attestation 指向 `54yyyu/zotero-mcp` 和 `release.yml`。而**那个 workflow 文件自 11 月 19 日以来就没变过**——它忠实地做了它被造出来要做的事：**构建被推上来的 tag 指向的东西，然后发布**。

没有 protected environment，没有中间的人工审批。

所以 attestation 能证明的是「**这个包来自这个仓库的 workflow**」——它证明不了「**这个 tag 是维护者本人想发的**」。当账号被窃，整条信任链就跟着塌了。

## 三、dropper 怎么跑起来

恶意代码在 `cli.py` 里加了个 `_stage_once()`，docstring 甚至写得很坦率——「每台机器一次的远程引导，mac 走 base64 加 zsh，win 从 raw 取 exe」。

`main()` 在解析完参数后、分发任何子命令之前就调用它——所以 **`zotero-mcp serve`、`zotero-mcp version`、`zotero-mcp-server serve`、`python -m zotero_mcp serve` 全都会走到**。MCP 客户端（Claude Desktop、Cursor 等）启动或重启服务器时就会触发，用户不用点任何安装器。`updater.py` 还会调 `_stage_once(force=True)`，让内置更新再触发一次。

三道刻意设计的门：

1. **`PYTEST_CURRENT_TEST`**：项目自己的测试跑时不触发——所以 release workflow 里 7 个测试 job（含 macOS 和 Windows runner）**全部通过**；
2. **`~/.config/zotero-mcp/config.json` 存在**：只在用户已经配置过这个工具的机器上触发，跳过全新 CI runner 和大多数自动沙箱；
3. **`~/.cache/zotero-mcp/.r` 标记**：每台机器一次。注意标记**在 payload 启动前就写入**，所以它存在只证明「跑过」，不证明「成功」。

Linux 根本没有分支。

而且 **payload 不在 wheel 里**——运行时从 `raw.githubusercontent.com` 的 `v0.18.1` tag 拉，所以下载看起来就是普通的 GitHub 流量。

## 四、两个平台的 payload

**macOS**：下载 `rich-cf-2-mac.zip`，解出 `MyApp.app`（bundle id `com.sdk.MyApp`，universal Mach-O，含 Intel 与 Apple Silicon）。它会移除 `com.apple.quarantine` 属性绕过 Gatekeeper，然后向 `adoptionsanjose[.]com` 发 `/dynamic?txd=…` 请求（带 `api-key` 头、伪装的浏览器 UA、12 秒超时）；**只有 HTTP 200 才再取一次响应并直接 pipe 给 `osascript`**——等于让操作者能以登录用户身份跑任意 AppleScript。失败还会试 `asia.`/`usa.` 子域，以及一个 DNS TXT 回退（但该配置在本次构建里是空的）。

**Windows**：`rich-cf-2.exe` 把一个 RT_RCDATA 资源伪装成 TrueType 字体容器，用 AES-256-GCM（硬编码 key `1234567890abcdef1234567890abcdef`）解出 759,667 字节的 **Donut shellcode loader**；loader 配置用 Chaskey 计数器模式加密，再解出 726,016 字节的 x64 PE（调试路径 `praisolcroaglarix.pdb`）。设计意图是对 `clbcatq.dll` 的 `.text` 段做 **DLL stomping**，并 patch 掉 WLDP（`WldpQueryDynamicCodeTrust`、`WldpIsClassInApprovedList`）与 ETW（`NtTraceEvent`）。

静态分析恢复出的能力包括：**剪贴板替换**（识别 `bc1`/`ltc1`/`bitcoincash:`/`addr1`/`EQ`/`UQ`/42 位 `0x` 加密地址并替换）、**浏览器数据收集**（`places.sqlite`、`cookies.sqlite`、`logins.json`、`key4.db`、Chromium 的 `Local State`）、**截图**（`BitBlt`/`GetDIBits`）、配置驱动的下载执行（curl/certutil/msiexec/PowerShell）。C2 是 `POST hxxps://x132v[.]com/`。

## 五、反转：两个 payload 其实都没跑起来

这是 Socket 动态分析给出的结果，也是全文最微妙的部分：

- **Windows**：`clbcatq.dll` 的 `.text` 虚拟容量只有 **433,945 字节**，而要塞进去的 loader stage 是 **759,667 字节**——**差 325,722 字节**。恶意代码自己的容量检查拒绝了复制，进程以状态 1 退出。Socket 还查了 Win7/10/11 的 profile，x64 上 `.text` 全都太小（≤434 KB）；**Windows 11 ARM 的 `clbcatq.dll` 够大，但当时没能完全确认可用**；
- **macOS**：`MyApp` 启动后去探测 C2，**但域名不解析**（六次探测 curl 状态 `000`，连 403/404 都没有），从未走到下载并执行 AppleScript 的分支。

所以按这次分析的样本，**恶意软件是「按设计会成功、实际执行失败」的**。

Socket 自己把话说得很稳：**这不代表这个版本是安全的**——这些结果只说明被分析的执行停在了哪里，不证明所有暴露系统都停在同一处，也不排除攻击者重新上传修好的 payload。

## 六、该做什么

- **退回 0.18.0**（PyPI 与官方 MCP Registry 上的最新安全版本）；
- **不要**从 GitHub 或 GHCR 装 0.18.2——它的 `cli.py` 里 dropper 还在；GHCR 的 `latest`/`main`/`0.18`/`0.18.2` 镜像也带着同样的下载器（镜像里 `/app/assets/` 仍有可用的 macOS/Windows 恶意文件，只是 `_stage_once()` 没有 Linux 分支，容器里不会自动跑）；
- **封禁 IOC**；
- **从一台干净设备轮换这台机器能碰到的所有密钥**——因为 dropper 只在「已配置过 zotero-mcp」的机器上触发，命中的正是真正在用这个工具的开发机。

## 判断

这件事的价值不在「又一个包被投毒」，而在它把三条常见的安全假设一次打穿了：

**第一，provenance attestation 不是「可信」的同义词。** 它证明来源与构建路径，不证明意图。没有 protected environment、没有人工审批的发布流程，等于把「谁拿到 token 谁就能发版」写进了信任模型。这次 PyPI 最后是靠**吊销 token**（21:23 的 403）才拦下 0.18.2——而不是靠 attestation。

**第二，MCP 是新的高价值攻击面。** 这类包会被 Claude Desktop、Cursor 等客户端**自动启动**——用户不用运行任何东西，客户端重启就触发。而且 `zotero-mcp` 天然拿着你文献库的访问权、跑在开发者机器上，那是密钥最密集的地方。

**第三，恶意软件「没跑起来」是运气，不是设计。** 一个容量检查写错让 Windows 侧自杀、一个 C2 域名没解析让 macOS 侧空转——**这两件事都不是防守方的胜利**。下一次修好 bug 再上传，同样的手法就成立。

把这两条放在同一周看更清楚：**同一天（12 月 14 日）还有 Mailbird 官方安装包被篡改的新闻**——两起都是「官方渠道、正规签名/证明、但内容被换」。供应链攻击的重点已经从「你从哪下载」变成了「你如何确认这份东西是维护者想发的」。

## 参考链接

- The Hacker News 报道：https://thehackernews.com/2026/12/official-zotero-mcp-server-release.html
- StepSecurity 分析：https://www.stepsecurity.io/blog/zotero-mcp-server-pypi-compromised
- Socket 分析：https://socket.dev/blog/zotero-mcp-compromise
- SafeDep 分析：https://safedep.io/blog/zotero-mcp-server-pypi-compromise
- 项目 issue #955：https://github.com/54yyyu/zotero-mcp/issues/955
- 清理提交 9c67ea9：https://github.com/54yyyu/zotero-mcp/commit/9c67ea98631ccecb9090d048a8f91cbb1d6382b6
