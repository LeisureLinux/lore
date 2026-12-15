---
title: "Linux 笔记本的 7 个开机必改项：Jack Wallen 的调优清单"
date: 2026-12-14
slug: linux-laptop-seven-tweaks
category: 技术/解读
author: FreeLAMP.com
original_source: "ZDNET（Jack Wallen，2026-12-14）《7 simple Linux tweaks I always make on new laptops – and why》。"
description: "整理 ZDNET 的 Jack Wallen（资深 Linux 作者，自 1990 年代末持续为 ZDNET/CNET/Linux.com 等撰稿）2026-12-14 发布的「新笔记本装 Linux 后必做的 7 个调整」：①选笔记本向的桌面环境（GNOME 开箱体验最佳，KDE Plasma/Pop!_OS 最可定制，Cinnamon/Enlightenment 备选）；②装第三方驱动（安装时给出选项就选，事后用 lspci -k 查 Wi-Fi/网卡/声卡）；③设对电源模式（Battery/Balanced/High Performance 三档，电池不够用切 Battery）；④配置触控板手势与键盘快捷键（GNOME/KDE 手势最顺，Ubuntu/Fedora 发行版支持最好，libinput-gestures 或 Fusuma 把滑动手势映射到快捷键，但别指望 MacBook 级别）；⑤砍掉不需要的自启服务（COSMIC 等桌面有自启应用管理，动手前先查清每个服务是干什么的）；⑥开分数缩放（高分屏文字图标按非整数倍放大，最多 125%–150%，Settings > Display）；⑦装一个键盘启动器（Albert，类 macOS Spotlight，应用启动/文件搜索/命令/简单计算/AI 一站式，少在键盘和触控板之间来回切）。"
published: true
---

# Linux 笔记本的 7 个开机必改项：Jack Wallen 的调优清单

12 月 14 日，ZDNET 的 Jack Wallen 发了一篇清单文：新笔记本装完 Linux，他**每次必做**的 7 个调整，以及为什么。

