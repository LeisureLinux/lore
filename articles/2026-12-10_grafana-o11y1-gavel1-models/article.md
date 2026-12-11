---
title: "Grafana O11y-1 与 Gavel-1：让 AI 懂可观测，再审判 Agent"
date: 2026-12-10
slug: grafana-o11y1-gavel1-models
category: 技术/解读
author: FreeLAMP.com
description: "解读 Grafana Labs 2026-12-10 新闻稿发布的两个专用 AI 模型。Grafana O11y-1 Flash：开放权重（Apache 2.0）的可观测专用模型，在 Qwen3.8-27B 上用 11,976 条 assistant-turn 样例微调（样例由 Grafana Assistant 跑内部评估任务、用合成数据生成的完整 agent session 产生），能建仪表盘、查事故、写查询；跑在团队自己的基础设施上，遥测不必送第三方模型 API，可自设访问控制，BF16/FP8 两种版本，配开源 Grafana MCP server 接入 LGTM stack。在开放基准 o11y-bench 上，O11y-1 Flash 三轮全对的仪表盘/调查/查询任务 52/64（81.3%），对比官方 o11y-bench 1.1 榜单上最高的 Qwen3.8-27B 成绩 41/64（64.1%）；因基准公开、权重开放，任何人可自行复现。训练数据与候选评估用 Fireworks 推理平台（联合创始人 Dmytro Dzhulgakov 评论）。Grafana Gavel-1：决策模型家族，读 AI agent 对话、判断 agent 是否真的完成了用户要求。最大 Gavel-1 从 Decider 1.3 微调、在 Grafana Cloud Agent Observability 私测；小的 Gavel-1 Flash（从 Decider Flash 1.3）和 Gavel-1 Nano（从 d3-nano）开放权重可自托管。用途：不必读完所有对话就找出静默失败、每对话给失败/部分成功/通过概率由人设阈值、低成本私密地全量检查。内部 JudgeBench（94 个任务、数百会话）上 Gavel-1 比上一代决策模型高 22 分（88 vs 66，百分制），成本约 1/4、速度 4 倍多（约 1.1 秒 vs 4.5 秒）。背景数据：2026 State of Observability Report 中 80% 受访者在构建或运营 LLM 功能，最大挑战是成本归属不清（25%）与输出质量不可预测（23%）；Grafana 高管 Mat Ryer「要有真正投入建模型，而不只是买别人的访问权」、Distinguished Engineer Sean Porter、Principal SWE Yasir Ekinci 的引述。判断：这是「领域模型 + 可自托管」路线的又一样本——大厂用自有领域数据微调开放模型、把权重开源换生态，同时用「评判 agent 的模型」切中 agent 时代的可信难题；但基准是自家 o11y-bench/JudgeBench、数字需第三方复核。"
published: true
---

12 月 10 日，Grafana Labs 发了两个专用 AI 模型，思路很清楚地分成两半：**一个把 AI 带进可观测，一个把可观测带进 AI**。

- **Grafana O11y-1 Flash**：开放权重的可观测专用模型，在你自己的基础设施上建仪表盘、写查询、调查事故；
- **Grafana Gavel-1**：读 AI agent 的对话，判断它到底有没有完成用户要求——专门抓「静默失败」。

## 一、为什么要做这两件事

Grafana 引了自己《2026 State of Observability Report》的数字：**80%** 的受访者在构建或运营 LLM 驱动的功能，而排前两位的挑战是**成本归属不清（25%）**和**输出质量不可预测（23%）**。

这两个模型正好各管一头：O11y-1 让 AI 懂可观测，Gavel-1 让 AI 的行为可检查。

Grafana 负责 AI 的高级总监 Mat Ryer 把立场说得很直白：你应该自己决定可观测怎么跑，背后的 AI 也是这个决定的一部分；「这需要真正投入建模型，而不是只是买别人的访问权」。

## 二、O11y-1 Flash：把可观测知识塞进一个小模型

做法很工程化：在 **Qwen3.8-27B** 上微调，用 **11,976 条 assistant-turn 样例**——这些样例来自让 Grafana Assistant 跑内部评估任务、用合成数据生成的完整 agent session。换句话说，**训练数据是「Grafana 自己的 agent 怎么用 Grafana」的真实轨迹**。

模型能干三件事：

- **建仪表盘**：用自然语言要一份初稿，agent 找到相关数据和关键遥测、搭出来、你要求时再补；
- **调查事故**：跨指标、日志、追踪把数据串起来；
- **理解数据**：找到正确数据源、写查询、解释结果。

**最关键的是部署方式**：它跑在团队自己的基础设施上，敏感遥测不用送到第三方模型 API，团队可以自己设访问控制、决定模型能碰到什么数据，并在 **Apache 2.0** 下改造它、围绕它建自己的 agent。提供 **BF16 和 FP8** 两个版本，用开源的 **Grafana MCP server** 连到你自己的 LGTM（Loki/Grafana/Tempo/Mimir）栈。

