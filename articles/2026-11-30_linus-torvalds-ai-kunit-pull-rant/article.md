---
title: "Linus 怒斥 4.1 万行 AI 补丁：RC 阶段不是倒垃圾的时候"
date: 2026-11-30
slug: linus-torvalds-ai-kunit-pull-rant
category: 技术/解读
author: FreeLAMP.com
original_source: "ZDNet 报道（Steven Vaughan-Nichols，2026-11-30）＋ 一手核对 LKML 原帖全程：Ts'o 的 PR（awW86EI5f）、Linus 的怒斥（CAHk-=whyUf）、Ts'o 的回应（awYonzw5）、Linus 的最终合并说明（CAHk-=whFaGF）。"
description: "解读 11 月 24–25 日的 LKML 风波：ext4 维护者 Theodore Ts'o 在 Linux 7.4-rc5 的 PR 里塞进 94 个 commit、68 个文件、41,197 行新增（主要是给 AI 生成的修复补 KUnit 测试，Ts'o 原文称 bulk of new lines 来自 KUnit tests）。Linus 罕见暴怒：STOP THINKING THAT YOU – OR AI – NEVER ADD BUGS WHEN YOU FIX SOMETHING、把新开发和测试放单独分支等 MERGE WINDOW、否则下次直接忽略。Ts'o 道歉并说测试本就在单独分支、可随时撤下；Linus 虽有保留仍合并，并自嘲测试冲突的解决看起来 ObviouslyCorrect 但自己没跑。讲清 Linux 的 RC 纪律、Linus 对 AI 的真实态度（工具、要用好，不是反 AI）、以及这件事对 AI 辅助开发的启示。"
published: true
---

感恩节前两天，Linux 社区上演了一出"老派暴怒"。ZDNet 11 月 30 日报道了这件事，但我把 LKML 原帖四封邮件都读了一遍——比二手报道更有意思。

## 一、起因：一个 4.1 万行的 RC pull request

11 月 24 日，ext4 文件系统维护者 **Theodore Ts'o**（从 1991 年就在做内核开发的老将）给 Linus 发了一个针对 **Linux 7.4-rc5** 的 git pull：**94 个 commit、68 个文件、41,197 行新增、621 行删除**。

Ts'o 在 PR 说明里写得很坦率：

> 新增行数的大头来自添加 KUnit 测试，这让验证 **AI 生成的补丁** 更安全。
>
> 一大堆 bug 修复，**其中大部分是 AI 生成的**……

问题在于 RC（release candidate）阶段本该是"稳定下来、修 bug"的时候，而不是往里塞几万行新代码。

## 二、Linus 的暴怒

几小时后，Linus 回了一封火气十足的邮件，句子全大写：

> **STOP THINKING THAT YOU – OR AI – NEVER ADD BUGS WHEN YOU FIX SOMETHING.**
> （别以为你——或者 AI——修东西的时候就不会引入 bug。）
>
> 这就是为什么我们有 release candidate、有几个星期来让事情冷却下来。
>
> 是的，我他妈很生气。
>
> 如果你觉得"41,197 行插入"没问题、因为大部分不会被编译、或者因为它们是给别的东西打补丁就不可能引入新问题，那你是在胡说八道。

他点出了最关键的逻辑：**如果这些 bug 是长期没被发现的微妙问题，那修复它们的代码本身也可能有 bug**——因为修的是罕见、没人注意到的东西。

然后是那句被 ZDNet 拿来做标题的话：

> **告诉你的 AI 伙伴振作点，把任何新开发和测试用例放在一个单独的该死的分支上，这样它就能在 MERGE WINDOW（合并窗口）期间被合并。**

他本来打算直接 unpull（撤销合并），但最后只是给了"严重警告"。

## 三、Ts'o 的回应与 Linus 的最终决定

Ts'o 很快降温：

> 是的，抱歉。测试本来就在单独的分支上，我故意把它们放在最后，这样如果你反对，我可以很容易地把它们从 PR 里撤掉，只发之前的 commit。如果你想撤销合并，我可以发一个修订版，把测试留到合并窗口。

