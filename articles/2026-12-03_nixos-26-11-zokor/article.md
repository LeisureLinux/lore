---
title: "NixOS 26.11 Zokor 发布：8486 个新包与后量子 SSH 主机密钥"
date: 2026-12-03
slug: nixos-26-11-zokor
category: 技术/解读
author: FreeLAMP.com
original_source: "一手核对：NixOS 官方发布公告《NixOS 26.11 released》（2026-12-03，发布经理 Scrumplex 与 yayayayaka）、NixOS 26.11 官方发布说明全文（含 nixos 与 nixpkgs 两部分）、NixOS 手册附录 B Release Notes、nixpkgs 仓库 rl-2611.section.md 与 nixos 模块发布说明原文；对照 LWN 简讯（Article 1111447）。"
description: "解读 NixOS 26.11『Zokor』：3348 名贡献者 73910 次提交，新增 8486 个包、更新 23965 个、移除 3098 个；新增 135 个模块与 2276 个配置选项。GNOME 51、GCC 16（LLVM 保持 21）、Nix 2.35、PostgreSQL 18 默认。安全相关变化集中：OpenSSH 默认生成混合后量子 ML-DSA 44/Ed25519 主机密钥（/etc/ssh/ssh_host_mldsa44_ed25519_key）；Podman 6 全面转向 nftables/SQLite/netavark/pasta，建议 nixos-rebuild boot 后重启完成迁移；newuidmap/newgidmap 从 setuid-root 改为 file capabilities；pkexec setuid 包装改为可选；security.wrappers 只接受 ELF；防火墙 checkReversePath 默认改 loose。破坏性变更还有 Python 2 从顶层包集移除、PHP 指向 8.5、大量模块重写。支持到 2027-06-30，26.05 Yarara 于 2026-12-31 EOL。"
published: true
---

12 月 3 日，NixOS 发布经理 Scrumplex 和 yayayayaka 宣布 **NixOS 26.11「Zokor」**正式可用。LWN 的简讯只给了三个数字：8486 个新包、23965 个包更新、GNOME 51 与 GCC 16。

但把官方发布说明的两个部分通读一遍会发现，这版真正的看点在**安全默认值**上——**SSH 主机密钥默认带上后量子算法**，Podman 6 强制迁移，一批 setuid 包装被收紧。

## 一、这一版的体量

先看官方给出的数据：

- **3348 名贡献者**，自上一版以来提交了 **73910 次 commit**；
- Nixpkgs 新增 **8486** 个包，更新 **23965** 个，移除 **3098** 个过时包（官方说这是为了保持包集可维护和安全）；
- NixOS 侧新增 **135 个模块**、**2276 个配置选项**；移除 36 个模块、759 个选项。

版本号 26.11 对应 2026 年 11 月，实际发布日是 12 月 3 日。这版会拿到 **7 个月**的错误修复与安全更新，直到 **2027-06-30**；旧版 26.05「Yarara」已经弃用，2026-12-31 之后停止安全更新。

桌面与工具链：GNOME 升到 **51「A Coruña」**，GCC **16**（LLVM 保持 21），Nix 升到 **2.35**。新装系统（stateVersion ≥ 26.11）的默认 PostgreSQL 是 **18**。

## 二、SSH 主机密钥默认带上后量子算法

这是我认为这版最值得单独拎出来的一条。

发布说明原文：**`services.openssh` 现在默认生成一把混合后量子 ML-DSA 44/Ed25519 主机密钥**，放在 `/etc/ssh/ssh_host_mldsa44_ed25519_key`。

拆开看：

- 它是**混合（hybrid）**密钥：经典 Ed25519 加 NIST 标准化的 ML-DSA 44（CRYSTALS-Dilithium）；
- 这是**主机密钥**（host key），也就是服务器向客户端证明「我就是这台机器」的那把钥匙，不是用户的登录密钥；
- 「默认生成」意味着新装系统开箱就有，不用自己配。

为什么重要？因为 SSH 主机密钥是**长期密钥**，一次生成可能用好几年。 adversary 今天记录流量，等量子计算机成熟后就有意义的场景——这正是「先收集、后解密」逻辑在 SSH 上的对应物。混合方案的做法是：只要 Ed25519 和 ML-DSA 有一个没被攻破，身份验证就还成立。它给迁移期上了一道双保险。

这也和本号最近写过的 NSA 后量子迁移、WireGuard 作者谈 PSK 是同一个趋势：**后量子不再只是密码学圈的议题，它开始成为发行版的默认配置。**

## 三、Podman 6：一次不留情面的大迁

