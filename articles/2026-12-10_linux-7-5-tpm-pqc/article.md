---
title: "Linux 7.5 给 TPM 铺路后量子：缓冲区提到 8KB 装下 ML-DSA"
date: 2026-12-10
slug: linux-7-5-tpm-pqc
category: 技术/解读
author: FreeLAMP.com
description: "解读 2026-12-10 Phoronix 报道、Linux 7.5 合并窗口前的 TPM 驱动拉取请求：TPM CRB（Command Response Buffer，TPM 2.0 的命令响应缓冲接口）驱动通过启用 TCG 新功能达到后量子密码（PQC）合规。补丁遵循 TCG TPM 2.0 Library Part 3 v185 规范，支持向 CRB 接口分块（chunking）发送数据与命令——这是 PQC 算法所需；补丁允许发送 8KB 命令，以满足 ML-DSA（Module-Lattice-Based Digital Signature Algorithm，FIPS 204）签名的空间要求。一手核对 LKML 上 Arun Menon 的 PATCH v4 5/6「tpm: Increase TPM_BUFSIZE to 8kB for chunking support」及 maintainer Jarkko Sakkinen 的追问：命令在发往后端前就按 TPM_BUFSIZE 做长度检查，故必须先把缓冲区从原值增大；选择 8192 的依据是——TCG v185 新增 ML-DSA 密钥对象与 ML-KEM 的 TPM2_Encapsulate()/TPM2_Decapsulate() 命令（Part 3 第 14.10/14.11 节）；NIST FIPS 204 表 2 中最大参数集 ML-DSA-87 私钥 4896 字节、公钥 2592 字节，加载一对密钥共 7488 字节，再加命令头、handle 和 session 约 7.7KB，8192 留有余量且让 kzalloc(TPM_BUFSIZE) 保持在 order-1 页分配（该点经 sashiko 审查后补进 commit message）；作者明确这是按「当前已定义的最大参数集」定的，不是时间线承诺——FIPS 205 的 SLH-DSA-SHA2-256f 签名已达 49856 字节，是当前缓冲区的六倍，未来可能需要重新评估。TCG 2026-03-22 公告：TPM 2.0 v185 支持 ML-KEM（含 endorsement key）与 ML-DSA（含 attestation key）；ML-KEM 用于 endorsement key 可抵抗「现在窃取密文、将来解密」（HNDL）；ML-DSA 用整条消息签名替代传统摘要签名，新增 sequence 系列命令支持任意长度消息。v185 还新增算法 ID（TPM_ALG_MLKEM 0x00A0 / MLDSA 0x00A1 / HASH_MLDSA 0x00A2）与 8 个 PQC 命令码（0x1A3–0x1AA）。判断：这是底层管道铺路而非「TPM 已支持 PQC」——硬件规范先行、内核驱动跟进、用户态工具链随后；8KB 这个被精确算出来的数字，本身就是后量子算法对经典基础设施提出的具体要求。"
published: true
---

12 月 10 日，Phoronix 报道了 Linux 7.5 合并窗口前发出的 TPM 驱动拉取请求。里面有一条容易被标题党放大的变化：**TPM CRB 驱动为后量子密码（PQC）做好了准备**。

这条新闻值得挖一层，因为「准备好了」和「已经能用」是两回事。而它底下那个 **8KB** 的数字，恰好把后量子算法对老基础设施的要求具体地摆了出来。

## 一、先说清楚改的是什么

改的是 **TPM CRB 驱动**。CRB 是 Command Response Buffer 的缩写，是 TPM 2.0 的一种命令/响应缓冲接口——内核和 TPM 芯片之间传命令走的通道。

这次的补丁做了两件事：

1. 启用 TCG（可信计算组）的新功能，让 CRB 驱动**符合 PQC 要求**；
2. 遵循新的 **TCG TPM 2.0 Library Part 3 v185** 规范，支持向 CRB 接口**分块（chunking）发送数据与命令**——这是支持 PQC 算法所必需的；补丁允许发送 **8KB 命令**，以满足 ML-DSA 签名的空间需求。

注意 Phoronix 的措辞是「preparations（准备）」。这不是「Linux 7.5 的 TPM 能签后量子签名了」，而是**内核侧把管道铺到了能承载后量子命令的宽度**。真正的端到端能力还取决于 TPM 硬件是否实现了 v185、用户态工具链是否跟上。

## 二、8KB 是怎么算出来的

这是整件事里最有意思的部分。LKML 上，补丁作者 Arun Menon 和 maintainer Jarkko Sakkinen 有一段问答，把这个数字的来历讲得很清楚。

Jarkko 先追问补丁里那句「目前 8KB 似乎够用了」——「目前」这个词让他不放心。Arun 的回答给出了完整推导：

**为什么必须增大缓冲区**：命令在发往后端之前就会按 `TPM_BUFSIZE` 做长度检查，所以缓冲区不放大，再大的命令根本进不了栈。

**为什么是 8192**：

