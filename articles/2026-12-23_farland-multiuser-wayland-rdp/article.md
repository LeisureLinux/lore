---
title: "farland：一台 Linux 虚拟机，给多个人各发一个远程桌面"
date: 2026-12-23
slug: farland-multiuser-wayland-rdp
category: 技术/实践
author: FreeLAMP.com
original_source: "一手核对：GitHub [mKenfenheuer/farland](https://github.com/mKenfenheuer/farland)（Apache-2.0，C++，创建于 2026-09-13）；`meson.build` 版本号 `0.0.1`；`docs/MULTI-SESSION.md`、`docs/ROADMAP.md`、`docs/PLAN.md`、`README.md`；npm/GitHub API 仓库元数据（star/fork/commit）。实测部分来自 Debian 13 虚拟机双用户 labwc 会话的实际部署记录。"
description: "farland 是一个用 C++ 写的 RDP 服务器，目标是接替 FreeRDP 的 server 成为 Linux 上的 RDP 协议栈。它解决的是一个很具体的需求：一台没有显示器的 Linux 机器，让多个人同时远程登录，每人拿到一个独立的 Wayland 桌面会话——而不是像传统远程桌面那样一个人连上去把别人挤掉。单端口 3389，NLA 认证（CredSSP + NTLMv2 或 Kerberos），每个用户一个 headless 会话，支持 GNOME（经 GDM）、Plasma、sway、labwc、cage 五种后端。安全上做了特权分离：预认证进程跑在 seccomp + Landlock 沙箱里，以 nobody 身份运行、无文件系统访问，因此碰不到密码哈希和 keytab。升级 farlandd 不会断开任何人。项目状态很早期——meson.build 里版本号是 0.0.1，README 自称 pre-release and unversioned，处于 ROADMAP 的 M6 里程碑（M0–M8 到 1.0），GitHub 上目前只有 2 个 star、最后一次 push 是 2026-09-30。本文记录三个实测踩到的坑：客户端 krb5.conf 指向不可达 KDC 导致登录卡 40 秒、桌面启动链条重复导致双顶栏、takeover 策略默认 ask 在 labwc 下超时接管。"
published: true
---

# farland：一台 Linux 虚拟机，给多个人各发一个远程桌面

