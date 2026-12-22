---
title: "Btrfs vs ZFS：RAID56 十年未稳，加密至今缺席"
date: 2026-12-22
slug: btrfs-vs-zfs-raid56-encryption-gap
category: 技术/解读
author: FreeLAMP.com
original_source: "一手核对：Btrfs 官方状态页（btrfs.readthedocs.io/en/latest/Status.html，逐特性标注 stable / mostly OK / unstable）；btrfs(5) man page「RAID56 STATUS AND RECOMMENDED PRACTICES」与「Missing/incomplete support」章节；btrfs Administration 文档的 nodatacow/nodatasum 挂载选项说明；Btrfs wiki 的 RAID5/6 页面；OpenZFS GitHub releases（zfs-2.4.5，2026-12-03）与 zfs-2.4.0 release notes（AVX2 AES-GCM、send:encrypted 权限）；FreeBSD 15.0-RELEASE 公告与发布说明（OpenZFS 升级到 2.4.0-rc4、adduser 支持 ZFS 数据集加密）；OpenZFS on FreeBSD 文档（boot loader 不允许从启用了加密的 root pool 引导）。对照 Vivian Voss《Btrfs vs ZFS: The Quiet War Inside Every Linux Server》（2026-12-18，vivianvoss.net）——本文核对后修正了其中两处。"
description: "对照 Btrfs 官方状态页与 man page，逐条核对「Btrfs 缺什么、ZFS 有什么」。① RAID56：Btrfs 官方状态页标 unstable，man page 明确写「should not be used in production, only for evaluation or testing」——从 2014 年合并算起已十二年；write hole 无解（未实现 write journal，全条带读改写性能太差），元数据禁止用 raid5/6、只能用 raid1/raid1c3。② 加密：Btrfs 状态页的特性表里根本没有 Encryption 这一行——不是「未完成」而是从未立项；ZFS 原生加密有 send:encrypted 权限（2.4.0）、AVX2 AES-GCM 加速，但 FreeBSD 的 boot loader 不允许从启用加密的 root pool 引导。③ RAID5/6 空间报告不准：与不同 raid profile 混在同一文件系统时 df / btrfs filesystem usage 数字是错的；scrub 会拖慢所有设备，只能逐设备跑。④ NODATASUM 的真实代价：nodatacow 隐含 nodatasum 并关闭压缩，就地更新换来性能但崩溃/掉盘时可能部分写——libvirt 的 COW 目录必须这么配，这是「为性能放弃完整性」的典型取舍。⑤ 许可证分裂才是起点：2007 年 CDDL（ZFS）与 GPLv2 不兼容，Chris Mason 才另起 Btrfs；今天两者仍是两个代码库、两套用户态工具。结论：Btrfs 适合单盘/raid1 + 快照场景，需要 RAID5/6 或原生加密就选 ZFS——但别在 FreeBSD 上给启动池开加密。"
published: true
---

# Btrfs vs ZFS：RAID56 十年未稳，加密至今缺席

