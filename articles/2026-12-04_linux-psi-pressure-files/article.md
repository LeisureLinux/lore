---
title: "Linux 隐藏的 PSI 文件：图表正常却卡成狗，问题藏在这里"
date: 2026-12-04
slug: linux-psi-pressure-files
category: 技术/解读
author: FreeLAMP.com
original_source: "一手核对：Linux 内核官方文档《PSI - Pressure Stall Information》（Johannes Weiner，2018-04，docs.kernel.org/accounting/psi.html）、内核源码 kernel/sched/psi.c 中的 SOME/FULL 定义；对照 MakeUseOf 教程（Afam Onyimadu，2026-12-04）、Facebook/Meta PSI 项目 Getting Started 文档、Kubernetes PSI Metrics 文档与 Major Hayden 的 PSI 使用实测（2019）。"
description: "实用科普：Linux 的 PSI（Pressure Stall Information，压力停滞信息）用三个文件回答『机器明明 CPU 不高、内存看着还行，为什么卡成狗』——/proc/pressure/cpu、/proc/pressure/memory、/proc/pressure/io。原理：传统 CPU 使用率只说明多少算力被用掉，不说明任务排队等了多久；PSI 记录任务因资源争用而停滞的墙钟时间占比。输出格式三者共用：some 行表示至少一个任务被该资源卡住的时间占比，full 行表示所有非空闲任务同时被卡住（CPU 空转、系统 thrashing）的时间占比，avg10/avg60/avg300 是 10 秒/1 分/5 分钟滑动平均，total 是累计停滞微秒数（便于发现瞬时尖峰）。细节：CPU 的 full 在系统级无定义，自 5.13 起为兼容报告为 0；内存看 full 更重要，RAM 条满常是缓存、看 free -h 的 available 列；即使没开 swap 也可能因回收不及时卡顿，systemd-oomd 靠 PSI 在恶化前杀掉选定负载；I/O 压力解释『鼠标能动但打不开文件』，load average 把等 CPU 和 D 状态任务混在一起会误导，需结合内存判断（内存问题会推高 I/O）；cgroup v2 下每个 cgroup 有 cpu.pressure/memory.pressure/io.pressure，可定位到具体服务。前提：内核 ≥4.20、CONFIG_PSI=y，部分发行版默认禁用需加 psi=1；用 watch -n 1 \"grep . /proc/pressure/{cpu,memory,io}\" 先建正常基线。PSI 源于 Facebook 2018 年贡献。"
published: true
---

12 月 4 日，MakeUseOf 发了一篇很实用的排查教程：**Linux 下有三个隐藏文件，能解释为什么你的电脑明明看起来一切正常，却卡得一动不动。**

这三个文件是 `/proc/pressure/cpu`、`/proc/pressure/memory`、`/proc/pressure/io`——它们背后是一套叫 **PSI（Pressure Stall Information，压力停滞信息）**的内核机制。

这个话题值得认真写，因为它回答了一个长期困扰 Linux 用户的问题：**为什么 htop 里 CPU 不高、内存条也没爆，机器却卡成狗？**

## 一、为什么传统的监控图表会「说谎」

先看一个常见场景：视频导出或编译到一半，鼠标开始一卡一卡。你打开系统监视器——CPU 曲线不高，内存条也没红。图表告诉你一切正常，但你的电脑正在爬行。

问题在于：**CPU 使用率只告诉你「多少算力被用掉了」，不告诉你「任务排队等了多久」。**

两台机器可以有相同的 CPU 使用率，但体感完全不同——区别就在于任务拿到 CPU 时间之前，等了多长时间。

PSI 填的就是这个空白。它不测「用了多少」，而是测**任务因为等资源而停滞了多久**。这套机制是 Facebook（现在的 Meta）在 2018 年贡献给内核的，作者是 Johannes Weiner，内核文档和源码（`kernel/sched/psi.c`）都在。

## 二、三个文件，一套格式

三个文件共用一个输出格式，看懂一个就看懂全部。执行 `cat /proc/pressure/cpu`：

```
some avg10=0.00 avg60=0.12 avg300=0.08 total=48213907
full avg10=0.00 avg60=0.00 avg300=0.00 total=0
```

字段的含义：

- **`some` 行**：过去一段时间里，**至少有一个任务**因等待该资源而停滞的时间占比；
- **`full` 行**：**所有非空闲任务同时**被该资源卡住的时间占比——这个状态意味着 CPU 在空转、整个系统在 thrashing，对性能影响最严重；
- **`avg10` / `avg60` / `avg300`**：分别是最近 **10 秒、1 分钟、5 分钟**的滑动平均值（百分比）；
- **`total`**：累计停滞时间，单位是**微秒**——平均值会掩盖瞬时尖峰，total 能帮你发现它们。

一个内核细节：**CPU 的 `full` 在系统级别是没有定义的**，自 5.13 起为了向后兼容一直报告为 0——所以看系统级 CPU 压力时忽略 `full` 行就好。

还有一个谋杀时间的细节：**这些文件不占磁盘空间**——它们是内核在你读取时动态计算出来的。你可以用文件管理器逛到 `/proc/pressure/`（Nemo 里 Ctrl+L 输入路径），但本质上它们不是真的「文件」。

