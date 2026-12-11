---
title: "Noctalia 要在 2027 年做完整 Wayland 桌面：四件套深度整合"
date: 2026-12-10
slug: noctalia-full-desktop-2027
category: 技术/解读
author: FreeLAMP.com
description: "解读 Linuxiac 2026-12-10 报道与 Noctalia 官方公告（2026-12-08《Wrapping up 2026 and looking ahead to 2027》）：Noctalia 团队宣布 2027 年做完整 Wayland 桌面环境，把四个自有组件深度整合成从登录屏到桌面的一致体验——Noctalia（桌面 shell，v5.7.0，约 12.6K GitHub stars，C++/TOML、插件 API，bar/launcher/控制中心/锁屏、壁纸驱动主题，原本为 Hyprland、Niri 等第三方合成器设计）、Umbriel（Wayland 合成器 + xdg-desktop-portal，v1.0.0 首个稳定版，C++23 + wlroots + umbrielfx（SceneFX fork），滚动/dwindle/master/stacking 布局、动态/固定/命名工作区、HDR/VRR/撕裂/direct scanout/显式同步、Xwayland/layer-shell/锁屏/屏幕共享、TOML 热重载/IPC）、Luciole（原生 Wayland 文件管理器兼文件选择对话框，v1.1.0，约 1.9K stars，C++23 直接 Wayland + OpenGL ES、不依赖 GTK/Qt，网格/列表/Miller 视图、标签/分栏/预览）、Noctalia Greeter（greetd 登录屏，镜像壁纸/配色/字体）。关键定位：不是把四个项目打包，而是「深度整合、每个组件自然连接」，因为同时掌握合成器/shell/文件管理器/登录屏，才能协同设计、不依赖各自独立维护的上游。当前没有发布时间表、没有技术路线图，团队 12-21 至 01-04 休假、期间放慢 PR 审核与 issue 响应；官方说 2027 年随开发推进再分享细节。Umbriel 虽发布 1.0 但团队强调仍是年轻项目、配置与行为可能在版本间变化。判断：这是一条「从组件到系统」的扩张路线——和 Olo、Ely 等一样体现桌面层正在被重做；但公告目前只有方向没有路线图，落地程度要等 2027 年看。"
published: true
---

一个原本给 Hyprland、Niri 等合成器做桌面壳的项目，宣布要在 2027 年做**整套桌面环境**。

Noctalia 团队在 12 月 8 日的官方博客《Wrapping up 2026 and looking ahead to 2027》里说，明年要做「迄今最有野心的项目」——一个完整的桌面环境。Linuxiac 在 12 月 10 日报道了这条消息。

## 一、四个组件，一次整合

Noctalia 之前把自己定位成「一个桌面壳」——给别人的 Wayland 合成器配上 bar、launcher、控制中心、锁屏和壁纸主题。现在它要把四个自有组件合成一个系统：

| 组件 | 是什么 | 现状 |
|------|--------|------|
| **Noctalia** | 桌面 shell：bar、launcher、控制中心、锁屏，壁纸驱动主题 | v5.7.0，约 12.6K stars |
| **Umbriel** | Wayland 合成器 + xdg-desktop-portal | v1.0.0 首个稳定版，约 2.3K stars |
| **Luciole** | 原生 Wayland 文件管理器 + 文件选择对话框 | v1.1.0，约 1.9K stars |
| **Greeter** | greetd 的图形登录屏，镜像 Noctalia 的壁纸、配色、字体 | 开发中 |

官方的原话很明确：**不是简单把这些项目打包在一起，而是做一个深度整合的系统，让每个组件都自然地连接、互相补台**——从登录屏到桌面，外观、设置和行为都协调一致。

为什么这很重要？**因为同时掌握合成器、shell、文件管理器和登录屏，才意味着你能协同设计这四层，而不必依赖几个各自独立维护、发布周期不同的上游项目**。这正是 GNOME/KDE 这类完整桌面与「壳 + 第三方合成器」组合的本质区别。

## 二、这一周它刚把地基铺完

这个公告不是空中楼阁——它出现在一周密集发布之后：

