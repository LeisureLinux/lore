---
title: "OpenSSH 默认密钥改用 ECDSA P-384：Ed25519 退位，后量子连夜跟上"
date: 2026-12-03
slug: openssh-default-key-ecdsa-p384
category: 技术/解读
author: FreeLAMP.com
original_source: "一手核对：OpenSSH-portable commit 5b63da2（ssh-keygen.c，2026-12-03，Damien Miller，OpenBSD-Commit-ID c5bfb4c2…）diff 原文、紧随其后的 myproposal.h 签名偏好 commit（OpenBSD 1bccee5e）与 composite ML-DSA 87/ECDSA P-384 支持 commit fc6f2653 的补丁原文；上下文核对 Filippo Valsorda《What to Make of the NSA Advisory》（2026-12-02）、NSA/ONCD/CISA 12-02 公告、Hacker News 讨论（item 50772977、50734452）、FreeBSD 审查 D62364 与 OpenSSH 10.6 发布说明。"
description: "解读 OpenSSH 2026-12-03 的关键 commit：ssh-keygen 默认密钥类型从 Ed25519 改为 ECDSA、ECDSA 默认位数从 256 提到 384（ecdsa-sha2-nistp384，约 192 位安全强度）——Ed25519 自 9.5（2023-10）以来的默认地位终结。commit 只改两行、没写理由，但时间点紧接 12-02 NSA/CISA/ONCD『立即迁后量子』公告，以及 Filippo Valsorda 对公告的解读『256 位椭圆曲线（P-256/Curve25519/X25519/Ed25519）可能已被攻破或大幅削弱，RSA/P-384 只是过渡，ML-DSA/ML-KEM 才是目标』。当天还有两个配套 commit：把默认签名偏好改成 ssh-mldsa44-ed25519 混合算法打头、ECDSA P-384 次之；以及新增 composite ML-DSA 87 / ECDSA P-384 支持（ssh-mldsa87-p384）。注意：这不是密码学定论——NSA 至今没点名任何受影响算法，Valsorda 明确说这是『字里行间的推断』， Schneier 也称来自未具名消息源，P-256 早在 2015/16 就被 NSS 弃用，很多人认为这是旧闻。实操：只影响新生成密钥，不动存量；仍可显式 -t ed25519；建议升 10.6 用 ssh-mldsa44-ed25519（需两端都支持），GitHub 等服务暂不支持混合密钥，P-384 是现实过渡。"
published: true
---

12 月 3 日，OpenSSH 提交了一个只有两行改动的 commit（**5b63da2**），标题是：

> switch default key type generated to ECDSA NISTP384; ok

diff 内容简单到不能再简单：

```c
-#define DEFAULT_KEY_TYPE_NAME "ed25519"
+#define DEFAULT_KEY_TYPE_NAME "ecdsa"
...
-#define DEFAULT_BITS_ECDSA	256
+#define DEFAULT_BITS_ECDSA	384
```

也就是说：**`ssh-keygen` 不带参数生成密钥时，默认类型从 Ed25519 改成 ECDSA，位数从 256 提到 384**——生成的是 `ecdsa-sha2-nistp384`，约 192 位安全强度。Ed25519 从 OpenSSH 9.5（2023 年 10 月）以来的默认地位，就这样结束了。

commit 由 Damien Miller 提交，Markus Friedl 批准，日志里**没有写任何理由**。

但把时间轴拉开看，这两行代码的背景，可能是最近密码学界最大的一场风波。

## 一、为什么是现在：紧接 NSA 公告的 24 小时

commit 日期是 **12 月 3 日**。一天前（12 月 2 日），NSA、CISA 与白宫国家网络总监办公室（ONCD）发布了那份震动业界的公告——本号已经写过：**要求立即加速迁移后量子密码，并首次提到「前沿 AI 公司披露了影响部分在用密码系统的发现」**。

同一天，密码学工程师 Filippo Valsorda 发了一篇《What to Make of the NSA Advisory》，逐句解读这份公告。他的结论有四条：

1. **256 位椭圆曲线（P-256、Curve25519/X25519/Ed25519）可能已被攻破，或比我们以为的弱得多**；
2. RSA 和 P-384 也许还能当过渡，但攻击只会越来越强，量子计算机也还在路上；
3. **ML-DSA 和 ML-KEM 没问题，这才是要尽快迁过去的目标**；
4. NSA 那份「盘点算法」清单里，点名了「P-384/P-521 之外的椭圆曲线、EdDSA、配对密码学」，却**没有点名 RSA**——这等于把 P-256 和 Ed25519（NIST 规范里唯一的 EdDSA）划进了可疑名单。

Valsorda 给普通人的一句话建议是：**升级 OpenSSH 到 10.6，把密钥换成 ssh-mldsa44-ed25519**。

OpenSSH 这次的改动，几乎是把这个判断直接写进了默认配置：**弃用 256 位曲线，过渡到 P-384，同时把后量子混合算法顶到签名偏好的第一位。**

## 二、不止一个 commit：当天连着三次调整

把 git 历史连起来看，12 月 3 日这一系列动作是一套组合拳：

**1）ssh-keygen 默认密钥（5b63da2，本 commit）**：Ed25519 → ECDSA P-384。

