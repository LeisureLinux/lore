---
title: "x86-64 微架构等级对不上真实硬件：Lemire 提议 v2+/v3+/v4+"
date: 2026-12-09
slug: x86-64-levels-hardware-mismatch
category: 技术/解读
author: FreeLAMP.com
description: "解读 Daniel Lemire 2026-12-09 博客《The x86-64 levels do not match the hardware》。背景：2020 年 AMD、Intel、Red Hat、SUSE 在 x86-64 psABI 中约定四个微架构级别，GCC/LLVM 用 -march=x86-64-v2/v3/v4 支持；v1=SSE/SSE2/CMOV（2003 首批 x86-64）、v2=SSE3/SSSE3/SSE4.1/4.2/POPCNT/CMPXCHG16B（约 Nehalem 2008）、v3=AVX/AVX2/BMI1/BMI2/FMA/LZCNT/MOVBE/F16C（约 Haswell 2013）、v4=AVX-512 F/BW/CD/DQ/VL（约 Skylake-X 2017）；想法是发行版说「需要 v3」而非列一堆指令，RHEL 10 就要求 v3。Lemire 指出等级是错的、与人们真实拥有的硬件不匹配：v3 号称描述 Haswell，但 PCLMULQDQ（无进位乘法）与 AES 早在 2010 Westmere 就有、AMD 从 Bulldozer 就有，几乎所有 v3 CPU 都支持，却被排除在 v3 外——用 -march=x86-64-v3 编译时编译器不发 pclmulqdq/aesenc，代码不能用相应 intrinsics；而无进位乘法不只是密码学，simdjson 用它做「字符串内哪些字符」的 64 位掩码前缀 XOR（一次全 1 的无进位乘法）、也是快速 CRC32 的基础，于是「Haswell」二进制在每台有该指令的机器上都回退慢路径——v3 不是 Haswell，是从未存在过的处理器。v4 更糟：它定义为早期 AVX-512 子集（Skylake-X/SP 2017、Cascade Lake、Cooper Lake），这些芯片跑重 512 位指令会降频且结束后维持一段时间，编译器都知道——调优 skylake-avx512 时 GCC/LLVM 默认偏向 256 位向量；而真正让 AVX-512 好用的指令（VBMI/VBMI2、BITALG、VPOPCNTDQ、IFMA、VNNI、GFNI、VAES、VPCLMULQDQ）在 Ice Lake 及之后才来，AMD Zen4/5 频率惩罚可忽略。所以 v4 包含「你不想用 AVX-512」的早期芯片、又漏掉「值得用 AVX-512」的指令；simdjson 的 AVX-512 内核 icelake 要 VBMI2，在 Skylake-X 上它用 AVX2 haswell 内核，编译成 v4 毫无收益。Lemire 的修正方案是 v2+/v3+/v4+：v2+=v2+PCLMUL+AES（Westmere 2010，代价是排除 Nehalem 与禁用 AES 的低端 Pentium/Celeron）、v3+=v3+PCLMUL+AES（代价是排除少数移动版如 Core i3-4000M）、v4+=v4+一串 Ice Lake 指令（代价是排除 Skylake-X/Cascade/Cooper Lake，它们可全速跑 v3+ 二进制）；收益是覆盖 Ice Lake/Tiger Lake/Rocket Lake/Sapphire/Emerald/Granite Rapids 与 AMD Zen4/5，即今天大部分 AVX-512 硬件、且全是 AVX-512 明确划算的那部分。评论里有人指出 v2/v3 也漏掉只有 AVX 没有 AVX2 的 Sandy/Ivy Bridge（AVX 在图像缩放里有显著提速）、有人认为等级本就不该绑硬件（PCLMUL 编译器不会自动发）、也有人提议发 LLVM 字节码由 OS 按 CPU JIT（Lemire 回：可以自己重编，Gentoo 就这么干；David Fetter 提安全面）。判断：这是「抽象地图与真实领土」的经典错位——等级作为能力标签有价值，但当标签的名字暗示某代硬件、内容却与那代硬件不符时，就会系统性地让优化失效。"
published: true
---

编译 x86-64 程序时，你要决定编译器能用哪些指令：盯最老的 CPU，二进制到处能跑但用不上新特性；盯新 CPU，老机器上可能直接崩。

