---
title: "QEMU 允许 AI 贡献：AI 不许写封面信，崩溃也不再自动算漏洞"
date: 2026-12-07
slug: qemu-ai-policy
category: 技术/解读
author: FreeLAMP.com
original_source: "一手核对：QEMU 官方 commit d16faf6《docs/devel: relax policy on AI-generated contributions》（Paolo Bonzini）与配套 AGENTS.md patch（PULL 2/3，2026-12-05）、QEMU 官方 Security Process 页面、qemu-devel 邮件列表（v5 补丁系列，2026-11-18；Daniel Berrangé 2026-12-04 回信）、Phoronix 报道（Michael Larabel，2026-12-07），并对照 Daniel Berrangé 在 Mastodon 对安全边界的说明（经 Phoronix 转述）。"
description: "解读 QEMU 2026-12 的两项政策调整。①放宽 AI 贡献：此前全面禁止含 AI 生成内容的贡献，新政策基于社区共识允许有限使用（比 GCC 宽）：背景用途（补全/审查）无需披露，小 bugfix（经验值 <10 行）需披露，大补丁中用 AI 写测试用例/样板代码一般允许、非平凡功能改动需披露；大部分或完全 AI 生成的大贡献此前暂不允许，v5 后改为需预先安排+高质量+充分测试；引入 AI-used-for: trailer（code/tests/docs）记录在 Signed-off-by 之前；禁止 AI 写封面信/commit message/回复审稿意见/issue 描述（自动化工具发现的缺陷可附原样输出但须人工创建）；LLM 只应用于『写得更好』而非『更快』；人类必须能理解并解释改动，否则视为行为准则违规。AGENTS.md 专门写给 agent，称人类遵守规则不可靠、agent 反而更靠谱，明确无自动发帖、缺陷检测 agent 绝非官方 agent。②收紧安全披露：只有能在虚拟化场景利用来打破隔离（guest-to-host / guest-to-guest）的才算漏洞，普通崩溃/断言失败/缓冲区越界不再一律当 CVE；TCG、MSHV 等加速器、全部 VirtIO GPU 代码（3D 支持太复杂难有信心）、非 XHCI USB 控制器排除在安全边界外；原因是 bug 报告激增、维护跟不上。"
published: true
---

12 月 7 日，Phoronix 报了一条对开源圈很有信号意义的消息：**QEMU 一边放宽了 AI 贡献政策，一边收紧了安全披露的范围。**

这两件事看似 unrelated，其实是同一个主题的两面——**当贡献和报告的洪水涌来，一个成熟开源项目该怎么保护它最稀缺的资源：维护者的注意力。**

## 一、从「全面禁止」到「有限使用」

QEMU 以前的代码来源政策很硬：**任何被认为包含或衍生自 AI 生成内容的贡献，一律拒收**。

官方 commit（`d16faf6`，Paolo Bonzini）给出的理由很实在：当 LLM 输出 rarely usable 时，一刀切禁令容易维护；但工具进步后，绝对禁止越来越难 justify、也难执行——**哪怕只是一个简单的代码审查任务，agent 也可能建议你改代码，或者产出一个有用的测试用例**。死板执行政策，反而让「明确允许」的用途也没法用。

新政策基于社区共识，允许**有限使用**——官方明确说比 GCC 允许的宽。分档如下：

- **背景用途**：问答、分析、提炼、检查、建议、审查——**无需披露**；
- **小型 AI 辅助 bugfix**（经验值 10 行以下）——**允许，需披露**；
- **大补丁里的局部使用**：测试用例、现有代码改写、新 API 样板代码、机械改动工具——一般允许；非平凡的功能代码改动要披露；
- **大部分或完全由 AI 写的大贡献**：shipping 的 v5 补丁里从「暂不允许」改为**需预先安排（pre-arranged）、高质量、充分测试**——预先安排指维护者事先在 IRC 或邮件列表表示愿意审，确保投入前有 review 带宽。

政策引入了一个新的 trailer：**`AI-used-for:`**（取值 `code` / `tests` / `docs`，可括号补充说明），写在 `Signed-off-by` 之前，用来标明 AI 用在补丁的哪些部分。它和常见的 `Assisted-by` 标准不同——目的是给审稿人更多信息，并划定 `Signed-off-by` 无法完全保证来源的部分。

有几条红线很清晰：

- **封面信、commit message、对审稿意见的回复、issue 描述/评论，必须由人写**。理由是这些「容易识别、浪费审稿人时间」，而且破坏代码评审所依赖的**人与人之间的互动**。轻度文字润色（比如帮非母语者）允许，但要小而精确。
- 例外：fuzzer 和 LLM 辅助缺陷检测等自动化工具发现的缺陷，issue 里**可以附上工具的逐字输出**，但必须由人审阅、由人创建、由人跟维护者沟通。
- **LLM 只该用来「写得更好」，不是「写得更快」**；无论哪种用法，人类贡献者都必须能**理解并解释改动、设计选择和理由**。
- 明确禁止用 LLM 对与 GPLv2+ 不兼容的代码做「净室重写」。
- 反复违规可按**行为准则违规**处理，甚至永久封禁。

