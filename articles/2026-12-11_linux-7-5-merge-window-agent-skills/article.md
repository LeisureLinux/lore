---
title: "Linux 内核 7.5 合并窗口开启：AI agent 技能正式提交进内核树"
date: 2026-12-11
slug: linux-7-5-merge-window-agent-skills
category: 技术/解读
author: FreeLAMP.com
original_source: "Phoronix 报道（Michael Larabel，2026-12-11）＋ 一手核对 Sasha Levin 提交给 Linus 的 pull request 原文（LKML）。"
description: "解读 Linux 内核 7.5 合并窗口前的一手信号：NVIDIA 工程师、LTS 维护者 Sasha Levin 已把 agents/skills 目录的 pull request 发给 Linus Torvalds，AI agent 技能正式争取进入 7.5 主线。背景：Torvalds 因假期提前请维护者尽早提交 PR，7.5 合并窗口要到月底才开。技能沿用我们 11-26 写过的那五个（find-fixes / stable-tag / find-siblings / commit-message / writing-kunit-tests），新增 coding-assistants.rst 清单，bug-fix 流程使用前四个技能，且四者只检查与报告、不改文件不建 commit 不发邮件。争议点：部分维护者认为 agents/ 应放在 Documentation/ 下，Sasha 回应 Markdown 技能有自己不同的布局。"
published: true
---

# Linux 内核 7.5 合并窗口开启：AI agent 技能正式提交进内核树

12 月 11 日，Phoronix 报道了一条简短但信号明确的消息：**AI agent 技能的 pull request 已经提交给 Linus Torvalds**，目标是 Linux 7.5。（Michael Larabel，[原文链接](https://www.phoronix.com/news/AI-Agent-Skills-For-Linux-7.5)。）

## 一、与 11-26 那篇的区别

我们 11 月 26 日写过这条线的完整背景（15–20% 的 `Fixes:` 标签是错的、五个技能分别干什么、设计原则、评审交锋）。那篇的核心是「**准备提交**」——Sasha 当时把 agents 分支从 linux-next 移除，说"我打算发给 Linus"。

这篇的核心是「**已经发了**」。时间线上的关键差别：

- 7.5 合并窗口要到**本月底**才开；
- 但 Torvalds 因为**假期**，提前请各维护者尽早把 PR 发进来；
- Sasha 遵照了这个节奏，把 PR 直接递了上去。

换句话说，这条新闻不是又一批技能，也不是新争议，而是一个**流程推进点**：从"准备"变成"在 Linus 桌上"。

## 二、PR 里多了一个清单

相比我们 11-26 核过的 v3 系列，这次 PR 里多了一个 `coding-assistants.rst`：它把技能列成清单，并说明**内核 bug-fix 流程使用前四个技能**（find-fixes → stable-tag → find-siblings → commit-message），writing-kunit-tests 单独用于测试场景。

PR 里的原话（英文引用仅此一处）：

> "Those four only inspect and report: they do not change files, create commits or tags, or send mail."

这条边界在 11-26 就写过，这次是**随 PR 一起进 Linus 视野**——评审者（和 Linus 本人）第一次直接读到这条设计承诺。

## 三、一个没解决的小争议

PR 里也带了评审过程里的一次小摩擦：部分内核维护者认为 `agents/` 这个**顶层目录**不合适，技能文档应该归到 `Documentation/` 下。Sasha 的回应是：这些是 Markdown、有自己不同的布局，和 `Documentation/` 里传统的 Sphinx 文档不是一个体系。

这个问题会在合并窗口里被正式裁决。无论结果如何，**目录位置不影响技能本身**——它只是"住在哪里"的问题。

## 四、对读者意味着什么

如果你在做内核开发、或关注 AI 辅助开发的边界：这条新闻的实际含义是**流程正式化**。技能不再是"某个团队内部的工作流"，而是**主线评审对象**。合并窗口里如果合入，任何工具（Claude Code、codex、pi、或其他编码代理）都可以把 `agents/skills/` 软链到自己的 skills 目录，直接调用内核官方维护的流程文档。

如果没合入，Sasha 的说法是"等下一个窗口"——但 PR 已在桌上，这个方向不会因为一次评审延迟。

## 五、判断

这一条是 2026 年 Linux 内核"AI 辅助开发"这条线上**最具体的一步**：不是讨论、不是提议，是一个可评审的 PR，带着明确的边界承诺（只检查、不越界）和一个目录归属争议。月底的合并窗口会给出第一个正式答案——内核社区对"AI 技能进树"这件事，第一次从讨论变成投票。

## 参考链接

- Phoronix 原文：https://www.phoronix.com/news/AI-Agent-Skills-For-Linux-7.5
- 我们 11-26 的背景解读：https://freelamp.com/articles/2026-11-26_linux-kernel-ai-agent-skills-7-5/
- 我们 11-07 的 7.5 主线解读（big TCP/IP 隧道、TPM PQC）：https://freelamp.com/articles/2026-12-07_linux-7-5-big-tcp-ip-tunnels/
