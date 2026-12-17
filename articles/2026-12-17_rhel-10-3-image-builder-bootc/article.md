---
title: "Linux 镜像模式落地：RHEL 10.3 image builder CLI 转正"
date: 2026-12-17
slug: rhel-10-3-image-builder-bootc
category: 技术/解读
author: FreeLAMP.com
description: "解读 Red Hat 博客（Shane McDowell，2026-12-17）：RHEL 10.3 / 9.9 中 image-builder CLI（`image-builder` 命令）正式 GA——从 10.1/9.7 的 tech preview 转正，是 daemonless 构建服务，在 AppStream 仓库与 Red Hat 容器仓库提供；随 GA，bootc-image-builder 被弃用、未来版本移除。核心是把 container-native 的 image mode（bootc）转成各云/虚拟化/裸机的可启动镜像：预构建云基础镜像内置 hypervisor 驱动、cloud-init 脚本、cloud agent 配置，省去自己写 containerfile。容器目录新增六个基础镜像：rhel10/rhel-bootc（通用）、-aws（AMI）、-azure（VHD）、-gcp（GCE）、-kvm（QEMU/KVM）、-installer（裸机 anaconda installer），可直接作为 FROM 基础。首启注册：CLI 传 --registration + JSON，或 web console 填 activation key，部署后首次启动自动连 Red Hat Lightspeed 做库存跟踪与预测分析。image builder 可用 Hybrid Cloud Console 托管服务或本地 CLI/web console。"
published: true
---

# Linux 镜像模式落地：RHEL 10.3 image builder CLI 转正

> 原文：[Deploying bootable images in the cloud with image builder for Red Hat Enterprise Linux 10.3](https://www.redhat.com/en/blog/deploying-bootable-images-cloud-image-builder-red-hat-enterprise-linux-103)（Red Hat，Shane McDowell，Principal Product Manager，2026-12-17，2 分钟读）。这是一篇产品公告性质的短文，本文按原文整理并补上解读。

RHEL 的 **image mode**（镜像模式）——把操作系统当容器镜像来构建、测试、更新的那套工作流——一直有一个"最后一公里"问题：**容器镜像怎么变成能启动的机器**。

RHEL 10.3 这次补的就是这段路：`image-builder` CLI 转正，同时放出六个预构建的云/虚拟化/裸机基础镜像。

## 一、image-builder CLI 正式 GA

随 RHEL 10.3 和 9.9 发布，`image-builder` 命令（image-builder CLI）**正式 GA**：

- 它最早在 RHEL 10.1 / 9.7 以 tech preview 形式引入；
- 是一个 **daemonless（无守护进程）** 的构建服务，把定制化的 RHEL 镜像组装成针对特定目标平台优化的格式；
- 获取途径有两个：RHEL **AppStream 仓库**，以及 **Red Hat 容器仓库里的容器镜像**。

一个直接的影响：**随着 image-builder CLI 容器镜像 GA，`bootc-image-builder` 被弃用**，并将在未来 RHEL 版本中移除。如果你现在还在用 `bootc-image-builder` 做镜像转换，这是明确的迁移信号。

## 二、为什么需要"云优化基础镜像"

image mode 的主张是：不再给运行中的主机打补丁（包级更新），而是把整个 OS 当成一个 bootc 镜像来构建、测试、更新，用容器原生工具走 GitOps / OS as Code。

但从容器镜像到可启动镜像，中间隔着一层平台差异：**公有云和虚拟化平台各有自己需要的包和配置**——hypervisor 驱动、cloud-init 脚本、cloud agent 配置——才能达到最优运行状态。过去这些要靠自己研究、写进 Containerfile。

RHEL 10.3 的做法是：**把这些平台专属的东西预置进基础镜像**，开发者直接拿来用。

## 三、六个新的 bootc 基础镜像

Red Hat 容器目录里现在有以下六个基础镜像：

| 镜像 | 用途 |
|------|------|
| `rhel10/rhel-bootc` | 通用基础镜像 |
| `rhel10/rhel-bootc-aws` | Amazon Web Services AMI |
| `rhel10/rhel-bootc-azure` | Microsoft Azure VHD |
| `rhel10/rhel-bootc-gcp` | Google Cloud Platform GCE |
| `rhel10/rhel-bootc-kvm` | QEMU/KVM 虚拟机 |
| `rhel10/rhel-bootc-installer` | 裸机 anaconda 安装器 |

用法很直接——在 Containerfile 里作为 `FROM` 基础：

```
FROM registry.redhat.io/rhel10/rhel-bootc-kvm:latest
```

然后在这个基础上加你自己的定制层，再用 image builder 构建成目标平台的可启动镜像。可以在 RHEL 10 主机上本地构建，也可以用 Hybrid Cloud Console 上的托管 image builder 服务。

## 四、首启注册：镜像即插即管

image mode 的系统可以直接连到 **Red Hat Lightspeed**（提供跨云和数据中心的预测分析、库存跟踪）。配置方式：

- **CLI 用户**：传 `--registration` 标志，附一个含注册信息的 JSON 文件；
- **Web console 用户**（guided image creation）：在构建时填入从 Hybrid Cloud Console 生成的 activation key。

部署后系统首次启动会自动连到托管服务，就能像包模式的 RHEL 一样进入库存、收到 Lightspeed 分析。

## 五、怎么定性

这篇短文的信号价值大于技术细节：

- **image mode 从"理念"走向"可落地"**。过去 bootc 的门槛在"容器镜像怎么变成能跑的机器"，六个预构建基础镜像 + GA 的 CLI 把这个门槛拆掉了——你不再需要自己维护每个平台的驱动和 cloud-init 配置。
- **`bootc-image-builder` 退场**说明 Red Hat 在收敛工具链：从"多个实验工具"归一到"一个 GA 的 image-builder"。对正在用旧工具的人，迁移窗口已经开始。
- **OS as Code 的拼图补齐了一半**：GitOps 那半（容器化构建、版本化）早就有了，这次补的是"分发到各云/裸机"那半。首启注册又把它接回了 Red Hat 的运维体系。

对使用方的实际建议：如果你在多云环境维护 RHEL，且已经在用或考虑 image mode，现在可以评估把 `bootc-image-builder` 流程迁到 GA 的 `image-builder`，并直接用 `rhel-bootc-<platform>` 系列作为 FROM 基础——这是 Red Hat 官方背书、少维护一套平台配置的路线。

## 参考链接

- 原文：https://www.redhat.com/en/blog/deploying-bootable-images-cloud-image-builder-red-hat-enterprise-linux-103
- image builder 快速入门（原文链接）：Red Hat Hybrid Cloud Console
- 容器目录：registry.redhat.io/rhel10/rhel-bootc*