（Jack Wallen 是老牌 Linux 作者，从 1990 年代末起为 ZDNET、CNET、Linux.com、The New Stack、Linode 等持续撰稿，同时是 50 多部小说的作者，其中一本就写 Linux 操作系统。[原文链接](https://www.zdnet.com/tech/linux-laptop-tips-and-tweaks/)。）

先说背景：他开头回顾了 Linux 笔记本「名声不好」的年代——Wi-Fi 和声卡要靠有线下载固件、解压、安装；显示支持时好时坏，桌面 UI 要么太大要么太小。他的结论是：**那些日子已经过去了**，现在 Linux 在大多数笔记本硬件上跑得很顺，Apple Silicon 笔记本甚至也能装。但「能跑」不等于「开箱即最佳」——这 7 条就是他个人反复用的那套。

## 一、选一个笔记本向的桌面环境

他的排序：**GNOME 开箱体验最佳**，**KDE Plasma 和 Pop!_OS 最可定制**，Cinnamon 也适合笔记本，Enlightenment 能跑但新手慎选。

逻辑很直接：**桌面环境选对了，后面要手工调的东西就少一半**。笔记本和桌面的差别主要在：电源管理入口、触控板、缩比、键盘布局、睡眠行为——这些 GNOME/KDE 都有原生入口，轻量 DE 往往没有。

## 二、装第三方驱动

**安装器给出「安装第三方驱动/专有固件」选项时，一律选装。** 这是这条清单里回报最高的一条。

Wi-Fi、声卡、显示驱动里，Linux 内核的开源版本能跑但经常不是最优（尤其是 Wi-Fi 的功耗和信号表现）。现代发行版（Ubuntu 系列、Pop!_OS、Fedora 等）在安装时就把这一步做成了勾选框，不勾就要自己事后找驱动。

事后补救的话，他的方法是：

- 桌面设置里查 CPU/GPU/内存型号（Pop!_OS 在 Settings > System & accounts）；
- **`lspci -k`** 查网卡、Wi-Fi、声卡的硬件与当前加载的驱动（`-k` 显示 kernel driver 状态，哪块在用开源驱动、哪块没驱动，一目了然）。

## 三、设对电源模式

主流桌面（KDE Plasma、GNOME、Pop!_OS、Cinnamon）都有三档电源 profile：

| 档 | 行为 |
|----|------|
| **Battery** | 降功耗、降性能，换续航 |
| **Balanced** | 默认，功耗与性能平衡 |
| **High Performance** | 拉满性能，功耗最高 |

入口通常在**系统托盘的电池图标**。他的建议很朴素：**电池不够用，就切 Battery 档**——性能会略降，但续航优先。插电办公、跑编译/推理的，High Performance。

这背后是 `power-profiles-daemon` 那一套（GNOME/KDE 共用），profile 会同时影响 CPU 调频、GPU 功耗、磁盘调度等，不是单纯的「降频」。

## 四、触控板手势与键盘快捷键

先泼冷水：**Linux 拿不到 MacBook 级别的触控板手势**。四指切换工作区、三指上滑 Mission Control 这种，目前做不到。

能做到的：

- GNOME / KDE Plasma 有**基础手势**（滚动、点按）；
- 发行版里 **Ubuntu 和 Fedora 的手势支持最好**；
- **`libinput-gestures`** 或 **Fusuma** 可以把滑动/捏合映射到任意快捷键或命令——相当于「手势 = 快捷键的别名」，自己定义。

他的建议是把常用操作（切窗口、切工作区、回桌面）绑到手势或快捷键，**少伸手摸触控板**。

## 五、砍掉不需要的自启服务

自启服务（daemon）大部分是系统必需的，但**你装的软件里有一批会偷偷自启**——同步客户端、更新器、遥测、后台索引。

他的做法：桌面提供自启管理入口的地方（COSMIC 在 Applications > Startup applications，GNOME 在 Settings > Startup Applications / `gnome-tweaker`），**逐个看、逐个决定**。

两条纪律：

1. **只关你确定不重要的**——关错关键服务，系统行为会莫名其妙地坏；
2. **关之前先查它是干什么的**（`systemctl status <service>`、man 页、`/lib/systemd/system/<service>.service` 的 Description）。

回报：开机快、内存占用低、**电池不被后台服务慢慢放掉**。

## 六、开分数缩放

高分屏（2K/3K 笔记本屏）上，整数缩放的 100% 字太小、200% 又太大。分数缩放（fractional scaling）让文字、图标、窗口按**非整数倍**放大，多数发行版支持到 **125% 或 150%**。

入口：Settings > Display（GNOME/KDE）。他的评价是：**「以前只能反复换分辨率碰运气，现在指数级变好」**——这是 HiDPI 笔记本上体感最明显的单项改进。

## 七、装一个键盘启动器

他的收尾推荐：**Albert**（[albertlauncher.io](https://albertlauncher.io)）——类 macOS Spotlight 的键盘启动器：启动应用、搜文件、跑命令、简单计算，还能挂 AI 后端。

逻辑：笔记本上最大的效率损耗之一是**手在键盘和触控板之间来回切**。启动器把「找东西、开东西、算东西」全收进键盘流，手不离开主键区。同类还有 KRunner（KDE 内置）、Ulauncher、Wofi（Wayland 通用）。

## 判断

这 7 条单独看都是「常识级」，但价值在于**组合**：一条新笔记本从装完到「顺手」，走完这 7 步大概半小时，之后每天省的是「找东西、切窗口、等开机、看电池掉得快」的碎片时间。

值得注意的是他的**排序**：桌面环境（第一）和驱动（第二）放最前面——因为这两条决定了后面 5 条的入口在哪、要不要做。先选对桌面，再补驱动，再调电源/手势/自启/缩放/启动器，是一条**依赖关系正确**的顺序，不是随便排的清单。

对已经用了几年 Linux 的人，这 7 条里真正该动手的大概率只剩 **五（自启服务审计）** 和 **四（手势映射）**——前 3 条和缩放、启动器早做过；但换新机时重走一遍，比凭记忆装新机要稳。

## 参考链接

- ZDNET 原文：https://www.zdnet.com/tech/linux-laptop-tips-and-tweaks/
- Albert：https://albertlauncher.io
- libinput-gestures：https://github.com/bhatghuty/libinput-gestures
- Fusuma：https://github.com/oino/fusuma
