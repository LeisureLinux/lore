---
title: "Alpine Linux 3.25 发布：容器发行版跳上 Linux 7.3 内核"
date: 2026-12-03
slug: alpine-linux-3-25
category: 技术/解读
author: FreeLAMP.com
original_source: "一手核对：Alpine Linux 官方公告《Alpine Linux 3.25.0 Released》（2026-12-03）全文、Alpine release branches 支持表、Phoronix 报道（Michael Larabel，2026-12-03），并与 vinish.dev 对 3.25 破坏性变更的整理交叉对照（其细节以官方 wiki/公告为准）。"
description: "解读 Alpine Linux 3.25.0：v3.25 稳定系列首个版本。linux-lts 从 6.18 跳到 Linux 7.3（PCB 官方预计 7.3 才是 2026 年的 LTS，而非 12 月底出的 7.4），树莓派内核仍留 6.18；PostgreSQL 19 成默认、PG16 移除、PG17 移到 community。桌面 GNOME 51 / KDE Plasma 6.8 / COSMIC 1.12；工具链 Ruby 4.0、Node.js 26.13 LTS、LLVM 23、Rust 1.100、Go 1.27、.NET 11、Docker 29.10、Valkey 9.2、Xen 4.22、GRUB 2.16。升级注意：apk upgrade --available、GRUB 用户必须重跑 grub-install、PG16 先迁移。破坏性变更含 Docker 29 不再自动把 loopback 当不安全 registry、Python dbm.ndbm 拆到 python3-ndbm、Kea Control Agent 移除、部分架构禁用 legacy iptables（nftables 不受影响）。支持到 2028-11-01。"
published: true
---

12 月 3 日，Alpine Linux 发布了 **3.25.0**，v3.25 稳定系列的第一个版本。

Phoronix 的标题很简单：《Alpine Linux 3.25 Released With Linux 7.3 Kernel, PostgreSQL 19 Default》。但这一版有个很有意思的时间点选择——**它跳过了 7.4，直接把 7.3 当成了 LTS**。

## 一、为什么是 7.3，而不是版本号更大的 7.4

官方公告写得很直接：`linux-lts` 内核从 **6.18 升级到 7.3**；树莓派内核仍是 6.18。

这里要补一个背景：截至发布时，kernel.org 还没正式宣布哪个版本是 2026 年的 LTS。Phoronix 的解读是——**Linux 7.3 预计才是今年的 LTS kernel，而不是 12 月底会出来的 7.4**。Alpine 已经直接把 7.3 标成自己的 `linux-lts`。

换句话说，Alpine 这次押注了 7.3 的长期支持地位。对一个以容器和嵌入式为主战场、极其在意内核生命周期的发行版来说，这是个明确的信号。想继续留在 6.18 长期系列的用户还有一个 `linux-lts6.18` 包，会跟到 Alpine 3.26 到来为止。

## 二、PostgreSQL 19 上位，16 出局

数据库方面，**PostgreSQL 19 成为默认版本**。PG16 从仓库移除，官方要求**升级前先迁移**；PG17 从 main 挪到 community 仓库，17、18、19 仍可安装。

对容器用户来说，PostgreSQL 默认版本的变化会直接影响基于 `postgres:alpine` 之类镜像的部署——升级前值得确认应用和备份工具兼容 19。

## 三、工具链与桌面：一次大版本号集体跳

Alpine 3.25 的版本号列表相当长，挑重点：

- **语言运行时**：Ruby 4.0、Node.js 26.13（LTS）、Go 1.27、Rust 1.100、Perl 5.44、.NET 11.0、Crystal 1.22
- **编译与基础设施**：LLVM 23、GRUB 2.16、Xen 4.22、Docker 29.10、Valkey 9.2、ISC Kea 3.2
- **桌面**：GNOME 51、KDE Plasma 6.8、COSMIC 1.12、Qt 6.12

.NET 8 和 9 因 EOL 被移除；一些老包也被清掉：redict / hiredict（让位给 Valkey）、ceph18、nextcloud32、wlroots0.19 等。

## 四、升级前必须注意的几件事

官方公告的 Upgrade notes 有三条硬要求：

**1）跨大版本升级必须用 `apk upgrade --available`。** 这是 Alpine 跨版本升级的标准动作，别用普通 `apk upgrade`。

**2）GRUB 用户升级后必须重跑 `grub-install`（EFI 用 `grub-install --efi-directory=...`）**，确保新的 GRUB 2.16 真正写进磁盘。

**3）PostgreSQL 16 已移除**，先迁移到新版本再升级。

还有几条值得留意的行为变化：

- **Docker 29.10**：在 `daemon.json` 或用启动参数配置 insecure registry 时，引擎**不再自动把 127.0.0.1、::1 这类 loopback 地址当作不安全 registry**——本地测试 registry 要显式写条目。
- **Python**：`dbm.ndbm` 拆到独立的 `python3-ndbm` 包；新增 `python3-extra` 包收录所有原生标准库扩展（含 zstd、uuid）。精简镜像里依赖 dbm 的可能要补包。
- **Kea 3.2** 移除了 Kea Control Agent（上游动作）。
- **部分非主流架构的内核禁用 legacy iptables**；默认 nftables 后端不受影响。
- 生成的镜像现在默认指向 `cdn.alpinelinux.org`，老的 `dl-cdn` 地址仍可用。

另外官方特别提醒：**`/` 和 `/usr` 分在不同文件系统（本身就不受支持）的用户，升级要格外小心**。

## 五、一点观察

Alpine 这一版连着两个「默认版本」的移动——内核跳到 7.3、数据库跳到 19——都是对「长期可用性」的下注。7.3 还没被 kernel.org 正式封 LTS，Alpine 就先按 LTS 对待，这种抢跑在轻量级发行版里不多见。

对容器用户来说，最实际的三件事：**升级用 `--available`、GRUB 重跑 `grub-install`、检查自己的镜像是否被 Docker 29 的 registry 变化影响**。

v3.25 分支会支持到 **2028-11-01**，时间很充裕，不用急着升。

## 参考链接

- Alpine 官方公告：https://alpinelinux.org/posts/alpine-3.25.0-released/
- Alpine 发布分支与支持表：https://www.alpinelinux.org/releases/
- Phoronix 报道：https://www.phoronix.com/news/Alpine-Linux-3.25