Podman 从 5.x 跳到 6，NixOS 的发布说明列了一长串破坏性变更，基本是「把历史包袱一次清空」：

- **BoltDB 支持移除**——从 5.8.0 起 Podman 开机时会自动迁到 SQLite，这版彻底删掉；
- **iptables 支持移除**——无条件使用 **nftables** 后端。副作用：**rootful 容器的自定义网络里，DNS 在没有相应防火墙规则时不再工作**（用 iptables 或 nftables 防火墙后端时），firewalld 后端不受影响；新增 `virtualisation.podman.dns` 配置 DNS 流量;
- **netavark 成为唯一网络后端**；
- **slirp4netns 不再支持 rootless**——`pasta` 是现在唯一选项，已有容器要用 `podman system migrate` 迁移；
- 配置文件按 **UAPI.6 配置规范**重写，拆成 common / rootful / rootless 三份；设置过 `graphroot` / `runroot` 的要把它们从 common 挪到 rootful 配置里。

官方的建议很明确：**用 `nixos-rebuild boot` 升级然后重启**，好让 BoltDB 迁移跑完、清掉残留的 iptables 规则。另外 `--init` 容器要重建才能用上新的稳定 init 路径。

## 四、一组安静但重要的安全默认值

除了 SSH 密钥，还有几条收紧默认值的改动，值得运维留意：

**1）newuidmap / newgidmap 告别 setuid-root。** 改用 `cap_setuid` / `cap_setgid` file capabilities，和 shadow 的 `--with-fcaps` 安装模式及其他主流发行版一致。Rootless 容器（Podman、docker-rootless、非特权用户命名空间）不受影响。唯一行为差异：通过 `/etc/subuid` 映射宿主 uid 0（NixOS 默认从不这么配）现在还需要 `cap_setfcap`。

**2）pkexec 的 setuid 包装变成可选。** 新增 `security.polkit.enablePkexecWrapper`，默认不启用。

**3）security.wrappers 只接受 ELF 可执行文件。** 官方给的理由就是两个字：安全。

**4）防火墙反向路径检查默认改 `loose`。** 为对齐上游 systemd，`networking.firewall.checkReversePath` 默认值从严格改为宽松；需要严格过滤的环境必须显式写 `= "strict"`。这是个会改变网络行为的默认值，升级前值得确认自己的环境。

## 五、清理与破坏性变更：升级前要看的单子

这版移除/变更的东西不少，挑几条影响面大的：

- **Python 2 从顶层包集移除**。`python2`、`python27`、`python2Packages` 以及旧的 `python` / `pythonPackages` 别名现在会直接抛错并指向 Python 3。唯一残留的 Python 2 解释器是 `resholve` 包里为 `oil` 依赖内嵌的那份，不对外提供。
- **PHP 指向 8.5**；PostgreSQL 14 因 EOL 移除。
- **Kafka 全系只剩 KRaft**——ZooKeeper 模式支持被删，`apacheKafka_3_9` / `4_0` 包移除，`services.apache-kafka.zookeeper` 选项也没了。
- **GitLab 18 → 19**，要求 PostgreSQL ≥ 17；Gitea 28 要求设置 `ROOT_URL` 且默认关闭自助注册。
- **Firefox 不再默认允许静默降级**（可能导致浏览器状态丢失），需要降级时用 `-allow-downgrade` 或 `MOZ_ALLOW_DOWNGRADE=1`。
- **strongSwan 6.1** 默认只接受 IKEv2 作为 responder；Apache 外一堆服务模块被重写或移除（paperless-ngx 3.0、Alfresco、dspam、sickbeard 等）。
- `nixexprs.tar.xz` 压缩包将在 2027-12-31 后随 Nixpkgs 27.05 停止提供，用 channel tarball 做 flake input 的要迁到 `.tar.zst`。

下一版是 **NixOS 27.05「Axolotl」**。

## 六、一点判断

NixOS 的发布说明一贯以「细到令人发指」著称，这次也一样——它把每一个需要用户动手的破坏性变更都写清楚了。但把这几条安全改动放在一起看，方向很清楚：

**后量子主机密钥、去 setuid、收紧 wrapper、网络后端统一**——这些不是新功能，而是把「默认安全」的基线又往上抬了一层。对存量系统来说，最实际的动作是：**读一遍自己用到的模块的变更项，然后 `nixos-rebuild boot` + 重启**，别只做 `switch`。

## 参考链接

- NixOS 官方公告：https://nixos.org/blog/announcements/2026/nixos-2611/
- NixOS 26.11 发布说明：https://nixos.org/manual/nixos/stable/release-notes
- LWN 简讯：https://lwn.net/Articles/1111447/
