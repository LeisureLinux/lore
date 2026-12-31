---
title: "GNU Hurd Q3 季报：三种 init 系统，AI 只用来 debug"
date: 2026-12-30
slug: gnu-hurd-q3-2026-three-init-systems
category: 系统/开源
author: FreeLAMP.com
original_source: "一手核对：GNU Hurd 官方季报 [2026-q3](https://www.gnu.org/software/hurd/news/2026-q3.html)（2026-12-30 最后编辑，GFDL 1.2+）；Phoronix 报道 [GNU Hurd Begins Seeing AI Contributions, Hurd Now Runs On Three Different Init Systems](https://www.phoronix.com/news/GNU-Hurd-Q3-2026)（Michael Larabel，2026-12-30）。"
description: "GNU Hurd 2026 年第三季度季报（12-30 发布）要点：一、AI 贡献——有开发者往 Hurd 邮件列表发了 AI 贡献的补丁，Hurd 还没有正式成文的 AI 政策，但贡献者应当知道 Samuel 不会合并实质性的 AI 代码；不过有几位开发者用 AI 调试代码，包括 SMP 代码。二、Hurd 现在跑在三种 init 系统上：Debian GNU/Hurd 用 sysvinit，Guix Hurd 用 GNU Shepherd，Gentoo Hurd 用 OpenRC；官方推荐新手用 Debian GNU/Hurd（包最多，有 X、Xfce、i3、icewm）。三、技术进展：GNU Mach 在 QEMU 上跑起 riscv64，后来还上了真机（StarFive JH7110）；MIG 的「typed IPC」讨论（Apple 的 MiG 是 untyped）；partfs 翻译器定稿；ext3/4fs 一堆可靠性修（含两个死锁）；rumpkernel bounce buffer；Mach 加 multiboot2；UEFI 支持在路上；pflocal 改完能跑 nginx；lwip 补 dhcpcd 兼容；有人在做 nscd 以让 Guix 可用；Hurd 的 Haskell 构建失败只在一台构建机上复现，尚未解决。"
published: true
---

# GNU Hurd Q3 季报：三种 init 系统，AI 只用来 debug

