---
title: "libinput 1.33 加入 Click Lock：按一下锁住鼠标键"
date: 2026-12-04
slug: libinput-click-lock
category: 技术/解读
author: FreeLAMP.com
original_source: "一手核对：Peter Hutterer 博客 Who-T《libinput and button click lock support》（2026-12-04）全文；对照 libinput 1.32 官方文档（tapping.html 的 sticky/timeout drag-lock、button-debouncing.html）、libinput 1.32.0 发布公告与 1.32rc1 邮件列表存档、2019 年《libinput and button scrolling locks》旧文，以及 KDE bug 529127、labwc/sway 对 sticky drag-lock 的集成讨论。"
description: "解读 libinput 即将在 1.33 引入的 Click Lock：可指定 BTN_LEFT/BTN_RIGHT 等按键进入类似 Caps Lock 的逻辑锁存——长按超过可配置超时（默认 1.2 秒）且移动小于可配置距离（默认 1 毫米）后松手即视为逻辑按住，再按一次释放；超时设为 0 则点击立即锁定。功能由 Owen Kent 实现，定位是无障碍特性，呼吁 compositor 尽快接入。文章梳理它与 1.15 以来的 scroll button lock、1.27 的 sticky/timeout drag-lock 的区别，以及 Linux 桌面上『能力在库里、开关在合成器手里』的老问题——KWin 至今只暴露 timeout 模式（KDE bug 529127）。"
published: true
---

12 月 4 日，Linux 输入栈老将 Peter Hutterer 在 Who-T 博客上发了一篇短文，开头先敲了三下桌子：

> 敲敲桌子：这玩意儿还能用吗？

停更了一阵，但 libinput 没闲着。他在文中预告：几个新特性已经排进即将到来的 **1.33**，这篇专门讲其中最新、最「创新」的一个——**Click Lock**。

## 一、Click Lock 到底是什么

一句话：**把鼠标按键做成 Caps Lock**。

正常情况下，要「按住」一个鼠标键，你就得一直用手指按着。Click Lock 让你指定某些按键（比如 `BTN_LEFT`、`BTN_RIGHT`）走锁存逻辑：

1. 按下并保持超过一个**超时**（默认 **1.2 秒**）；
2. 期间移动距离小于一个**阈值**（默认 **1 毫米**）；
3. 松手——此时按键在逻辑上仍是「按住」状态；
4. 再按一次同一个键，才真正释放。

超时、移动阈值都**可配置**；超时设成 0，那点一下就立刻锁住，等于一个纯切换开关。

用 Caps Lock 类比最恰当：按一下进入锁定状态，再按一下退出。区别是 Caps Lock 锁的是字母大小写，Click Lock 锁的是鼠标按键本身——于是你可以松开手指，照样拖窗口、拉进度条、框选文本。谁需要？Peter 点名的是**身体原因无法持续按压的人**，或者单纯「没耐心一直按着」的人。

这项功能由 **Owen Kent** 实现。Peter 在文末特意开玩笑说：功劳归他，我写这篇博客只是为了骗点网络积分。

## 二、它为什么算「无障碍」，而不是又一个 tweak

Peter 在脚注里自己吐槽：查了一下 xf86-input-mouse 驱动，这个特性至少从 2003 年首次 git import 时就在了；再往前他懒得翻。「但苹果把已有的功能最终实现之后也叫做创新，我们为什么不行？」

玩笑归玩笑，真正的变化在于它进了 **libinput**——Wayland 合成器和 X.Org 输入栈的公共层。以前要做这事，得在 X 配置里写 `DragLockButtons "2 1"`，牺牲中键去锁左键；或者每台机器自己折腾 xbindkeys 之类的外部脚本。现在它成为输入库的一等公民，合成器只要接一行配置就能给用户。

这也解释了 Peter 在文里那句认真话：**这是个早就该有的无障碍特性，我鼓励合成器开发者尽快集成。**

## 三、别和 libinput 里已有的几个「lock」搞混

libinput 里带 lock 名字的东西不少，Click Lock 是新的那一类。捋一下容易混的三个：

**1）Scroll button lock（1.15 起）。** 按住某个键移动设备会变成滚动事件；button lock 让「点一下这个键」就等于逻辑按住，再点一下释放——但它的作用域只限**滚动**，和 Click Lock 的通用按键锁存不是一回事。Peter 2019 年专门写过一篇讲它。

**2）Tap drag-lock（1.27 起支持 sticky）。** 这是**触摸板**的：轻点+按住开始拖动后，手指抬起不会立刻结束拖动。它有 **timeout** 和 **sticky** 两种模式——前者手指抬起超过一段固定时间（实现相关，约几百毫秒）就结束；后者一直保持到再次轻点。Peter 当年的建议是：默认关闭，一旦启用就默认 sticky。

**3）Click Lock（1.33 待发）。** 这是**鼠标按键本身**的通用逻辑锁存，可以指定 `BTN_LEFT`、`BTN_RIGHT` 等按键，用可配置的超时/位移门槛判定，锁住的是真实的按键状态——拖动之外，框选、多选、按住修饰键组合操作都能用。

换句话说，前两个是「某个场景下的权宜锁」，Click Lock 是把「逻辑按住」这件事抽象成了通用能力。

## 四、老问题：能力在库里，开关在合成器手里

libinput 的历史经验是：**库里实现了不等于用户能用上**。

最典型的例子就是 drag-lock。libinput 1.27 起就支持 sticky 模式，但 KDE 的 KWin 到 6.8.3 还只把布尔开关 `tapDragLock` 映射到 timeout 模式，用户在设置界面里根本选不到 sticky——有人 2026 年 11 月专门开了 KDE bug 529127 要求暴露它。labwc、sway 等 Wayland 合成器也各自有一轮「要不要默认 sticky、选项怎么命名」的讨论。

Click Lock 面临同样的处境：libinput 提供的是**机制**，用户看到的是**合成器的设置面板**。GNOME、KDE、wlroots 系合成器什么时候把 `click-lock` 的开关和超时/阈值暴露出来，才是这个功能真正落地的日子。Peter 在文里直接点名 compositor 开发者「尽快集成」，原因就在这里。

## 五、一点观察

这篇博客的语气一如既往——脚注比正文有料，自称骗积分，把 23 岁老功能叫「创新」。但背后的方向是清楚的：**Linux 桌面的无障碍能力正在从「各显神通的补丁」收敛进公共输入栈。**

从 1.15 的滚动键锁、1.27 的 sticky drag-lock，到 1.32 的边缘自动 drag-lock，再到 1.33 的 Click Lock——libinput 花了十几年，把「按住」这个对人类来说理所当然、对某些人来说却很难的动作，一点点做成了系统级的可配置能力。

接下来就看合成器了。功能已经在路上了，开关什么时候出现在设置里？

## 参考链接

- Peter Hutterer 原文：http://who-t.blogspot.com/2026/12/libinput-and-button-click-lock-support.html
- libinput 官方文档（tapping.html 的 drag-lock）：https://wayland.freedesktop.org/libinput/doc/latest/tapping.html
- libinput 官方文档（button debouncing）：https://wayland.freedesktop.org/libinput/doc/latest/button-debouncing.html
- KDE bug 529127（暴露 sticky drag-lock）：https://bugs.kde.org/show_bug.cgi?id=529127
