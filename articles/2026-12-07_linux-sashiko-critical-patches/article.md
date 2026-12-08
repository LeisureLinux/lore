---
title: "Linux 内核一天修 54 个高危漏洞：全部由 AI 审查发现，人来修"
date: 2026-12-07
slug: linux-sashiko-critical-patches
category: 技术/解读
author: FreeLAMP.com
original_source: "一手核对：Lee Jones 发往 linux-kernel 的五个补丁系列原始邮件（[PATCH 00/10] mtd: nand、00/10 Bluetooth、00/14 EDAC、00/10 platform/x86、00/10 serial，2026-12-07，含逐条 commit 完整根因说明、Closes 链接与 stable 标注）、lore.kernel.org 与 Patchew 系列页、lkml 线程状态；报道核对 Phoronix（Michael Larabel，2026-12-07）与 fosswire 汇总。"
description: "解读 2026-12-07 Linux 内核一次高密度安全修复：Google 工程师 Lee Jones 当天提交五个补丁系列，为 NAND、蓝牙、EDAC、x86 平台驱动和串口驱动共修复至少 54 个被评为 critical 与 high 的安全缺陷。所有问题均由 Google 自研的 AI 代码/补丁审查工具 Sashiko 发现——每个 commit 末尾都带一行 Closes: https://sashiko.dev/#/bug/linux-<uuid> 指向该工具的具体条目，并统一标注 Cc: stable@vger.kernel.org 以回移到受支持的稳定分支，同时进入进行中的 7.4 周期。类型高度集中在嵌入式与外设驱动的内存安全与生命周期管理：NAND 系列覆盖 Ingenic/Qualcomm/QPIC/Renesas FLCTL/FSMC/Nuvoton MA35D1 的 ECC 寄存器偏移、返回码、缓冲区边界、raw 读与坏块错误处理、命令描述符校验、DMA 完成与 unmap 路径、每芯片子页缓冲区分配；蓝牙系列覆盖 6LoWPAN/btintel_pcie/btmtkuart/hci_bcm/hci_qca 的 skb 头部线性性检查、模块引用与设备拆除序列化、Intel PCIe ring 索引与 NULL hdev 校验、MediaTek skb 释放后使用、Broadcom 设备查找安全、Qualcomm memdump 取消；EDAC 系列覆盖 GHES/EDAC PCI core/ThunderX/Altera/Versal NET/i82875p/i10nm/AMD64 的 CPER 位置缓冲区边界、kobject 生命周期与私有数据释放、ThunderX 字符串边界与 IRQ 拆除、Altera Port B 展开、Versal NET RPMsg 校验、PCI 引用计数、i10nm munit 发现、AMD64 ECC 状态恢复；x86 系列覆盖 amd-pmc/hp-bioscfg/lenovo-yogabook/x86-android-tablets 的 devres 拆除顺序、SMU 命令错误检查、BIOS 属性错误传播、整数溢出、sysfs kobject 生命周期、ACPI 缓冲区对齐、IRQ 申请与释放顺序；串口系列覆盖 ma35d1/8250/fsl_lpuart/arc_uart 的别名边界、时钟校验、IRQ 加锁与 sysrq 处理、控制台段不匹配、IRQ 哈希加锁、GPIO 与 DMA 指针拆除、端口数组清理、ARC UART 移除与错误路径。核心观察：AI 负责批量发现与给出可复现的边界条件，人负责理解、修复、验证与 backport 标注——这是 AI 辅助安全工程迄今最清晰的一次分工样本。"
published: true
---

12 月 7 日，Linux 内核出现了一次**密度极高的安全修复日**：Google 工程师 **Lee Jones** 当天提交了五个补丁系列，为五个子系统修掉**至少 54 个被评为 critical 和 high 的安全缺陷**。

但这批修复最值得注意的地方不在数量，而在**分工**：

> **所有问题，都是 AI 审查工具发现的。所有补丁，都是人写的。**

发现者是 Google 自研的 **Sashiko**——一个 AI 代码/补丁审查工具。

## 一、Sashiko 是什么，它在补丁里留下了什么

每个 commit 的末尾，除了常规的 `Fixes:` 和 `Signed-off-by:`，还有一行：

```
Closes: https://sashiko.dev/#/bug/linux-<uuid>
```

**每一行都直接指向 Sashiko 数据库里对应的那条具体记录。** 这意味着这批 54 个漏洞不是「某人顺手报的」，而是一套**可追溯、可复核、可批量处理**的机器审查产出——每一个缺陷都有公开的 ID、公开的条目、公开的边界条件描述。

