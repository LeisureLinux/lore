---
title: "NSA 要求立即迁后量子：前沿 AI 公司通报了影响在用密码的发现"
date: 2026-12-02
slug: nsa-immediate-actions-post-quantum-cnsa2
category: 技术/解读
author: FreeLAMP.com
original_source: "一手核对：NSA 新闻稿《NSA Advises Immediate Transition to Post-Quantum Cryptography to Protect National Security Systems》（2026-12-02）＋ 配套网络安全公告《Immediate Actions to Push Toward Post-Quantum》（PP-26-4956，2026 年 12 月 Ver 1.0）全文；并与此前 CIRG 对 Anthropic 格密码发现的评估、WireGuard 作者 Jason Donenfeld 引用本公告的邮件交叉对照。"
description: "解读 NSA 12-02 的紧迫表态：要求国家安全系统（NSS）所有者/运营者/厂商立即加速迁往后量子密码（PQC），并首次在官方文件中写明「前沿 SI（超智能）公司已与美国政府接触，负责任地披露了影响部分在用密码系统安全性的近期发现」。公告给出六步立即行动：盘点密码依赖、TLS 迁 1.3 用 CNSA 2.0 profile（混合密钥交换按 RFC 10024）、建立 PQC CA 与信任根（根用 RSA 3K 或 P-384）、替换证书/PKI/代码签名、升级软硬件启用 PQC、隔离不可升级系统并做弱密码实时检测。附录列出 CNSA 2.0（AES-256、ML-KEM-1024、ML-DSA-87、SHA-384/512、固件签名用 LMS/XMSS）与 CNSA 1.0（P-384、DH/RSA 3072 位）算法表，并点名 DSA、非 P-384/P-521 的曲线、EdDSA、废弃 DH group、配对密码学为需替换项。也指出固件签名与硬件信任根难更新、对手已在「先收集密文、等能力成熟再解密」。与 CIRG「银河级、尚不威胁 NIST 标准」的评估形成张力——两者可同时成立，NSA 取审慎立场。"
published: true
---

12 月 2 日，美国国家安全局（NSA）发了一条很少这么急的新闻稿：**要求国家安全系统（NSS）的所有者、运营者和厂商「立即加速」向后量子密码（PQC）迁移。**

而里面有一句话，可能是整个 2026 年密码学领域最重要的一句话之一：

> **Frontier SI companies have engaged with the U.S. government to responsibly disclose recent discoveries that impact the security of some cryptographic systems currently in use.**
> （前沿 SI 公司已与美国政府接触，负责任地披露了**影响部分在用密码系统安全性**的近期发现。）

## 一、"SI" 是什么？这个缩写值得单独说

公告配套的网络安全文件《Immediate Actions to Push Toward Post-Quantum》（编号 PP-26-4956，2026 年 12 月）在 Purpose 一节里自己解释了这个缩写：NSA 的使命包含网络安全与**超智能**两块，而「超智能」的英文正是 super intelligence——SI 就是它的缩写。

也就是说，**"Frontier SI companies" 指的是前沿超智能（AI）公司**——不是某个缩写错误，而是 NSA 官方文件里对前沿 AI 实验室的称法。

这是美国政府第一次在官方文件中，把"AI 公司披露的、影响在用密码的发现"作为**加速 PQC 迁移的理由之一**写进去。它和量子计算机的既有担忧并列，构成了「重大威胁」。

## 二、NSA 的六步立即行动

公告不是空喊口号，给了有排序的清单——**从见效最快、覆盖面最广的开始**：

**1）盘点密码用在哪里。** 枚举外网和内部系统（TLS、IPsec、SSH、PKI/证书、代码签名、Wi-Fi、身份凭证），记录每个系统在**密钥建立、签名、证书**三处用的算法，特别标出 CNSA 2.0/1.0 未批准的（**DSA、P-384/P-521 之外的椭圆曲线、EdDSA、废弃的 DH group、配对密码学**）。产出"产品型号+补丁级别+负责人+算法用在哪"的清单。

**2）TLS 迁到 1.3 并用批准的 profile。** 这是覆盖面最大的协议：能开 PQC 就开，否则用最强的已批准经典算法；需要混合密钥交换的按 **RFC 10024**；**移除所有弱椭圆曲线和废弃 DH 选项（如 IKE group 22-24）**，验证并记录配置变更。

**3）建立 PQC 证书颁发机构与信任根。** 更新基础设施时的根，用 **RSA 3K 或 P-384** 作为基准尺寸。

**4）替换/重配证书、PKI 与代码签名。** 重签软件、固件和更新包；装好外部厂商的新包，确保系统将来能认新证书签的更新。

**5）升级软硬件以启用 PQC。** 升级后**配置成只用批准的密码 profile，别留着非 PQC 默认值**。

