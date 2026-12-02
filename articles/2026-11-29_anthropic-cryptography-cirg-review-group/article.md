---
title: "Anthropic 密码突破传闻与 21 人审查组：目前没有任何实际破解"
date: 2026-11-29
slug: anthropic-cryptography-cirg-review-group
category: 技术/解读
author: FreeLAMP.com
original_source: "CoinDesk 报道（Aoyon Ashraf，2026-11-29）＋ 一手核对 CIRG 官网与 11-30 首份声明《Initial Assessment of Anthropic's Findings on Lattice Cryptography》、Coinbase 11-28 博客、Vinod Vaikuntanathan/Scott Aaronson/Adam Back 等的公开帖文。"
description: "解读 AI 破解加密的传闻风暴与 21 位密码学家的回应：Stanford 的 Dan Boneh、Johns Hopkins 的 Matthew Green、MIT 的 Yael Tauman Kalai 与 Vinod Vaikuntanathan 等成立独立组织 CIRG，就密码分析进展提供披露建议与韧性规划。强调没有任何人公开证明 AI 能破解广泛使用的 RSA 或区块链签名；Riemann 猜想被 AI 宣称证明不等于能破 RSA；比特币不用 RSA（用 ECDSA/Schnorr + SHA-256），大数分解突破本身不威胁它。Coinbase 称无即时威胁。重点补充 CIRG 11-30 首份声明：Anthropic 11-16 分享的格密码结果是一个量子、准多项式时间的 module-lattice 攻击，但用于 NIST 标准（ML-KEM/ML-DSA）所需计算量远超已知攻击、规模是 galactic，意义只在渐近；Anthropic 也承认对经典攻击与无结构格无改进，反而强化了无结构格的安全基础。建议继续迁移 PQC、选最高安全级别、混合方案、密码敏捷性。"
published: true
---

11 月 29 日，CoinDesk 报道：一群顶级密码学家组建了 **CIRG（Cryptography Incident Review Group，密码学事件审查组）**，专门审查密码分析进展、就如何披露安全弱点给出建议。背景是最近几天网上盛传"AI 实验室破解了广泛使用的加密"。

我核对了 CIRG 官网、Coinbase 的声明，以及 CIRG 在 11 月 30 日刚发布的**首份技术评估**——结论比传言冷静得多，但也有些真东西值得说。

## 一、CIRG 是谁

21 位密码学家，来自 Stanford、MIT、Johns Hopkins、UCSD、EPFL、IBM Research 等机构，包括：

- **Dan Boneh**（Stanford）
- **Matthew Green**（Johns Hopkins）
- **Yael Tauman Kalai**、**Vinod Vaikuntanathan**（MIT）

官网写得很清楚："我们就如何披露一次破解、如何与受影响者沟通、如何规划密码韧性提供建议。"成员**以个人身份任职**，机构只作标识。

Vaikuntanathan 在周日发帖提醒：社交媒体上关于 AI 破解密码系统的说法"有些被夸大，有些完全错误"。他呼吁研究者在攻击者之前用先进 AI 模型测试现有密码系统，并投资新方法和备用系统——**"在 Plan A 崩溃之前，把 Plan B 和 Plan C 准备好。"**

触发关注的其实是 Anthropic 一名工程师 Steve Weis 在 X 上分享了 CIRG 网站，他随后澄清：**这个小组独立于 Anthropic，那条帖子不是任何形式的公告**。

## 二、传言链条：从 Riemann 猜想到"2048 位 RSA 被破"

传言的中心是：AI 是否找到了更有效解决 RSA 等加密底层数学问题的方法。

- **11 月 15 日起**就有相关帖子（Galaxy Digital 的 Alex Thorn 追溯了时间线）；
- **11 月 20 日**，Anthropic 数学家 Levent Alpöge 宣布他和 Claude 给出了 **167 年历史的 Riemann 猜想**的证明——但**证明 Riemann 猜想并不提供破解 RSA 或比特币签名的方法**；
- 计算机科学家 **Scott Aaronson** 在一篇"模拟访谈"里写自己"有具体信息表明实验室很快会发布理论密码分析的重大突破——但不会给任何现有部署的密码系统带来迫近危险"；他也承认听到过更重大发现的传闻，但没有可证实的具体信息；
- **Elon Musk** 回复一条"某顶级实验室可能破解了 2048 位 RSA"的帖子说"我从几个人那听说过"——没有任何证据；
- 传言从"攻击某些加密货币用的数字签名"一路演变成"AI 实验室找到了高效大数分解方法"。

**没有任何人公开证明过 AI 能破解广泛使用的 RSA 或保护主流区块链的数字签名。**

## 三、为什么比特币基本不受这条线影响

CoinDesk 特别澄清了一个常见误解：**比特币不用 RSA**。它用椭圆曲线数字签名（ECDSA，2021 年 Taproot 升级后还有 Schnorr），挖矿用 SHA-256。**大数分解上的突破，本身不会自动威胁这些系统。**

