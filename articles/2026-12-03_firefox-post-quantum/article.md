---
title: "Firefox 后量子提速：NSA 公告后，P-384 顶替 X25519 成过渡首选"
date: 2026-12-03
slug: firefox-post-quantum
category: 技术/解读
author: FreeLAMP.com
original_source: "一手核对：Mozilla 官方博客《Accelerating our post-quantum transition》（Dennis Jackson & John Schanck，2026-12-03）全文、NSA 12-02 新闻稿与 ONCD/NSA/CISA 联合声明、九家科技公司联合声明（经 The Register / Security Magazine 报道）、Mozilla 官方对其决策依据的说明；对照 It's FOSS（Sourav Rudra，2026-12-07）、The Register（Connor Jones，2026-12-04）、tldrTLS 时间线整理与 tptacek / Valsorda 等公开讨论。"
description: "解读 Mozilla 2026-12-03 宣布加速 Firefox 后量子迁移。触发点：NSA 12-02 要求立即迁 PQC，称前沿 AI 公司披露影响在用密码的发现；Mozilla 明确表示发现的性质未被告知，但其理解是『至少一个广泛部署的公钥密码系统出现了实体密码分析（classical cryptanalysis）的重大进展』——注意是经典攻击、非量子。Mozilla 的判断措辞克制：不推测威胁形式，但假设至少一个广泛使用的非对称密码可能已在资金充足的国家级行为体能力范围内，构成对高价值目标『即时但狭窄』的威胁。现状：Firefox 自 2024-10 支持 TLS 后量子，52% 发起的 TLS 握手已受保护，用形式化验证的 ML-KEM/ML-DSA；Certificate Transparency/CRLite/OneCRL 曾在上月 eMudhra 事件披露后 3 小时内保护用户。行动：继续优先 X25519MLKEM768 混合密钥交换，不可用时把 P-384 提到 X25519/P-256 之前；TLS 后量子认证已上线（限私有 PKI），公信任 PQ CA 尚未有，押注 Merkle Tree Certificates；Web PKI 中多数中间/根证书已用 P-384/RSA-4096，少数弱的将先与 CA 协调；Firefox 部分组件仍用 P-256/Curve25519/RSA-2048，在『更强经典过渡』与『直接跳 PQ』间权衡。呼吁网站运营者部署 X25519MLKEM768（防先收集后解密），做不到至少开 P-384（TLS 1.2 也支持），并上 ACME 自动化证书；硬件根信任/固件签名买时没做抗量子可能永远无法更新。Mozilla 不在九家背书公司之列、自行发布计划。"
published: true
---

12 月 2 日 NSA 发公告要求「立即迁后量子」之后，反应最快的大厂之一不是银行、不是云厂商，而是 **Mozilla**。

12 月 3 日，Mozilla 密码工程团队的 Dennis Jackson 和 John Schanck 发文：**加速 Firefox 的后量子部署时间表，并采取临时措施在当下保护用户。**

这篇公告的价值，在于它把「NSA 公告到底意味着什么」这个各方都在猜的问题，用工程团队的语言说得相当克制、也相当具体。

## 一、Mozilla 知道什么，不知道什么

先说最关键的一点：**Mozilla 也不知道那些发现到底是什么。**

公告原文：「发现的性质尚未向 Mozilla 披露，但我们理解，在至少一个广泛部署的公钥密码系统上，**经典密码分析（classical cryptanalysis）出现了重大进展**。」

两个细节值得咂摸：

- **「经典」**——是普通计算机上的密码分析进展，不是量子计算突破。这印证了 Valsorda 此前的判断：AI 公司披露的可能是经典攻击；
- **「至少一个广泛部署的公钥密码系统」**——没有点名是哪一个。

Mozilla 对威胁的定性非常小心：**不推测具体形式**，但团队「假设至少一个广泛使用的非对称密码系统可能已在资金充足的国家级行为体（well-resourced state actors）能力范围内」——这构成对**高价值目标**「**即时但狭窄的威胁**」（immediate but narrow threat）。

这句话其实是对 NSA/ONCD/CISA 联合声明里「不构成迫在眉睫且广泛的威胁」的一种工程化翻译：**对普通人不是紧急威胁，但对特定高价值目标，防守方必须按最坏情况准备。**

 Mozilla 还顺手给了一个历史类比：早期 TLS 用 512 位 RSA，当时也被认为够用，后来最低可接受密钥长度 2012 年升到 1024 位、2014 年升到 2048 位。现在 AI 把密码分析研究的速度也提上来了——**「够用」的标准是会变的。**

## 二、Firefox 现在的状态：52% 的握手已经受保护

一个很多人不知道的事实：**Firefox 从 2024 年 10 月就支持 TLS 后量子加密了，目前 52% 由 Firefox 发起的 TLS 握手已经受到保护。**

几个技术细节：

- Firefox 用的是**形式化验证（formally verified）**的 ML-KEM 和 ML-DSA 实现——对新密码系统来说，防止实现 bug 和防止算法被破一样重要；
- 普及的限制**不在浏览器，在服务器**——很多网站还没开启后量子支持；
- Mozilla 的安全基础设施也很成熟：证书透明日志（Certificate Transparency）让攻击者难以偷偷使用被盗密钥，CRLite 和 OneCRL 吊销系统能快速缩小窗口——**上个月 eMudhra 事件披露后 3 小时内，Firefox 用户就得到了保护**。

