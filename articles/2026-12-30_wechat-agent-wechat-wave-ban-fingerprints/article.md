---
title: "agent-wechat 被微信同步拉网：5 处硬编码指纹，项目已暂停"
date: 2026-12-30
slug: wechat-agent-wechat-wave-ban-fingerprints
category: 安全/平台治理
author: FreeLAMP.com
original_source: "一手核对：GitHub 仓库 [thisnick/agent-wechat](https://github.com/thisnick/agent-wechat)（MIT，2026-02-01 创建，现仅存单 commit「Pause Agent WeChat」）；issue [#1610 严重风控警告](https://github.com/thisnick/agent-wechat/issues/1610)（Elliotwu-7，2026-12-27，含 5 处源码指认与建议）、#1606（两个账号同分钟受限，其一仅登录一次零消息）、#1604、#1602、#1615（RayDutchman：Windows Native 与「从未用 Native 的官方 Linux 微信 + UI 自动化」同分钟受限，两者登录机器名都是 agent-wechat）、#1645（维护者暂停公告，2026-12-30）；微信安全中心 2026-12-03 公告《针对在微信使用「外挂」行为的打击公告》（明确禁止「私自构造通信协议的外挂程序」）；源码逐条核对取自 fork（如 muzi-xiaoren/agent-wechat）。"
published: true
description: "2026-12-27 19:34–19:38（UTC+8），微信服务端对 agent-wechat 做了一次跨版本、跨操作系统的同步拉网：v4.7.2 到 v4.18.0、Windows/macOS/Linux ARM64 Docker 全中，收到 push serviceCode -13 / renewal serviceCode -100 被踢下线，并被限制「扫码登录其他设备」72 小时。多个对照样本排除了「行为频率」解释：#1606 账号 B 只登录过一次、零消息、事发时在线的是官方 Mac 微信；#1610 有 read+media 只读 token 23 小时零发送零写入的样本；#1615 更有一台跑官方 Linux 微信 4.1.13.23 + UI 自动化、从未用过 Native 的账号也同分钟中招——两者共同点是登录机器名 agent-wechat。issue #1610 指认 5 处指纹：DEFAULT_COMPUTER_NAME 明文 agent-wechat、全平台硬编码 device_type=UnifiedPCLinux x86_64 与 client_version=-227271398（validate 拒绝其它值）、device_id 恒为 l+15 位 hex、manual_auth/auto_auth 的校验字段传空、sysmsg ClientCheckGetExtInfo 被归为 ClientCheckWithoutHandler 直接忽略。微信安全中心 2026-12-03 公告已明确把「私自构造通信协议的外挂程序」列为禁止项。维护者 2026-12-30 以单个 commit 暂停项目、删除全部 release 与源码历史，issues 暂停。"
---

# agent-wechat 被微信同步拉网：5 处硬编码指纹，项目已暂停