安全研究者认为更现实的长期风险是**足够强的量子计算机**——理论上可用 Shor 算法从暴露的公钥推导私钥。这样的机器目前不存在，专家对其何时出现也有分歧。若真出现，公钥已在链上可见的钱包最脆弱。

Blockstream CEO、Hashcash 发明者 **Adam Back** 直接反驳迫近威胁的说法："加密的天空没有塌下来！"（The cryptography sky is not falling!）——他认为讨论中的数学进展不太可能攻破 SHA-256 或椭圆曲线密码，比特币也可以换签名方案。

哥伦比亚商学院的 Omid Malekan 则提醒：如果真有能攻破主流密码的突破，**整个金融体系都会出问题**，不只是加密资产——"真要破产，你应该做空整个股市。"

**Coinbase 11 月 28 日**明确表态：没有发现 AI 突破对现代密码系统构成即时实际威胁；"截至今天，没有人公开证明任何主流区块链的签名方案被实际破解。"它同时区分了"未经证实的传言"和真实的研究进展——比如 Anthropic 的 Claude 曾在某后量子签名设计部署前帮着发现弱点，这正是安全研究该做的事。

## 四、关键更新：CIRG 11-30 的首份评估

CoinDesk 发稿时 CIRG 的声明"尚未公布"。**11 月 30 日，这份声明发布了**，标题是《对 Anthropic 格密码发现的初步评估》——它把传言背后的真实研究讲清楚了：

- **11 月 16 日**，Anthropic 向几位 CIRG 成员分享了一批关于**格密码（lattice cryptography）**的数学结果。格密码是"后量子密码"（PQC）的主流方向，其中**结构化格中的 module lattice 是多个 NIST PQC 标准的基础**（ML-KEM、ML-DSA）。
- Anthropic 最醒目的主张是一个**量子、准多项式时间**的攻击，针对某些 module-lattice 问题（包括部分 Ring-LWE / Module-LWE 版本）。
- **但**：Anthropic 自己说，对**经典（非量子）攻击**没有任何改进，对**无结构格**的量子攻击也没有改进；其他发现反而**强化了无结构格密码的理论基础**。CIRG 认为这是支持无结构格系统后量子安全性的"有意义证据"。
- 对 NIST 结构化标准（ML-KEM/ML-DSA），这个攻击**所需计算量远超此前已知的最佳攻击**——而那些攻击早就远超实际可行范围。CIRG 用了个词形容新攻击的规模：**"galactic"（银河级）**。原文脚注说，即便 2^1000 次量子操作，对最小参数集（ML-KEM-512、ML-DSA-44）仍远低于其成本。
- 它的意义是**渐近性**的：如果把这些标准按某种方式放大，量子安全性增长会比原先以为的慢。这个改进来自利用标准所用的代数结构；预计近期会有改进，但**关键问题是这些改进能否真正降低破解现实参数的成本**。

CIRG 的建议很务实：

1. **继续推进后量子密码迁移**——当前攻击远不足以攻破现行 NIST 标准，拖延迁移反而更危险；
2. 采用 NIST 标准时**选应用能支持的最高安全级别**；
3. 鼓励**混合不同数学基础的方案**；
4. 设计**密码敏捷（cryptographic agility）**的系统，以便单个方案出问题时能快速替换；
5. 建议 NIST 等机构**优先标准化更多不同设计思路的公钥密码系统**；
6. 敦促前沿 AI 实验室与密码学界合作、分享发现——包括试了什么、哪些系统扛住了、各花了多少功夫。

## 五、怎么定性

这件事是个很典型的"**传闻跑在证据前面**"的案例：从一句"听到了些传闻"，到"2048 位 RSA 被破"，中间隔着 Riemann 猜想、模拟访谈、马斯克的转发和一堆没头没尾的截图。而真实的进展——Anthropic 对格密码的渐近性结果——既有价值又远没到"破解"的程度，CIRG 的评估把它老老实实摆在了这个位置上。

密码学家的态度也很有意思：他们没有说"AI 没用"，而是说"AI 是工具，用它来验证我们把安全保障建立在什么之上，并为 Plan A 失效做准备"。Vaikuntanathan 那句"Have Plan B and Plan C ready before Plan A breaks"，大概是这整件事最值得记住的一句话。

## 参考资料

- CoinDesk 原文：https://www.coindesk.com/tech/2026/11/29/top-cryptographers-form-review-group-as-rumors-swirl-over-ai-breakthroughs-in-encryption
- CIRG 官网：https://cirg.org/
- CIRG 首份评估（11-30）：https://cirg.org/statements/1/
- Coinbase《AI and cryptography: What we know》：https://www.coinbase.com/en-ca/blog/ai-and-cryptography-what-we-know-and-how-we-protect-client-assets
- Anthropic 格密码结果：https://github.com/anthropics/formal-math/tree/main/lattices