一句话概括新政策的核心：**AI 可以帮你写，但不能替你负责。**

## 二、一份专门写给 agent 的 AGENTS.md

QEMU 还merge 了一份 `AGENTS.md`（PULL 2/3），直接写给 AI agent 看。Paolo Bonzini 在提交说明里那句话很有意思：

> 人类在遵守规则上极其不可靠，即便直接反复告知也是如此；告诉 agent 该做什么，效果似乎更好。

这份文件把规矩直接讲给 agent：

- **不得有任何 AI 写的内容到达维护者**——封面信、commit message、审稿回复、issue 描述都禁止；
- **禁止自动发帖**：不要用任何 API、CLI、Web UI 去操作 QEMU 邮件列表、创建/编辑/关闭 issue、在 MR/issue/commit 上发评论、开 MR（QEMU 也不用 MR）；
- **缺陷检测 agent 永远不是「官方项目 agent」**——可以在 issue 里附原样工具输出，但无权创建 issue；
- 人类工作流可能要求你 commit 或产出私下的 maintainer-facing 文本草稿——允许，但必须标注「发布前需人工重写」；
- agent 要**帮人类遵守政策**：提供替代方案而非硬塞答案、在交接时提醒人类哪些部分还没检查过、人类跑得比理解快时要慢下来问清楚；
- 冲突时以 AGENTS.md 为准，因为是专为 agent 写的。

它的起点是 GStreamer 的 AGENTS.md，但刻意调整成「合作」而非「模型觉得你喜欢你就抢着主导」的语气。

## 三、为什么同时收紧安全披露

QEMU 的另一项调整是**安全边界（security boundary）**。

新规则：**不是所有崩溃、断言失败、缓冲区越界都算安全漏洞**——只有在**虚拟化使用场景下可被利用来打破隔离**（guest-to-host 或 guest-to-guest）的才走安全漏洞流程。

Daniel P. Berrangé 在 Mastodon 上说明了被排除在安全边界外的部分：

- **TCG、MSHV 及其他部分加速器**；
- **全部 VirtIO GPU 代码**——理由直白：「VirtIO 的 3D 支持太复杂，目前对其安全性没有足够信心」；
- **非 XHCI 的 USB 控制器**。

QEMU 官方 Security Process 页面也写明：新的披露必须通过 GitLab issue（标记为 confidential）提交，不再收邮件；维护者第一步是判断是否符合安全流程——**非虚拟化用途的代码/功能，通常不作为安全漏洞处理**，会直接去掉 confidential 标记转为公开 bug 报告。

原因就一句话：**bug 报告激增，维护者跟不上工作量。**

## 四、一点判断

这两件事放在一起看，逻辑非常清楚：**开源项目正在为「AI 把贡献和报告的门槛降到接近零」这件事重新立法。**

以前的成本模型是：写补丁贵、写报告贵，所以来的一定是有分量的东西。现在 agent 可以批量产出补丁、fuzzer 可以批量产出崩溃报告，稀缺资源从「产出」转移到了「审查」。QEMU 的两项政策都是在保护审查带宽：

- 对**贡献**：允许 AI 提高质量，但把「人类理解并负责」写成硬门槛，把「AI 跟人对话」的部分（封面信、回复）完全禁止；
- 对**报告**：把「安全漏洞」的定义收窄到真正打破隔离的情形，避免海量低价值崩溃报告挤占安全流程。

值得注意的是 QEMU 选择的姿态——既不是 Zig 式的全面禁止，也不是放任，而是「cautious experimentation」（谨慎试验）+ 给 agent 写行为守则。这套做法会不会成为大型 C 项目的模板，值得观察。对本号读者来说，最实用的一句话是：**用 AI 可以，但你必须能解释你提交的东西，而且别让 AI 替你说话。**

## 参考链接

- Phoronix 报道：https://www.phoronix.com/news/QEMU-AI-Changes
- AI 政策 commit d16faf6：https://github.com/qemu/qemu/commit/d16faf691ce428691e691dd700be0bb1f8980b17
- AGENTS.md patch（PULL 2/3）：https://www.mail-archive.com/qemu-devel@nongnu.org/msg1248996.html
- QEMU Security Process：https://www.qemu.org/contribute/security-process/
- v5 政策补丁系列（qemu-devel）：https://lore-kernel.gnuweeb.org/qemu-devel/20261118084905-mutt-send-email-mst@kernel.org/T/