> 一手核对：[thisnick/agent-wechat](https://github.com/thisnick/agent-wechat)、[issue #1610「严重风控警告」](https://github.com/thisnick/agent-wechat/issues/1610)（2026-12-27）、#1606 / #1615 / #1645、[微信安全中心 2026-12-03 公告](https://news.bjd.com.cn/2026/12/03/12053472.shtml)。源码逐条核对取自 fork（上游已删库）。

**先看事实：2026 年 12 月 27 日 19:34–19:38（UTC+8），微信服务端做了一次跨版本、跨操作系统的同步清理。**

| 版本 | 平台 | 结果 |
|---|---|---|
| **v4.7.2** | Windows | 19:38:04 收到 `account.connection` `source: "push", serviceCode: -13`，续期 `serviceCode: -100`，强制登出 + **72 小时扫码登录限制** |
| **v4.15.0** | macOS | 19:37:57 被踢（**只登录过一次**） |
| **v4.16.0** | Linux ARM64 Docker | 19:37 被限制 |
| **v4.18.0** | Windows / macOS | 19:37:46–19:38:17 同步收到通知 |

**手机端收到的安全提醒原文（#1606）：**

> 「该微信号因存在异常的使用行为（如使用外挂、模拟器等非官方客户端程序或其他违规技术），为保护账号安全，需完成安全验证后可以使用扫码登录其他设备。2026-12-30 19:37 后可申请解除保护。若你已开通微信支付，该保护措施不会影响你使用支付相关功能。」

**注意通知里的措辞：「如……或其他违规技术」。它只是举例，没有指名是哪个软件。**

## 一、三组对照实验：不是「你发太多消息」

**这次最要命的一点，是它推翻了所有人的第一反应「小心点用、低频只读总没事」：**

| 样本 | 使用强度 | 结果 |
|---|---|---|
| **#1606 账号 B** | 12-25 20:59 用 v4.15.0 登录**一次**，**从未发过消息**；12-27 19:37 当时在线的是**官方 Mac 微信** | 19:37:57 被踢 + 72 小时限制 |
| **#1610 / AriYin-CJ** | macOS ARM64 v4.16.0，**只带 `read` + `media` 作用域的 token**，每 15 分钟轮询两个群，**23 小时里零发送、零写入、零通话** | 19:37:54 收到 `scene_type=8` 提醒，**99.55 秒后**被踢 |
| **#1615 / RayDutchman 的同事** | **完全没用过 Native** ——用的是**官方 Linux 微信 4.1.13.23 + UI 自动化** | 同样在约 19:37 被限制 |

**最后一组是决定性的：** 它把「命中 `agent-wechat` 某个版本独有的代码路径」这个解释也打掉了——**因为那台机器上根本没有那段代码。**

**#1615 的作者顺手找到了共同点：**

> 补充确认：两个受限账号的**登录机器名都是 `agent-wechat`**。…两台机器、两个账号**至少从 2026 年 11 月 6 日起就长期使用**。…我们目前判断**大概率与统一使用 `agent-wechat` 这个名称有关**。

**换句话说：一颗在服务端特征库里的字符串，足以把一个「用官方客户端 + UI 自动化」的老方案一起带走。**

## 二、源码核查：5 处硬编码指纹（我在 fork 里逐条验证过）

**上游仓库已经被删到只剩一个 README，所以这些是我从 fork（如 `muzi-xiaoren/agent-wechat`）里对出来的。** 5 处指认全部属实：

| # | 位置 | 代码 | 含义 |
|---|---|---|---|
| 1 | `wechat-core/src/computer_name.rs:9` | `pub const DEFAULT_COMPUTER_NAME: &str = "agent-wechat";` | **默认设备名直接明文自报**；在 `qr_request` / `manual_auth` / `auto_auth` 三个认证包里都上报（`wire.rs:47 / 220 / 249`） |
| 2 | `wechat-core/src/runtime.rs:1222, 1263, 3026` + `wechat-protocol/src/client.rs:76, 90` | `DeviceProfile::generate("UnifiedPCLinux x86_64".into())`；`client_version: -227271398`（`0xF274111A`），`validate()` 里 `ensure!(self.client_version == -227271398)` | **全平台硬编码同一个 `UnifiedPCLinux x86_64`**，且版本号锁死、**换别的值直接报错** |
| 3 | `wechat-protocol/src/client.rs:72` | `format!("l{}", hex::encode(bytes))` 截断到 16 字节 | **`device_id` 恒为 `l` + 15 位小写十六进制**（`^l[0-9a-f]{15}$`） |
| 4 | `wechat-protocol/src/wire.rs:222` 与 `:251-252` | `manual_auth` field 11 传 `&[]`；`auto_auth` field 11 传 `b"en"`、field 12 传 `&[]` | **反作弊/环境校验载荷（`ClientCheckData` 一类）长期为空** |
| 5 | `wechat-core/src/system_control.rs:216-226` | 解析 `<sysmsg type="ClientCheckGetExtInfo">` → `NoLocalEffectSystem::ClientCheckWithoutHandler` | **服务端主动下发的风控探针，收到后直接丢掉，不回任何东西** |

**第 5 条最狠：服务端问「你是什么环境」，客户端装聋作哑。** 在一个主动做反作弊校验的体系里，**「下发探针却没有合法回包」几乎等同于自报「我是非官方客户端」。**

**而第 1 条解释了为什么「我只改设备名」也没用**：#1610 里有人用 `AGENT_WECHAT_COMPUTER_NAME` 把名字改成别的，照样在 19:39:19 中招——**因为剩下 2–5 条指纹还在。**

## 三、微信的规则不是今天才写的

**2026-12-03，微信安全中心发过公告，原文明确点了这件事：**

> 「根据《微信个人账号使用规范》，平台明确禁止使用各类外挂。禁止范围包括但不限于：**利用模拟按键、自动化脚本，或私自构造通信协议的外挂程序操控微信**，实现各类非正常自动化功能。典型情形包括账号多开、自动回复、批量管理聊天记录、批量添加好友、虚拟定位及自动发布朋友圈。…平台将**依托技术识别机制**，并结合用户举报，对相关账号及行为**持续开展专项清理**。」

**「私自构造通信协议的外挂程序」——agent-wechat 就是干这个的。**（它的 README 和仓库描述里写得很直白：纯 Rust 直连微信服务器，不带官方客户端。）

**所以这不是「灰区里赌运气」，而是「设计本身撞在一条明写的禁止项上」。**

## 四、项目结局：删库、删 release、暂停 issue

**2026-12-30 02:06（PST），维护者 Nick Yu 把仓库压成单个 commit `a85312d`「暂停 Agent WeChat」**：

- **源码全部删除**（现在仓库里只剩 `LICENSE`、`README.md`、`site/`）
- **release 全部删除**（API 查当前 release 数 = **0**）
- **issue 与 PR 全部暂停**
- 公告（#1645）只有一句话：

> 「我已暂停这个项目的开发，并移除了发布版下载。Issue 和 Pull Request 也暂停处理。目前没有更多可以分享的信息。**如果你还在使用已安装的版本，请谨慎：12 月 27 日有用户反馈账号受到限制。**」

**但代码没死。** 仓库被 fork 了 **2,383 次**（star **5,855**）——**我就是从这些 fork 里核对上面那 5 处源码的。** **删库是删不干净 Git 的：fork 就是副本。**

**规模不小**：2026-02-01 建仓；第一代是「Docker 里跑官方 Linux 微信 + Xvfb + AT-SPI + Frida 注入」的容器 RPA；2026 年 10 月作者用 AI/逆向工具、约 7 天 91 次提交重写成**纯 Rust 协议栈**（基于 Linux 4.1.13.26）；12-26 发 v4.18.0；曾上 **GitHub Trending 第 3**。

## 五、现在该怎么办（按 #1610 的建议）

**如果你还在跑它：**

1. **立刻停用**，删掉 `wx` / `agent-wechat` 进程、开机自启、Watchdog 守护；**别再自动重连、别反复扫码**；
2. **72 小时限制期内，绝对不要改用安卓模拟器登录那个微信号** —— **模拟器是最危险的设备指纹**，很可能把「限制扫码登录电脑」升级成「限制全部社交功能」甚至永久封号；
3. **只在原本登录过的实体真机上保持正常轻度使用**，等 72 小时保护期过去，或走微信安全中心实名申诉；
4. **停掉所有下游**：基于 `wechat-protocol` 的客户端和插件（`astrbot-plugin-wechat-native` 之类）同样是这个协议指纹。

**如果你打算继续研究：**

- **改设备名不够**（第 2–5 条指纹还在）；
- **只读、低频、不发消息也不够**（对照样本已证）；
- **换回官方客户端 + UI 自动化也不一定够**（#1615 的同事就是这么中招的）；
- **而且历史账号在服务端已有登录指纹记录**——升级版本、改配置都抹不掉已命中的标记。

## 六、我的判断

**这件事的三层，一层比一层难看：**

**1. 「只读就安全」是这次被证伪得最彻底的假设。** 三个独立对照样本——**只登录一次零消息、只有 read+media 权限 23 小时零写入、以及根本没用过 Native**——全部在同分钟被带走。**这说明判定依据不是行为，是「你是谁」。**

**2. 用 5 处硬编码指纹去赌一个主动做反作弊校验的平台的盲区，是注定输的。** device_type 全平台写死成 `UnifiedPCLinux x86_64`、版本号锁死到 `validate()` 拒绝其它值、`device_id` 恒定 `l` + 15 hex、校验字段传空、**探针来了直接丢**。**每一条单独看都能当「暂时够用」；合起来就是一个高置信度的特征画像。** 而且它是在**一个明文禁止「私自构造通信协议」的规则框架下**跑的——**技术上能跑 ≠ 平台允许你跑。**

**3. 最该记住的一句是「延时拉网」。** 这次不是「上线就查你」，而是**服务端攒了历史指纹，一次性结算**——**包括那些早就切回官方客户端的账号**。**这意味着一件事：今天没被封，不代表你的账号没被标记。** 这也是「换版本、改名字、少发消息」全都无效的原因。

**最后一句给还在 fork 里找出路的人：** 从 2,383 个 fork 里删掉项目很容易，**难的是删掉服务端已经记下的指纹**。**这类「逆向直连」的项目天生只有两堵墙——规则墙（写得明明白白）和对抗墙（黑盒、会演进）；没有「跑得稳」的可能，只有「没被结算到」的运气。**

## 参考

- [issue #1610：严重风控警告 / Critical Ban Risk——2026-12-27 19:34-19:38 大规模同步风控](https://github.com/thisnick/agent-wechat/issues/1610)（Elliotwu-7，2026-12-27，含 5 处源码指认、对照样本与处置建议）
- [#1606：两个账号同时被微信限制扫码登录电脑，其中一个只在 4.15.0 登录过一次、没发过消息](https://github.com/thisnick/agent-wechat/issues/1606)（zzojin，含安全提醒原文）
- [#1615：补充受限案例——Windows Native 长期使用账号与从未使用 Native 的官方 Linux 自动化账号同分钟受限](https://github.com/thisnick/agent-wechat/issues/1615)（RayDutchman，2026-12-28）
- [#1604 / #1602](https://github.com/thisnick/agent-wechat/issues/1604)：同期其他受限报告
- [issue #1645：Agent WeChat is paused / 已暂停](https://github.com/thisnick/agent-wechat/issues/1645)（维护者，2026-12-30）
- [微信安全中心 2026-12-03《针对在微信使用「外挂」行为的打击公告》](https://news.bjd.com.cn/2026/12/03/12053472.shtml)
- 仓库：`thisnick/agent-wechat`（MIT，2026-02-01 创建；现仅剩单 commit「暂停 Agent WeChat」，release 已清空，star 5,855 / fork 2,383）
