---
title: "Linus 一行代码修好多年 WiFi 故障：一个 2022 年的标志位没人打开"
date: 2026-12-07
slug: linus-ath10k-one-line-fix
category: 技术/解读
author: FreeLAMP.com
original_source: "Linus Torvalds 的 commit 13781efe819fdb9a5f5b786f7711214566dde6f0《ath10: set 'hw_restart_disconnect' for qca6174 hw3.2》原文与 diff（作者日期 2026-11-17、提交 2026-12-07）、他发给 linux-wireless/ath10k 列表与 maintainer Jeff Johnson 的补丁邮件全文、引用的历史 commit 2c3fc50591ff（Youghandhar Chintala，2022-03）与 75bd32f5ce94（2023-05）一手核对；报道核对 Phoronix（Michael Larabel，2026-12-07）、ComputerBase、techgefrickel 与 Meridian 交叉核查。"
description: "解读 Linus Torvalds 亲自提交并直接合入 7.4 的一行 ath10k 修复：把 qca6174 hw3.2（PCIe）硬件参数表里的 .hw_restart_disconnect 从 false 改成 true。他自己旧 Dell XPS 13 多年来 WiFi 时不时『看起来连着但没流量』，必须手动重启无线；改完后测试三周多再无此问题。根因：固件崩溃重启会重置 Wi-Fi MAC 帧序列号，序列号跳回过去后 AP 拒绝与该机器通信——一切看起来正常但没有实际流量。机制不是 Linus 发明的：2022 年 3 月 Youghandhar Chintala 的 commit 2c3fc50591ff 引入 hw_restart_disconnect 与硬件重启后断开 station 的逻辑，当时只对 WCN3990 开启，QCA6174 hw3.2 的 PCI 与 SDIO 条目都测试了却保持 false；2023 年 5 月 commit 75bd32f5ce94 把断开时机从过早改到 ath10k_reconfig_complete()。Linus 只是把标志位对这个硬件打开——代码四年前就躺在那儿。他坦言只是在复述第一条 commit 的说明、其实不懂 ath10 硬件重启，并怀疑所有 ath10 设备都该设这个标志、或干脆删掉条件判断，但只有这台硬件能实测，请更懂的人决定。边界：修复不改变固件本身、仍可能短暂断开需用户态重新建连；只覆盖 PCIe 上的 qca6174 hw3.2 与 WCN3990，SDIO 版本/hw2.1/hw3.0/QCA9377/QCA988X/QCA99X0 不含；commit 没有 Cc: stable 也无 Fixes:，是否回移未定。另注：Phoronix 把芯片写成 QCA988x 有误，实际是 QCA6174 hw3.2。"
published: true
---

12 月 7 日，Linus Torvalds 自己给自己写了一个补丁，并且**直接合进了 Linux 7.4**——一行代码。

改动小到不能再小（commit `13781efe819f`，文件 `drivers/net/wireless/ath/ath10k/core.c`）：

```diff
-		.hw_restart_disconnect = false,
+		.hw_restart_disconnect = true,
```

就这一个 `false` 变 `true`，让他的旧 Dell XPS 13 **多年来第一次不再每隔一阵就得手动重启 WiFi**。

## 一、症状：看起来连着，其实没流量

Linus 在 commit message 里把症状和原因讲得很明白：

> 我已经在我的旧 Dell XPS 13 上跑了将近一个月，**这是我拥有这台笔记本以来，第一次不需要在固件出问题时偶尔手动重启无线**。
>
> 发生的事情看起来是这样：**固件重启会重置一个 WiFi MAC 序列号**，结果是 AP 不再和这台机器说话，因为序列号「跳回了过去」。最终结果是：**固件重启后一切看起来都正常，但实际上没有任何流量通过。**

这个描述对任何一个被 WiFi「假连接」坑过的人来说都太熟悉了：图标显示已连接、信号满格、IP 地址还在，**但网页打不开、ping 不通**。传统处理办法就是关掉 WiFi 重开，或者干脆重启。

## 二、这不是新机制——代码四年前就躺在那了

这是整件事最值得讲的部分：**Linus 没有发明任何新代码，他只是把一个已经存在四年的开关打开了。**

- **2022 年 3 月**，高通工程师 **Youghandhar Chintala** 提交 `2c3fc50591ff`（"ath10k: Trigger sta disconnect on hardware restart"）：引入 `hw_restart_disconnect` 布尔标志与「硬件重启后主动断开 station 连接」的逻辑。动机和 Linus 描述的完全一样——固件把序列号重置成 0，AP 会丢帧直到收到它期望的序列号。**但当时这个标志只对 WCN3990 开启**；QCA6174 hw3.2 的 PCI 和 SDIO 两种条目**都测过，却保持 `false`**。
- **2023 年 5 月**，`75bd32f5ce94` 又修了一把：WCN3990 上的断开请求**发得太早**，mac80211 期望它在硬件重启完成后再发，于是把处理挪到了 `ath10k_reconfig_complete()` 里。

也就是说，**整套逻辑早就写好了**——只是对 Linus 那块芯片没启用。

## 三、Linus 自己怎么说

他的 commit message 里有一段罕见地坦率，值得原样读：

> 我怀疑所有 ath10 的情况都应该设置这个标志（或者干脆把 `ath10k_reconfig_complete()` 里的那个条件判断删掉），但**这是唯一一块我能实测的硬件**。
>
> ……我只是**在复述第一条 commit 的说明，其实根本不知道 ath10 硬件重启是怎么工作的、AP 序列号又是怎么影响时间的**。
>
> **更懂这个驱动的人应该来决定**：这整个重启是不是应该对所有 ath10 版本无条件执行、是否该扩展到更多条目、还是真的只有几个特例……

