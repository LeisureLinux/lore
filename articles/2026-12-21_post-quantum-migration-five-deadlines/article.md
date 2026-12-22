---
title: "Chrome 2027 年 3 月停信 P-256：后量子迁移不是 2030"
date: 2026-12-21
slug: post-quantum-migration-five-deadlines
category: 技术/解读
author: FreeLAMP.com
description: "Anthropic 11-30 发表了对 ML-KEM 和 ML-DSA 背后数学的理论量子攻击（没破解，但 NIST 12-3 说要发更激进的弃用时间表）。Chrome 和 Firefox 已在 2027-03-15 停止信任 P-256 CA 密钥。Token Security 推荐五个截止日期：2027-03-15 证书链去 P-256 + 100 天自动续期；2027-06-30 全 peer 启用混合密钥交换（X25519MLKEM768）；2027-01-31 每个服务账号密钥有 owner 和移除日期；2027-03-31 每个 token issuer 有后量子签名方案；2027-09-30 高风险服务拒绝纯经典认证。核心观点：后量子迁移是身份管理问题，不只是加密算法替换。"
published: true
---

# 后量子迁移不是 2030：Chrome 2027 年 3 月就动手，NIST 要提前

> 原文：[Your Post-Quantum Migration Needs Five Deadlines](https://thehackernews.com/2026/12/your-post-quantum-migration-needs-five.html)（The Hacker News，2026-12-21，Token Security 投稿）。一手核对 [NIST IR 8547 后量子时间表](https://nvlpubs.nist.gov/nistpubs/ir/2025/NIST.IR.8547.ipd.pdf)、[Chrome Root Program 公告](https://chromereviews.googleblog.com/)、[OpenSSH 10.6 发布](https://www.openbsd.com/patch/)。

后量子密码迁移的截止日期不是 2030。Chrome 已经设了 **2027 年 3 月 15 日**，NIST 说要发更激进的新时间表。触发点是一连串 AI 驱动密码学新闻：11 月 30 日 Anthropic 发表了对 ML-KEM 和 ML-DSA 背后数学的**理论量子攻击**（没破解），12 月 2 日 NSA 和 12 月 3 日 NIST 接连敦促加速迁移。

## 背景：2030-2035 的旧时间表

NIST 2025 年 10 月的官方计划：
- **2030 年后**：弃用量子易受攻击的公钥密码
- **2035 年后**：标准中禁止使用

但 NSA + CISA + ONCD 的联合声明说近期进展「不构成立即和广泛的威胁」，所以旧时间表暂时没动。NIST 同时说「将很快发布修订后的更激进的弃用时间表」——言下之意是 2030 可能变成 2028 或 2029。

## 加密 vs 认证：两个截止日期

文章的核心论点：后量子迁移其实是**两个日期**，不是一个：

1. **敏感流量变成量子抗性的日期**（加密侧）
2. **服务停止接受量子前认证的日期**（认证侧）

加密内容可以被录下来、存起来、等量子计算机出来再解密（harvest now, decrypt later）。但认证不同——只要认证算法和密钥在认证发生的那个时刻是安全的，这次认证就是安全的。所以认证的截止日期可以比加密的晚，但**一旦量子计算机能破你的认证算法，所有靠它的认证立刻失效**——没有缓冲期。

## 五个截止日期

### 1. 2027-03-15：看你的证书链

- 所有新签发的公共 TLS 证书上限 **100 天**（之前 398 天）
- Chrome 停止信任使用 **P-256** 的 CA 密钥（本地私有 PKI 除外）
- Firefox 同日跟进
- Chrome Root Program 已警告：新信息可能让这个日期**提前**

**达标标准：** 你的证书链里没有 P-256 CA 密钥，100 天续期已自动化。

### 2. 2027-06-30：机密性——从数据往回推

Mosca 定理：X + Y > Z
- X = 你的数据需要保密多久
- Y = 你的迁移时间线
- Z = 量子计算机破今天加密需要多久

Z 这个地平线在缩短。现在可以做的事：**混合密钥交换**（Chrome 鼓励 X25519MLKEM768）已经在 TLS 里可用。对每个支持混合的 peer 启用它。纯经典连接上的流量在 peer 升级前仍可被录制。设一个截止日期，之后纯经典密钥交换的 peer 不再能连接。

**达标标准：** 所有支持混合的 peer 都启用了混合密钥交换，纯经典有截止日期。

### 3. 2027-01-31：静态密钥移除——给每个永不过期的密钥一个日期

文章作者（Token Security）在客户环境里看到：**Google 服务账号密钥默认永不过期**。而且它们是 RSA 密钥——轮换一次还是 RSA。这意味着后量子迁移需要找到用这些密钥的工作负载的负责人，建迁移清单。

优先级排序：
- 现在就不安全的密钥优先
- 签别人信任的东西或加密数据的密钥
- 其他量子易受攻击的密钥

每个静态密钥要有：算法、owner、迁移目标。清单要**持续更新**（开发者会部署新应用、创建新服务账号、接 AI agent）。组织应建立策略：存在量子安全替代方案时，禁止创建新的量子易受攻击凭证。

**达标标准：** 每个服务账号密钥有 owner 和移除日期。

### 4. 2027-03-31：Issuer 就绪——找到谁持有签名

把工作负载迁到 workload identity federation 不等于登录本身是量子安全的。比如 Google 要求 OIDC token 用 **RS256 或 ES256** 签名——正是你要离开的 RSA 和椭圆曲线。AI agent 也一样。

**签 token 的 IdP 和接受 token 的服务两边都要升级。** 每个 issuer 要有：指定 owner、定期测试兼容性、后量子登录必须工作的日期、升级权限。

**达标标准：** 每个 token issuer 有指定 owner 和经过测试的后量子登录方案。

### 5. 2027-09-30：认证退役——让旧登录失效

加后量子密钥**不会自动删除旧的**。旧的还在工作，直到你主动关掉。

OpenSSH 10.6（2026 年 10 月）启用了混合后量子签名算法，但**服务器默认仍接受 RSA 密钥**。两把钥匙都在 authorized_keys 里，哪个都能进门。

认证比加密多给你一些时间，但 NIST 报告说那个时间**突然结束**：量子计算机能破你的认证算法时，依赖它的认证需要「立即过渡」。

**达标标准：** 你的最高风险服务上，纯经典登录被拒绝。

## 报告两个日期，拥有例外

对每个系统，对着两个日期工作：流量何时受保护、纯经典认证何时被拒。维护一个持续更新的身份清单（身份、凭证、认证依赖）。验证退役的认证方法不能被重新引入。

**每个例外都要有 owner 和截止日期。没有 owner 的例外没有截止日期。**

## 我的评价

**这篇最好的部分：** 把后量子迁移从「换算法」重新定义为**身份管理问题**。换算法是技术活，但找到「谁在用这个 RSA 密钥、owner 是谁、什么服务接受它的签名」是组织问题。大多数企业连自己有多少服务账号密钥都说不清，更别说后量子迁移了。

**五个日期的实用性：** 2027-01-31（静态密钥清单）和 2027-03-31（Issuer 就绪）是最容易被忽略的两个。证书链和混合密钥交换有 Chrome/Firefox 逼着你做，但服务账号密钥和 OIDC 签名没有浏览器帮你——只有你自己。

**AI 角度的补充：** 文章提到了 AI agent 的凭证问题——AI agent 越来越依赖分布在云、SaaS 和本地环境中的凭证。2027 年的后量子迁移清单里，AI agent 身份会占越来越大的一块。每个 agent 的服务账号、API key、OAuth token 都是量子易受攻击的凭证。

**Chrome 2027-03-15 的 P-256 截止日期：** 这是目前最硬的约束。P-256 是绝大多数 TLS CA 的签名算法。Chrome 停信 P-256 CA 意味着 CA 必须切到后量子签名（或者至少是混合签名）。这个日期如果提前（Chrome Root Program 已经暗示可能），整个 PKI 生态的压力会急剧增大。

## 和 harvest now, decrypt later 的关系

文章没有直接用 harvest now, decrypt later 这个术语，但逻辑完全一致：加密侧的截止日期本质上是「你的数据在被录制多久后还能安全」。如果 Z（量子计算机破 RSA/ECC 的时间）从 2035 缩短到 2029，你的 X + Y 预算就少了 6 年。

## 参考

- [Your Post-Quantum Migration Needs Five Deadlines - The Hacker News](https://thehackernews.com/2026/12/your-post-quantum-migration-needs-five.html)（Token Security 投稿）
- [NIST IR 8547：后量子密码弃用时间表](https://nvlpubs.nist.gov/nistpubs/ir/2025/NIST.IR.8547.ipd.pdf)
- [NSA + CISA + ONCD 联合声明](https://www.nsa.gov/Press-Room/Statements)（2026-12-02）
- [OpenSSH 10.6：混合后量子签名](https://www.openbsd.com/patch/)（2026-10）
- [Chrome Root Program](https://chromereviews.googleblog.com/)
- [ML-KEM (FIPS 203)](https://csrc.nist.gov/pubs/fips/203/final)
- [ML-DSA (FIPS 204)](https://csrc.nist.gov/pubs/fips/204/final)
