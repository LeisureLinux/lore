---
title: "LibreVDDK：VDDK 下架三个月后，开源替代品来了"
date: 2026-12-22
slug: librevddk-vddk-open-source-replacement
category: 技术/解读
author: FreeLAMP.com
description: "2026 年 8-9 月 Broadcom 把 VMware VDDK 的公开下载收紧到 TAP 合作伙伴，Azure Migrate、MTV、Nutanix Move、virt-v2v、nbdkit 全线受影响（我们 9 月写过这件事）。三个月后答案来了：LibreVDDK（Apache 2.0），一个 clean-room 的 VixDiskLib 8.0.3 drop-in 替代——同名 .so/.dll、同 C 接口、43 个公开函数、3 种传输（NBDSSL/NBD + Linux 上的 HotAdd）、测过 vSphere 6.7→9.1、0 行 VMware 代码。血统：Andrija Panić 的 OpenVDDK（只读）→ AltaStor fork（加写 + Windows x64），类比 LibreSSL 之于 OpenSSL。写入默认关闭，只写关机 VM 的当前盘，不回落明文 NBD。当前版本 26.12.09。"
published: true
---

# LibreVDDK：VDDK 下架三个月后，开源替代品来了

> 原文：[LibreVDDK: The Free Open-Source Drop-in for VMware VixDiskLib](https://www.vladan.fr/librevddk-the-free-open-source-drop-in-for-vmware-vixdisklib-that-powers-reliable-vmware-backups-and-v2v-tools/)（Vladan Seget，ESX Virtualization，2026-12-21）。一手核对 [librevddk.org](https://librevddk.org/)、[GitHub AltaStor/librevddk](https://github.com/AltaStor/librevddk)、[COMPATIBILITY 账本](https://github.com/AltaStor/librevddk)。

9 月我们写过 [Broadcom 下架 VDDK 下载](https://freelamp.com/articles/2026-09-08_vmware-vddk-broadcom-pull-downloads/)——Azure Migrate、Red Hat MTV、Nutanix Move、virt-v2v、nbdkit 全线受牵连，当时给的结论是「企业该把 Plan B 提上日程」。

**三个月后，Plan B 来了。**

## LibreVDDK 是什么

**LibreVDDK** 是一个 **clean-room 的 VixDiskLib 8.0.3 drop-in 替代品**，Apache 2.0 开源。

它的全名很有意思：**VMware Dependency Delete Kit**——故意蹭 VDDK 这个缩写，但明确写着「不是 VMware 那个虚拟磁盘开发套件」。官网上写得很直白：**「把库换掉，程序不用改」**。

- 源码：[github.com/AltaStor/librevddk](https://github.com/AltaStor/librevddk)（Apache 2.0）
- 官网：[librevddk.org](https://librevddk.org/)
- 维护方：**AltaStor**（爱沙尼亚 Norvitex OÜ），做免费开源的 VMware / Hyper-V 备份复制软件
- 当前版本：**26.12.09**（2026-12-09 发布），首个版本 26.11.27

## 血统：从 OpenVDDK 到 LibreVDDK

这个项目的来历清楚：

1. **Andrija Panić** 先写了 **OpenVDDK**——一个独立的 VMDK 读取实现（**只读**）。
2. **AltaStor fork 了它**——「就像 LibreSSL 从 OpenSSL 长出来那样」——加上**写入支持**和 **Windows x64**。

目标写得很明确：**与公开的 VixDiskLib API 和行为 100% 兼容**，这样项目就不用改源码，也不会丢掉用户依赖的行为。

## 「drop-in」到底是什么意思

不是「API 差不多」，是**同名同接口**：

- **Linux x86-64**：构建为 `libvixDiskLib.so.8.0.3`，带 `.so.8` 和 `.so` 链接（glibc 2.28+）
- **Windows x64**：构建为 `vixDiskLib.dll` + 导入库 `vixDiskLib.lib`（Windows 10 / Server 2016+，不需要额外的 C 运行时）

应用程序**直接加载它**，源码不用改。而且兼容性**逐函数记录**，你可以核对自己用到的调用。

## 数字

| 项 | 值 |
|---|---|
| 公开函数 | **43 个**（VixDiskLib 8.0.3 的全部公开函数） |
| 测过的 vSphere | **6.7 → 9.1**（6.7 U3、7.0.3、8.0.3、9.1.1），经 vCenter 或独立 ESXi |
| 传输 | **NBDSSL 和 NBD**（两平台）+ **HotAdd**（仅 Linux，走 vCenter） |
| VMware 代码行数 | **0**（clean-room，带溯源记录） |

**写入**是 AltaStor 加上去的部分，也是这次的关键增量——只读的替代品解决不了恢复场景。

## 写入的设计：默认关闭，而且很谨慎

| 规则 | 说明 |
|---|---|
| **默认关闭** | 即使程序默认以可写方式打开磁盘（比如不带 `-r` 的 nbdkit），升级库之后仍然是只读 |
| **只写关机 VM 的当前盘** | 不允许指定快照 |
| **磁盘格式** | Flat、sparse、SEsparse |
| **不回落明文** | **永远不会从 NBDSSL 回落到明文 NBD**；每次 NBD 写入打开都会在日志里警告 |
| **安全联锁不是访问控制** | 谁能写由 vCenter / ESXi 账号权限决定 |
| **测过的范围** | 写入只在 vSphere 8.0.3 + VMFS 上测过 |

打开写入有两种方式（都在程序外面设）：

```ini
# /etc/librevddk/vddk.conf
OpenVDDK.nbd.write = "true"
OpenVDDK.hotadd.write = "true"
```

```bash
# 或环境变量
OPENVIX_NBD_WRITE=1
OPENVIX_HOTADD_WRITE=1
```

## 兼容性账本：43 个函数的诚实分级

这是我觉得做得最好的部分——**不吹「完全兼容」，而是逐函数列状态**：

| 状态 | 数量 | 含义 |
|---|---|---|
| 已支持 | **8** | 实现 + 差分测试 |
| 部分支持 | **21** | 有文档化的子集；其他输入会明确失败 |
| 计划中 | 1 | 已导出，暂时返回 NOT_SUPPORTED |
| 设计上不支持 | 3 | 不会实现 |
| 尚未调查 | **10** | 在定性前明确失败 |

**没支持的一律显式失败**，并在 notes 里写错误——不是静默返回垃圾。这个设计对调用方友好得多。

## 工程细节：clean-room 和可复现

**没有一行 VMware 代码。** 写法是：公开文档 + 链接所需的事实 + 观察 VMware 的库运行时**可见的行为**。每一项行为怎么学来的都有记录：

- `docs/CLEAN-ROOM.md`、`PROVENANCE.md`
- `docs/observations/` 下的观察记录
- 写入部分记在 `docs/decisions/` 的 D-A001 到 D-A004

**可复现构建：** 每次构建都在固定版本的 AlmaLinux 8 容器里离线跑（rootless Podman）；Windows 交叉编译在 Debian 13 上用 mingw-w64。`make repro` **构建两次并逐字节比较**。

**测试三层：**
1. **ABI 门禁**
2. 原生 C 一致性测试
3. **对着 VMware 官方 VDDK 做差分运行**——你自己提供只读的官方库作为输入

## 新增：Go 模块（不用 cgo）

26.12.09 加了个挺实用的东西：

```
import librevddk "github.com/AltaStor/librevddk/go"
```

**不需要 cgo、不需要 C 工具链、不需要库文件**——库直接编进你的程序。Linux 和 Windows 都支持，读写走 HotAdd / NBDSSL / NBD，规则、错误码和消息跟 C 调用一样。

磁盘是 `io.ReaderAt` / `io.WriterAt`，**可以多个 goroutine 同时用**。写入仍然要在程序外面打开。

Go 接口目前是 version 0，可能随版本变。发布标签规则：`v0.YY.MDD`，所以 26.12.09 就是 `v0.26.1209`。

## 谁在用

官网列的**已验证应用**：

- **AltaStor Backup & Replication**
- **AltaStor V2V Converter for Windows**
- **nbdkit VDDK plugin**
- **virt-v2v**

**AltaStor B&R v26.11** 里可以**按环境或按任务选磁盘 API**：LibreVDDK（新装默认）、官方 VMware VDDK（如果你有权限）、或纯 vSphere SOAP。这个「三选一」在混合环境里很实用。

另外 **AltaStor V2V Converter v26.12.14**（Windows x64）用 LibreVDDK 的 `vixDiskLib.dll` 访问 VMware 虚拟磁盘，可以在 **vSphere 和 Hyper-V 之间双向转换关机 VM**，不改源 VM 也不改源磁盘，也可以只转单个虚拟磁盘。

## 对照 9 月那篇：Plan B 清单变了

9 月那篇给的方案里，现在多了一条：

| 场景 | 9 月的答案 | 现在的答案 |
|---|---|---|
| Azure Migrate | 切 agent-based 迁移 | 多了 LibreVDDK 这条路（如果工具链支持替换库） |
| Red Hat MTV / OpenShift | 找 Broadcom 要副本；等 storage copy offload | 同上 + LibreVDDK |
| Nutanix Move | TAP 计划要合法副本；存储级复制 | 同上 + LibreVDDK |
| virt-v2v / nbdkit | 卡住 | **直接换库**（官方已验证） |
| Proxmox | 不受影响（内置导入器不依赖 VDDK） | 不变 |

**关键差别：** 以前只能「绕开 VDDK」或者「找 Broadcom 要」，现在可以「**换掉 VDDK**」。

## 我的评价

**这件事的意义不在技术，在「可替代性」：**

1. **9 月的判断被验证了。** 当时说「堵 VDDK 会加速客户转向不依赖它的方案」——三个月后，替代品出现了，而且是 Apache 2.0、可再分发、clean-room。

2. **工程态度比功能更值钱。** 逐函数兼容性账本（8/21/1/3/10 分级）、不回落明文 NBD、写入默认关闭、可复现构建、差分测试对着官方库跑——**这些是「我知道自己还不完整，所以我把边界标清楚」的做法**。对比一下 Broadcom 那边「不公告、不解释、直接 404」，反差很大。

3. **clean-room 这个约束很重要。** 「0 行 VMware 代码、有溯源记录」是它能合法存在的前提。如果它是从 VDDK 反编译或者抄了代码，Broadcom 的律师函早就到了。

4. **AltaStor 的动机也不难猜。** 它是做免费开源 VMware 备份的——没有可再分发的 VDDK，它自己的产品就没法分发。**fork OpenVDDK 加写入，本质是自救**，但顺手把整个生态的公共依赖问题解决了。这个模式（LibreSSL / OpenSSL）在开源史上反复出现。

**要注意的：**

- **写入只在 vSphere 8.0.3 + VMFS 上测过**。备份（读）成熟得多，恢复（写）还是新东西。
- **10 个函数「尚未调查」**，21 个「部分支持」——你的工具如果用到这些调用，会明确失败（好事，但也是限制）。
- **HotAdd 只有 Linux 有**，Windows 上只有 NBDSSL / NBD。
- **4 星，0 open issue**——非常新的项目（2026-11-24 建仓），社区还没起来。
- **作者提醒：** 任何备份技术，上生产前**在实验环境里把恢复完整测一遍**，原地恢复和异地恢复都要测。

**一句话：** VDDK 下架是一次「供应商收回退出权」的动作；LibreVDDK 是社区用三个月给出的回答——**一个 Apache 2.0、clean-room、能读也能写的 drop-in**。它还不完整（43 个函数里只有 8 个是完整支持），但它证明了这条路走得通。

## 参考

- [LibreVDDK: The Free Open-Source Drop-in for VMware VixDiskLib - Vladan Seget](https://www.vladan.fr/librevddk-the-free-open-source-drop-in-for-vmware-vixdisklib-that-powers-reliable-vmware-backups-and-v2v-tools/)（2026-12-21）
- [librevddk.org](https://librevddk.org/)
- [GitHub: AltaStor/librevddk](https://github.com/AltaStor/librevddk)（Apache 2.0）
- [前文：Broadcom 下架 VDDK 下载](https://freelamp.com/articles/2026-09-08_vmware-vddk-broadcom-pull-downloads/)（2026-09-08）
- [AltaStor](https://altastor.com/)
- [OpenVDDK（Andrija Panić）](https://github.com/andrijapanicsb/openvddk)
