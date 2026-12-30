---
title: "MD5 与 SHA-1 首次同时碰撞：16 核 CPU 20 秒"
date: 2026-12-29
slug: md5-sha1-first-simultaneous-collision
category: 安全/密码学
author: FreeLAMP.com
original_source: "一手核对：Kevin P. Dyer 仓库 [kpdyer/dualcoll](https://github.com/kpdyer/dualcoll)（2026-12-29 创建，MIT，C++17 实现 + Python verifier）与论文 [The First Collisions for MD5 + SHA-1 and MD5 + SHA-0](https://kpdyer.com/publications/dualcoll.pdf)（10 页）；我自己 clone 仓库跑了 md5sum / sha1sum / sha256sum 与仓库自带 scripts/verify.py --no-poppler 复核；历史对照 SHAttered（Stevens 等，2017，2^63.1 次压缩、约 6500 CPU 年 + 100 GPU 年）、Joux 2004、Mendel-Rechberger-Schläffer 2009、Leurent-Peyrin 2020「Shambles」；TLS 1.0/1.1 的 MD5‖SHA-1 组合见 RFC 2246 / 4346，RFC 8996 已弃用。"
description: "2026-12-29 Kevin P. Dyer 开源 dualcoll 并发表论文：首次构造出同时碰撞 MD5 与 SHA-1（以及 MD5 与 SHA-0）的消息对。方法是从一个「等长、64 字节对齐、全状态」的 SHA-1 碰撞出发（可直接用 2017 年 SHAttered 的 PDF），其后只追加两文件相同的字节以保持 SHA-1 状态一致，再用约 50 个共享的 near-collision 块把 MD5 的 128 位状态差逐步抵消——每块用 SAT 求解器把两条 MD5 运行对齐到「只有每个 32 位字的最高位不同」（den Boer–Bosselaers 差异），再用 message tunneling 扫自由位凑出目标输出差，利用 32 位加法可交换性按任意顺序匹配，总开销 2^31.5–2^33.2 次 MD5 求值 + Round-1 SAT 约 5 秒（16 核）。实测：把 SHAttered 的 PDF 扩成双碰撞 <20 秒（16 核）、保持 PDF 有效、无需新的 SHA-1 碰撞搜索；从零生成 MD5‖SHA-0 碰撞 PDF 101.56 秒；构造 1,024 个文件共享同一 MD5 与 SHA-0 的 multicollision（10 级链，600.75 秒）。作者本人核验：两份拓展后 PDF 各 425,989 字节、仅 62 字节不同（偏移 192–319），MD5 同为 c6317e426addbf1f79bf61c6592181d3、SHA-1 同为 35ca5d2ca22fef807617505a0d627f77dd2b7323、SHA-256 不同；仓库自带 verifier 6 组碰撞对 + 1024 条 multicollision 全部 PASS。意义：TLS 1.0/1.1 用 MD5‖SHA-1 拼接做「双保险」的思路在实战上被证明失效；但攻击在线 TLS 会话仍需一次全新的 chosen-prefix SHA-1 碰撞且要留出共享后缀空间，SHA-256 不受影响。"
published: true
---

# MD5 与 SHA-1 首次同时碰撞：16 核 CPU 20 秒

