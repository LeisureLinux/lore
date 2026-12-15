---
title: "systemd 263-rc3：本地机器名收紧为单标签，堵住 DNS 影子劫持"
date: 2026-12-11
slug: systemd-263-rc3
category: 技术/解读
author: FreeLAMP.com
description: "解读 systemd 263-rc3（2026-12-11 发布，Phoronix 报道）。本篇重点不是常规 bug 修复，而是 Lennart Poettering 在发布前一周推入的一项收紧：nss-mymachines 与 systemd-resolved 的 machined 钩子现在只解析「单标签」机器名（名字里不能带点）。此前一台注册为 foo.example.com 的机器，其本地解析会 shadow（遮蔽）真正的全球 DNS 同名记录，等于在本地劫持一个全球名字；收紧后，机器名对客户端只以单标签形式暴露，machined 对机器名子树下的名字统一返回 NXDOMAIN。另附 263 开发线已确定的两个安全向默认变更：AF_VSOCK 按网络命名空间隔离（内核 ≥ 7.0 时默认 net.vsock.child_ns_mode=local），ProtectSystem=strict 下 /run/ 恢复为只读。systemd 263 stable 版随后放出。"
published: true
---

# systemd 263-rc3：本地机器名收紧为单标签，堵住 DNS 影子劫持

12 月 11 日，systemd 263-rc3 发布。按惯例，rc3 就是稳定前的最后一轮收尾——Phoronix 的原话是，除了一堆最后时刻的 bug 修复，只有一项**最后时刻的行为变更**值得单拎出来。

这项变更不大，但它堵的是一个真实的安全面：**本地注册名字可能遮蔽全球 DNS 名字**。（Phoronix 报道：Michael Larabel，2026-12-11。[原文链接](https://www.phoronix.com/news/systemd-263-rc3)。）

## 一、先说清 machined 是干什么的

`systemd-machined` 负责跟踪本机上的「机器」——物理机本身、`systemd-nspawn` 容器、QEMU 虚机。每台机器拿到一个名字（通常就是主机名），这个通过 `nss-mymachines` 这个 NSS 模块和 systemd-resolved 的钩子暴露出去：你直接 `getent hosts <machinename>` 或 `ping <machinename>`，就能解析到那台容器/虚机的 IP，不用手写 `/etc/hosts`。

这套机制在容器/虚机组里很方便。但它带来一个副作用：**本地注册的名字会参与解析，而且优先级高过外部 DNS**。

## 二、rc3 收紧的具体内容

Phoronix 报道的原文要点，用中文转述如下（英文原文引用只留这一处）：

> "nss-mymachines and the resolved hook of systemd-machined now only resolve machines whose names consist of a single label. In other words no dots."

拆开来看就是三条：

1. **机器名只允许单标签**——名字里不能带点。`nss-mymachines` 和 resolved 的 machined 钩子，现在只解析这种名字。
2. **带点名字的解析被关掉**——一台机器即使历史上注册成了 `foo.example.com`，本地也不再解析它。
3. **机器名子树统一 NXDOMAIN**——`systemd-machined` 现在对「某机器名之下」的名字返回 NXDOMAIN，不再让本地解析去碰它。

## 三、为什么要堵这件事

Phoronix 点得很直接：旧行为下，如果有一台机器注册成了 `foo.example.com` 这种带点名字，那么**在本地**，这个名字就能被解析——解析结果是那台本地机器的 IP，而不是真正 `example.com` 域下那个全球 DNS 记录。

这就是所谓的「shadow（影子/遮蔽）」：同一个名字，本地和全球各指一个目标。后果有两类：

- **静默流量劫持**：应用在本机连 `foo.example.com`，本来应该走全球 DNS 到对方服务器，结果被本地解析拐到本地那台机器上。哪怕操作者自己没干坏事，也是一条不经过预期的路径。
- **本地名字抢注（hijack）**：谁先把本机机器注册成 `foo.example.com`，谁就能在本机范围内让这个全球名字指向自己。在开发机、CI runner、CI 集群里，机器名往往可控——这就成了一个**本机范围的 DNS 投毒点**。

收紧之后，机器名只对单标签开放，客户端无法通过 machined 注册一个能覆盖全球 DNS 名字的形状。

## 四、这条改动的时间点为什么值得注意

rc3 是 stable 发布前的最后一个候选版本。这种「发布前最后一周才推入的行为变更」，通常意味着两件事之一：

- 要么是维护者刚意识到这个行为比原先想的更危险；
- 要么是上游讨论后认为**必须在这个版本收口**，不能等下一个大版本。

systemd 263 这条属于第二类：Poettering 在发布前一周单独推入，明确目标是「收紧 machined / resolved 集成规则」。它和 263 开发线里另两个已经写进 release notes 的「默认行为收紧」是同一个思路——

- **AF_VSOCK 按网络命名空间隔离**：默认 `net.vsock.child_ns_mode=local`（内核 ≥ v7.0 时生效），带私有网络的服务（`PrivateNetwork=yes`、带私有网络的容器）默认不能再通过 vsock 摸到主机或别的路径上的 vsock 服务。
- **`/run/` 在 `ProtectSystem=strict` 下恢复只读**：从 v248 起 `MountAPIVFS=` 生效时 `/run/` 一直是错误可写，这个默认漏洞现在收口；需要可写 `/run/` 的服务必须显式 `ReadWritePaths=` 或 `RuntimeDirectory=`。

三条放在一起，是 263 的一股明显倾向：**把「本地默认能看到/触达的东西」的边界往回收**——本地容器名不 shadow 全球 DNS、vsock 不跨网络命名空间、`/run/` 不因 mount 选项而意外可写。

## 五、对使用方的实际影响

- **跑 `systemd-nspawn` / 虚机、用 machined 名字互访的**：确认机器名都是单标签（就是正常的主机名，不带点）。带点名字以前能解析的，263 起不解析，**这是行为破坏，不是 bug**。
- **依赖 vsock 跨网络命名空间通信的容器化部署**：默认会被切断，需要显式恢复（drop-in 里 mask `net.vsock.child_ns_mode`，并重建 initrd）。
- **依赖 `ProtectSystem=strict` 下 `/run/` 可写的服务**：现在会写失败，加 `ReadWritePaths=/run/xxx` 或 `RuntimeDirectory=`。

263 stable 版随后放出。升级前，对这三条默认变更逐一过一遍——这是动 PID1 与命名空间语义，不是普通的库升级。

## 六、判断

这条改动本身很小，但它是 2026 年 Linux 系统「本地信任边界收紧」这条线上的又一枚钉子。machined 这个名字暴露机制本来是给容器/虚机组用的便利，但它天然带着「本地可注册名字」这个面，而这个面一旦与全球 DNS 重叠，就变成攻击面。Poettering 选择在最贴近 stable 的 rc 上把它关掉，而不是留到下一个大版本，这个判断是对的：**安全面上的默认收紧，越早越好**。

一句话收尾：systemd 263-rc3 的头条不是新特性，而是把「本地机器名不得带点」写死——堵的是一条「在本机把全球名字指向自己」的路。

## 参考链接

- Phoronix 原文：https://www.phoronix.com/news/systemd-263-rc3
- systemd v263-rc3 release notes：https://github.com/systemd/systemd/releases/tag/v263-rc3
- 我们 08-26 的 262-rc1 解读：https://freelamp.com/articles/2026-08-26_systemd-262-rc1/
- 我们 09-22 的 262 正式版解读：https://freelamp.com/articles/2026-09-22_systemd-262-released/