性能和边界都说清楚了：在 Grafana 的开放基准 **o11y-bench** 上，O11y-1 Flash 在三轮里**全部答对**的仪表盘/调查/查询任务有 **52/64（81.3%）**；对比官方 o11y-bench 1.1 榜单上最高的 Qwen3.8-27B 成绩是 **41/64（64.1%）**。因为基准公开、权重开放，**任何人都能自己复现这个对比**——这点比数字本身更值得称道。

训练和候选评估用了 Fireworks 的推理平台。Fireworks 联合创始人 Dmytro Dzhulgakov 的说法是：开放模型已经到了「深度懂某个领域的团队能建出专用模型并拥有它」的程度，Grafana 把它十多年的可观测经验教给了一个开放模型。

## 三、Gavel-1：专门抓「agent 默默做错了」

Gavel-1 解决的是 agent 时代一个很难受的问题：**agent 可能跑着、答得很快、但答案是错的**——没有报错，也没人能把每段对话都读完。

它是一个**决策模型家族**，专门读 agent 对话、判断 agent 有没有按用户要求做：

- **Gavel-1**（最大）：从 Decider 1.3 微调，在 Grafana Cloud 的 Agent Observability 里**私测**（Private Preview）；
- **Gavel-1 Flash**：从 Decider Flash 1.3 微调，**开放权重**；
- **Gavel-1 Nano**：从 d3-nano 微调，**开放权重**。

三个用途说得很实在：

1. **不用读完所有对话就能找到失败**：每段都查，包括那些「看起来没事」的；
2. **让人只处理重要的 case**：每段对话给出「失败 / 部分成功 / 通过」的概率，团队自己定多确信才转人工；
3. **便宜且私密地全量检查**：用商业模型逐段评判既贵又把每段对话送给第三方，Gavel-1 成本更低，小模型还能跑在自己基础设施上。

内部基准 **JudgeBench**（94 个任务、数百个会话）上，Gavel-1 比上一代决策模型高 **22 分**（百分制 88 vs 66），每会话成本约 **1/4**，速度快 **4 倍多**——一次判断约 **1.1 秒**，上一代走 API 要 4.5 秒。

Principal Software Engineer Yasir Ekinci 说得很到位：「把任务交给 agent 很容易，难的是事后知道它有没有做完。」

## 四、怎么拿到

- **O11y-1 Flash**：现在就能下载，BF16 / FP8 版本，Apache 2.0；配开源 Grafana MCP server 接自己的 LGTM 栈；
- **Gavel-1**：Grafana Cloud 私测，有兴趣联系客户经理；
- **Gavel-1 Flash / Nano**：开放权重，可下载自托管。

## 五、判断

把这条新闻放进近期的趋势里看，它不是孤例，而是**「领域模型 + 可自托管」路线的又一个样本**：

**第一，领域知识的载体变了。** 过去可观测的经验写在文档、runbook、dashboard 模板里；现在 Grafana 把它蒸馏进模型权重——用自己 agent 的真实轨迹微调，而不是指望通用模型「大概懂」。这和我们前面写过的 ElyOffice、Olo 那条线一致：**实现成本塌缩后，价值转移到领域数据与工程判断**。

**第二，开源权重成了信任与分发的工具。** O11y-1 用 Apache 2.0、Gavel 的小模型开放权重，让「敏感遥测不出内网」成为可用选项——这对金融、医疗、政府场景是硬需求，也是闭源 API 给不了的。Grafana 用开放权重换生态采用，和它一以贯之的开源立场相符。

**第三，「评判 agent 的模型」是个新物种。** 当 agent 数量上来，瓶颈从「agent 能不能做」变成「怎么知道它做没做对」。用一个模型去读另一个模型的对话并给出概率判断，很可能是未来 agent 平台的标准组件——而且它天然适合本地跑，因为对话本身就是敏感数据。

**要打折的地方**：o11y-bench 和 JudgeBench 都是 **Grafana 自家的基准**——o11y-bench 虽公开、可复现，但任务设计和「三轮全对」的口径由发布方定；JudgeBench 明确是「内部测试」。数字能不能推广到你的环境，得等第三方复核。另外 O11y-1 只针对 Grafana 生态的数据源，用别的监控栈价值会打折。

即便如此，方向是对的：**让 AI 干活，再让另一个 AI 盯着它有没有干对**——而这两件事，Grafana 都想让你跑在自己的机器上。

## 参考链接

- Grafana Labs 新闻稿：https://grafana.com/press/2026/12/10/grafana-labs-introduces-specialized-open-weight-and-decision-models/
- Grafana 官网：https://grafana.com/
- o11y-bench（Grafana 开放可观测基准）：见新闻稿与 Grafana 官方博客
