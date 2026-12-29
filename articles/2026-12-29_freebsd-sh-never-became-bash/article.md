---
title: "FreeBSD sh 从未变成 bash：Shellshock 那条路今天还开着"
date: 2026-12-29
slug: freebsd-sh-never-became-bash
category: 系统/Shell
author: FreeLAMP.com
original_source: "一手核对：Vivian Voss [FreeBSD's sh Never Became bash](https://vivianvoss.net/blog/sh-never-became-bash)（2026-12-21，含作者自己在 FreeBSD 15.1-RELEASE-p3 上的实测数据与表）；FreeBSD sh(1) 手册的历史两句话；David Wheeler 的 Shellshock 时间线；CVE-2014-6271 / CVE-2016-7543 / CVE-2019-18276 记录；Fedora bash.spec、CentOS Stream 10 spec、openSUSE bash-sh 包描述、Arch bash PKGBUILD、Debian wiki 的 /bin/sh 变更记录。"
description: "Vivian Voss 2026-12-21 的文章：FreeBSD 的 /bin/sh 至今是 Kenneth Almquist 1989 年写的 sh（ash），而 Fedora、RHEL/CentOS Stream、openSUSE、Arch 至今仍把 /bin/sh 指向 bash（Fedora bash.spec 的 Provides: /bin/sh 与 ln -sf bash；openSUSE 的 bash-sh 包；Arch 的 provides=('sh')）。bash 自 1989-08-05（1.03）起从环境变量导入函数定义，这条特性导致 2014-09-24 的 Shellshock（CVE-2014-6271，Stéphane Chazelas 发现），后续补丁 27（Florian Weimer，Red Hat）只是给导出函数加了前缀后缀 BASH_FUNC_x%%，特性仍在——所以今天 bash 5.3 仍能 `env 'BASH_FUNC_greet%%=…' bash -c greet`，而同一行在 FreeBSD /bin/sh 上只是字符串。危险在于大量不经人手的路径（PHP system() → /bin/sh -c、DHCP 客户端 hook、cron）在 Linux 上落到 bash。Debian 自 Squeeze（2011）改用 dash（同为 Almquist 血统），FreeBSD 14.0 起 sh 还是 root 登录 shell。作者实测（FreeBSD 15.1-p3 + bash 5.3.20）：程序代码 162,805 vs 1,275,446 字节（约 8 倍）、1000 次 sh -c : 3.36–3.53 s vs 4.59–4.74 s（慢三分之一）、源码 17,534 行 vs 108,430 行（约 6 倍）、bash 还多拉 libintl/libthr；FreeBSD 自 1996 年 760 条安全公告中无一条点名 sh，而 bash 之后仍有 CVE-2016-7543（SHELLOPTS/PS4 提权）与 CVE-2019-18276（disable_priv_mode）。"
published: true
---

# FreeBSD sh 从未变成 bash：Shellshock 那条路今天还开着