**6）隔离不可升级系统 + 实时检测残留弱密码。** 对升不动的设备做分段/限制流量路径、部署针对弱/遗留密码的流量检测，并把它们记进缓解计划（POA&M 或硬件换新）。

## 三、为什么这次特别强调固件和信任根

公告点了两个"事后很难救"的地方：

公告的原话意思是：**固件签名与硬件信任根是额外挑战，因为它们的密码算法在整个设备生命周期内可能都难以更新。**

如果在**采购阶段**没把抗量子保护做进去，就会产生**持久漏洞，并需要昂贵的硬件更换**。

这正好接上本号刚写的 18 年老 UEFI 漏洞（CVE-2026-97631）——**固件是那一层你打了 OS 补丁也管不到的地方**。NSA 这次是把它提到采购清单里。

## 四、一句很冷的话：先收集，后解密

公告直接写着：**对手已经在收集加密信息，等能力成熟之后再解密。**

这就是经典的 **harvest now, decrypt later**。它的含义对读者很实际：**你今天加密、但需要长期保密的数据，已经在风险里了**——不管量子计算机明天到不到。

## 五、CNSA 2.0 到底用什么

公告附录给了完整表格，值得抄下来：

| 功能 | CNSA 2.0 算法 | 参数 |
|------|--------------|------|
| 对称加密 | AES | 256 位 |
| 密钥建立 | **ML-KEM**（原 CRYSTALS-Kyber） | **ML-KEM-1024** |
| 数字签名（含固件/软件签名） | **ML-DSA**（原 CRYSTALS-Dilithium） | **ML-DSA-87** |
| 哈希 | SHA-384 / SHA-512 | — |
| 固件与软件签名（特定应用） | **LMS / XMSS** | LMS SHA-256/192 推荐 |
| 硬件完整性（内部） | SHA3-384 / SHA3-512 | 仅内部用途 |

对比 CNSA 1.0（过渡期用）：AES-256、**ECDH/ECDSA 用 P-384**、SHA-384、**DH 与 RSA 最小 3072 位**。

## 六、和 CIRG 那份评估的张力

读到这里，值得回想本号 11-29 写过的 CIRG 首份技术评估——那是对 Anthropic 格密码结果的评审，结论是：

- 攻击是**量子、准多项式时间**的，对 NIST 标准（ML-KEM/ML-DSA）所需计算**远超已知攻击**，规模是"**galactic**"；
- 意义只在**渐近**；
- Anthropic 自己对**经典攻击**和**无结构格**都没有改进。

**那份评估说"现在没有实际危险"，NSA 这份说"立即加速"。两者矛盾吗？**

不矛盾，只是**立场不同**：

- CIRG 描述的是**当下技术事实**（今天破不了）；
- NSA 站在**国家安全与长周期采购**的角度——它要管的是"设备要用十年"、"数据要保密三十年"、"对手已经在囤密文"。在这个时间尺度上，"现在还能撑"不是可以等待的理由。

不过也要诚实指出：NSA 那句话只说"影响**部分**在用密码系统"，**没有说哪些、也没说到了什么程度**。它把具体发现留在了不公开的渠道里。所以**不要把这句读成"RSA 已被破解"**——CIRG 的技术评估仍然是公开信息里最具体的一份。

## 七、怎么定性

这份公告真正的价值不在算法表（那些早就有），而在**它标志着官方叙事的转变**：

从"量子计算机将来会威胁密码" → 变成"**AI 能力 + 对手囤密文**已经构成需要立即行动的威胁"。WireGuard 作者 Jason Donenfeld 恰好在 12 月 2 日发邮件引用这份公告，建议用户先用 256 位预共享密钥兜底——**开源社区和政府部门这次的反应是一致的：别等**。

对运维和技术决策者的具体含义，可以压缩成三件事：

1. **先盘点**——不知道自己哪里用了 EdDSA、P-521、废弃 DH group 的话，后面全是空谈；
2. **TLS 先动**——覆盖面最大、改配置就能见效；
3. **采购时把 PQC 写进要求**——固件和信任根是唯一"买错了就换硬件"的地方。

## 参考资料

- NSA 新闻稿（2026-12-02）：https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/
- 配套网络安全公告《Immediate Actions to Push Toward Post-Quantum》（PP-26-4956）：https://media.defense.gov/2026/Dec/01/2004039413/-1/-1/0/CSA_Immediate_Actions_Push_Toward_PQC.PDF
- NSA 后量子资源中心：https://www.nsa.gov/Cybersecurity/Post-Quantum-Cryptography-Resource-Hub/
- IETF RFC 10024（PQ/T 混合密钥交换）：https://datatracker.ietf.org/doc/rfc10024/