> 一手核对：[GNU Hurd 2026-q3 季报](https://www.gnu.org/software/hurd/news/2026-q3.html)（2026-12-30 最后编辑）、[Phoronix 报道](https://www.phoronix.com/news/GNU-Hurd-Q3-2026)（Michael Larabel，2026-12-30）。

**12 月 30 日，GNU Hurd 发了 2026 年第三季度的季报（他们自称 "Qoth"）。** 两条最容易被引用、也最值得单独看的：

**① Hurd 现在跑在三种不同的 init 系统上；② 收到了 AI 贡献的补丁，但规矩很清楚——实质性的 AI 代码不合并，AI 用来 debug 可以。**

## 一、AI：**代码拒收，调试欢迎**

**季报原文的意思把这条界线划得很清楚：**

> 本季度有开发者往 Hurd 的邮件列表发了**一些 AI 贡献的补丁**。**Hurd 还没有正式成文的 AI 政策**，但贡献者应当注意：**Samuel 不会合并实质性的 AI 贡献代码**。不过要提到，**有几位开发者用 AI 调过一些代码，包括我们的 SMP 代码。**

**拆开看就是三句话：**

| 项 | 态度 |
|---|---|
| **AI 写的代码（实质部分）** | **不合并** |
| **AI 帮忙 debug**（包括 SMP 这种硬骨头） | **有人这么干，而且被季报记了一笔** |
| **正式政策** | **还没写**——现在是「维护者（Samuel Thibault）的口头规矩」 |

**这条尺度值得记**：**它比「全面禁止」宽松，比「照单全收」严格**——**不拒绝你拿 AI 找问题，但要求提交到主干的东西是人的责任。**

## 二、三种 init 系统：**这算是一个小里程碑**

> 感谢 Gentoo 那边有才华的开发者们，**Hurd 现在跑在三种不同的 init 系统上**：
>
> - **Debian GNU/Hurd —— sysvinit**
> - **Guix Hurd —— GNU Shepherd**
> - **Gentoo Hurd —— OpenRC**

**对一个以「服务端架构长期没落地」著称的项目，能同时被三条发行版路线各自接住，是件不小的事。** 而且季报还给了明确的新手建议：

> **推荐新用户用 Debian GNU/Hurd**，因为它包最多——**包括 X、Xfce、i3、icewm 等等。**

**另有 Alpine 路线**：Joshua Branson 补了一页 Hurd Alpine wiki，记录 Sergey Bugaev 的 Alpine 移植——**「此后没投入太多开发精力，但任何人欢迎复活它」。**

## 三、架构上最有意思的一段：**MIG 的 typed IPC**

**这是技术读者最该看的：**

> Sergey 和 Damien 就 **MIG 的一个新特性「typed IPC」** 有场有意思的讨论。**Apple 那版 MiG 用的是 untyped MiG——内核不解析消息。** Sergey 深挖了细节。**基本上，GNU Hurd 现在完全在用 typed IPC。**

**季报给了两段 C 结构对照（我按原文的意思转述）：**

**typed IPC（Hurd 走的路）**：消息里带 `mach_msg_type_t`，**内核会解析类型、大小、数量，还会翻译 OOL（out-of-line）内存与端口**。

```c
struct {
    mach_msg_header_t head;
    mach_msg_type_t count_type;   /* 内核检查类型/大小/数量 */
    int count;
    mach_msg_type_t data_type;    /* 内核翻译 OOL 内存 / 端口 */
    vm_offset_t data;
} msg;
```

**untyped MiG（Apple 走的路）**：内核**尽量少解析**。

```c
struct {
    mach_msg_header_t head;
    /* 只有带端口或 OOL 区域时才有可选的 mach_msg_body_t */
    int count;          /* 内核看不懂 */
    char data[64];      /* 未解析的原始负载 */
} msg;
```

**为什么这事有意思**：**typed IPC 把「消息长什么样」的校验交给了内核**——更安全、更可验证，**代价是内核要知道每一位的格式**。**Apple 那边选了让内核当搬运工、把语义留给两端。** Hurd 明确站在前者。

## 四、其余进展（按人归拢）

### GNU Mach / 硬件支持

| 人 | 进展 |
|---|---|
| **Hakan Candar** | **GNU Mach 在 QEMU 上跑起 riscv64**；随后又报**在真 riscv64 硬件上启动成功（StarFive JH7110 SoC）** |
| **Michael Kelly** | 给 Mach 写了**相当大一套 multiboot2 支持的 RFC 补丁系列**，Samuel「很快合了」；同时在做 **UEFI 支持** |
| **Damien Zammit** | **去掉 SMP 对 HPET 的依赖**；更新 `smbfs`；发现 Hurd 测试套件**根本没测 Xen 支持**，于是把可选启用的代码合了 |

**注意这组词的顺序**：**先 QEMU、再真机**——而且**是 RISC-V，不是 x86**。对一个还没完全跑通主流硬件的系统来说，这个顺序不太寻常，但很有 Hurd 风格。

### 文件系统与翻译器（translator，Hurd 的招牌机制）

| 人 | 进展 |
|---|---|
| **Mikhail Karpov** | **`partfs` 翻译器定稿**——现在你的磁盘分区要靠 `/dev/wd0s1…wd0s16` 硬编码进去，**以后可以动态显示**；他还修了一堆「没检查 `alloc` 返回值」和 `vm_*` 返回值的地方；另外发了一个 **overlayfs 翻译器的 RFC** |
| **Milos Nikic** | 给 journal 加边界检查；**和 Samuel 合了一大批让 ext3/4fs 更可靠的补丁，包括修掉两个死锁**；修了 `libports` 崩溃；加了简化 ext3/4fs journal 的 `libdiskfs` 补丁 |
| **Michael Kelly** | **rumpkernel** 的 DMA 层**加 bounce buffer 的支持合了**；还给上游 NetBSD 报了 rumpkernel 内存驱动的问题 |
| **Sergey / Donjuanplatinum** | `libfuse` 合了一个补丁（**加了 BPF filter 长度的边界检查**）；Sergey 还在做一个**更原生的 libfuse**（WIP） |
| **gfleury** | 改了 **`pflocal`——改完之后他能跑 `nginx` 了** |
| **Joan Lledó** | 几笔 **lwip** 补丁合了，为的是 **dhcpcd 兼容** |
| **David Bidner** | 两笔 **`pfinet`** 补丁合了，还修了个 vm bug |

**`partfs` 与 overlayfs 那两段是这一季最像「Hurd 本色」的东西**：**把「文件系统是什么」当成可组合的翻译器来实现。** 连 Guix 都想用 unionfs 来简化 Hurd 移植的代码量——而 Mikhail 提的 overlayfs 翻译器，是因为**Linux 那边 overlayfs 已经取代了 unionfs，Docker 就在用它**；Samuel 的建议是**做一个同时实现二者的翻译器**。

### 其他

| 人 | 进展 |
|---|---|
| **Johannes Schauer Marin Rodrigues** | 给 `showtrans` 加了 `--zero` 选项 |
| **Damien Zammit** | CI 现在会把构建失败**发邮件到 commit-hurd 列表**；还在**继续移植 Java**（还缺工，他公开喊人帮忙） |
| **freebert** | 给 Hurd 做了**文字 banner**（建议各发行版加到 tty 登录屏）；维护一个 **Hurd 的 Lemmy 社区**；指出 hurd.gnu.org 的 RSS 源过期了——**Samuel 立刻修了** |

**该说一句的「还在流血的地方」**：

- **Hurd 上的 Haskell 构建失败**：Michael Kelly 写了小程序去查哪些 Haskell 包被污染，**发现「只有一台虚拟构建机会产出损坏的二进制」**——**问题还没解决**，但「更近了」。
- **`nscd` 在 Hurd 上跑不起来**：yelninei 在弄（**这对 Guix 正常工作很关键**），并顺手报了个 bug（在本地 socket 上用 `select` + `accept4` 后 `read` 直接 `EWOULDBLOCK`），Samuel 修了。

## 五、我的判断

**这一季的季报最值得读的不是「Hurd 又能跑在什么上了」，而是两个态度。**

**1. 「AI 代码不合并，但欢迎用 AI 调试」——这是 2026 年最务实的一条线。** 它没有陷入「AI 能不能写代码」的空谈，而是落在**责任归属**上：**提交到主干的代码要是人能担保的，用它找 bug 没问题。** 特别值得注意那句「**包括我们的 SMP 代码**」——**SMP 是 Hurd 最核心也最难的那块**，AI 在那里帮上了忙，但报告仍然把「代码」和「调试」分得很开。

**2. 三种 init 系统同时支持，是「有人真的在用它」的证据。** Debian 的 sysvinit、Guix 的 GNU Shepherd、Gentoo 的 OpenRC——**三条完全不同的发行版哲学，各自把 Hurd 接起来了**。这比任何一次「Hurd 即将可用」的声明都实在。**而且官方给新手的答案很干脆：用 Debian GNU/Hurd，因为有 X、Xfce、i3。**

**3. 真正的长期瓶颈还是那些老问题**：**Haskell 构建污染、`nscd` 没通（Guix 依赖它）、Java 还没移植完**。**这些不是「新特性」，是「能不能当日常系统用」的地板**。季报把这些未完成的事**老老实实写出来**（谁的、卡在哪、需要人），是这个项目最可爱的地方。

**最后一条给技术选型的人**：**GNU Hurd 现在在做的很多事——typed IPC、可组合文件系统翻译器——都是「另一种设计取舍」的活样本。** 你不必换系统，但**看它为什么在 2026 年还要坚持「内核解析消息」**，比看十篇纯理论讨论更有意思。

## 参考

- [GNU Hurd 2026-q3 季报（官方）](https://www.gnu.org/software/hurd/news/2026-q3.html)（2026-12-30 最后编辑，GFDL 1.2+）
- [Phoronix：GNU Hurd Begins Seeing AI Contributions, Hurd Now Runs On Three Different Init Systems](https://www.phoronix.com/news/GNU-Hurd-Q3-2026)（Michael Larabel，2026-12-30）
- 相关：GNU Hurd 的 UEFI 启动与从 NVMe SSD 启动的早期支持（Phoronix 相关新闻）
