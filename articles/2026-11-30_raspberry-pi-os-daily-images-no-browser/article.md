---
title: "Raspberry Pi OS 改每日出镜像：AI 挖洞太多，浏览器也不预装了"
date: 2026-11-30
slug: raspberry-pi-os-daily-images-no-browser
category: 技术/解读
author: FreeLAMP.com
original_source: "Phoronix 报道（Michael Larabel，2026-11-30）＋ 一手核对 Raspberry Pi 官方博客《A new approach to Raspberry Pi OS releases》（Simon Long，2026-11-30）与多家媒体的补充细节。"
description: "解读 Raspberry Pi OS 发布策略的重大变化：因 AI 工具让漏洞发现激增（每天几十个），官方把安装镜像从「几个月一更」改成「每天更新」，新下载的镜像包含最近几天的所有补丁。同时不再预装 Chromium/Firefox——因为大部分漏洞出在浏览器；首启向导改成「询问是否安装」，跳过后有点开链接时提示安装的小工具。Control Centre 的 About 页显示镜像版本日期/下载日期/最后更新日期（启动画面不再显示版本号）。也提醒：仍要每周/每天更新系统，Full 版还是老镜像，已有的系统不用重装。"
published: true
---

11 月 30 日，Raspberry Pi 宣布了一个不小的策略变化：**Raspberry Pi OS 的安装镜像改为每天更新**，而且**不再预装 Chromium 和 Firefox**。Phoronix 当天做了报道，我核对了官方博客原文。

## 一、为什么改成每日镜像

官方博主 Simon Long 说得很直白：AI 工具虽然在很多时候有用，但在一个特定方面"是个彻底的头疼事"——

> 它们让即使没有技能、没有经验的恶意人士也能发现并利用软件漏洞——每天都有几十个新问题被发现，利用者和我们这些阻止他们的人之间，正在进行一场持续的赛跑。

问题出在"**陈旧的镜像**"上：如果用户下载了几个月前的镜像，装上后没有马上更新，系统里就带着一堆**已知的、正好是攻击首选目标**的漏洞。

> "继续提供含有这类已知问题的下载，是不负责任的。"

所以，从"有重大改动才更新镜像（通常几个月一次）"改成：**下载页面上的镜像每天更新**。今天下载，就能拿到最近几天发布的所有补丁。

（顺带一提，Raspberry Pi OS 基于 Debian 13，内核 6.18——Debian 里也是每天一堆修复。）

## 二、浏览器不预装了

这是普通用户感受最明显的部分。**Chromium 和 Firefox 都不再进镜像**。

原因还是漏洞：**大部分被发现的漏洞都在浏览器里**——Chromium 和 Firefox 代码量巨大，天生暴露在互联网上，目前每周都在更新。

- 以前：首启向导问你"把哪个设为默认浏览器"；
- 现在：那个页面变成"**要不要安装其中一个**"；
- 如果你不装（比如跑 home server、传感器、kiosk），系统里就**根本没有浏览器**，浏览器漏洞也就永远影响不到你；
- 如果跳过了向导、或用 Raspberry Pi Imager 预配置，官方加了个小工具：你点浏览器图标或打开链接时，它提示你装浏览器，装完再打开该链接。

已有的浏览器照常通过包管理每周更新——这不是砍功能，是把"装不装"的决定权交还给用户。

## 三、版本号从启动画面挪走了

因为镜像天天变，启动画面（boot splash）上印版本号不现实了。新的 **Control Centre → About** 页会显示：

- 硬件信息；
- OS 版本；
- **镜像的原始下载日期**；
- **最后更新日期**。

对一台 Pi 来说，构建日期比一个可能几个月前的版本号有意义得多。

## 四、仍要更新，已有系统不用重装

官方强调：新镜像只是让你"起点尽可能安全"，**装完仍要常常更新**——建议大概每天更新一次，桌面点更新图标，或命令行：

```bash
sudo apt update
sudo apt full-upgrade
```

几点务实提醒：

- **已有系统不用重装**——这些变化只影响新下载的镜像，老机器照常 `apt` 更新即可；
- 新镜像从下载页或 Raspberry Pi Imager 获取；
- 注意不同镜像的刷新节奏不同——有媒体核对发现，截至 12 月 1 日，标准版和 Lite 版已是 11 月 30 日的新镜像，但 **Full 版（带推荐应用）还是 10 月 6 日的**——下载时看一眼日期。

## 五、怎么定性

这是"**AI 挖洞潮改变发行版工程实践**"的一个很具体的样本。我们前面写过 Cacti 零日、NFS2ROOT、Linux 内核 agent skills——都在讲 AI 让漏洞发现和代码产出加速；Raspberry Pi 这次是把后果落到了最朴素的地方：**既然漏洞按天出现，那镜像就按天重建；既然浏览器是漏洞大户，那就默认不装。**

Simon Long 把这件事放在一条更长的安全轨迹里：早些年他们去掉了默认用户名/密码、不再默认开启 SSH，现在又改发布模型。用他的话说，这是在"安全和可用性之间持续找最好的路径"，是一次"大多数人都可接受的妥协"。

对用户来说，这是一次很值得点赞的默认安全改进——尤其对那些跑着一堆无人值守 Pi 的场景：**少一个你从来不用的浏览器，就少一大片攻击面。**

## 参考资料

- Phoronix 报道：https://www.phoronix.com/news/Raspberry-Pi-OS-Daily-ISOs
- Raspberry Pi 官方博客《A new approach to Raspberry Pi OS releases》：https://www.raspberrypi.com/news/a-new-approach-to-raspberry-pi-os-releases
- 下载页：https://www.raspberrypi.com/software/operating-systems/
