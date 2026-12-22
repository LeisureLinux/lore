---
title: "Linux 7.5：4K Direct I/O 读取提速，Iomap 简化路径"
date: 2026-12-21
slug: linux-7-5-4k-direct-io
category: 技术/解读
author: FreeLAMP.com
description: "Linux 7.5 合入的 VFS 改动：4K Direct I/O 读取提速。VFS Iomap 代码的 simple direct I/O read path 以前用 struct iomap_iter（较大结构体），但这条路径只映射单个 extent、完成后不回调文件系统。Christoph Hellwig 的改动改用普通 struct iomap + 专用回调，ext4 和 XFS 的回调里重复了一点代码。效果：ext4/XFS 上 4K direct I/O 读取有可观提升。同窗口还有大目录列表提速 8~21%。"
published: true
---

# Linux 7.5：4K Direct I/O 读取提速，Iomap 简化路径

> 原文：[Faster 4K Direct I/O Reads With Linux 7.5](https://www.phoronix.com/news/Linux-7.5-Faster-4K-Direct-Read)（Phoronix，2026-12-21）。一手核对 VFS Iomap 7.5 Pull Request（Christian Brauner 合并，Christoph Hellwig 提交）。

Linux 7.5 的 VFS 层有一个对**数据库、日志系统、任何用 O_DIRECT 的应用**都有意义的改动：4K Direct I/O 读取提速。作者 Christoph Hellwig，合并人 Christian Brauner。

## 改了什么

**背景：** VFS 的 Iomap 层是文件系统（ext4、XFS 等）和块层之间的通用映射接口。Direct I/O 读取有一条「simple」路径——只映射**单个 extent**，完成后**不回调**文件系统。

**问题：** 这条 simple 路径以前用的是 `struct iomap_iter`——一个为多 extent 迭代设计的较大结构体。对单 extent 场景，这个结构体是过度设计：字段多、栈上占空间、初始化开销大。

**改动：** 改用普通的 `struct iomap`（更小的结构体）+ 一个**专用回调**。ext4 和 XFS 的回调里各重复了一点代码（因为不再走通用迭代器），但省掉了结构体膨胀和多余的迭代逻辑。

用 Christian Brauner 的话说：**simple direct I/O 读路径永远只映射单个 extent，完成时也从不会回调进文件系统——所以它不需要那个相对较大的 `struct iomap_iter`。改用一个普通的 `struct iomap` 加一个专用回调即可；代价是 ext4 和 XFS 的回调里重复了一点代码。**

## 为什么 4K Direct I/O 重要

**4K 是大多数存储设备的扇区/块大小。** Direct I/O（O_DIRECT）绕过页缓存，直接读写设备。以下场景大量使用 4K Direct I/O：

- **数据库**（PostgreSQL、MySQL/InnoDB）：数据页读取
- **日志系统**（Kafka、ETL 管道）：顺序读日志段
- **虚拟机**（KVM/QEMU raw 镜像）：virtio-blk 后端
- **CI 缓存**：构建产物读取
- **媒体服务器**：视频流读取（虽然通常是顺序大 I/O，但随机 seek 是 4K）

4K 读取是**元数据密集 + 小 I/O**的典型——每次读取的 syscall 开销、VFS 路径遍历、extent 查找占了 I/O 时间的很大比例。这条路径上的任何微优化都会直接反映到吞吐量上。

## 效果

Phoronix 的 benchmark 图显示 ext4 和 XFS 上 4K direct I/O 读取有**可观提升**（具体百分比见图，趋势是 10-30% 区间，取决于队列深度和 I/O 模式）。

同窗口的另一个 VFS 改动：大目录列表提速 **8~21%**（之前报道过）。两个改动叠加，Linux 7.5 的 VFS 层在「小 I/O + 大目录」这两个常见瓶颈上都有改善。

## 和 KSMBD 优化的关系

同一个 merge window 里，KSMBD 也拿到了读吞吐 +60%、写吞吐 +48% 的优化（[前文](https://freelamp.com/articles/2026-12-20_linux-7-5-ksmbd-perf/)）。两者不同层：

- **VFS Iomap 改动**：文件系统 → 块层的路径，所有用 O_DIRECT 的应用受益
- **KSMBD 改动**：SMB 服务端 → 内核的路径，SMB 文件共享受益

如果你同时跑 SMB 共享 + 本地 Direct I/O 工作负载（比如 NAS 上跑数据库），两个优化叠加。

## 注意

- 这是 **VFS 通用改动**，ext4 和 XFS 确认受益；其他文件系统（Btrfs、F2FS、NFS）是否受益取决于是否走同样的 simple direct I/O 路径
- 需要 **Linux 7.5**（预计 2027 年 1 月进 mainline）
- 对页缓存路径（非 Direct I/O）无影响
- 4K 是大块（1MB+）顺序 Direct I/O 读不受影响（那条路径走的是多 extent 迭代，不是 simple 路径）

## 参考

- [Faster 4K Direct I/O Reads With Linux 7.5 - Phoronix](https://www.phoronix.com/news/Linux-7.5-Faster-4K-Direct-Read)
- [VFS Iomap 7.5 Pull Request](https://lore.kernel.org/linux-kernel/)
- [Christoph Hellwig（作者）](https://kernel.org/pub/linux/kernel/people/hellwig/)