## 三、三个文件分别怎么看

**1）`/proc/pressure/cpu`：任务在排队吗**

短暂尖峰（视频导出、编译）是正常的；**持续的高压**意味着大量任务在排队等 CPU，这时该考虑减少同时跑的重任务了。

对系统级 CPU 压力，`some` 行是主要看的对象，`full` 行如上所述忽略即可。

**2）`/proc/pressure/memory`：为什么内存快满却不一定有问题**

很多人看到内存条快满就紧张，其实**空闲内存通常被缓存占着，Linux 在程序需要时能回收大部分**。想看更有意义的数字，用 `free -h` 看 **available 列**，而不是 used。

内存压力测的是：**Linux 为了腾出应用需要的内存，花在回收缓存或换出到 swap 上的时间**——也就是应用「等内存」的时间。

这里 `some` 和 `full` 都重要：

- `some`：至少一个任务被内存压力卡住；
- `full`：所有非空闲任务同时被卡住——**这个更要盯**，持续非零意味着系统在剧烈抖动。

注意：**即使没开 swap，也可能因为内存回收不够快而卡顿**。内核有 OOM killer，但它不保证在你感觉到卡之前就介入——这正是 `systemd-oomd` 存在的理由：它监控内存压力，能在情况恶化前主动结束选定的负载。

**3）`/proc/pressure/io`：鼠标能动，但什么都打不开**

这个症状太典型了——光标流畅，但打开文件夹或保存文件就卡住，常见于慢速 U 盘或 microSD 卡。

I/O 压力衡量任务等 I/O 完成的时间。磁盘能处理请求不代表不会拖慢一切——请求堆积起来，应用就会失去响应，而 CPU 和可用内存看起来都正常。

这里有个陷阱：**load average 会把「等 CPU 的任务」和「卡在不可中断睡眠（D 状态）的任务」混成一个数字**，看着吓人却不知道问题出在哪个资源。I/O 压力文件正好把存储瓶颈和 CPU 压力分开。

还要注意：**内存问题会推高 I/O 压力**——所以看到 I/O 高，先确认内存。如果确实是存储瓶颈，去查更新、索引、备份，或者一块快死的盘。人们常把存储引起的卡顿怪到 CPU 头上。

## 四、怎么用：先建基线，再看差异

教程给了个很实用的命令，**在电脑状态正常时先跑一遍，建立基线**：

```bash
watch -n 1 "grep . /proc/pressure/cpu /proc/pressure/memory /proc/pressure/io"
```

然后等卡顿时对照三个文件的数值，看是哪一个飙上去了：

- `cpu` 高 → 排队等 CPU，减少并发重任务；
- `memory`（尤其 `full`）高 → 内存回收/swap 在拖后腿，考虑 `systemd-oomd` 或减少负载；
- `io` 高 → 存储瓶颈，查后台 I/O 或硬盘健康。

**前提条件**：这套机制需要内核 **4.20 及以上**、`CONFIG_PSI=y`。有些发行版编进了 PSI 但默认禁用（`CONFIG_PSI_DEFAULT_DISABLED`），这时要在内核启动参数加 `psi=1` 开启。找不到这三个文件，通常是内核太老或 PSI 没开。

**一个重要的局限**：这些文件告诉你**哪个资源在承压，但不告诉你是哪个程序**。要往下钻，得看 **cgroup v2**——每个 cgroup 目录下都有 `cpu.pressure`、`memory.pressure`、`io.pressure` 三个文件，格式相同，可以定位到具体服务。systemd 的服务本质上就在各自的 cgroup 里，这就是从「系统卡了」到「哪个服务在作妖」的桥梁。

## 五、一点判断

PSI 代表了一种很好的可观测性思路：**别只测「资源用了多少」，要测「任务等了多久」。**

CPU 使用率、内存占用这些指标回答的是「供给端」，而卡顿是一种「需求端的等待体验」——两者之间的鸿沟，正是无数「图表正常但我电脑卡死」的困惑来源。PSI 用很低的开销（内核按调度事件聚合，读取时才计算）把这道鸿沟填上了。

它还有个被低估的价值：**可编程的阈值触发**。内核文档里写了，你可以向 `/proc/pressure/memory` 写入类似 `some 150000 1000000`（1 秒内累计停滞 150ms）的阈值，然后用 `poll()` 等待事件——这意味着监控工具可以**在用户感到卡之前就介入**，而不只是事后画图。

对普通用户来说，最简单的收获是：**下次电脑卡住而 htop 看起来一切正常时，记得挨个 `cat` 这三个文件**。这三个小文件，可能比那堆花花绿绿的图表更懂你的电脑。

## 参考链接

- Linux 内核 PSI 官方文档：https://docs.kernel.org/accounting/psi.html
- 内核源码 kernel/sched/psi.c：https://github.com/torvalds/linux/blob/master/kernel/sched/psi.c
- MakeUseOf 教程：https://www.makeuseof.com/linux-has-3-hidden-files-that-can-explain-why-your-pc-feels-frozen/
- Meta PSI 项目文档：https://facebookmicrosites.github.io/psi/docs/overview.html
- Kubernetes PSI 指标文档：https://kubernetes.io/docs/reference/instrumentation/understand-psi-metrics/