**2）默认签名算法偏好（OpenBSD 1bccee5e，随后一分钟）**：`myproposal.h` 里的 `KEX_DEFAULT_PK_ALG` 顺序改成——**`ssh-mldsa44-ed25519`（后量子混合）排第一，ECDSA P-384 紧随其后**，然后才是 ssh-ed25519、nistp256 等老算法。含义是：连接时优先用后量子混合签名；对方不支持，就退到更强的经典 P-384，而不是过去的 128 位曲线。

**3）新增 composite ML-DSA 87 / ECDSA P-384（12 月 5 日，fc6f2653）**：基于 IETF draft-ietf-sshm-composite-sigs-01，加入 `ssh-mldsa87-p384` 签名与证书类型——把最高等级的 ML-DSA-87 和 P-384 组合成复合签名。Hacker News 上有人一语道破：**第一个 commit 把默认密钥换成 P-384，正是为这个复合算法铺路**——composite 方案需要 P-384 这一半。

另外 FreeBSD 也在同一天跟进（审查 D62364），把这套偏好提前合入 main，理由就是「提前发现广泛发布前的问题」。有开发者在评论里点出关键的现实约束：**GitHub 等大量服务还不支持 `mldsa44-ed25519`，所以现阶段默认用 `ecdsa-sha2-nistp384` 更实际。**

## 三、必须说清楚：这不是「Ed25519 已被破解」的定论

这点非常重要，我不想让读者带着错误结论离开。

- **NSA 至今没有点名任何受影响的具体算法**，公告同时声明这些发现「不构成迫在眉睫且广泛的威胁」；
- Valsorda 明确说他的解读是「**字里行间的推断**」（reading between the lines），是假设，不是确认；他在 Bluesky 上坚持这个判断，但也承认这是推断；
- Bruce Schneier 说他从「可靠消息源」听说 P-256 被破，但同样不知道细节；
- Hacker News 上有力反驳：**P-256 早在 2015/2016 年从 Suite B 迁到 CNSA 时就被 NSS 弃用了**，那份「可疑算法清单」十年来一直如此——拿一份旧清单推断「今天出了新漏洞」，可能读过头了。Adam Back 也把它称为「以讹传讹的误读」。

所以更准确的说法是：**在一份官方公告暗示 256 位曲线可能有问题、且没有任何机构否认的背景下，OpenSSH 选择了保守 sidestep——默认跳到 P-384，并把后量子方案顶上来。** 这是风险管理，不是「Ed25519 完蛋了」的宣判。

commit 本身也完全没提原因。把所有因果写死在「NSA 公告导致 OpenSSH 改默认」上，是推测；但两者在时间上先后脚发生、且方向与公告建议高度一致，这个关联值得写出来。

## 四、对用户实际操作的影响

**1）只影响新生成的密钥。** 已有密钥文件一个字节都不动。你现有的 Ed25519 密钥照常能用，不用连夜更换——但如果你想遵循新的安全基线，可以主动轮换。

**2）想继续用 Ed25519，仍然可以显式指定：** `ssh-keygen -t ed25519`。没有禁止，只是不再是默认。

**3）想上前量子：** 升级到 OpenSSH 10.6+，显式生成 `ssh-mldsa44-ed25519` 密钥（`ssh-keygen -t ssh-mldsa44-ed25519`）。但记住 Valsorda 的提醒——**连接两端都得支持这个算法**，GitHub 之类的大量服务目前还不行，所以 P-384 是现实中的过渡选择。

**4）服务器主机密钥同理。** 之前 NixOS 26.11 已经默认生成 ML-DSA 44/Ed25519 混合主机密钥；OpenBSD/OpenSSH 现在把签名偏好也往这个方向调。整个生态在往「经典 + 后量子」双保险迁移。

## 五、一点判断

这个 commit 是个很有意思的样本：**两行代码，背后是密码学、政府政策、行业惯性和工程现实的多方角力。**

它反映的不是「某个算法突然不能用了」，而是一个趋势的加速——本号最近连续写的 NSA 迁后量子、WireGuard 作者的 PSK 过渡、NixOS 默认后量子主机密钥，加上这次 OpenSSH 改默认，**后量子迁移正在从「密码学圈议题」变成「操作系统和工具的默认配置」**。

对用户来说，最实际的动作不是恐慌，而是三件事：**知道自己的 SSH 密钥是什么类型、确保 OpenSSH 版本够新、在两端都支持时逐步换用混合算法**。Valsorda 那句话最实在——照例，确保你还能更新。

## 参考链接

- OpenSSH commit 5b63da2：https://github.com/openssh/openssh-portable/commit/5b63da24d393ec5f08ec4371e09b692fc86587a8
- 签名偏好 commit（OpenBSD 1bccee5e）：https://github.com/openbsd/src/commit/1bccee5e7a382a99997a04d141bf4914b39520ba
- composite ML-DSA 87/P-384 支持（fc6f2653）：https://github.com/openssh/openssh-portable/commit/fc6f265302adcbf88c5b4273e9cc9f4e5f81ab94
- Filippo Valsorda 解读：https://words.filippo.io/nsa-advisory/
- Hacker News 讨论：https://news.ycombinator.com/item?id=50772977
- FreeBSD 审查 D62364：https://reviews.freebsd.org/D62364