> 一手核对：[Vivian Voss 原文（2026-12-21）](https://vivianvoss.net/blog/sh-never-became-bash)。文中数据为作者自己在 FreeBSD 15.1-RELEASE-p3 上实测。

**2014 年 9 月 24 日，一大批 Web 服务器收到了这样的 User-Agent：**

```
User-Agent: () { :;}; /bin/cat /etc/passwd
```

**CGI 会把每个请求头变成环境变量。如果那个程序是 bash，或者任何会调 bash 的东西，bash 启动时读一遍环境变量，就会把这串东西当成函数定义，然后把后面的 `;` 之后照样执行。**

**问题在于：那些被打下来的机器，很多根本没写过 bash 脚本。** 一个用 `system()` 调 ImageMagick 缩图的 PHP 页面走的是 `/bin/sh -c`，一个 DHCP 客户端的 hook 也是——**而在相当多的 Linux 上，`/bin/sh` 就是 bash。**

**同一台 FreeBSD 上，同样的页面、同样的请求头，交到 `/bin/sh` 手里，它只当一个字符串，然后继续缩图。**

## 一、1989 年的两个决定，在 2014 年撞上

Voss 把这条线拉得很清楚：**同一个夏天，两个 shell 各做了一个决定。**

### FreeBSD 这边：Almquist 的 sh

FreeBSD 的 `sh(1)` 手册把历史压缩成两句话：

> 这个版本的 sh 于 1989 年在 BSD 许可下重写，源出 AT&T 的 System V 第四版 Bourne shell，首见于 4.3BSD 的 Net/2 发行。

作者是 **Kenneth Almquist**，所以这个 shell 到今天仍常被叫作 **ash**。它生来就是「系统 shell」：**跑启动脚本，跑别的程序交给它的命令**。

**FreeBSD 从那天起一直用到现在。** `#!/bin/sh` 在 `/etc/rc` 里是第一行，应用 DHCP 租约的脚本也是；**FreeBSD 14.0 起，它还是 root 的登录 shell**（发行说明说它「为交互使用增加了许多新特性」）。

### bash 这边：从环境变量读函数（1989-08-05）

按 David Wheeler 的 Shellshock 时间线（依据 ChangeLog 与邮件列表），**「从环境变量导入函数定义」这段代码在 1989 年 8 月 5 日进 bash，随 1.03 发布。**

**想法很友善**：你在一个 shell 里定义函数、export 它，**每个子 shell 启动时就会看到它**。

**25 年后，这个特性成了 Shellshock（CVE-2014-6271）。** Stéphane Chazelas 2014 年 9 月发现；NVD 的描述是「bash 4.3 及之前会处理环境变量值中函数定义之后的尾部字符串，从而允许远程攻击者通过构造环境执行任意代码」。

**注意它的位置：在读环境变量、还没打印第一个提示符的那段代码里。** **那就是「系统 shell」最不该有的能力——它还没开始干活，就已经在执行别人塞进来的东西了。**

### 补丁只封了门，没拆掉特性

**持久的修复来自 Red Hat 的 Florian Weimer，落成 bash 4.3 patch 27。** 做法是：**导出函数从此走前缀+后缀**（`BASH_FUNC_x%%`），普通变量不再被当代码解析。**特性本身留下了。**

**所以今天还在：** Voss 当场在 FreeBSD 上跑给你看（bash 5.3，来自 packages）：

```bash
$ env 'BASH_FUNC_greet%%=() { echo imported from the environment; }' bash -c greet
imported from the environment
$ env 'BASH_FUNC_greet%%=() { echo imported from the environment; }' /bin/sh -c greet
/bin/sh: greet: not found
```

**FreeBSD 的 sh 只导出变量，手册里根本没有「函数能从环境里进来」这种方法。** 于是长得像函数定义的请求头，**它当字符串。**

## 二、哪些地方 /bin/sh 到今天还是 bash

**打包文件自己就写着**（这是 Voss 查 spec 得到的，不是猜）：

| 发行版 | 证据 |
|---|---|
| **Fedora** | `bash.spec`：`Provides: /bin/sh`，并 `ln -sf bash %{buildroot}%{_bindir}/sh` |
| **CentOS Stream 10**（RHEL 10 的构建源） | spec 里同样的两行 |
| **openSUSE** | 有个包就叫 **`bash-sh`**，全部描述就是一句话：用 bash 当 /bin/sh 的实现 |
| **Arch** | `PKGBUILD` 里 `provides=('sh')`，`/usr/bin/sh` 链到 bash |

**在这些系统上，每一个 `system()`、每一个 `#!/bin/sh`，都落进同一个人用的那个解释器里。**

**支持这个选择的理由也公平**：多年写出来的脚本第一行是 `#!/bin/sh`、底下全是 bash 习惯（数组、`[[`），换个更小的 shell 会在第一行不认识的地方停下；而且一个 shell 干两件事，只需要测一个 shell——**「熟悉的魔鬼」**。

**但 Voss 说得很准：那些是「习惯与方便」的理由，代价是「系统 shell 把整套交互式语言带进了根本没人敲键盘的地方」。**

### Debian 选了另一条路

Debian wiki 记着：**到 Lenny 为止，bash 是默认的非交互式 shell；从 Squeeze 起，`/bin/sh` 指向 dash**（也就是 2011 年起）。**dash 的许可证文件一行交代了它的血统**：这份代码源自加州大学伯克利分校 Kenneth Almquist 的贡献。**Herbert Xu 自 1997 年维护 dash。**

**换句话说：Linux 世界对「系统 shell 该是什么」最好的答案，就是 BSD 从 1989 年一直在用的那个。**

## 三、重量：作者自己量的

**测试环境**：FreeBSD 15.1-RELEASE-p3 宿主（i5-13500），jail 用户态 15.0-RELEASE，bash **5.3.20** 来自包。

| 指标 | FreeBSD sh | bash 5.3 | 差距 |
|---|---|---|---|
| 程序代码（`size`） | **162,805 字节** | **1,275,446 字节** | **约 8 倍** |
| 1000 次 `sh -c :`（三趟） | **3.36–3.53 s** | **4.59–4.74 s** | **慢约三分之一** |
| 源码行数（C + 头文件） | **17,534** | **108,430**（主目录 84,151 + built-ins 24,279） | **约 6 倍** |
| 额外依赖 | 不需要 | 多拉 **libintl / libthr** | — |
| 环境里的函数 | 找不到 | **会导入** | — |

（行数用 `wc -l`，两边都**不含**行编辑库，注释算在内——测量口径对齐了。）

**「一个 6 倍大的解析器，就有 6 倍的地方可以在它本该停下来的地方继续读下去。」**（顺便记一句：Shellshock 就长在「第一个提示符之前读环境」的那段代码里。）

**安全记录也顺着体积走**：**FreeBSD 自 1996 年以来发布的 760 条安全公告里，没有一条点名 `sh`**（最接近的是 2000 年一条 libedit 的）。**而 bash 在 Shellshock 之后还在出号**：

| CVE | 内容 |
|---|---|
| **CVE-2016-7543** | bash 4.4 之前，本地用户可通过构造 `SHELLOPTS` 与 `PS4` 环境变量以 root 提权——**又是从环境进来的** |
| **CVE-2019-18276** | `disable_priv_mode` 里的问题——**那段代码本来就是用来降权的** |

## 四、代价：一条 cron 起一个 1.3 MB

Voss 最后算了一笔账，说的是完全普通的 Fedora 服务器：

> 每一个 cron 任务、每一个 daemon 调的 `system()`，都起一个 **1.3 MB** 的解释器，而它**至今仍会从环境里读函数**——因为 1989 年那个最友善的特性被留着，只是加了包装。

**旁边那台 FreeBSD 起的是 165 KB、从没学会这招的东西，而且快三分之一。**

**那台机器上没有人需要改成 dash，也没有人去读 spec 文件；大多数管理员甚至从没想过 `/bin/sh` 到底是什么。**

> **「决定是 1989 年做的，之后就再没动过。」**
>
> **跑别人命令的那个 shell，应该是话最少的那个。**

## 五、它的代价也在这里：没有数组、没有 `[[`

得把话说全：**FreeBSD 的 sh 是 POSIX shell 加少量扩展**，为「快速、可预测地跑脚本」而生。**它既没有数组也没有 `[[`**——**所以写 bash 的脚本就得用 bash。** 在 FreeBSD 上这是一条命令的事：`pkg install bash`，**装到 `/usr/local/bin/bash`**。**这意味着 `#!/bin/bash` 的脚本在改第一行成 `#!/usr/bin/env bash` 之前找不到它。**

**每天在提示符前生活的人，第一天就装 bash 或 zsh，系统也让他们装——因为登录 shell 是个人的事，`/bin/sh` 是系统的事。**

## 我的判断

**这篇的东西一句技术都没有新技术，但它说的是一句很硬的设计判断：系统 shell 该有的能力，和交互式 shell 该有的能力，不是同一件事。**

三条值得留下的：

**1. 「我们只在需要的时候才用 bash」是个错觉。** 你以为你没用 bash，其实**每一个 `system()`、每一个 `#!/bin/sh`、每一个 DHCP hook、每一个 cron** 都在用——**只要 `/bin/sh` 链到 bash。** Shellshock 打下来的机器里，**相当一部分从来没写过一行 bash 脚本**，这句是全文最有力的论据。

**2. 一个「为了友善」加的特性，二十五年后变成了远程代码执行。** 从环境导入函数在 1989 年是为了方便；**它的位置（提示符之前、读环境那段代码）决定了它一错就是最严重的那种错。** 补丁 27 没有拆掉特性，只是把变量名加了前后缀——**这条路今天真的还开着，作者当场演示了。**

**3. 「少即是多」在系统组件上是可度量的。** 8 倍体积、三分之一启动开销、6 倍解析器代码量、760 条公告里 0 条点名——**这不是审美，是可测的攻面。** 而且 Debian 用 dash、FreeBSD 用 sh，**两边选了同一个 1989 年的祖先**——**这个巧合本身就是答案。**

**如果你在自己管 Linux 机器**：`ls -l /bin/sh` 看一眼。**如果那条链指向 bash，那你每一次 `system()` 都在把一个交互式 shell 拉进没人看着的地方**——`dpkg-reconfigure dash`（Debian 系）或者干脆明确点：**系统脚本用 `#!/bin/sh`、只写 POSIX，需要数组的地方再说。**

## 参考

- [Vivian Voss：FreeBSD's sh Never Became bash](https://vivianvoss.net/blog/sh-never-became-bash)（2026-12-21，含实测表与 `BASH_FUNC_` 演示）
- FreeBSD `sh(1)` 手册（历史两句话）
- David Wheeler 的 Shellshock 时间线（依据 bash ChangeLog 与邮件列表）
- CVE-2014-6271（Shellshock）、CVE-2016-7543、CVE-2019-18276
- Fedora `bash.spec`、CentOS Stream 10 spec、openSUSE `bash-sh` 包、Arch `bash` PKGBUILD、Debian wiki `/bin/sh` 变更记录