而在发给 maintainer Jeff Johnson 和 linux-wireless、ath10k 邮件列表的补丁邮件里，他补了一句：

> 我把它（在笔记本上跑了三周多后）直接合了，因为**它真的带来了明显可感知的差别**——哪怕固件问题要一两天才触发一次。

这段话里有两层意思：

**第一层，是一个务实的工程判断。** 三周多的单机实测、效果显著，对一个「改一个布尔值」的补丁来说已经足够了。它不会破坏任何东西——最坏情况就是多一次重新协商连接。

**第二层，是一次公开的「我不懂，请专家接手」。** 一个内核项目的领导者，在自己直接合入一个补丁的同时，公开承认自己不懂这个驱动的细节、并请维护者决定要不要推广到全部硬件——**这种「能力边界的诚实」在技术社区里是稀缺品质**。

## 四、重要边界：别以为这是万能钥匙

几个必须说清楚的限制：

**1）修复不改变固件本身。** 你的 WiFi 固件**仍然会崩溃**。这个补丁改变的是崩溃后的恢复行为——让系统在硬件重启完成后**主动断开这条已经坏掉的连接**，用户态才会重新建连。**短暂的断网仍会发生**，只是不再需要你手动干预。

**2）覆盖范围很窄。** 这个改动只影响 **PCIe 总线上的 QCA6174 hw3.2**。SDIO 版本的同一芯片、QCA6174 hw2.1 和 hw3.0、QCA9377、QCA988X、QCA99X0 **全部不含**。目前设置该标志的条目只有两个：**QCA6174 hw3.2（PCIe）** 和 **WCN3990**。

> 📌 **顺带纠正一处媒体报道**：Phoronix 在正文里把这个补丁描述成适用于 "Qualcomm Atheros QCA988x / 802.11ac driver"——**这是不准确的**。commit 原文、diff 位置与德国 ComputerBase 的核对都指向 **QCA6174 hw3.2**。别因为看了标题就去查错芯片。

**3）是否进稳定版内核，未知。** 这个 commit **既没有 `Cc: stable`，也没有 `Fixes:` 标签**。它会在 Linux 7.4（预计 12 月下旬发布）里，但**不保证会回移到 7.3、6.18 LTS 等稳定分支**——是否回移取决于后续维护者决定。发行版用户不要看到「Linus 修好了」就以为更新已经到手。

**4）证据边界。** 目前唯一的证据是**Linus 自己一台笔记本上三周多的使用体验**——没有固件崩溃次数的统计、没有流量对比、没有跨多设备的对照实验。他本人也没有声称做了这些。

## 五、怎么判断自己受不受影响

德国 ComputerBase 给了一个很实用的检查方法——**ath10k 在加载时会把识别到的芯片名写进内核日志**：

```bash
sudo dmesg | grep ath10k
```

如果看到 **`qca6174 hw3.2`** 且走的是 PCIe 驱动 `ath10k_pci`，那这个改动就适用于你。**固件崩溃**在日志里表现为 `firmware crashed!`。

至于症状，Linus 描述得很清楚：**WiFi 仍显示连接状态，但数据不再通过**。如果你的机器有这个现象，在 Linux 7.4 进入你的发行版之前，解决方法和 Linus 多年来做的一样——**手动重启 WiFi**。

## 六、一点判断

这个补丁之所以值得写一篇，不是因为技术难度——**它是一行布尔值**，而是因为它把几件事凑在了一起：

**第一，老代码的复利。** 2022 年的工程师写下了正确的机制，但因为一个标志位没对某块芯片打开，问题继续存在了四年。**修复的成本几乎为零，但发现「该打开哪个开关」的成本很高**。Linus 的贡献不是写代码，是**用自己的机器把这个缺失确认了出来**。

**第二，一线用户的价值。** 这是一个「顶级开发者用自己的日常设备做长期实测」的范例。三周多、一台旧笔记本、一个明显的体验改善——**这种证据在内核开发里长期被低估**。它不需要严谨的实验设计，但需要一个愿意把不舒服用到底并追下去的人。

**第三，公开的能力边界。** 前面说过了，但值得再强调一次：**"I don't know the driver"** 这句话出自 Linus 之口，并且是在他已经合入补丁之后说的。这比补丁本身更能说明一个健康的技术社区该是什么样。

最后一个很实际的小结：**一行改动，四年机制，三周实测，一次坦诚的求助**——这大概是 2026 年最「/Linux/」的一个补丁了。

## 参考链接

- Linus 的 commit 13781efe819f：https://github.com/torvalds/linux/commit/13781efe819fdb9a5f5b786f7711214566dde6f0
- 补丁邮件全文：https://kernelthread.org/t/gmail-patch-mxdgikns.j83zarqvktvr@linux-foundation.org
- 2022 年的原始机制 commit 2c3fc50591ff（见 Linus commit message 中的引用）
- 2023 年的时机修正 commit 75bd32f5ce94（同上）
- Phoronix 报道：https://www.phoronix.com/news/Ath10k-One-Line-Torvalds-Fix
- ComputerBase 交叉核查：https://www.computerbase.de/news/betriebssysteme/linux-7-4-torvalds-behebt-jahrelangen-wlan-fehler-mit-einer-zeile-code.100712/
