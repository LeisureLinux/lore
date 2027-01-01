---
title: "NTP 怎么对齐时间：四个时间戳、stratum，和 2027 年要废掉的闰秒"
date: 2026-12-31
slug: ntp-clock-sync-leap-second-abolished
category: 网络/基础设施
author: FreeLAMP.com
original_source: "一手核对：Sandeep Belgavi 的科普原文 [How NTP Clock Synchronization Works: Stratum, Offset, Slewing](https://aicassindra.com/blogs/networking/net_ntp.html)（Belgavi.AI Lab，2026-07-09）；NTPv4 规范 RFC 5905（2010，更新于 RFC 7822/8573/9109/9748/9769）；NTS 规范 RFC 8915（2020）；NTP 最佳实践 RFC 8633（2019）；Linux 内核 [include/linux/timex.h](https://github.com/torvalds/linux/blob/master/include/linux/timex.h)（MAXPHASE / MAXFREQ）与 kernel/time/ntp.c；chrony 官方文档（makestep / maxslewrate / poll 间隔）；BIPM [CGPM 第 28 届大会 Resolution 5 (2026)](https://www.bipm.org/en/cgpm-2026/resolution-5) 与 IERS Bulletin C。"
description: "从一篇 NTP 科普出发，把机制补到能落地的深度：NTP 用四个时间戳 T1–T4 算往返延迟 δ=(T4−T1)−(T3−T2) 与时钟偏差 θ=((T2−T1)+(T3−T4))/2，靠「来回延迟大致对称」这个假设；不对称与抖动靠 clock filter（多次采样取最小延迟样本）与 RFC 5905 的 select/cluster/combine 阶段处理。stratum 层级：0 为参考钟（原子钟/GPS），1 直接连着参考钟，往下是树。时钟纪律（discipline）里 slewing 与 step 的区别：Linux 内核把 adjtimex 的 slew 上限写死为 ±500 ppm（MAXFREQ 500000 ns/s）与 500 ms 最大相位（MAXPHASE），超过就得 step——这就是为什么「大偏移只能跳」。精度阶梯：NTP 毫秒、chrony 在局域网可到亚毫秒、PTP 用硬件时间戳到亚微秒、TrueTime 把「时间」还变成区间。安全：NTP 本身可被伪造，NTS（RFC 8915）做认证，RFC 8633 是最佳实践。最后是 2026 年的硬新闻：CGPM 第 28 届大会 10 月 15 日通过 Resolution 5，UTC 连续化于 2027-05-20 生效，|UT1−UTC| 上限放宽到 3600 秒——闰秒（含从未发生过的负闰秒）就此退场，软件里那套 smear 逻辑也要跟着退役。"
published: true
---

# NTP 怎么对齐时间：四个时间戳、stratum，和 2027 年要废掉的闰秒