- TCG v185 加入了 ML-DSA 密钥对象，以及 ML-KEM 的 `TPM2_Encapsulate()` / `TPM2_Decapsulate()` 命令（Part 3 第 14.10、14.11 节）；
- NIST **FIPS 204 表 2** 里，最大参数集 **ML-DSA-87** 的私钥是 **4896 字节**，公钥 **2592 字节**；
- 加载一对密钥要把两者都带上：4896 + 2592 = **7488 字节**；
- 再加上命令头、handle 和 session，总共**约 7.7KB**；
- 8192 覆盖它还有余量，而且让 TPM 栈里的 `kzalloc(TPM_BUFSIZE, ...)` 保持在 **order-1 页分配**——这个点是经过 sashiko（内核自动审查工具）检查后补进 commit message 的。

**这个数字不是承诺**：Arun 特别说明，8192 是按「今天已定义的最大参数集」定的，不代表未来够用。他举了个反例：FIPS 205 的 **SLH-DSA-SHA2-256f 签名已经达到 49856 字节**，是当前缓冲区的**六倍**。如果将来有算法或参数集超过 8192，这里还得再改。

这段问答的价值在于它展示了基础设施适配后量子时的真实工作方式：不是喊口号，而是把密钥尺寸、命令开销、页分配阶数一项项算清楚。

## 三、v185 规范到底加了什么

TCG 在 2026 年 3 月 22 日发布公告，说明 TPM 2.0 v185 规范的 PQC 内容：

- 支持 **ML-KEM**（含 endorsement key）和 **ML-DSA**（含 attestation key）两种后量子算法；
- **ML-KEM 用于 endorsement key**，可以抵抗「今天记录加密流量、将来解密」的 **HNDL（Harvest Now, Decrypt Later）** 威胁；
- **ML-DSA 用对整条消息签名替代传统的摘要签名**，新增的 sequence 系列命令（SignSequenceStart / SignSequenceComplete / VerifySequenceComplete 等）支持对任意长度消息签名验签。TCG 主席 Joe Pennisi 称这是 TCG 后量子路线图的「重要里程碑」。

从规范文本看，v185 给算法注册表加了三个 ID：`TPM_ALG_MLKEM = 0x00A0`、`TPM_ALG_MLDSA = 0x00A1`、`TPM_ALG_HASH_MLDSA = 0x00A2`；命令码新增 8 个，从 `0x1A3` 的 VerifySequenceComplete 到 `0x1AA` 的 SignSequenceStart（0x1A2 保留）。

这也解释了为什么内核驱动要动：老的命令通道假设命令很小，而 ML-DSA 的密钥和签名动辄几千字节，必须分块传。

## 四、把它放回这条主线

如果你一直在追这个系列，这条新闻的位置很清楚：

- 12 月 5 日，Anthropic 与 OpenAI 披露 ECC 数学弱点，NSA 要求加速迁移后量子密码；
- 12 月 9 日，Chrome 和 Edge 宣布 2027 年 3 月起不再信任 ECDSA P-256 CA 证书链，Cloudflare 把 PQC 迁移提前到 2027 年底；
- 12 月 9 日，Dropbear 修 ECDSA 时序侧信道，同时把默认曲线改到 P-384；
- 12 月 10 日，**Linux 内核的 TPM 驱动开始为后量子命令铺管道**。

前三条是「密码算法层面要换」，这一条是「可信计算硬件的接口层面也要换」。TPM 在磁盘加密密钥保护、安全启动度量、远程证明里都扮演角色，它的后量子化是整个信任链后量子化的一部分——比某个网站换证书更深一层。

## 五、判断

别把这条读成「Linux 7.5 让 TPM 支持后量子了」。准确的说法是：**内核驱动把通道拓宽到了 v185 规范要求的宽度，让未来的后量子 TPM 命令有路可走**。

三个条件要分开看：**硬件**是否实现 v185（老 TPM 固件显然不行）、**内核**是否把命令送得进去（这次补的就是这一环）、**用户态**（tpm2-tools、密钥管理、应用）是否会用新算法。三者齐了才算端到端可用。

但 8KB 这个数字值得记住。它不是拍脑袋的性能参数，而是 ML-DSA-87 的 4896 + 2592 字节密钥、命令头、handle、session 和一点余量加起来的结果——**后量子迁移最终会落到这些极其具体的数字上**：缓冲区多大、页分配几阶、总线带宽够不够。

顺带一提，LKML 那段讨论里 maintainer 对「for now」的警惕也很典型：他在意的不是代码能不能跑，而是这个「暂时够用」到底锚定在什么上。答案是「锚定在今天最大的参数集，未来不保证」——这种诚实的边界说明，比一句「已支持 PQC」有价值得多。

## 参考链接

- Phoronix 报道：https://www.phoronix.com/news/Linux-7.5-TPM-Preps-PQC
- LKML 补丁讨论（PATCH v4 5/6，TPM_BUFSIZE → 8KB）：https://lkml.iu.edu/hypermail/linux/kernel/2610.3/04361.html
- TCG 官方公告（TPM 2.0 v185 支持 ML-KEM / ML-DSA）：https://www.trustedcomputinggroup.org/news/new-computing-specification-implements-pqc-measures-to-protect-users-from-quantum-attacks
- TCG TPM 2.0 Library Part 3 v185 规范：https://medias.cdn.trustedcomputinggroup.org/production/Trusted_Platform_Module_2_0_Library_Part_3_Commands_Version_185_pub_87a5c10230.pdf
- NIST FIPS 204（ML-DSA）：https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.204.pdf
- NIST FIPS 205（SLH-DSA）：https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.205.pdf
