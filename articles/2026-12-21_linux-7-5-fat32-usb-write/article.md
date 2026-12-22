---
title: "Linux 7.5：FAT32 U 盘写入提速 2~3 倍，flush 选项下的 I_SYNC 修复"
date: 2026-12-21
slug: linux-7-5-fat32-usb-write
category: 技术/解读
author: FreeLAMP.com
description: "Linux 7.5 合入的 FAT 驱动修复：便宜 USB 3.0 U 盘（FAT32 + flush 挂载选项，UDisks 默认）写入速度从 6.8~9.1 MB/s 提升到 17.2~18.0 MB/s（约 2~3 倍），平均写请求从 293KB 增到 984KB。原因：FAT 驱动在 flush 模式下没设 I_SYNC，导致后台 flusher 和 close 时的 flush 并发写同一 inode，互相阻塞。修复加了一个 helper 确保 I_SYNC 被设置。高端 U 盘不受影响。补丁由 Bryanna Marihugh 和 OGAWA Hirofumi 编写（LLM 辅助）。"
published: true
---

# Linux 7.5：FAT32 U 盘写入提速 2~3 倍，flush 选项下的 I_SYNC 修复

> 原文：[Linux Now 2~3x Faster For Writing To Cheap USB Flash Drives With FAT32](https://www.phoronix.com/news/Linux-Faster-Writes-Cheap-Flash)（Phoronix，2026-12-21）。一手核对 FAT 驱动 7.5 Pull Request。

Linux 7.5 合入了一个**很具体但效果很大**的 FAT 驱动修复：便宜 USB 3.0 U 盘（FAT32）写入速度从 6~9 MB/s 跳到 17~18 MB/s。如果你的 U 盘是 FAT32 格式的、通过 UDisks 挂载（默认带 flush 选项），这个修复直接让你的拷贝速度翻倍。

## 问题：flush 模式下 I_SYNC 没设

**FAT32 + flush 选项的背景：**

UDisks（Linux 桌面的存储管理）挂载可移动介质时默认加 `flush` 选项。这个选项让每次 write 都 flush 到磁盘，防止断电丢数据——对 U 盘来说是合理的安全策略。

**bug：** FAT 驱动在 flush 模式下**没有设置 `I_SYNC` 标志**。`I_SYNC` 是 VFS 用来标记「这个 inode 正在被写入」的锁。没设 `I_SYNC` 的后果：

- 用户态 `close()` 时触发一次 flush（写数据）
- 后台 flusher（`pdflush`/`flush` 线程）同时也在写同一个 inode
- 两路写**并发**到同一文件，互相阻塞，I/O 请求被切成碎片

对高端 U 盘（控制器好、内部有缓存），这个并发问题被掩盖了。但**便宜 U 盘**（PNY 这种入门级，控制器弱、无缓存）上，碎片化的 I/O 请求直接让写吞吐崩到 6~9 MB/s。

## 修复

加了一个 helper 函数，确保 flush 模式下 `I_SYNC` 被正确设置。效果：

- close 和后台 flusher **不再并发**写同一 inode
- I/O 请求从碎片化（293KB 平均）变成**大块顺序写**（984KB 平均）
- 写吞吐从 6.8~9.1 MB/s → **17.2~18.0 MB/s**（约 2.5 倍）

测试硬件：PNY USB 3.0 U 盘（154b:00ed），FAT32，3GB 文件拷贝。

## 为什么便宜 U 盘受影响最大

便宜 U 盘的特点：
- 控制器没有 DRAM 缓存（或很小）
- 内部 NAND 写入速度慢、随机写更慢
- 控制器固件对并发 I/O 处理差

当 Linux 把 I/O 切成 293KB 的碎片请求、还让两路并发时，便宜控制器的固件调度直接崩了。高端 U 盘有缓存吸收碎片、控制器能处理并发，所以差别不大。

修复后 984KB 的顺序大块写，便宜控制器也能高效处理——NAND 顺序写和随机写的速度差可以到 5~10 倍。

## 适用场景

- **U 盘拷贝大文件**（视频、镜像、备份）
- ** FAT32 格式的可移动存储**（U 盘、SD 卡、CF 卡）
- **通过 UDisks 自动挂载的介质**（桌面环境默认）
- **嵌入式设备**（用 FAT32 SD 卡的树莓派、工业设备）

## 注意

- 需要 **Linux 7.5**（预计 2027 年 1 月进 mainline）
- 只对 **FAT32 + flush 选项**生效；ext4/NTFS/exFAT 不受影响
- 高端 U 盘（Samsung T7、SanDisk Extreme Pro 这种带 DRAM 缓存的）改善不明显
- 如果你手动 `mount -o flush` 挂 FAT32 U 盘，也受益
- 补丁由 Bryanna Marihugh 和 OGAWA Hirofumi 编写，**LLM 辅助**（commit message 里明确提到）

## 一个有趣的细节

这个补丁的 commit message 里明确写了是 LLM 辅助编写的。Linux 内核的补丁越来越多地由 AI 辅助编写，但经过 maintainer 审查和 benchmark 验证。这个修复的效果（2.5 倍）是实打实的数字，不是 AI 幻觉。

## 参考

- [Linux Now 2~3x Faster For Writing To Cheap USB Flash Drives With FAT32 - Phoronix](https://www.phoronix.com/news/Linux-Faster-Writes-Cheap-Flash)
- [FAT 驱动 7.5 Pull Request](https://lore.kernel.org/linux-kernel/)