同时，几乎所有 commit 都带：

```
Cc: stable@vger.kernel.org
```

这是要求**回移到受支持的稳定分支**的标准标注。所以这批修复不只是进 7.4 周期，而是**同时覆盖已经在跑的 LTS**——这对已经在生产环境里的嵌入式设备尤其重要。

Lee Jones 在邮件里的措辞统一得近乎模板化：

> These issues were reported by Sashiko. / This series addresses ten critical and high issues across ...

**这是流水线式的工程**：机器报，人批量修。

## 二、五个系列，54 个漏洞

我把五个系列的原始 commit 说明过了一遍，可以看出这些缺陷的**高度同质性**——它们几乎全部集中在嵌入式和外设驱动里的两类问题：**内存安全**与**生命周期管理**。

### 1）NAND 驱动（10 个）

覆盖 **Ingenic、Qualcomm、QPIC、Renesas FLCTL、FSMC、Nuvoton MA35D1** 六个驱动。

具体包括：ECC 寄存器偏移错误、返回值不正确、**缓冲区边界未检查**、raw 读路径与坏块错误处理问题、命令描述符校验缺失、DMA 完成与 unmap 路径缺陷、**每芯片子页缓冲区分配错误**。

最后一个特别值得看——**每芯片子页缓冲区的分配写错了**，意味着多个芯片会共用或错误共享同一块缓冲区。

### 2）蓝牙栈（10 个）

覆盖 **6LoWPAN、btintel_pcie、btmtkuart、hci_bcm、hci_qca**。

包括：skb 头部线性性检查、6LoWPAN 模块引用计数与设备拆除的**序列化问题**、Intel PCIe 的 ring 索引与 NULL hdev 校验、**MediaTek 的 skb 释放后使用**、Broadcom 设备查找的安全性、Qualcomm memdump 工作取消。

### 3）EDAC 错误检测与纠正（14 个，最多的一个）

覆盖 **GHES、EDAC PCI core、ThunderX、Altera、Versal NET、i82875p、i10nm、AMD64**。

这是本批里技术含量最高的一组，涉及**内存错误上报路径**本身的问题。举几个例子：

- **CPER 位置缓冲区边界**：`cper_dimm_err_location()` 假定目标缓冲区总有 256 字节可用，且用 `snprintf()`（返回值可能超出缓冲区长度）。修复方式是**把目标缓冲区长度传进去**、换成 `scnprintf()`，并从调用方传入剩余空间；
- **EDAC PCI 的 kobject 生命周期**：`edac_pci_free_ctl_info()` 无条件调用 `edac_pci_remove_sysfs()`——**即使 `edac_pci_create_sysfs()` 从未被调用或已经失败**。加上 `sysfs_create_link()` 失败路径上的 `kobject_put()`，会先释放 `pci` 再让调用方的错误路径去用它，造成**释放后使用和双重释放**。修复方式是引入 `sysfs_created` 标志、失败时用 `kobject_del()` 而不是 `kobject_put()`；
- **ThunderX 的 IRQ 拆除顺序**：用 `devm_request_threaded_irq()` 注册中断，但 `devres` 要等 `.remove` 返回后才拆除——**飞行中的中断会解引用已释放的 `mci`**。修复是改用普通 `request_threaded_irq()` 并显式 `free_irq()`；
- **Altera Port B 的展开**：Port A 失败时 `devres_release_group()` 会释放 Port B 的 IRQ，但 Port B 仍注册在 EDAC core 上，留下**悬垂的 MMIO 指针和 debugfs 条目**；
- **Versal NET 的 RPMsg 校验**：`rpmsg_cb()` 不校验 len、offset、length 就把固件传来的数据拷进 `mc_priv->regs[]`，**畸形 RPMsg 载荷可越界读或溢出**；
- **AMD64 的 ECC 状态恢复**：硬件拒绝启用 ECC 上报时直接跳到错误路径，**留下被修改过的寄存器状态没恢复**。

### 4）x86 平台驱动（10 个）

覆盖 **amd-pmc、hp-bioscfg、lenovo-yogabook、x86-android-tablets**。

包括：devres 拆除顺序、SMU 命令错误检查、BIOS 属性错误传播、**整数溢出**、sysfs kobject 生命周期、ACPI 缓冲区对齐、IRQ 申请与释放的顺序、平板错误路径上的**引用泄漏**。

### 5）串口驱动（10 个）

覆盖 **ma35d1、8250、fsl_lpuart、arc_uart**。