> 一手核对：[Btrfs 官方状态页](https://btrfs.readthedocs.io/en/latest/Status.html)、[btrfs(5) man page](https://btrfs.readthedocs.io/en/latest/btrfs-man5.html)（RAID56 STATUS AND RECOMMENDED PRACTICES 章节）、[OpenZFS releases](https://github.com/openzfs/zfs/releases)（zfs-2.4.5，2026-12-03）、[FreeBSD 15.0-RELEASE 公告](https://www.freebsd.org/releases/15.0R/announce/)。对照 [Vivian Voss《Btrfs vs ZFS: The Quiet War Inside Every Linux Server》](https://vivianvoss.net/blog/zfs-btrfs)（2026-12-18）。

「Btrfs 还是 ZFS」这个问题被问了十几年，答案一直没变：**看你需不需要那两样东西——RAID5/6 和原生加密。**

这两样恰好是 Btrfs 的短板，而且**不是「还没做完」，是官方文档自己承认的状态**。下面逐条核对。

## 一、RAID56：十二年，状态还是 unstable

### 官方怎么说

Btrfs 官方状态页（`btrfs.readthedocs.io/en/latest/Status.html`）里有一张特性表，每一行标着 stable / mostly OK / unstable。**RAID56 那一行写的是 `unstable`**，旁边还有一句：不要在生产环境用。

`btrfs(5)` man page 说得更具体：

man page 把话说得很重：**RAID56 提供跨多个设备的条带与校验，和传统 RAID5/6 一样；但存在一些实现与设计上的缺陷，使它在某些边角情况下不可靠——该特性不应在生产环境使用，只应用于评估或测试。**

同一页还补了一句：**RAID56 的元数据断电安全性不是 100%。**

### 时间线：十二年

- **2007 年**：Chris Mason 开始写 Btrfs——因为 ZFS 的 CDDL 许可证和内核的 GPLv2 不兼容
- **2014 年 3 月**：Josef Bacik 把 RAID5/6 支持合并进主线（commit `98f4a1fbc`）
- **2026 年**：状态页仍标 `unstable`

**十二年。** 而且 man page 里那句「实现与设计上的缺陷」——是**设计**层面的，不是等着修 bug 就能解决的。
### write hole：没有解

man page 的「Missing/incomplete support」章节列了 write hole 问题：

man page 的「Missing/incomplete support」章节列了 write hole 问题：**非正常关机可能让一个部分写入的条带处于这样一种状态——一些条带范围和数据校验来自旧的写入，另一些来自新的。哪些是哪些，没有被记录。Write journal 没有实现。**

**两条出路都被堵死了：**

1. **实现 write journal** —— 没做
2. **改成全条带读改写**（保证整个条带一起写）—— man page 说试过，**性能太差，不能用**

所以这不是「还没排上日程」，是**已知的两难，且两条路都不通**。

### 元数据：官方直接禁止用 raid5/6

man page 里有一句加粗的禁令：

man page 里有一句加粗的禁令：**不要对元数据使用 raid5 或 raid6，分别改用 raid1 或 raid1c3。**

理由也给了：替代 profile 提供同样的「抗 1–2 块盘失效」保证，某些方面甚至更好——恢复时只需访问剩下的第一/第二份副本，而条带 profile（类似 raid0）需要所有设备随时在线。

**空间消耗也不同：** N 个设备上，raid5 的每 1 GiB chunk 在每个设备都预留 1 GiB；raid1 则是每 1 GiB chunk 存在 2 个设备上。**所以元数据用 raid1 反而更省、更好转换。**

### 还有两个坑

**空间报告不准：** man page 明确写，当 RAID56 与不同的 raid profile 在同一个文件系统里时，`df`、`btrfs filesystem df`、`btrfs filesystem usage` **报的数字是错的**。只有每种块组类型只有一个 profile（比如数据全用 RAID5）时才准确。

**scrub 会拖慢所有设备：** 一旦在 RAID56 文件系统上启动 scrub，它会在**所有设备**上跑，显著拖慢性能。**官方给的变通办法是：逐个设备分别启动。** 而且由此产生的 device stats 可能与实际状态不符，某些错误会被重复报告。

## 二、加密：不是「没做完」，是根本没立项

### 状态页里没有这一行

Btrfs 官方状态页那张特性表里，有 `RAID56`、`QUOTAS/QGROUPS`、`DEVICE REPLACE`、`ZONED MODE`……

**但没有 Encryption。**

这个区别很重要：
- 「mostly OK」= 做了但有小问题
- 「unstable」= 做了但不能用
- **没有这一行 = 从未进入特性列表**

### ZFS 那边有什么

OpenZFS 2.4.0（2025-12-18 发布）的 release notes 里有两条与加密相关：

- **用 AVX2 加速 AES-GCM**，改善加密性能
- **新增 `send:encrypted` 权限**——允许用户发送加密数据集的副本而不必拥有密钥本身

FreeBSD 15.0-RELEASE（2025-12-02）把 OpenZFS 升级到 2.4.0-rc4，并且 `adduser(8)` 现在会为新用户家目录创建 ZFS 数据集，**支持 ZFS 加密**。

### 但 FreeBSD 有个坑

OpenZFS on FreeBSD 的官方文档里有一句警告：

OpenZFS on FreeBSD 的官方文档里有一句警告：**FreeBSD 的引导加载程序不允许从启用了加密的 root pool 引导——即使该加密并未使用**。所以不要在用于启动的池上尝试加密。

**「即使未使用」也不行。** 这条在选型时很容易踩。

### Btrfs 用户怎么办

社区的做法是**外挂**：LUKS（块层）或 fscrypt（目录级）。

代价是：**快照和发送跨越不了加密边界**。你不能把一个加密的 Btrfs 子卷 send 到另一台机器再解密——因为 send 流里没有密钥管理。ZFS 的原生加密是数据集级的，`zfs send -w` 可以带密钥一起走。

## 三、NODATASUM：为性能放弃完整性

这条不是「缺陷」，是**有意识的取舍**，但用错了会出事。

### man page 的原文

`btrfs(5)` 里 `datacow, nodatacow (default: on)` 这一条：

`btrfs(5)` 里 `datacow, nodatacow (default: on)` 这一条说：**nodatacow 隐含 nodatasum，并关闭压缩。在 nodatacow 下创建的所有文件也会设置 NOCOW 文件属性。**

以及：

以及：**就地更新能提升频繁覆写工作负载的性能，代价是写入被中断时——系统崩溃、设备故障——可能出现部分写入。**

### 为什么 libvirt 要这么配

libvirt 的镜像目录必须设成 NODATASUM/NOCOW，原因是 **qemu 需要 O_DIRECT**。而 COW + 校验和与 O_DIRECT 冲突。

所以这是**被迫的取舍**：为了虚拟机磁盘能正常跑，放弃数据完整性校验。

### 顺带一个限制

`nodatacow`、`nodatasum`、`compress` **不能用挂载选项按子卷设置**——Administration 文档说，这些选项只在第一个挂载的子卷上生效，因为「在 Linux VFS 框架内正确实现被证明很困难」。要按文件/目录设，得用 `chattr +C`。

## 四、许可证分裂：一切的开始

回到 2007 年。

**ZFS 是 CDDL 许可证，内核是 GPLv2——两者不兼容。** Sun 的 ZFS 代码无法进入 Linux 内核。

于是 Chris Mason 另起炉灶写 Btrfs，用 GPLv2。

**这个决定定义了后来十九年的一切：**

- Btrfs 必须从零实现 ZFS 已有的东西（CoW、校验和、快照、池管理）
- **不能直接抄**——即使想借鉴，代码许可证也不允许
- 结果就是：**ZFS 领先了将近二十年**，而 Btrfs 在追

到今天，两者仍是**两个代码库、两套用户态工具**：`zfs`/`zpool` vs `btrfs-progs`。快照语法不同、发送格式不同、池管理命令不同。**没有任何一方能无缝迁移到另一方。**

## 五、FreeBSD 上 ZFS 是「基座」，不是「选项」

这一条容易被忽略。

OpenZFS on FreeBSD 的文档写得很清楚：

OpenZFS on FreeBSD 的文档写得很清楚：**FreeBSD 基系统自带 ZFS，从 FreeBSD 13.0 起——目前是 14.x 和 15.x stable、16.0-CURRENT。**

**ZFS 在 FreeBSD 里是操作系统的一部分，不是第三方包。**

对比一下 Linux：OpenZFS 在 Linux 上是**外部模块**，每个内核版本都要重新编译适配。OpenZFS 2.4.5（2026-12-03）的支持平台写的是「Linux: compatible with 4.18 – 7.3 kernels」——**内核升到 7.4 就不在支持列表里了**，得等 OpenZFS 跟进。

FreeBSD 没这个问题：ZFS 和内核一起发布、一起测试。

## 六、Btrfs 不是不能用：它的强项

说完短板，得说清楚 Btrfs **适合什么**。

官方状态页里标 `mostly OK` 或 `stable` 的包括：
- **QUOTAS/QGROUPS**（mostly OK）——ZFS 直到 2.4.0 才加了默认用户/组/项目配额
- **DEVICE REPLACE**（mostly OK）
- **ZONED MODE**（mostly OK）
- **SEND/RECEIVE、子卷快照**

**Btrfs 的真实优势场景：**

| 场景 | 为什么选 Btrfs |
|---|---|
| 单盘 + 快照 | 内核原生，零依赖，`snapper` 一套搞定 |
| raid1 / raid10 | 稳定，且元数据用 raid1 比 raid5 更省空间 |
| 发行版默认根文件系统 | openSUSE/SUSE 的默认选择，工具链完整 |
| 需要与内核一起升级 | 不用等外部模块适配新内核 |

**Btrfs 的真实短板场景：**

| 需求 | 该选谁 |
|---|---|
| RAID5/6 大容量池 | **ZFS**（Btrfs 的 RAID56 十二年 unstable） |
| 原生数据集加密 + 带密钥发送 | **ZFS**（Btrfs 只能外挂 LUKS/fscrypt） |
| 跨平台数据迁移 | **ZFS**（FreeBSD/Illumos/Linux/macOS 都有） |
| 成熟的重复数据删除 | **ZFS**（Btrfs 至今没有） |

## 七、我该做什么

**一句话决策：**

> **需要 RAID5/6 或原生加密 → ZFS。单盘或 raid1 + 快照 → Btrfs 完全够用，而且更省心。**

**检查你的 Btrfs 有没有踩雷：**

```bash
# 看文件系统用了什么 profile
sudo btrfs filesystem usage /

# 如果看到 data=raid5 或 metadata=raid5/6 —— 生产环境请迁移
# 官方建议：元数据用 raid1，数据别用 raid56

# 看是否开了 nodatacow（libvirt 目录常见）
lsattr -d /var/lib/libvirt/images
```

**如果已经在用 Btrfs RAID56：**

1. **先备份**——write hole 意味着非正常关机可能丢数据
2. 元数据换成 `raid1`：`btrfs balance start -mconvert=raid1 /`
3. 数据尽量迁到 `raid1`/`raid10`，或整体换 ZFS

**如果在 FreeBSD 上考虑 ZFS 加密：**

```bash
# ⚠️ 不要在启动池上开加密——boot loader 不允许
zfs create -o encryption=on -o keylocation=prompt -o keyformat=passphrase \
  tank/data     # ✅ 数据池可以
# tank（root pool）❌ 不行，即使加密未启用
```

## 参考

- [Btrfs 官方状态页](https://btrfs.readthedocs.io/en/latest/Status.html)（特性稳定性表）
- [btrfs(5) man page — RAID56 STATUS AND RECOMMENDED PRACTICES](https://btrfs.readthedocs.io/en/latest/btrfs-man5.html)
- [Btrfs Administration 文档 — nodatacow / nodatasum 挂载选项](https://btrfs.readthedocs.io/en/latest/Administration.html)
- [OpenZFS releases（zfs-2.4.5，2026-12-03）](https://github.com/openzfs/zfs/releases)
- [OpenZFS 2.4.0 release notes](https://github.com/openzfs/zfs/releases/tag/zfs-2.4.0)（AVX2 AES-GCM、`send:encrypted`）
- [FreeBSD 15.0-RELEASE 公告](https://www.freebsd.org/releases/15.0R/announce/)（OpenZFS 升级到 2.4.0-rc4）
- [OpenZFS on FreeBSD 文档](https://openzfs.github.io/openzfs-docs/Getting%20Started/FreeBSD.html)（boot loader 加密限制）
- [Vivian Voss《Btrfs vs ZFS: The Quiet War Inside Every Linux Server》](https://vivianvoss.net/blog/zfs-btrfs)（2026-12-18）