11 月 25 日凌晨，Linus 回了最后一封：

> 我确实有点反对，但我已经做了合并，虽然测试基础设施的改动引起了一些冲突，我不觉得值得撤销。
>
> 所以我把我的合并推出去了。请检查我做得对不对。测试的冲突解决在我看来是"ObviouslyCorrect(tm)"（显然正确）的，**但我没有跑任何测试，所以它们可能是彻头彻尾的垃圾。**

——嘴上骂，手上还是合了，还不忘自嘲一句"我没跑过测试"。ZDNet 标题概括得很准："then merges it anyway"（然后还是合并了）。

## 四、这不是"Linus 反 AI"

ZDNet 的文章特意强调了一点，很多人会误读：

**Linus 不是反对用 AI，而是要求用对方式。**

- 他 7 月说过："AI 是一个工具，和其他工具一样，而且显然是个有用的工具。"他自己现在也用 AI 写内核代码；
- 他 5 月说过：如果你用 AI 工具发现了 bug，很可能别人也发现了。要真正创造价值，就**读文档、也做一个补丁、在 AI 做完的基础上增加真正的价值**，别做那种"随手发个报告、其实根本不懂"的 drive-by 玩家；
- 这次他生气的点也不是"你用了 AI"，而是"在 RC 阶段塞进 4 万行测试代码，还管这叫 fix"。

他的核心原则可以用一句话概括：**"Thou shalt not pack the RCs with junk"**（不可往 RC 里塞垃圾）——这是一条很老的内核纪律，跟 AI 无关，AI 只是让制造垃圾的速度变快了。

## 五、这件事对 AI 辅助开发的启示

1. **AI 让"产出代码"变得极其廉价，但"评审和集成成本"没有。** 4 万行 KUnit 测试可能对 ext4 很有价值，但把它放在 RC 阶段，就要整个内核队伍为它承担冲突风险和 review 负担；
2. **"修 bug 的代码也可能有 bug"这条铁律，对 AI 生成的代码同样成立**——而且因为 AI 能一次产出海量代码，这条风险被放大了；
3. **分支纪律是 AI 时代的稀缺品**：把实验性的、大批量的改动放单独分支，等合并窗口再提，是人需要主动维持的边界——AI 不会替你守；
4. **测试不是免死金牌**：Ts'o 加测试是为了"更安全地验证 AI 补丁"，初衷很好，但 Linus 的反问很有力——你现在往 RC 里塞的这些测试，本身也需要被验证。

## 六、怎么定性

这场骂战看着热闹，本质上是**一个成熟的工程体系在吸收 AI 产能时的摩擦**：内核的 RC/合并窗口纪律是几十年磨出来的节奏，而 AI 让个人贡献者能在几天内生成过去几个月的产量。节奏对不上，就会撞出火。

值得注意的是，Linus 发完火还是合了，而且承认里面大部分修复是好的——**他反对的是流程和规模，不是技术本身**。ZDNet 说得对：这不是什么恩怨，这两位长期合作得很好。

对普通开发者的启示可能是：**当 AI 让你一天能写过去一个月的量时，"什么时候、往哪里提交"比"能不能写出来"更重要。**

## 参考资料

- ZDNet 报道：https://www.zdnet.com/innovation/linus-torvalds-ai-code-rant-linux-kernel/
- Ts'o 的原始 PR：https://lore.kernel.org/lkml/awW86EI5fYafQx-o@mit.edu/
- Linus 的怒斥：https://lore.kernel.org/lkml/CAHk-=whyUfwzMDMTpih8Xs1MxmhwTCDAc_YwUSZG79vXFMLU=Q@mail.gmail.com/
- Ts'o 的回应：https://lore.kernel.org/lkml/awYonzw5rsvf0cnZ@mit.edu/
- Linus 的最终合并说明：https://lore.kernel.org/lkml/CAHk-=whFaGFFcyyWXvm9NEUchjhRHSa7LbB7ki3SzWKcRx3xJQ@mail.gmail.com/