> 一手核对：[Belgavi.AI Lab 的科普原文](https://aicassindra.com/blogs/networking/net_ntp.html)（2026-07-09）、RFC 5905、Linux 内核 `include/linux/timex.h`、chrony 文档、CGPM 第 28 届大会 Resolution 5 (2026)、IERS Bulletin C。

**这篇科普讲的三件事——stratum、offset、slewing——是对的，也是 NTP 的骨架。** 但要把它们讲圆，得补上三个更重要的问题：

1. **offset 到底怎么算出来的？**（那句「假设对称」一句话带过，但公式和假设的失效方式才是重点）
2. **为什么 Linux 只能「慢慢调」而不能「直接改」？**（因为内核里就写着两个上限）
3. **闰秒没了这件事，对 NTP 意味着什么？**（这是 2026 年的新消息，原文写于 7 月，还没赶上）

## 一、四个时间戳，和一个「对称」的假设

客户端要同步，必须知道自己的钟和服务器差多少（**offset**）。但网络有延迟——你收到服务器的时间时，那时间已经「旧」了。

**NTP 的办法是让两边各记两个时间：**

| 时间 | 谁记的 | 含义 |
|---|---|---|
| **T1** | 客户端 | 发出请求的时刻 |
| **T2** | 服务器 | 收到请求的时刻 |
| **T3** | 服务器 | 发出回复的时刻 |
| **T4** | 客户端 | 收到回复的时刻 |

**两个公式（RFC 5905 的定义）：**

```
round-trip delay  δ = (T4 − T1) − (T3 − T2)
clock offset      θ = ((T2 − T1) + (T3 − T4)) / 2
```

**δ 就是「回程时间减服务器处理时间」**，剩下全是网络；**θ 假设去程和回程各占一半**——所以公式里是除以 2。

**这个「对称假设」是整个协议唯一脆弱的地方。** 如果去程 40 ms、回程 10 ms，算出来的 θ 就偏了 15 ms。**NTP 对此的应对有两条：**

- **clock filter**：**不是采一次就算**，而是多次采样，**挑往返延迟最小的那个样本**——因为延迟越小，不对称的空间越小。原文说的「拒掉坏样本」就是这一步。
- **RFC 5905 的多阶段算法**：**clock filter → select（多源交叉，找出可靠的）→ cluster（剔除离群的）→ combine（加权合并）→ discipline（调整时钟）**。**你要是见过 `chronyc tracking` 里的 offset/`root delay`，那是这条流水线的输出。**

## 二、stratum：为什么它是一个树

| stratum | 是什么 |
|---|---|
| **0** | **参考钟**——原子钟、GPS、无线电授时。它不是「服务器」，是「时间源」 |
| **1** | 直接连着参考钟的服务器 |
| **2** | 从 stratum 1 同步的服务器 |
| …… | 往下是树 |

**stratum 不过 15/16 也是有原因的**：**每跳一次都会引入误差**，层数越多精度越差，而且**层级也用来防环**（A 跟 B、B 跟 A）。

**每个高 stratum 的服务器都同时在给下游提供「它的不确定度」（root distance）**——下游据此判断该信谁。**这也解释了为什么你该配多个源**：不是「为了快」，是**为了能交叉验证——只有一个源时，你没有任何东西可以拿来自证它是不是错的。**

## 三、为什么是「slew」不是「step」：**内核材料说了算**

原文讲得很清楚：**直接跳时间（step）会让时间倒退或跳空**，于是——

- **时间戳乱序**（日志里的先后对不上）
- **持续时间变负数**（测到的耗时是负的）
- **基于时间的逻辑炸掉**

**所以 NTP 是「调速不只是调值」**：把时钟的**速率**调快或调慢一点，让它自己追上（**slew**）。

**但这事不是 ntpd/chrony 说了算——上限写在内核里。** Linux `include/linux/timex.h`：

```c
#define MAXPHASE 500000000L  /* max phase error (ns) —— 500 ms */
#define MAXFREQ  500000      /* max frequency error (ns/s) —— 500 ppm */
```

**两句话：**

1. **内核允许你调的频率是 ±500 ppm**（也就是一天最多修正约 43 秒的偏差）；
2. **单靠 slew 能纠正的相位偏差上限是 500 ms**（`MAXPHASE`）。

**超过 500 ms 怎么办？** **只能 step。** 而**chrony 的 `makestep` 就是管这个的**：只在启动后的头几次更新里、且偏差大于阈值时才允许跳（文档示例 `makestep 0.1 3`）；**运行久了绝不许跳**。**这就是「主板电池没电、时钟差了一小时」的场景要下手动的命令的原因。**

## 四、精度阶梯：NTP / PTP / TrueTime 各解决什么问题

| 方案 | 典型精度 | 怎么做到 |
|---|---|---|
| **NTP（公网）** | 毫秒~几十毫秒 | 软件时间戳 + 多次采样过滤 |
| **NTP（局域网 / chrony 硬件时间戳）** | 亚毫秒~几十微秒 | 网卡硬件时间戳、更好的滤波 |
| **PTP（IEEE 1588）** | 亚微秒~纳秒 | **硬件时间戳** + 交换机/网卡的硬件辅助，逐跳校正 |
| **TrueTime（Spanner）** | 明说「不确定度」 | **不是给你一个时刻，是给你一个区间** |

**TrueTime 那一条是思路上的分水岭**：**与其假装时钟是准的，不如明确说「现在是 [X, Y] 之间」**——然后**用这个不确定性去做一致性决策**（比如等这个区间过去再定序）。

**而最新的一次 NTP 精度改进其实在 RFC 上**：**RFC 9769「NTP 交织模式」（2025 年 5 月）**——让服务器可以等到真正把包发出去之后再填发送时间戳，从而去掉网卡/内核的发送延迟不确定性。**这是 NTP 出现以来少见的精度更新。**

## 五、安全：时间是一个可被伪造的信任根

**为什么 NTP 值得当成攻击面看：**

- **明文 UDP 123，无认证**——中间人可以改时间戳
- **时间倒退能做很多事**：**让过期的证书重新「有效」**、让 token 不过期、**造成日志证据错乱**
- **NTP 反射放大**（`monlist` 那类查询历史上被打成 DDoS 放大器）

**对策有三层：**

| 机制 | 内容 |
|---|---|
| **NTS（RFC 8915，2020）** | **Network Time Security**：先用 TLS 做密钥交换，再给 NTP 包加三种扩展字段做认证——**防伪造、防重放** |
| **RFC 8573 的 MAC** | 对称密钥的消息认证码（要预共享密钥，规模上不如 NTS） |
| **RFC 8633（BCP 对比）** | NTP 最佳实践：多源、别信单一服务器、注意远端的 stratum 与 root distance 等 |

**NTS 解决的痛点很实际**：原文说的「攻击者把时钟拨回去，让过期证书被接受」——**在公共 NTP 上这真的不需要任何特技。** 现在 chrony 和 ntpd 都支持 NTS。

## 六、**2026 年的硬新闻：闰秒要被废掉了**

原文写于 2026 年 7 月，那时「闰秒怎么 smear」还是标配话题。**但 10 月 15 日，CGPM 第 28 届大会通过了 Resolution 5（2026）——废掉闰秒。**

| 项 | 内容 |
|---|---|
| 决定 | **UTC 连续化，2027-05-20 起生效** |
| | `|UT1−UTC|` 上限从不小于 0.9 秒**放宽到 3600 秒（1 小时）** |
| 影响 | **闰秒（含从未发生过、被评估为高风险「负闰秒」）不再引入**；**IERS 的 Bulletin C 公告机制在 2028 年 1 月后停止**（IERS 的公告文本已预告 2028 年 1 月为最后一期） |
| 为什么 | 估到 2035 年**负闰秒**概率升到 30%；**从未实施过**，被认为对关键基础设施风险很高；**准备成本量级与千年虫相当** |

**这对 NTP 的实际影响：**

- **那套「leap smear」（把 1 秒摊到几小时里慢慢加）可以退役了**——Google、AWS 等各家 smear 方式不一致造成的**跨系统时间不一致**也会消失
- **23:59:60 这个「不存在的秒」** 不再出现 → **依赖它的解析、日志、调度逻辑可以拆掉**
- **但过渡期要小心**：**2027-05-20 之后 IERS 还在发 Bulletin C 到 2028 年 1 月**，软件得知道「不会再有了」而不是「一直没来」。

## 七、运维该盯的三件事

```bash
chronyc tracking          # 看 offset / drift / root distance / leap status
chronyc sources -v        # 每个源的开销与可达性（^ * + - 之类标记）
chronyc sourcestats -v    # 每个源的偏移估计与残差
timedatectl show-timesync # systemd-timesyncd 视角
```

**三件事比命令行更重要：**

1. **至少两个、最好三个以上的源**（多源才能交叉验证；只有一个源时你无从判断谁错）
2. **盯 offset 与 drift 的趋势**，而不只是「同步成功没成功」——`chronyc tracking` 的 offset 一直在几十毫秒跳，说明网络/负载有问题，而不是「已经在同步了」
3. **在虚拟化/容器里要格外小心**：guest 时钟受宿主机调度影响（`kvm-clock`、`hv_clock`），**容器共用宿主机时钟却没有权限调**——**别在容器里跑 NTP 客户端**，在宿主机同步一次

## 我的判断

**这篇科普的价值在于「选对了三件事」**：**offset/delay 的四个时间戳、stratum 的层级、以及 slew 而不是 step**。这三件事是 NTP 的全部骨架，作者讲得清楚、不绕。

**但要把这套东西讲透，还差三块（我补上了）：**

1. **公式与它的脆弱点**：`θ=((T2−T1)+(T3−T4))/2` 背后是「来回对称」假设，**NTP 的全部工程质量都花在怎么在假设不成立时活下来**（最小延迟采样、多源交叉、cluster）。
2. **内核限定的两个数字**：**±500 ppm 的频率调整 + 500 ms 的相位上限**——**这不是实现选择，是内核写死的**，也是「为什么要 step」「为什么 chrony makestep」的根本原因。
3. **闰秒真要退场了。** 原文还在教「smear 怎么避免不连续」，**而 2027-05-20 之后 UTC 是连续的**——**一套为天文学妥协了几十年的机制，在 2026 年 10 月被投票关掉**（代价是 `|UT1−UTC|` 放宽到 1 小时）。

**最后一句给运维**：**NTP 的故障里，「同步失败」占少数，「同步到一个错的时间」才要命。** 因为看门狗只看 `timedatectl` 的 `synchronized: yes` 是看不出时间对不对的——**要给偏移量本身加告警。**

## 参考

- [How NTP Clock Synchronization Works: Stratum, Offset, Slewing](https://aicassindra.com/blogs/networking/net_ntp.html)（Sandeep Belgavi，Belgavi.AI Lab，2026-07-09）
- **RFC 5905**：NTPv4 规范（2010，更新于 RFC 7822 / 8573 / 9109 / 9748 / 9769）；**RFC 9769**：NTP Interleaved Modes（2025-05）
- **RFC 8915**：Network Time Security for NTP（2020）；**RFC 8633**：NTP 最佳实践（2019）；RFC 8573：NTP MAC
- Linux 内核 [`include/linux/timex.h`](https://github.com/torvalds/linux/blob/master/include/linux/timex.h)：`MAXPHASE 500000000L`（500 ms）、`MAXFREQ 500000`（500 ppm）
- chrony 文档：`makestep`（启动时按阈值跳）、`maxslewrate`、`minpoll/maxpoll`（默认 2^6=64s，最大 2^24）
- **BIPM [CGPM 第 28 届大会 Resolution 5 (2026)](https://www.bipm.org/en/cgpm-2026/resolution-5)**：UTC 连续化 2027-05-20 生效，`|UT1−UTC|` 上限 3600 秒
- IERS Bulletin C 系列（公告闰秒与否；2028 年 1 月后停止发布）
