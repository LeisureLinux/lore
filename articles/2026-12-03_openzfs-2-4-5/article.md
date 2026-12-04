---
title: "OpenZFS 2.4.5 发布：追上 Linux 7.3 LTS，八个多月修复一次打包"
date: 2026-12-03
slug: openzfs-2-4-5
category: 技术/解读
author: FreeLAMP.com
original_source: "一手核对：OpenZFS GitHub 官方发布页《zfs-2.4.5》（tag zfs-2.4.5，2026-12-03，发布者 tonyhutter）完整变更清单与 Supported Platforms、Phoronix 报道《OpenZFS 2.4.5 Released With Support For Linux 7.3》（Michael Larabel，2026-12-03），并对照 linuxiac 整理与 issue #20016（patchset 动机）说明。"
description: "解读 OpenZFS 2.4.5：距上一个 point release（8 月）八个多月积累的 2.4 系列修复总打包。最重要变化是 Linux 7.3 支持——从 2.4.4 的最高 7.2 提升，官方支持 Linux 4.18-7.3、FreeBSD 13.3/14.0 及更新；7.3 预计是 2026 年 LTS 内核（Alpine 3.25 同日已把它当 linux-lts）。修复涵盖：避免在 pool suspended 时 txg_sync_thread 忙等空转、RAID-Z 扩容拒绝过小替换盘/未 reflow 行按自身宽度重建/导入恢复失败保留 scratch 副本、pool rewind 加速并容忍轻微损坏、DDT 扩展跨 RAID-Z 扩容等多处修复、ARC 与 L2ARC use-after-free、xattr owner 检查死锁、加密数据集增量接收后用户计数错误、zstd 压缩块纠正接收、zpool status -c phy 查看 SAS PHY 统计、修复 6.11+ 内核写缓存检测与 ARM 上 SHA-256 检测。另有 block cloning 双重释放、设备移除遇 I/O 错误不再完成等数据面修复。"
published: true
---

12 月 3 日，OpenZFS 发布 **2.4.5**。这是 2.4 系列自 8 月上一个 point release 以来，**八个多月积累的修复总打包**——官方发布页的列表单行长度超过一百条。

最重要的一条在开头：**支持 Linux 7.3 内核**。

## 一、Linux 7.3：从「装不上」到正式支持

OpenZFS 2.4.4 的内核支持上限是 7.2。7.3 出来后， community 遇到了实打实的问题：GitHub issue #19032 记录了一个 DKMS 构建失败——内核 commit 移除了 `inode_operations.create()` 的 flags 参数探测所依赖的东西，configure 直接报错 `None of the expected "iops->create() interfaces were detected`，2.4.4 在 7.3 上根本配置不过。

2.4.5 把 7.3 兼容集整个 backport 了回来：官方 Supported Platforms 现在写的是 **Linux 4.18 - 7.3 kernels**，FreeBSD 仍是 **13.3 / 14.0 及更新版本**。具体改动包括 `inode_operations.create` 去掉 flag 参数、`bvec_iter.bi_bvec_done` 改名 `bi_offset`、给 kernel threads 提供 host filesystem 访问、用 `cpu_feature_enabled()` 替代 `static_cpu_has()` 等。

为什么这条这么要紧？因为 **Linux 7.3 预计是 2026 年的 LTS 内核**。同一天发布的 Alpine Linux 3.25 已经把它标成自己的 `linux-lts`；Fedora 45 也在用 7.3.3。ZFS 用户想在 LTS 内核上继续跑，2.4.5 是门槛。

## 二、数据面修复：不只是「兼容更新」

如果只是内核兼容，那这事一篇短讯就够了。但翻一遍 release notes，能看出这版修了不少真问题。挑几条要紧的：

**避免 suspended 池上的 CPU 空转。** `Don't busy-loop in txg_sync_thread() while the pool is suspended`——事务组同步线程在池挂起时会持续空转吃 CPU，这版修掉，还配了一条 ZTS 测试确保不再 spin。

**RAID-Z 扩容（raidz expansion）一连串修复。** 包括拒绝过小的替换设备、对尚未 reflow 的行用自身宽度重建、扩容时持有 rangelock 直到 repair 写完、导入恢复失败时保留 scratch 副本、避免 DDT 扩展跨 RAID-Z 扩容等。RAID-Z 扩容是 2.4 系列的大特性，这批修复是在给它打地基。

**池恢复提速并容忍轻微损坏。** `Speed up pool rewind and allow it to tolerate minor damage`——pool rewind（把池回滚到之前的状态）在元数据轻微损坏时原本更容易失败，现在更宽容也更快。

**几处内存安全与正确性修复。** ARC 与 L2ARC 的 use-after-free、xattr owner 检查里的死锁、克隆一个有 pending free 的块时的双重释放、加密数据集增量接收后的用户计数错误、zstd 压缩块的纠正接收（corrective recv）、接收时临时克隆名长度检查、receive_spill 调整大小时的越界访问。

**写缓存与加密检测。** 修复 6.11+ 内核上的写缓存检测，以及 ARM 上同时支持 SHA-512 时 `zfs_sha256_available()` 的误判。

**运维侧的新工具：** `zpool status -c phy` 显示 SAS PHY 统计，诊断 SAS 线缆/链路问题多了一个抓手。

## 三、性能与行为变化

几处在 release notes 里容易滑过去的：

- **L2ARC**：同步读重试路径的 use-after-free 修复、in-flight 写入时保留 L2HDR、不写入 MAC 不一致的加密缓冲；
- **block cloning**：rewrite 操作现在可以跳过已克隆和已快照的块；
- **设备移除**：遇到 I/O 错误时不再把移除流程标记完成（原来可能留下不一致状态）；
- **镜像重建**：不从 degraded 的子盘拷贝过期数据；
- **metaslab**：单盘 degraded vdev 上不再给每块都 gang；
- **zgenhostid**：生成的 hostid 现在用系统 CSPRNG 作种子。

## 四、怎么看待这次发布

三点判断：

**1）这是「LTS 配套」发布。** 7.3 是今年的 LTS 候选，发行版（Alpine、Fedora）已经跟上，ZFS 必须同步——否则整套存储栈在 LTS 上缺位。OpenZFS 用 backport 兼容集的方式把 2.4 系列抬到 7.3，而不是逼用户升到更新的 2.5 分支。

**2）八个多月的修复密度说明 2.4 分支还在活跃维护。** 一百多条变更里，真正的数据面 bugfix 占了大头——RAID-Z 扩容、DDT、ARC/L2ARC、加密接收、错误恢复，都是「出事就是数据问题」的部分。把这些收进一个 point release，比零散打补丁更省事。

**3）升级建议。** 如果你在 Linux 7.3 / Fedora 45 / 新 LTS 上跑 ZFS，2.4.5 是必须的版本；如果已经在 2.4.4 上稳定运行且内核未变，这版主要是修复已知的边缘场景，可以按自己的升级节奏来。FreeBSD 13.3/14.0+ 用户同样在支持范围内。

## 参考链接

- OpenZFS 官方发布页（含完整变更清单）：https://github.com/openzfs/zfs/releases/tag/zfs-2.4.5
- Phoronix 报道：https://www.phoronix.com/news/OpenZFS-2.4.5-Released
- Linux 7.3 兼容 issue：https://github.com/openzfs/zfs/issues/19032