2020 年 AMD、Intel、Red Hat、SUSE 约定了四个**微架构级别**，进到 x86-64 psABI，GCC 和 LLVM 都支持 `-march=x86-64-v2`、`-v3`、`-v4`。想法很合理：发行版不用写「这个二进制需要 AVX2、BMI2、FMA、LZCNT」，只需说「需要 v3」——RHEL 10 就要求 v3。

但 Daniel Lemire 在 12 月 9 日的博客里指出一个尖锐的问题：**这些等级是错的，它们和人们真实拥有的硬件对不上。**

## 一、四个等级与它们的「大概对应」

| 等级 | 主要新增指令 | 大致对应 |
|------|-------------|---------|
| v1 | SSE、SSE2、CMOV | 第一批 x86-64（2003） |
| v2 | SSE3、SSSE3、SSE4.1/4.2、POPCNT、CMPXCHG16B | Intel Nehalem（2008） |
| v3 | AVX、AVX2、BMI1/2、FMA、LZCNT、MOVBE、F16C | Intel Haswell（2013） |
| v4 | AVX-512 F/BW/CD/DQ/VL | Intel Skylake-X（2017） |

问题就出在这个「大致对应」上。

## 二、v3 不是 Haswell，是个不存在的 CPU

Lemire 拿 v3 开刀：**v3 号称描述 Haswell，但 Haswell 支持的指令比 v3 定义的多了关键的两种**——无进位乘法（PCLMULQDQ）和 AES 指令。

事实上 Intel 在 **2010 年的 Westmere** 就同时加入了这两组指令，比 Haswell 早三年；AMD 从 Bulldozer 起就有。Lemire 说，**他不知道有任何一颗 v3 级别处理器是不带无进位乘法的**；AES 只在少数移动部件上缺席（比如 Core i3-4000M），但那些芯片仍然有无进位乘法。

然而 v3 **不包括它们**。用 `-march=x86-64-v3` 编译，编译器不会发 `pclmulqdq` 或 `aesenc`，代码不用额外 flag 就用不了对应 intrinsics。

**这不只是密码学的事。** 在 simdjson（Lemire 自己是作者之一）里，无进位乘法用来找出「哪些字符在字符串内部」——对 64 位掩码做一次「全 1 的无进位乘法」就得到前缀 XOR；它也是快速 CRC32 的基础。结果就是：**一个「Haswell」二进制，在每台实际有该指令的机器上都得走慢路径。**

他的结论很干脆：**v3 不是 Haswell，它是一颗从未存在过的处理器。**

## 三、v4 更糟：包含不该用的芯片，漏掉值得用的指令

v4 定义为最早的 AVX-512 子集：F、BW、CD、DQ、VL——这正是 **2017 年 Skylake-X / Skylake-SP** 及后继 Cascade Lake、Cooper Lake 提供的能力。

问题在于：**这批芯片有个已知的坑**。跑重的 512 位指令时，核心会降频，而且 512 位代码结束后还会把低频维持一段时间。如果程序只有一小部分用 AVX-512，可能反而让其余部分变慢。编译器作者都清楚这一点——**调优 `skylake-avx512` 时，GCC 和 LLVM 默认偏向 256 位向量**。

后来的芯片修好了这个问题：Intel **Ice Lake 及之后**频率惩罚很小；**AMD Zen 4 / Zen 5** 几乎可以忽略。而且正是这些后来的芯片带来了**让 AVX-512 真正好用的指令**：VBMI、VBMI2（字节置换、按字节/字 compress-expand）、BITALG、VPOPCNTDQ、IFMA、VNNI、GFNI、VAES、VPCLMULQDQ。

于是 v4 的错位是双向的：

- **它包含了「你大概率不想用 AVX-512」的早期芯片**；
- **又漏掉了「让 AVX-512 值得用」的那批指令**。

simdjson 的例子很直观：它的 AVX-512 内核 `icelake` 需要 VBMI2；在 Skylake-X 上它不用 AVX-512，而是用 AVX2 的 `haswell` 内核。所以**把 simdjson 编译成 v4，什么也得不到**。

## 四、Lemire 的修正：v2+、v3+、v4+

他的提议是给等级补上真实硬件本来就有的东西：