> 一手核对：[kpdyer/dualcoll](https://github.com/kpdyer/dualcoll)（代码，MIT）、[论文 PDF](https://kpdyer.com/publications/dualcoll.pdf)（10 页）。**我把仓库 clone 下来自己算了一遍哈希，也跑了它自带的 verifier。**

**结论：两套早已各自被判死刑的哈希，第一次被同一对文件同时撞上——而且把 2017 年那对 SHAttered PDF 升级成「双碰撞」，在 16 个 CPU 核上不到 20 秒。**

作者 **Kevin P. Dyer**，2026 年 12 月 29 日开源代码并挂出论文：《**The First Collisions for MD5 + SHA-1 and MD5 + SHA-0**》。

## 一、我自己的复核（不是转述论文）

```console
$ md5sum  shattered-md5-1.pdf shattered-md5-2.pdf
c6317e426addbf1f79bf61c6592181d3  shattered-md5-1.pdf
c6317e426addbf1f79bf61c6592181d3  shattered-md5-2.pdf
$ sha1sum shattered-md5-1.pdf shattered-md5-2.pdf
35ca5d2ca22fef807617505a0d627f77dd2b7323  shattered-md5-1.pdf
35ca5d2ca22fef807617505a0d627f77dd2b7323  shattered-md5-2.pdf
$ sha256sum …   # 两个不同的值
```

| 项 | 结果 |
|---|---|
| 文件大小 | 各 **425,989 字节** |
| 差异字节数 | **62 字节**，全部落在偏移 **192–319** 之间 |
| MD5 | **相同**（`c6317e42…`） |
| SHA-1 | **相同**（`35ca5d2c…`） |
| SHA-256 | **不同** |

再跑仓库自带的验证脚本：

```console
$ python3 -B scripts/verify.py --no-poppler
PASS md5-sha0-pdfs             (191,180 B,  34 diff B) | MD5 5e7eea7b… | SHA0 7b601756…
PASS md5-sha1-shattered-pdfs   (425,989 B,  62 diff B) | MD5 c6317e42… | SHA1 35ca5d2c…
PASS md5-sha1-shattered-prefix (  3,968 B,  62 diff B) | MD5 1a6ca474… | SHA1 0ebc8a96…
PASS md5-sha1-shambles         (  4,864 B, 331 diff B) | MD5 80a44112… | SHA1 7ae6e2a6…
PASS md5-sha0-joux2004         (  3,328 B,  74 diff B) | MD5 990b17c6… | SHA0 e91e1f70…
PASS md5-sha0-wyy2005          (  3,712 B,  23 diff B) | MD5 e971c5d2… | SHA0 8df7a455…
PASS md5-sha0-multicollision   ( 34,048 B x 1,024) | MD5 70d820fc… | SHA0 7bd0d993… | 1,024 unique SHA-256
Verified all 6 checked-in collision pairs and the 1,024-message multicollision.
```

**六组碰撞对 + 1,024 条 multicollision 全过。**（`md5-sha0-pdfs` 那对是 MD5 + **SHA-0**，不是 SHA-1——SHA-0 的碰撞不蕴含 SHA-1 碰撞，两者消息调度差一个旋转。）

## 二、为什么以前做不到，而他做到了

**先说为什么天真做法不行。**

想「先拿现成的 SHA-1 碰撞，再套 MD5 碰撞」是行不通的：

> **标准 MD5 碰撞攻击会把不同的字节放进两个文件（ΔB ≠ 0）。而 SHA-1 已经撞平的状态，一旦两个文件再次分叉就立刻重新分开——SHA-1 碰撞就丢了。**

**要保住 SHA-1，从那之后两个文件只能追加「完全相同」的字节（ΔB = 0）。** 论文里把这类叫 **identical-suffix（type-3）碰撞**：**差值只能从状态里出，不能从消息里出。**

**所以他要解决的是一个纯状态问题**：MD5 此刻还是两个不同的 128 位状态，**你得只用「两文件完全相同的块」把这个差消掉。**

### 思路：约 50 个共享块，一点一点把差距磨平

MD5 的状态是四个 32 位字，每个块算完**把压缩输出加到状态上**（Davies–Meyer feed-forward，模 2³²）：

- 每追加一个**共享**块，**它给两个状态各加一份输出 → 状态差 = 旧差 +（两份压缩输出之差）**
- 一个块就消掉任意 128 位差？**做不到**
- **那就分 ~50 个共享块，一块消一部分**

**每个块怎么造**：

1. **用 SAT 求解器**（Mironov & Zhang 2006；Biere 等 2020）把两条 MD5 运行对齐到**只有每个 32 位字的最高位不同**——这是 **den Boer–Bosselaers（1994）**发现的 2³¹ 差分，**在 ΔB=0 下能自我传播**
2. 其他位留着当「自由位」，**用 message tunneling（Klíma 2006）扫这些自由位**，直到该块产生我们还需要的那一份输出差
3. **因为 32 位加法可交换，这些目标差可以按任意顺序去配**

**总代价**：**`2^31.5` 到 `2^33.2` 次 MD5 求值**，加上 **Round-1 SAT 约 5 秒（16 核）**。

### 和以往理论攻击的对比（论文表格）

| 对 `MD5‖SHA-1`（或 SHA-0）的攻击 | 需要多少个 SHA 碰撞 | MD5 工作量 | 状态 |
|---|---|---|---|
| 理想 288 位哈希生日界 | — | 2¹⁴⁴ 组合 | 不可行 |
| Joux (2004) / Leurent & Peyrin (2020) | **64 个全新链式碰撞**（SHA-1 约 2^67.2） | 2⁶⁴ 次求值 | **未实施**（集群级） |
| Mendel / Rechberger / Schläffer (2009) | ~60 个全新链式碰撞（约 2^67.1） | 2^60.19 次求值 | **未实施**（集群级） |
| **本文** | **1 个全状态碰撞（可复用，比如 SHAttered）** | **2^31.5 – 2^33.2 次 + Round-1 SAT** | **Practical** |

**关键差别在第一列：别人要 60 几个「全新」碰撞，他只要 1 个——而且可以是你手上现成的那个。**

## 三、三个结果

| 结果 | 数据 |
|---|---|
| **把已发表的 SHA-1 / SHA-0 碰撞对升级成双碰撞** | 包括**完整的 2017 SHAttered PDF**；**<20 秒**（16 核 CPU）；**PDF 仍然有效**；**不需要做新的 SHA-1 碰撞搜索** |
| **从零生成 MD5‖SHA-0 的碰撞 PDF** | **101.56 秒**（16 核、无 GPU），两份各 191 KB；用「JPEG 注释长度跳变」把共享 MD5 后缀夹在 JPEG 流里，零尾随字节 |
| **Multicollision** | **1,024 个不同文件共享同一个 MD5 和同一个 SHA-0**（10 级链，600.75 秒，34 KB 一份） |

**升级的可不只 SHAttered**：论文把 2004 年 Joux 等人的那对、2005 年王旻/于红波/Yin 那对、2020 年 Leurent–Peyrin 的 **Shambles** chosen-prefix 对，**全都升级成了 MD5 碰撞。**

## 四、它被拿来打谁：TLS 1.0 / 1.1 的「双保险」

**早期对 MD5 的结构性弱点（den Boer–Bosselaers 1994；Dobbertin 1996）暴露之后，协议设计者把两个哈希拼起来用：**

> **TLS 1.0（RFC 2246）和 TLS 1.1（RFC 4346）在握手与签名的哈希里把 MD5 和 SHA-1 并排放——`MD5(handshake)‖SHA1(handshake)`**（注意：是**拼接**这个组合器；TLS 1.0/1.1 的 PRF 是另一套 XOR 结构，不是同一回事）

**当时的想法是**：**就算一个崩了，攻击者也没法同时构造出一个在两边都撞上的输入。**

**这个想法在 2026 年 12 月 29 日之后不再成立。** **而 TLS 1.0/1.1 早已被 RFC 8996（2021）正式弃用**——现在还在用这套组合的系统，本来就该退役了。

### ⚠️ 但别慌：它不能直接打在线会话

**这点作者自己写在论文和 README 里，必须照抄：**

> **在线 TLS 会话的握手摘要里掺了新鲜的随机 nonce。** 要撞活会话，**仍然需要先做一次全新的 chosen-prefix SHA-1 碰撞，而且还得留出放共享后缀的空间**（`colliding a fresh SHA-1 prefix still requires one full-state SHA-1 collision first`）。

**换句话说：** 这次证明的是 **「组合器这个构造」输了**，不是 **「今天就能冒充某个 TLS 服务器」**。**而且 SHA-256 一点事没有**（密码学强度、以及它在你系统里的那些用法，都不受影响）。

**它也不能「伪造」一份你没参与生成的文件**：碰撞对里的两个文件**都是攻击者自己造出来（或从既有碰撞派生）的**——这是所有碰撞攻击固有的边界。

## 五、我的判断

**这是一篇「教科书级构造」的论文，而不是一个漏洞报告。** 三点值得记：

**1. 「双保险」这个直觉，在密码学上从来不是简单的加法。** 当年把 MD5 和 SHA-1 拼起来**是为了防「单个哈希崩」**——这个目标在 MD5 单独崩、SHA-1 单独崩之后仍然成立过 9 年。**但第二个前提是「没人能把两者同时撞上」，而这只在「你得做 60 几个链式碰撞（~2^67）」的距离上被当成安全。** **这个距离被压到 2^31.5——因为「可复用现成碰撞」这一招把 60 个全新碰撞降成了 1 个。** **组合器的强度取决于最便宜的那个同时碰撞，而不是两个哈希各自的强度。**

**2. 真正的技术难点是「ΔB = 0」这个约束，而不是 MD5 也不安全了。** MD5 碰撞 2004 年就有了；**难的是「我只准追加两文件完全相同的字节，还得把 128 位状态差磨掉」**——这需要 den Boer–Bosselaers 的 2³¹ 差分能**自我传播**、**SAT 求解器**把两条运行对齐到只剩最高位差、**message tunneling** 去扫自由位、以及**32 位加法可交换**才能按任意顺序配目标差。**这是把四五个 1990s–2000s 的老工具拼起来的一次胜利。**

**3. 成本这个数字值得单独说。** **20 秒、16 个 CPU 核、无 GPU。** 对比 SHAttered 自己：**2^63.1 次压缩、约 6500 CPU 年 + 100 GPU 年**。**「不可行」和「一杯咖啡时间」之间，隔的是 60 → 1 的算法洞察——不是算力增长。**

**行动项，三条，按优先级：**

1. **别再拿 MD5‖SHA-1 当「双保险」**：任何**自己设计**的校验方案里，双拼哈希的组合器**今天不再算数**（论文的结论对任何 `C(MD5(M), G(M))` 形式都成立）。
2. **迁移到 SHA-256 / SHA-3**（对**已有文件**做碰撞抵抗，**非 SHA-256 不可**）。**去重用 MD5 或 SHA-1、或两者一起用，都当成「对能构造双方文件的人无效」处理。**
3. **老协议退役**：**TLS 1.0/1.1（含那套 `MD5‖SHA1` 签名）已被 RFC 8996 弃用**——**还在用的，理由不再是「风险低」，而是「你还没动」。**

## 参考

- [kpdyer/dualcoll](https://github.com/kpdyer/dualcoll)：开源 C++17 实现 + Python 验证器（MIT，2026-12-29 创建），`examples/` 下 6 组碰撞对 + `chain_1024.json`
- [论文：The First Collisions for MD5 + SHA-1 and MD5 + SHA-0](https://kpdyer.com/publications/dualcoll.pdf)（Kevin P. Dyer，10 页；`paper/main.tex` 也在仓库里）
- SHAttered：Stevens、Bursztein、Karpman、Albertini、Markov，*The first collision for full SHA-1*（2017，2^63.1 次压缩），[shattered.io](https://shattered.io/)
- Joux (2004)；Mendel、Rechberger、Schläffer (2009)；Leurent、Peyrin，*SHA-1 is a Shambles*（USENIX Security 2020）
- den Boer & Bosselaers (1994)；Klíma，message tunneling (2006)；Mironov & Zhang (2006) SAT 辅助 MD5 碰撞
- TLS 1.0/1.1：RFC 2246 / RFC 4346；弃用：RFC 8996
