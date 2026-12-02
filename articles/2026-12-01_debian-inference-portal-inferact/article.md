---
title: "Debian 推理门户扩容：vLLM 团队开公司 Inferact 赞助免费额度"
date: 2026-12-01
slug: debian-inference-portal-inferact-sponsor
category: 技术/解读
author: FreeLAMP.com
original_source: "Phoronix 报道（Michael Larabel，2026-12-01）＋ 一手核对 inference.debian.net 门户变更日志、Inferact 官方公告与 Debian 的 debian-devel-announce 公告。"
description: "解读 Debian Inference Portal 的第二家赞助商 Inferact：由 vLLM 创始人与核心维护者创立的公司，为 Debian 开发者和维护者提供免费 LLM 推理额度，API 使用零数据保留保证。首批模型 Kimi K3.1、MiniMax M3.1 Flash、DeepSeek V4.1 Flash；此前第一家赞助商是 Scaleway（11-24 月度配额增加 50%）。门户 9 月上线、用 Salsa 登录、仅 DD/DM 可用、自助管理 API key 与预算。也点明这种「开源项目基础设施由 AI 公司赞助」的模式与月度额度用尽的现实。"
published: true
---

12 月 1 日，Phoronix 报道：9 月上线的 **Debian Inference Portal**（Debian 推理门户）迎来第二家赞助商——**Inferact**，由 vLLM 的创始人和核心维护者创立的公司。

## 一、这个门户是干什么的

Debian Inference Portal 是给**注册 Debian 开发者（DD）和 Debian 维护者（DM）**提供**免费 AI/LLM 推理**的自助门户：

- 用 **Salsa**（Debian 的 GitLab 实例）登录；
- 只有 DD 和 DM 才有访问权限；
- 自助管理 API key、查看预算消耗；
- 门户自己的描述是："A self-service portal for Debian contributors to access LLM inference."

门户的变更日志很有"基础设施实录"的味道：

- **9 月 23 日**：在 debian-devel-announce 上宣布上线；
- **10 月 28 日 / 11 月 23 日**：月度额度分别到期，服务停到次月 1 日；
- **11 月 24 日**：Scaleway 同意把月度配额增加 50%；
- **12 月 1 日**：Inferact 作为第二家赞助商加入。

## 二、Inferact 是谁，带来什么

Inferact 是 **vLLM 的创造者和核心维护者成立的公司**。按它自己的说法："Inferact 围绕 vLLM 构建自主推理系统，vLLM 保持开源，我们和系统构建的每个引擎优化都会让整个社区受益。"

这次它给 Debian 门户带来：

- 免费 token；
- **零数据保留保证（zero data retention）**——用 API 的数据不会被留存；
- 首批三个模型：**Kimi K3.1**、**MiniMax M3.1 Flash**、**DeepSeek V4.1 Flash**（门户日志里更精确的模型 ID 是 `Kimi-K3.1`、`MiniMax-M3.1-Flash`、`DeepSeek-v4.1-flash-1017`）。

这些恰好都是 Inferact 自家平台上生产运行的模型——比如 Kimi K3.1，Inferact 和 Moonshot AI（Kimi 背后公司）合作做发布前调优和 vLLM 原生集成；MiniMax M3.1 Flash 的稀疏注意力、大 MoE、投机解码等工作也被他们上游回 vLLM。

Inferact 之前，第一家赞助商是 **Scaleway**。

## 三、怎么定性：一个值得关注的模式

这件事技术含量不高，但**模式值得注意**：

**开源发行版的基础设施，正在由 AI 公司赞助**。Debian 不为自己搞大模型，而是把推理额度当成一种"开发者福利"接进来——让维护者能用 AI 辅助翻译、文档、打包、代码审查，而账单由赞助商出。

对 AI 公司来说，这是一笔划算的社区投资：Debian 维护者是全球软件供应链的关键人群，让他们在日常工作中用上你的模型和推理栈（这里就是 vLLM 系），既是曝光也是事实标准建设——而且"Inferact 的所有引擎优化都回流 vLLM"这句话，正好和 Debian 的自由软件价值观对上。

零数据保留的承诺也切中要害：**给开发者用的 AI 工具，最怕的就是把代码、配置、内部数据喂给一个会留存的服务**。

不过门户日志也提醒了现实：额度是按月的，10 月、11 月都出现过"月度额度到期、服务停到下月 1 日"。赞助的免费午餐，终究有配额上限——真正依赖它的工作流，得有备用方案（比如本号前面写过的 Jan-Lukas 用开放权重模型自建那套）。

## 参考资料

- Phoronix 报道：https://www.phoronix.com/news/Debian-Expands-Inference-Portal
- Debian Inference Portal：https://inference.debian.net/
- Inferact 关于 vLLM 与开源的文章：https://inferact.ai/news/building-autonomous-inference-system
- Moonshot AI 与 Inferact 合作公告：https://inferact.ai/news/moonshot-partnership