> 一手核对：[GitHub mKenfenheuer/farland](https://github.com/mKenfenheuer/farland)（Apache-2.0，C++）、[`docs/MULTI-SESSION.md`](https://github.com/mKenfenheuer/farland/blob/main/docs/MULTI-SESSION.md)、[`docs/ROADMAP.md`](https://github.com/mKenfenheuer/farland/blob/main/docs/ROADMAP.md)。实测部分来自 Debian 13 虚拟机双用户 labwc 会话的部署记录。

我们家里、公司里总有一台不接显示器的电脑，24 小时开着。想从别的机器远程进去用它，通常只有一个人的桌面：你连上去，别人就被挤掉了。

**如果想多个人同时用呢？**

这个需求在信创替代的场景里特别常见：一台 Linux 服务器摆在机房里，团队里好几个人都要远程用它干活，而不是各自占一台机器。

这几天我在一个 Debian 13 虚拟机上试了试，找到一个叫 **farland** 的开源项目，把这件事做成了。两个人同时远程登录，每人拿到一个自己独立的桌面，互相看不见，各开各的窗口。全程没有花钱，只有一个要求：客户端装 FreeRDP。

## farland 是什么

它是一个 RDP 服务器——就是 Windows 远程桌面用的那个协议。作者给它定位得很明确：**目标是接替 FreeRDP 的 server，成为 Linux 上的 RDP 协议栈**。用 C++ 写在自己的 sans-IO 协议核心上。

但它不给你 X11 那种老桌面，而是给你真正的 Wayland 桌面。你可以把它想象成一栋公寓楼：

- **3389 端口是楼门**，所有人从这一个门进来
- **进门要刷卡**（NLA 认证：CredSSP + NTLMv2 或 Kerberos）
- **每人分一间独立的房**（一个独立的 headless 桌面会话）
- **房和房之间不互通**，你在你的房子里开窗关门，别人不受影响

### 和常见方案比一比

| 方案 | 多人同时用 | Wayland 桌面 | 额外要求 |
|---|---|---|---|
| XRDP | 能 | 不能，只有 X11 | 无 |
| GNOME 远程桌面 | 能 | 能 | 必须整套 GNOME + GDM |
| KDE Plasma 6.8 | 不能，一人一个 | 能 | 无 |
| **farland** | **能** | **能** | **无** |

结论摆在那儿：要「多个人 + Wayland + 不绑死一整套桌面」，目前只有 farland 一条路。

它支持 `gnome`（经 GDM）、`plasma`、`sway`、`labwc`、`cage` 五种后端。一台没显卡的虚拟机也能跑轻量合成器，每个桌面会话只占一百兆左右的内存。

### 一个值得单独说的设计：特权分离

farland 的安全模型不是「一个进程干所有事」：

**每个客户端由一个独立的沙箱网络进程处理 TLS 和 NLA。** 这个进程以 `nobody` 身份运行，套着 **seccomp + Landlock，完全没有文件系统访问**。它做完认证才把解密后的连接交给那个账户自己的 `farland-agent`。

结果是：**密码哈希和 keytab 根本不出现在网络进程里**——整个安全上下文留在 `farlandd` 守护进程内，网络进程通过控制通道一个个操作地驱动它。作者说这是照 OpenSSH 的 privsep 模型做的。

**另外：升级 `farlandd` 不会断开任何人。** agent 持有桌面和客户端的 socket，重启守护进程后它会拿着自己保留的 token 去跟新的 `farlandd` 打招呼，会话原样接回来。

## 三个坑

项目还很新——`meson.build` 里版本号是 `0.0.1`，README 自称尚未发布、也没有正式版本号，处于 ROADMAP 的 **M6** 里程碑（M0–M8 才到 1.0）。所以我踩的坑比收获还多，挑三个说。

### 坑一：慢的不是服务器，是客户端自己带了张过期地图

我连上去，登录要转 **40 秒**才进桌面。

我盯着服务器日志看了半天，**服务器那边一秒都没耽误**。慢的竟然是我自己笔记本上的 Kerberos 配置：它非要去找一个早就不存在的域控制器，超时好几轮之后才肯放弃，改用密码登录。

在连接参数里加一句跳过 Kerberos（`/auth-pkg-list:!kerberos`），登录立刻变成一秒以内。

**排查半天的结论是：慢的不是提供服务的机器，是来敲门的人自己带了张过期的地图。**

### 坑二：桌面的东西只能有一个启动入口

我一开始不放心，怕桌面里的顶栏没起来，就从外面用 SSH 又手动启动了一次。

结果一个屏幕上是**两条顶栏**，还画错了地方。

规矩很简单：**桌面的东西只能有一个启动入口**，写在桌面自己的自动启动文件里，外面谁也别再插手。

### 坑三：默认策略会「抢房间」

这个坑值得展开讲，因为它跟文档的表述不完全一致。

`[policy] takeover` 有四个值：

| 值 | 行为 |
|---|---|
| `ask`（**默认**） | 在原会话里弹一个桌面通知「要交出你的会话吗？」，带连接用户名、客户端地址和名字，两个按钮；**30 秒倒计时**（`takeover_timeout`），超时按 `takeover_on_timeout`（默认 `allow`） |
| `always` | 静默接管 |
| `never` | 有人占着就拒绝新连接 |

文档写的是「先问再用的人」。但**我实测在 labwc 下这个询问总是超时然后接管**——轻量合成器上弹不出那个通知，于是 30 秒后自动放行。

对团队共用来说这很危险。**farland 要设成 `never`**，第二个人就会被礼貌拒绝，而不是把第一个人挤出去。

> ⚠️ 顺带说一句：`takeover` 管的是「远程连接之间」的抢占。还有一个反方向的 `[policy] seat_takeover`——有人在机器前面登录时能对客户端持有的会话做什么。它需要在显示管理器的 account 栈里装 `pam_farland.so`，不装的话登录会直接放行、客户端 simply 丢掉会话。**多人共用场景这两个都该看一眼。**

## 装好之后

一条命令连上去，壁纸、顶栏、右键菜单、终端、浏览器，一个不缺，和我在本地机器上体验差不多。

整套东西的配置文件加起来不到两百行（`/etc/farland/farland.toml`），全在虚拟机里，哪天不想要了删掉就是，不留任何痕迹。

**这个配置文件有个设计我很喜欢：白名单制。** 文档明说「未知的 section 和 key 都是错误，会报出行列号」——写错一个键名服务直接起不来，而不是静默忽略。`farlandd --check-config` 还会把它将要使用的每一项设置打印出来。

## 该不该在生产上用

**先把话说在前面：这个项目非常早期。**

| 项 | 状态 |
|---|---|
| 版本号 | `meson.build` 里是 `0.0.1`；README 自称尚未发布、也没有正式版本号 |
| 里程碑 | ROADMAP 的 **M6**（M0–M8 才到 1.0） |
| star / fork | **2 / 0** |
| 最后一次 push | 2026-09-30 |
| 测试覆盖 | 作者自述：对 FreeRDP 测过；mstsc 和 Windows App「只是部分试过」 |
| 打包 | 没有 apt/dnf 源，deb/rpm/AUR/容器镜像由 CI 从 checkout 构建 |

**还有一件事必须知道：** README 里专门有一节讲打过补丁的 mutter 和 kwin 包——**两个设置需要发行版不带的补丁**，因为合成器不会去画一个在它 seat 上不活跃的会话，而远程客户端持有的会话正是这种。作者的原话是没有任何发行版带这些补丁，两个修复都还在等上游。

**所以实际影响是：** 默认的 `gdm_display = "seat"` 在没有补丁的 Mutter 上会退化成「一次只能一个客户端，而且是公开的」。作者给的解法是**在标准发行版上设 `[session] gdm_display = "headless"`**——代价是失去 greeter（在机器前面登录会开第二个空会话，回不到原来那个）。

## 如果你也想试

如果你有一台吃灰的旧电脑或者虚拟机，想让它变成家里人、同事都能连的云桌面，或者你在做信创场景的桌面虚拟化选型，可以去看看这个项目。

**它新，新到你现在是早期用户；但它把「多人 Wayland 远程桌面」这条别人还没走通的路，先走出来了。**

最小可用路径：

```bash
# Debian/Ubuntu (amd64)：从 CI 构建里取 deb
gh release download continuous -R mKenfenheuer/farland -p 'farland_*_amd64.deb'
sudo apt install ./farland_*_amd64.deb

# 选桌面（gnome / plasma / sway / labwc / cage）
sudoedit /etc/farland/farland.toml     # [session] desktop = "labwc"
sudo systemctl restart farlandd

# 每个要登录的用户自己跑一次
farlandctl passwd

# 连接
xfreerdp3 /v:SERVER:3389 /u:alice /p:"…" /cert:tofu /dynamic-resolution /timeout:60000
```

**装完记得改两处：** `[policy] takeover = "never"`（别抢房间），以及标准发行版上的 `[session] gdm_display = "headless"`（否则一次只能一个客户端）。

## 参考

- [GitHub mKenfenheuer/farland](https://github.com/mKenfenheuer/farland)（Apache-2.0，C++）
- [docs/MULTI-SESSION.md](https://github.com/mKenfenheuer/farland/blob/main/docs/MULTI-SESSION.md) — 会话、策略、Kerberos、用户、指标与升级
- [docs/ROADMAP.md](https://github.com/mKenfenheuer/farland/blob/main/docs/ROADMAP.md) — 里程碑 M0–M8（到 1.0）
- [docs/PLAN.md](https://github.com/mKenfenheuer/farland/blob/main/docs/PLAN.md) — 范围、架构、测试、安全、风险
- [rcarmo/wrdp](https://github.com/rcarmo/wrdp) — 同赛道的实验性方案（Rust + IronRDP）