包括：别名索引边界未校验（设备树 alias ≥ MA35_UART_NR 就会**越界写静态数组**）、时钟校验、IRQ 加锁与 sysrq 处理、控制台段不匹配、IRQ 哈希加锁、GPIO 与 DMA 指针拆除、端口数组清理、ARC UART 移除与错误路径。

## 三、这批漏洞的三个共同点

把 54 个漏洞放一起看，规律非常明显：

**第一，类型几乎全是"教科书级"的经典错误。** 越界写、释放后使用、双重释放、引用计数不平衡、整数溢出、缺少 NULL 校验、错误路径上状态未回滚——**没有一个涉及新的攻击原语，也没有任何一个需要什么精巧的利用链**。

**第二，它们集中在「不常用、没人测」的代码里。** NAND 的嵌入式驱动、EDAC 的厂商私有硬件错误检测、串口的各种 UART 变体——这些代码路径的共同点是：**既冷门又复杂，还没有像主线网络栈那样被反复 fuzz**。

**第三，每一个都附带明确的 `Fixes:` 回溯。** 比如 `Fixes: 930cbf92db01 ("tty: serial: Add Nuvoton ma35d1 serial driver support")`——**直接指到最初引入问题的那次提交**。这类定位工作靠人做会非常耗时。

## 四、一点判断：这是 AI 辅助安全工程迄今最清晰的一次分工样本

我给这批修复贴一个标签：**分工明确、成果可验证、责任边界清晰**。

**AI 做的**：批量阅读驱动代码、发现边界条件缺失、给出可复现的触发路径、在公开数据库里留下可追溯的条目。

**人做的**：判断问题是否真实、理解代码的上下文、写出符合内核规范的修复、决定哪些要 backport、以及——**最关键的——判断哪些维护者的分支能直接接受补丁**。

这最后一点在邮件列表里看得见：EDAC 系列的维护者 Borislav Petkov 当晚就回复，说其中两个补丁（i82875p、thunderx）**「是孤儿了，你可以忽略它们」**——因为 Versal NET 那边有一个正在飞的补丁集会一并解决 Sashiko 的所有抱怨。

**这种「机器报了一堆、人来判断哪些已经被别人顺手修了」的交互，是人机协作里最难自动化的一环——而它正是由人完成的。**

第二个观察：**这批修复的形态恰恰说明了为什么「AI 找漏洞」比「AI 修漏洞」更靠谱。** 这些补丁里没有一个是「让 AI 写个修复然后人 review」的产物——每一个都带着人类对内核惯例的理解：什么时候用 `devm_`、什么时候必须显式 `free_irq()`、kobject 的引用该由谁持有。这些知识不在训练语料的统计规律里，**在十几年的内核社区实践中**。

第三个观察，也许是最重要的：**Sashiko 找出的这些缺陷，恰恰是「人手审查几乎不可能覆盖」的那一类。** 不是因为它们难懂，而是因为**量太大、代码太冷门**。NAND 驱动里一个 ECC 寄存器偏移写错，评审者如果没有逐行读那段代码，根本看不出来。

所以这批 54 个漏洞背后，真正值得关注的信号可能不是「AI 发现了 54 个漏洞」，而是：

> **当代码审查的边际成本被 AI 压到接近零，那些原本「不值得看」的冷门代码，第一次变成了值得看的。**

Linux 内核的代码量有三千多万行，其中大量是只有特定硬件、只有特定场景才会跑到的路径。**这些代码此前一直是「靠 fuzz 靠运气」覆盖的**——现在多了一层系统性扫描。

还有一个务实的观察：**这些漏洞影响的是嵌入式与外设驱动。** 对绝大多数 Linux 用户来说，这不痛不痒。但对运行工业设备、网关、路由器、NAS 的场景——**今天这批补丁意味着刚出货的设备固件里可能带着这 54 个洞**，而其中至少有几个（越界写、释放后使用）只需要本地低权限访问。

## 参考链接

- NAND 系列原始邮件：https://lists.openwall.net/linux-kernel/2026/12/07/1850
- EDAC 系列原始邮件：https://lore-kernel.gnuweeb.org/lkml/20261207191843.1919506-14-lee@kernel.org/t/
- 串口系列（Patchew）：https://patchew.org/linux/20261207165913.619240-1-lee@kernel.org/20261207165913.619240-2-lee@kernel.org/
- Sashiko 缺陷数据库：https://sashiko.dev/
- Phoronix 报道：https://www.phoronix.com/news/Dozens-Critical-Linux-Patches