- **12 月 7 日**：Luciole 1.0，原生 Wayland 文件管理器，**不依赖任何 GTK 或 Qt**，C++23 直接走 Wayland 和 OpenGL ES；网格/列表/Miller 视图、标签、分栏、不阻塞窗口的预览；
- **12 月 8 日**：Umbriel 1.0，基于 **wlroots** 的 Wayland 合成器，带一个 `umbrielfx`（SceneFX 的 fork）做视觉效果；滚动、dwindle、master、stacking 布局，动态/固定/命名工作区，HDR、VRR、撕裂、direct scanout、显式同步，Xwayland、layer-shell、会话锁、屏幕共享，TOML 热重载和 IPC；
- 同时发布 **Noctalia 5.7** 和 **Luciole 1.1**，把各项目更新到最新修复。

官网首页现在的表述已经是「**A family of native Wayland projects that feel like one desktop**」——一套共享同一外观、同一配色、同一哲学的原生 Wayland 项目；可以一起用，也可以各取所需。这句话其实就是 2027 完整桌面的预告。

一个务实的提醒：Umbriel 虽然发了 1.0，团队自己强调它**仍是年轻项目**，配置选项和行为可能在版本之间变化——这也意味着现在把它当日常主力合成器的人，要有心理准备。

## 三、现在到底确定了什么

必须把「宣布了」和「交付了」分开：

**确定的**：

- 方向：2027 年做一个完整 Wayland 桌面，整合上述四个组件；
- 动机：深度整合而非打包，追求从登录到桌面的一致体验；
- 组件：shell、合成器、文件管理器、登录屏这四块都在自己手里。

**没确定的**：

- **没有发布时间表**；
- **没有技术路线图**；
- 没有支持发行版清单、硬件要求；
- 团队 12 月 21 日到 1 月 4 日休假，期间 PR 审核变慢、issue 响应变慢；
- 官方明确说「现在谈细节还太早」，2027 年随开发推进再更新。

所以准确的说法是：**这是一个方向性公告，不是一个有日期的产品计划**。2027 年「做」，不等于 2027 年「发布」。

## 四、判断

把这条放进近期的桌面生态里看，它和本号前面写过的 **Olo Desktop**（一个人 + agent 用 Rust 写的 BeOS 风格桌面）、**ElyOffice**（保留 LibreOffice 引擎、换掉整套界面）属于同一个趋势：**桌面层正在被重新组装**。

Noctalia 的路线和前两者有个关键不同——**它不是从头造一个桌面，而是从已有的四个成功组件往上收敛**。shell 有 12.6K stars 的用户基础，合成器和文件管理器已经发了稳定版，登录屏在做。这种「先做出被用户认可的零件，再合成整车」的路径，比一上来就宣布「做个新桌面」要扎实得多。

它的赌注也很清楚：**深度整合是完整桌面相对「壳 + 第三方合成器」的唯一护城河**。如果只是把四个包放进一个安装器，用户完全可以自己拼；只有当你能做到壁纸主题从登录屏一路贯穿到文件管理器、设置在一处统一、行为跨组件协调时，「完整桌面」才成为值得选的东西，而不只是一个标签。

风险同样明显：完整桌面意味着要维护的东西指数级增加——更新器、设置中心、认证、打印、电源管理、无障碍……这些在公告里一个字都没提。而且团队规模、长期维护能力都是问号（这一点在本号写 Olo 时也提过）。

**现在能做的判断很有限**：地基已经打好，方向说得清楚，路线图一片空白。等 2027 年他们把「怎么整合」讲出来，才是真正评估这个项目的时候。如果你想关注，盯官方博客和那四个仓库的进展即可——不必急着把现在的合成器换掉。

## 参考链接

- 官方公告：https://noctalia.dev/blog/wrapping-up-2026
- Noctalia 官网（四件套介绍）：https://noctalia.dev/
- Linuxiac 报道：https://linuxiac.com/noctalia-plans-full-fledged-wayland-desktop-environment-for-2027/
- Umbriel 1.0 发布说明：https://noctalia.dev/changelogs/umbriel/v1.0.0
