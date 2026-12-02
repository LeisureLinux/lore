---
title: "IBM 开源 Granite Docling V2：PDF 转结构化数据，表格公式都不丢"
date: 2026-11-30
slug: ibm-granite-docling-v2-open-models
category: 技术/解读
author: FreeLAMP.com
original_source: "TNW 报道（Ana Maria Constantin，2026-11-30）＋ 一手核对 IBM 在 Hugging Face 的官方博客《Granite Docling V2: Compact Vision-Language Models for End-to-End Document Conversion》与模型卡。"
description: "解读 IBM 开源 Granite Docling V2：两个 Apache 2.0 的小模型（2B 主打精度、500M 主打速度，单张 H100 每秒 18.49 页）把页面图像一步转成结构化文档，保留标题/表格/公式/代码/图片的类型、页面位置与阅读顺序，不压成纯文本；输出 DocLang 格式，可转 Markdown/HTML/JSON 供搜索/RAG/agent 用。DocLang 由 IBM/NVIDIA/Red Hat/ABBYY/HumanSignal 在 LF AI & Data 下制定的开放格式；支持 Transformers/vLLM/MLX-VLM/Docling。IBM 自评 2B 在十个 benchmark 上最准，但重新打分、统一评分方法、两个内部测试集，不能与公开榜单直接比；更快 Flash 版在付费 watsonx。对照 Mistral OCR 4。"
published: true
---

11 月 30 日，IBM 的 Docling 团队发布 **Granite Docling V2**——两个开源小模型，能把扫描页和 PDF **一步转成结构化文档**。TNW 当天报道，我核对了 IBM 在 Hugging Face 的官方博客。

## 一、它解决什么问题

大多数文档转换工具把页面**压成纯文本**，表格、公式、阅读顺序全丢了。Granite Docling V2 的做法是：**一个模型读整页，每个元素各归其位**。

- 标题、段落、表格、公式、代码块、图片——每个元素都保留**类型、页面位置和在阅读顺序里的位置**；
- 输出是 **DocLang** 格式，再经 Docling 轻松转成 **Markdown / HTML / JSON**——正是 AI 模型、搜索和 RAG 系统喜欢读的格式；
- 只想要页面的一部分？可以只要表格、公式或文字。

## 二、两个模型：一个求准，一个求快

| 模型 | 定位 | 关键数据 |
|------|------|----------|
| **Granite Docling V2 2B** | 最准 | 十个 benchmark 上精度最高、页面布局最好；能读密集页面、小字、复杂表格公式；覆盖论文、财报、表单、报纸、幻灯片 |
| **Granite Docling V2 500M** | 最快 | 单张 H100 上 **18.49 页/秒**；只对需要的页面（密集页、小字）看得更细，其余保持快；适合大规模文档库 |

500M 比上一代 Granite Docling 258M 还快。这是 SmolDocling → Granite Docling 258M 之后的第三步。

## 三、DocLang：一个值得注意的开放格式

模型输出用的是 **DocLang**——由 IBM、NVIDIA、Red Hat、ABBYY、HumanSignal 在 **LF AI & Data** 下成立的工作组制定的开放文档格式。

这点比模型本身更值得关注：**IBM 不只开源模型，还在推一个跨厂商的文档表示标准**。当各家模型都输出同一种结构化格式，文档转 AI 数据的管线就有了通用中间层——这和它前面推 MCP（模型上下文协议）的路数很像。

## 四、怎么用

- **许可证**：Apache 2.0（真开源）；
- **运行**：Hugging Face Transformers、vLLM（快速服务）、Apple 芯片上的 MLX-VLM、Docling；
- 有 **Playground** 可以丢一页上去看 DocLang 输出；有 **Docling Benchmark Explorer** 看对比；有技术报告（arXiv）。

如果需要更快，IBM 在付费的 **watsonx** 服务里提供 **2B Flash / 500M Flash**，精度相同、速度更快。

## 五、那个"十项第一"要打个问号

IBM 说 2B 在十个 benchmark 上最准——但 TNW 特别指出，**这是 IBM 自己重新打的分**：

- 它**更正了答案**；
- 对所有系统**统一用一种评分方法**；
- 明确表示**结果不能与公开榜单直接比较**；
- 其中**两个测试集是内部**的。

这不代表结果不可信——统一评分方法在方法论上甚至更严谨——但"十项第一"这个说法得按 IBM 自己的口径理解，别当成公开榜首。

这是个很实用的提醒：**看 benchmark 宣称，先看是谁跑的、怎么跑的**。本号前面写 Futurum 赞助研究、Anthropic 格密码评估时都强调过同一件事。

## 六、怎么定性

文档解析是 RAG 和 AI agent 的"脏活地基"——PDF 转得烂，后面检索、问答全受影响。Granite Docling V2 的价值在于：

1. **小而可用**：500M 单卡每秒 18 页，2B 求准，都不需要巨型模型；
2. **真开源**：Apache 2.0 + 多框架支持，能自托管；
3. **结构化优先**：不是"识别文字"，而是"理解文档结构"。

竞争对手也不少——6 月 Mistral 出了可自托管的 OCR 4。但 IBM 这手"模型 + 开放格式 + 生态工作组"的组合拳，赌的是**标准层**而不只是模型层。

对需要把大量 PDF/扫描件喂给 AI 的团队，这套东西值得放进候选清单——自己跑一遍 benchmark，别只看厂商那份。

## 参考资料

- TNW 报道：https://thenextweb.com/news/ibm-granite-docling-v2-open-document-conversion-models
- IBM 官方博客（Hugging Face）：https://huggingface.co/blog/ibm-granite/granite-docling-v2-compact-vision-language-models
- 2B 模型卡：https://huggingface.co/ibm-granite/granite-docling-v2-2b
- 500M 模型卡：https://huggingface.co/ibm-granite/granite-docling-v2-500m
- DocLang：https://doclang.ai/