| 等级 | 定义 | 编译 flag | 对应处理器 |
|------|------|-----------|-----------|
| v2+ | v2 + PCLMUL + AES | `-march=x86-64-v2 -mpclmul -maes` | Intel Westmere（2010） |
| v3+ | v3 + PCLMUL + AES | `-march=x86-64-v3 -mpclmul -maes` | Intel Haswell（2013） |
| v4+ | v4 + VBMI/VBMI2/BITALG/VPOPCNTDQ/VNNI/IFMA/GFNI/VAES/VPCLMULQDQ | 一长串 `-m...` | Intel Ice Lake（2019） |

**你会失去什么**：

- v2+：排除 Nehalem 和少数禁用 AES 的低端 Pentium/Celeron——都是老机器了；
- v3+：排除少数移动版（如 Core i3-4000M）；
- v4+：排除 Skylake-X、Cascade Lake、Cooper Lake——而这些芯片本来就能全速跑 v3+ 二进制，甚至可能比跑 AVX-512 代码还快。

**你会得到什么**：v4+ 覆盖 Ice Lake、Tiger Lake、Rocket Lake、Sapphire Rapids、Emerald Rapids、Granite Rapids，以及 AMD Zen 4 和 Zen 5——**今天卖出的大部分 AVX-512 硬件，而且恰好是 AVX-512 明确划算的全部硬件**。

## 五、评论区的三个反驳值得记

博客下面有 5 条评论，其中三种意见很有代表性：

1. **Giraffe** 指出：v2/v3 也漏掉了 **Sandy Bridge 和 Ivy Bridge**——它们有 AVX 但没有 AVX2；在他的图像缩放代码里，AVX 在 Sandy Bridge 上有显著提速。也就是说「漏掉的指令」远不止 PCLMUL/AES，取决于你做什么；
2. **-.-** 认为等级**本来就不该和具体硬件严格绑定**——它只是「广泛能力」的标签、表示编译器能自动利用什么；像 PCLMUL 这种没有 intrinsics 编译器大概率不会自动发，所以不进 v3 有道理。而且 v2 的意义恰恰是「老」，排除老 CPU 不算 bug；
3. **Miroslav Pokorny** 提了个更激进的想法：编译成 LLVM 之类的字节码，由操作系统按实际 CPU 发射最优代码。Lemire 回答「你可以为自己的机器重新编译，Gentoo 和其他发行版就这么做，但有缺点」；David Fetter 则提醒这类提议总会撞上「攻击面」这堵墙——这正是 fat binary / JIT 路线长期没普及的原因。

这些反驳不是抬杠，它们说明了**「能力分级」这件事本身的张力**：分得太粗则优化失效，分得太细则等级数量爆炸，等于回到 `-march=native`。

## 判断

Lemire 这篇文章的价值，在于它点破了一个「抽象地图 ≠ 真实领土」的经典错位。

微架构级别作为**能力标签**是有价值的——它让发行版能用一句话描述二进制的门槛。但当**标签的名字暗示了某代硬件、内容却与那代硬件的真实能力不符**时，后果是系统性的：编译器被人为限制、优化被静默放弃、而用户根本不知道自己机器上那些指令一直闲置。

更微妙的是 v4 的教训：**「支持某指令集」不等于「应该用某指令集」**。早期 AVX-512 芯片有降频惩罚，编译器自己都选择不用 512 位向量——那么一个把它们标为「v4 达标」的分级，反而制造了误导。分级不仅要描述「能不能」，在理想情况下还得描述「值不值得」。

实用建议：

- 如果你在发布通用二进制、在意性能，别把 `-march=x86-64-v3/v4` 当成「覆盖 Haswell/Skylake-X 全部能力」——它不覆盖；
- 需要无进位乘法/AES 时，显式加 `-mpclmul -maes`，或者干脆按 Lemire 的 v+ 思路自己定义目标；
- 追求 AVX-512 的实际收益，得瞄 Ice Lake / Zen 4 那一代及以后的指令集（VBMI2 等），而不是早期的 F/BW/CD/DQ/VL；
- 真正想榨干机器的场景，`-march=native` 或像 Gentoo 那样按本机重建，仍然是最直接的路。

**等级是个有用的近似，但近似不是事实。** 当性能差个几倍时，这点「不精确」就不再是细节了。

## 参考链接

- 原文：https://lemire.me/blog/2026/12/09/the-x86-64-levels-do-not-match-the-hardware/
- 作者：Daniel Lemire
- x86-64 psABI（微架构级别定义）：https://gitlab.com/x86-psABIs/x86-64-ABI