## 三、Firefox 要改什么

**1）密钥交换的偏好顺序。** Firefox 连接 TLS 服务器时会同时通告多种密钥交换方式，包括混合后量子 `X25519MLKEM768` 和经典的 P-256、X25519。新策略是：**继续优先混合 PQ，但在服务器不支持混合方案时，把更强的 P-384 提到 X25519 和 P-256 之前。**

注意这和我在另一篇写的 **OpenSSH 默认密钥改用 P-384** 是同一个逻辑：在混合后量子不可用的地方，用更强的经典曲线（P-384）顶上，而不是留在 128 位强度的曲线上。

**2）认证（证书）是更难的部分。** TLS 的后量子认证支持上个月已经进入 Firefox，但**只能用于组织自己的私有 PKI**——**目前没有任何公开信任的后量子证书颁发机构**。Mozilla 的长期押注是 **Merkle Tree Certificates（Merkle 树证书）**：把公开日志内建进证书本身，从而削减大型后量子签名带来的日志开销。认证路线图会在未来几周公布。

**3）Web PKI 的清理。** 多数中间证书和根证书已经用 P-384、RSA-4096 等更强算法；少数还在用弱算法的，Mozilla 会**先与相关 CA 协调再公布计划**——不是单方面拉黑。

**4）Firefox 自身的组件。** 部分组件仍用 P-256、Curve25519、RSA-2048。Mozilla 正在权衡：是先用更强的经典算法（P-384/RSA-4096）过渡，还是直接跳到后量子。更新和附加组件校验用的算法更强（主要是 P-384 和 RSA-4096），认为没有即时风险，但仍需最终迁移。

## 四、Mozilla 对网站运营者的请求

公告后半段是对服务器一侧的喊话，很实用：

- **尽快在 TLS 里部署 `X25519MLKEM768`**——这是防「先收集、后解密」（Harvest Now, Decrypt Later）的关键，服务器软件已广泛支持；
- **实在部署不了混合 PQ，至少启用 P-384 做密钥交换**——连 TLS 1.2 的服务器也支持，可以作为过渡；
- **证书方面还没法上 PQ，但可以先上 ACME 自动化证书生命周期管理**——这样将来换证不用人工干预，也能更快应对 Web PKI 的事件。

一句话：**连接的强度取决于最弱的那一端。** 浏览器再强，网站不支持也白搭。

## 五、几个没有答案的地方

作为解读，必须诚实列出空白：

- **到底是哪个密码系统出了问题？** 没点名。公告的清单指向 256 位椭圆曲线，但那是从「要排查什么」推断的，不是确认；
- **公信任的 PQ 证书什么时候有？** 没有时间表。Mozilla 只承诺未来几周给认证路线图；
- **Firefox 组件何时完成迁移？** 没有版本、没有日期；
- **Mozilla 与 NSA 的关系：** Mozilla **不在**那九家背书联合声明的科技公司（Amazon、Anthropic、Apple、Cloudflare、Google、Microsoft、OpenAI 等）之列，它是自行发布计划的——这反而说明它有独立的工程判断。

硬件问题也没解决：NSA 警告过，**硬件信任根和固件签名可能在设备买入后就无法更新**，采购时没做抗量子，将来可能要昂贵地换硬件。

## 六、一点判断

把这几天的事串起来看，后量子迁移的节奏明显加快：

- **12-02**：NSA 公告 + ONCD/NSA/CISA 联合声明 + 九家科技公司背书；
- **12-03**：Mozilla 公布 Firefox 加速计划；**同一天** OpenSSH 把默认密钥从 Ed25519 改成 ECDSA P-384（本号已写）；
- **12-07**：NixOS 26.11 把默认 SSH 主机密钥设为混合 ML-DSA 44/Ed25519（本号已写）。

三个看起来不相关的项目，同一个逻辑：**在「经典密码可能被削弱、量子威胁仍在路上」的双重不确定性下，先把能换的换成更强的经典算法（P-384），能上混合的立刻上混合。**

Mozilla 这份公告最值得肯定的不是具体技术动作，而是**它公开说明了自己「知道什么、不知道什么、按什么假设行动」**——在一个充满传闻和过度解读的议题上，这种克制本身就是一种专业。

对用户来说，实际影响很小：**Firefox 用户什么都不用做，52% 的连接早就在后量子保护下了。** 真正需要行动的是网站运营者——检查你的服务器有没有开 `X25519MLKEM768`，没开就开；开不了，至少把 P-384 排到前面。

## 参考链接

- Mozilla 官方博客：https://blog.mozilla.org/en/mozilla/post-quantum-transition/
- NSA 12-02 新闻稿：https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/
- It's FOSS 报道：https://itsfoss.com/news/firefox-post-quantum-nsa-advisory/
- The Register 报道：https://www.theregister.com/security/2026/12/04/google-mozilla-kicking-out-p-256-in-wake-of-mystery-cryptographic-algo-weakness/5314707
- tldrTLS 事件时间线：https://tldrtls.com/december-2026-advisory/
