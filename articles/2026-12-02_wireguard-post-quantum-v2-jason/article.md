---
title: "WireGuard 作者谈后量子：先用 256 位预共享密钥，v2 已在路上"
date: 2026-12-02
slug: wireguard-post-quantum-v2-jason-donenfeld
category: 技术/解读
author: FreeLAMP.com
original_source: "WireGuard 邮件列表 Jason A. Donenfeld 原帖《Post Quantum WireGuard, WireGuard v2, ongoing AI discoveries, and so forth》（2026-12-02）＋ Hacker News 讨论（item 50736464）与其引用的 NSA 后量子过渡公告一手核对。"
description: "解读 WireGuard 作者 Jason Donenfeld 12-02 的邮件：回应近期 AI 带来的密码分析进展传闻，给出当下就能用的方案——WireGuard 自带 256 位预共享密钥（PSK）选项，若能离线安全预共享，安全性归结为攻破 256 位 ChaCha20 而非任何非对称原语；不能预共享则可在已建立的隧道里跑多种 PQ 密钥交换再放进 PSK 槽（已有 VPN 厂商在做）。未来已在研究 WireGuard v2：利用 versioned crypto 设计在需要时升版本、换原语；坦言用现有 PQ 原语很难保持 WireGuard 的优雅，ECC 曾处人机工程甜点但必须离开。附 HN 讨论精华：PSK 让开放端口几乎不可探测、SSH 缺 PSK 混合、凭公开密钥哈希可做零管理成本的对称混合等。背景 NSA 敦促立即过渡 PQC。"
published: true
---

12 月 2 日，WireGuard 作者 **Jason A. Donenfeld** 在 WireGuard 邮件列表发了一封简短但信息量很大的邮件，标题是《Post Quantum WireGuard, WireGuard v2, ongoing AI discoveries, and so forth》。它很快上了 Hacker News（237 分、38 条评论）。

背景是最近关于"AI 带来的数学进展可能影响密码安全"的连续传闻——本号前面写过 Anthropic/CIRG 的格密码评估、Google/Anthropic 发现的 18 年 UEFI 漏洞、以及 NSA 敦促立即过渡后量子密码的公告（Jason 在邮件里引用了它）。

## 一、现在就能做的：用 256 位预共享密钥

Jason 开门见山提醒了一个很多人忽略的功能：**WireGuard 有 256 位预共享密钥（PSK）选项**。

- 如果你**能通过安全的离线方式预共享密钥**（比如面对面、带外），那么 WireGuard 的安全性就**归结为攻破 256 位的 ChaCha20 密钥**——"这不会发生"——而**不再依赖任何非对称原语**；
- 如果不能离线预共享，也可以**在一条已经建立的 WireGuard 隧道里**，跑一种或多种 PQ 密钥交换，把结果**塞进 PSK 槽**。Jason 说"我相信已有一些 VPN 厂商在这么做了"。

他把这两条称为"目前形势下的好方案"。

（HN 上有用户问"PSK 和 peer key 是一回事吗"——不是，PSK 是**额外的一层**对称密钥，叠加在 WireGuard 原有的非对称密钥交换之上。有人吐槽"管理 PSK 是 WireGuard 客户端管理的噩梦"，OPNsense 的 WireGuard 插件为了让这事不那么痛做了不少工作。）

## 二、WireGuard v2 已在研究中

Jason 明确说：**他已经着手研究更新协议、做 WireGuard v2**。但他特意强调——这不是邀请大家在邮件列表里集体设计（"not an invitation to 'let's all design it in a mailing list thread'"），只是告知"事情在推进中"。

他的设计思路延续 WireGuard 一贯的 **versioned crypto（版本化密码）**：

> 当东西被攻破时（希望是在被攻破之前），我们就发布新软件，就像处理其他软件问题一样——需要时递增版本号、换上新原语和新想法。

但他也很坦率：

> 用目前这批 PQ 密码原语，想做出一个保留我们所熟知和喜爱的 WireGuard 全部特性的、真正优雅的方案，是有挑战的（但希望不是不可能）。**ECC 曾处在一个人体工学上的甜蜜点，我们将不得不离开它。**

一句话：**密码分析的进步在向前，WireGuard 也会。**

## 三、HN 讨论的几个亮点

这条帖子在 Hacker News 上引出了很有质量的讨论：

- **开放端口的差别**：有人说自己一直在 WireGuard 服务器上用 PSK，"这是让我相信暴露在公网的 WireGuard 端口仍然安全的原因"。另一位补充：**没有正确密钥时 WireGuard 端口不产生任何响应，几乎无法被扫描探测**；SSH 则很容易被扫。当然有人反驳这是"security through obscurity"，随之引发了一场关于"所有安全本质上都是某种程度的隐蔽性、安全是成本问题而非二元问题"的哲学辩论；
- **与 SSH 的对比**：有人指出 regreSSHion（CVE-2024-6387，OpenSSH 服务器未认证 RCE）说明"任何远程攻击者在认证前都能触发大量代码"的固有风险，而 WireGuard 用 PSK 时攻击者几乎碰不到代码；也有人说 WireGuard 的代码跑在 ring 0（内核态），"这也可以描述为固有风险更大"——两边各有道理；
- **nullc 的深度建议**：他指出 SSH 缺少 PSK 混合密码系统很遗憾——"要求攻击者同时偷到 PSK 并完成新的非对称攻击，是强大的组合"；他还提出把用于认证的公钥哈希当作零额外管理成本的预共享组件，以及"链式对称秘密"方案来对抗"先存后解"攻击；
- 也有人提到 OpenSSH 未来的 RFC 10042（mlkem1024nistp384-sha384），以及 "tailscale 也得跟上"。

一条很能代表社区情绪的评论：**"非常冷静克制的声明，让我觉得 WireGuard 继续在可靠的人手里。"**

## 四、怎么定性

这封邮件最好的地方是它的**克制和务实**：

- 没有制造恐慌（"AI 破解了一切"），也没有轻描淡写（"与我们无关"）；
- 给了**今天就能用的缓解**（PSK，以及隧道内 PQ 交换注入 PSK）；
- 对长期方案给出方向（v2、versioned crypto），同时坦率承认 PQ 原语不如 ECC 优雅；
- 明确划边界——不在邮件列表里众包设计协议。

这就是成熟密码工程的样子：**在转型期给用户可操作的行动，同时为协议演进留出制度化通道**。对照本号前面写的 CIRG 那份评估——建议也是同一套逻辑：继续迁移、选最高安全级别、混合方案、保持密码敏捷性。

如果你在用 WireGuard：**检查一下你的配置里有没有 `PresharedKey`**——如果两端都能安全地离线交换一把，这可能是当前 AI 焦虑下最划算的一步加固。

## 参考资料

- Jason Donenfeld 原帖：https://lists.zx2c4.com/pipermail/wireguard/2026-December/009817.html
- Hacker News 讨论：https://news.ycombinator.com/item?id=50736464
- NSA 后量子过渡公告（原帖引用）：https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/
