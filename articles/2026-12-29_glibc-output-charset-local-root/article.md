---
title: "glibc CVE-2026-136270：一个环境变量就能拿 root"
date: 2026-12-29
slug: glibc-output-charset-local-root
category: 安全/漏洞
author: FreeLAMP.com
original_source: "一手核对：Wakefield 研究页 [A 26-year-old glibc bug gives you root without a password](https://wakefield.co/research/glibc-local-privilege-escalation)（Yigit Colakoglu / Toon Kling / Ozgun Kultekin / Taha Biyikli，2026-12-29 更新）；glibc 安全公告 GLIBC-SA-2026-0033（oss-security 2026-12-08，Siddhesh Poyarekar）；修复提交 360590d3「intl: Ignore OUTPUT_CHARSET in AT_SECURE programs (CVE-2026-136270)」；后续加固补丁系列 [PATCH 0/2] Follow-on hardening patches for CVE-2026-136270（sourceware，2026-12-14）；USN-9730-1。"
description: "CVE-2026-136270（GLIBC-SA-2026-0033，CVSS 7.8）：glibc 2.2 到 2.44 的 OUTPUT_CHARSET 环境变量未在 AT_SECURE（setuid）程序里净化。OUTPUT_CHARSET 自 1999-08-22（Drepper 的 c90a2db6）起可覆盖 gettext 翻译输出编码，2000-09-26 建立 unsecvars.h 时漏掉了它。攻击链：LANGUAGE=de + OUTPUT_CHARSET=UTF-7 跑 su -Z，翻译里 ü 变 +APw-，而 NUL 终止符被 UTF-7 编码成 +AA（不再有 NUL），fprintf 把翻译串当格式串继续往后读，读到紧邻的、由 OUTPUT_CHARSET 尾部控制的堆内存 → 攻击者可控格式串 → %n 写原语 → su 在问密码前就给 root。2020 年两笔提交（91927b7c glibc 2.32 字符集名解析器改在堆上拷贝；7d4ec75e glibc 2.33 让 gettext 用该解析器处理 OUTPUT_CHARSET）解释了为什么 marker 恰好落在紧邻内存——所以 2020 年前的系统打不出来。修复提交 360590d3（Ozgun Kultekin，12-08 合入 2.45）：把 OUTPUT_CHARSET 加入 UNSECURE_ENVVARS，并在 get_output_charset 用 __libc_secure_getenv。Wakefield 在 Debian 12/11/13、Ubuntu 20.04~26.04、Amazon Linux 2023、RHEL 8/9、Fedora 45、Arch、openSUSE Leap 15.6 上均拿到 root（表内列出每个系统「试几次成功」）。不受影响：Alpine/musl、Ubuntu server 与 cloud 镜像（除非装了语言包）、多数容器镜像（例外：官方 postgres/postgis 镜像带翻译，DB 用户或能用 COPY … TO PROGRAM 的人可容器内 root）、Amazon Linux 2 与 CentOS 7（glibc 太老，但 Amazon 仍发修复）。修好后需重启；Red Hat 称无可接受的缓解措施。"
published: true
---

# glibc CVE-2026-136270：一个环境变量就能拿 root

> 一手核对：[Wakefield 研究页](https://wakefield.co/research/glibc-local-privilege-escalation)（2026-12-29 更新）、[GLIBC-SA-2026-0033](https://openwall.com/lists/oss-security/2026/12/08/8)（2026-12-08）、修复提交 `360590d3`、后续加固补丁 [PATCH 0/2](https://sourceware.org/pipermail/libc-alpha/2026-December/183085.html)。

**先看三行命令，就知道这事有多离谱：**

```
$ su -Z
su: invalid option -- 'Z'
Try 'su --help' for more information.

$ LANGUAGE=de su -Z
su: Ungültige Option -- Z

$ OUTPUT_CHARSET='UTF-7//…02656.02657…' LANGUAGE=de su -Z
+ACU-s: Ung+APw-ltige Option -- +ACU-c
+AA56.02657.02658.02659.02660.02661…
```

**第二条里那串 `+AA56.02657…` 是从 `OUTPUT_CHARSET` 里来的——它不该出现在错误消息里。** 第三条就是漏洞：**`su` 把攻击者控制的字节当成了 `printf` 的格式串。**

再下一步：

```
$ OUTPUT_CHARSET="$(python exploit.py)" LANGUAGE=de su -Z
$ id
uid=0(root) gid=0(root) groups=0(root)
```

**没有输入密码。`su` 还没问密码，就已经是 root 了。**

**编号 CVE-2026-136270，公告 GLIBC-SA-2026-0033，CVSS 7.8。影响 glibc 2.2 到 2.44，修在 2.45。** 发现方是 **Wakefield**（Yigit Colakoglu、Toon Kling、Ozgun Kultekin、Taha Biyikli），**12 月 29 日公开**，**12 月 8 日修复就已经发给各发行版**。

## 一、链条：从「德语错误消息」到「格式串写内存」

### 1. 一个变量管「用什么编码打印」

在 Linux 上，**`LANGUAGE`** 决定程序用哪种语言回话，**`OUTPUT_CHARSET`** 决定**打印时用哪种编码**。

Wakefield 的 agent 在 Debian 12 上把 `LANGUAGE=de`、`OUTPUT_CHARSET=UTF-7` 一起设上，然后让 `su` 报个「无效选项」的错——**就看到了上面那行怪东西**。

### 2. UTF-7 把 NUL 终止符吃掉了

UTF-7 是给「只能传 7 位 ASCII 的老邮件系统」用的编码：**大多数非 ASCII 字符写成 Base64**，比如 `ü` → `+APw-`。

**关键在这里：**

- 翻译串末尾那个 **NUL 终止符**，`gettext` **也拿去转换了**
- **glibc 的 UTF-7 转换器不把 NUL 原样传过去**，而是把它当普通字符一起 Base64 编码
- **16 个零位 → 两个 `A`**，再加未 flush 的残留位 → **本该结束的地方留下了三个可打印字符 `+AA`**

**于是这条消息不再以 NUL 结尾。** `printf` 不会在那里停——**它继续往内存后面读。**

### 3. 为什么「后面」正好是攻击者的字节（2020 年的两笔提交）

Wakefield 也解释了「如果这些代码 2000 年就齐了，为什么 CentOS 7 和 Amazon Linux 2 打不出来」——**答案在 2020 年的两笔提交**：

| 提交 | 时间 | 做了什么 |
|---|---|---|
| `91927b7c`（Arjun Shankar，glibc 2.32） | 2020-07 | 重写字符集名解析器，**在堆上拷了一份临时副本** |
| `7d4ec75e`（glibc 2.33） | 2020-09 | **让 `gettext` 用那个解析器处理 `OUTPUT_CHARSET`**（为了支持 `UTF-8//TRANSLIT` 这类写法） |

**两笔提交本来都不是为了翻译越界**。但在他们的测试里，**转换后的消息有时就落在解析器刚用过的那块内存里**——**所以那个属于字符集名的标记，才会出现在「无效选项」的报错后面。**

### 4. 最后一步：格式串

**`getopt` 把翻译后的字符串当作 `fprintf` 的第二个参数传了进去——也就是格式串。**

**`%n` 会把「到目前为止已写出的字节数」写进参数表里取出的指针**。**格式串在我们手里，这就是 `su` 内部的一个写原语。**

Wakefield 说：**「大约两小时后，我们在 Debian 12 上拿到了 root shell，在 `su` 还没问密码之前。」**

## 二、26 年：三个本该拦住的时刻

| 时间 | 发生了什么 | 结果 |
|---|---|---|
| **1998-05-19** | Ulrich Drepper 在 `gettext` 里加了 `LANGUAGE` 的检查（setuid 程序里**跳过带斜杠的语言名**） | 说明「setuid 程序不能信环境」这件事 1998 年就懂了 |
| **1999-08-22** | Drepper 把 `gettext` 切到 glibc 自己的 `gconv`，**`OUTPUT_CHARSET` 就在这里被引入**（commit `c90a2db6`，**公告里写的「vulnerable commit」**） | **没有加对应检查**，哪怕在 setuid 程序里也直接 `getenv()` |
| **2000-09-26** | glibc 有了 `unsecvars.h`——**启动 setuid 程序前要摘掉的环境变量清单**（commit `74955460`） | **清单里没有 `OUTPUT_CHARSET`**（它在 2.2 里已经存在一年了） |
| **2000-09** | Bruno Haible 把 **UTF-7 转换器**加进 glibc（commit `f6ad4726`），随 **glibc 2.2（2000-11-09）** 发布 | 缺的那块拼图到位 |

**到 glibc 2.44，`unsecvars.h` 那张清单有 34 个名字——还是没有 `OUTPUT_CHARSET`。**

## 三、修复：让 setuid 程序根本看不到这个变量

**修复提交 `360590d3`「intl: Ignore OUTPUT_CHARSET in AT_SECURE programs」，作者 Ozgun Kultekin（也是报告人之一），2026-11-09 写、12-08 合入**（Reviewers：Adhemerval Zanella、Carlos O'Donell、Siddhesh Poyarekar）。

**提交说明把危害写得比新闻稿清楚：**

> `OUTPUT_CHARSET` 为**每一条翻译消息**（包括**被翻译过的 printf 格式串**）选择 iconv 的目标字符集。**重新编码到非 ASCII 兼容的字符集（ISO-2022-*、EBCDIC、UTF-7）可能产生原文里不存在的 `%` 字节，或者让结果不再以 NUL 结尾**——于是 setuid 程序的调用者能往它的消息里注入 printf 指令。

**两处改动：**

```diff
  # sysdeps/generic/unsecvars.h（启动时摘掉）
    "NIS_PATH\0"
    "NLSPATH\0"
+   "OUTPUT_CHARSET\0"
    "RESOLV_HOST_CONF\0"
```

```diff
  # intl/dcigettext.c（运行期再设也不认）
-  const char *value = getenv ("OUTPUT_CHARSET");
+  const char *value = __libc_secure_getenv ("OUTPUT_CHARSET");
```

**为什么选这个位置**——Wakefield 自己的说法：

> 有好几个地方可以修。**我们挑了最早的那个：setuid 程序本来就不该接受用户给的 `OUTPUT_CHARSET`。** 这也意味着**不用去动 UTF-7 转换器**。

**配套还有第二笔提交**：新增测试 `tst-gettext-output-charset-secure`——它把自己重新执行成一个 SGID 程序，验证该变量被摘掉、**而且即使程序运行期再设一次也会被忽略**。

### 12 月 14 日还有一组「后续加固」

Siddhesh Poyarekar 在 libc-alpha 转发了两笔**报告人随报告一起交上来、当时被刻意拆开以保持修复最小、便于 backport** 的补丁：

| 补丁 | 内容 |
|---|---|
| **intl: Reject converted translations that are not NUL-terminated strings** | 每次转换前重置转换描述符；**只在转换结果以 NUL 结尾、且 NUL 个数与原文一致时才使用**（否则退回未翻译的原文）。因为 UTF-7 把 U+0000 编码成 Base64，UTF-16/UTF-32 会产生多余 NUL |
| **stdio: Use fortified printf checks in `__fxprintf_nocancel`** | 给这条 printf 路径加 fortify 检查 |

⚠️ **注意：第一笔在内部评审里被打了回票。** Siddhesh 原话是：「内部评审时我们觉得**更好的修法可能是在 NUL 边界切分输入、分别转换**，而不是直接拒绝。」

## 四、影响面：它到底能打到谁

**三条前提全满足才成立：**

1. **系统用 glibc**（Debian、Ubuntu、RHEL、Fedora、Amazon Linux、SUSE、Arch 都是）
2. **glibc 有 2020 年那两处改动**（glibc 2.32 / 2.33；**RHEL 8 和 Debian 11 是 backport 进去的**）
3. **至少装了一种语言的翻译**（桌面一定有；很多服务器也有）

**Wakefield 实测拿到 root 的系统与「平均试几次成功」：**

| 系统 | 用的 setuid 程序 | 大约几次成功 |
|---|---|---|
| Debian 12 | `su` | **1/2** |
| Debian 11 | `chfn` | 1/9 |
| Debian 13（任意非 C locale） | `su` | 1/13 |
| Ubuntu 20.04 desktop | `chfn` | 1/5 |
| Ubuntu 22.04 desktop | `sudo` | **1/2** |
| Ubuntu 24.04 / 26.04 desktop | `su` | 1/170 ~ 1/260 |
| Amazon Linux 2023 | `su` / `umount` | 容器里 1/2；真机 1/150 ~ 1/500 |
| RHEL 8 系（英文安装） | `su` | **1/2** |
| RHEL 9 系（英文安装） | `umount` | 容器里 1/2；真机约 1/1500 |
| Fedora 45 Workstation | `su` / `passwd` | 1/25 |
| Arch | `su` / `passwd` | 1/35 |
| openSUSE Leap 15.6（带 `glibc-lang`） | `su` | 1/20 |

**「失败一次就是程序崩一次，攻击者再跑一遍。」** 在 Ubuntu 上**每次只要几十毫秒**，所以哪怕 1/250 也是**几秒钟拿到 root**。**最慢的是 RHEL 9 真机，平均约半小时。**

**一个值得记的细节**：**RHEL 及其重编译版不需要 glibc 自带的翻译**——`su` 和 `umount` **自带翻译**（在签过名的 util-linux 包里），**这就够触发。**

### 不受影响 / 影响小的

- **Alpine 和其他 musl 系统**（Wakefield 还顺口说了句：上一个 musl 的 OpenSSH 洞之后，Alpine 该歇口气了）
- **Ubuntu server 与 cloud 镜像**——**除非有人装了语言包**
- **多数容器镜像**（翻译被裁掉了）
- ⚠️ **例外：官方 `postgres` 和 `postgis` Docker 镜像装了翻译** —— 在那里**数据库用户，或者任何能从 SQL 里跑 `COPY … TO PROGRAM` 的人，可以在容器内变成 root**
- **Amazon Linux 2 和 CentOS 7**：glibc 太老，这套手法打不动——**但 Amazon 仍然发了修复，你也该装**

## 五、修好之后：要重启，而且没有配置级缓解

| 发行版 | 修复版本 | 公告 |
|---|---|---|
| Ubuntu 22.04 LTS | 2.35-0ubuntu3.19 | **USN-9730-1** |
| Ubuntu 24.04 LTS | 2.39-0ubuntu8.13 | USN-9730-1 |
| Ubuntu 26.04 LTS | 2.43-2ubuntu2.8 | USN-9730-1 |
| Ubuntu 26.10 | 2.44-1ubuntu2.2 | USN-9730-1 |
| Debian 12 | 2.36-9+deb12u15 | DLA-4975-1 |
| Debian 13 | 2.41-12+deb13u6 | DSA-6693-1 |
| RHEL 8.10 | 见 errata | RHSA-2026:110773 |
| RHEL 9 | 见 errata | RHSA-2026:110819 |
| RHEL 10.3 | 见 errata | RHSA-2026:110775 |

⚠️ **三件容易漏的：**

1. **必须重启。** 已经在跑的程序**继续用旧的库**。
2. **没有配置级 workaround**——glibc 公告里没有，Wakefield 也没给。**Red Hat 明确说：没有符合其标准的缓解措施。**
3. **别用版本号判断。** Ubuntu 的 CVE 页面到 12 月 29 日仍把 20.04 / 18.04 / 16.04 标为需要修复；而 **2.36、2.39 也可能是已经打全补丁的**——**按发行版公告里的包版本 / changelog 对，别按上游版本号猜。**

## 六、我的判断

**这事的三个点，每个都比「又一个提权」重要。**

**1. 「setuid 程序不能信环境」这条规则，1998 年就写下来了——1999 年新加一个变量时忘了套。** Drepper 在 1998 年给 `LANGUAGE` 加了检查，说明当时的认知是完整的；**一年后他加 `OUTPUT_CHARSET` 时没有等价检查，2000 年建立 `unsecvars.h` 那张「要摘掉的变量」清单时又漏了它**。**这类洞不是「没想到」，是「规矩有了，新成员没登记」。** 清单式安全**每次加新东西都要回头补一遍**——而 `unsecvars.h` 到 2.44 有 34 个名字，**缺的偏偏是这一个**。

**2. 危险组合是「翻译 + 编码 + 格式串」。** 单独看每个都正常：`gettext` 转码是合理的，UTF-7 是历史包袱，`printf` 的格式串传翻译结果也是老写法。**合起来就是：一条消息的「结尾」由字符集决定，而字符集由攻击者决定。** 那句提交说明写得最好——**「重新编码到非 ASCII 兼容字符集，可能产生原文里不存在的 `%` 字节」。**

**3. 发现方式值得单独记一笔。** **「我们的 agent 在测试德语错误消息时发现的」**——起点是**一个最不起眼的日常操作**（让 `su` 报个错，看看德语的文案），**不是去翻 CVE、不是去 fuzz 系统调用**。而且 **「写 exploit 花了几分钱」**。**这类「跨层组合的边角语义」正好是人工审计最容易跳过的：没有人会因为一条德语报错去读 `gettext` 的转码路径。**

**最后一条给做平台的人**：**AI agent 大多以普通本地用户身份跑在共享主机上**——**这个洞对它们和人类账号一视同仁。** 学生、CI、外包、agent，**只要能在未修复机器上执行一个 setuid 程序，就能变成 root**。**先升级、再重启、然后才是讨论别的。**

## 参考

- [Wakefield：A 26-year-old glibc bug gives you root without a password](https://wakefield.co/research/glibc-local-privilege-escalation)（2026-12-29 更新，含各发行版成功率表与交互式演示）
- [GLIBC-SA-2026-0033（oss-security，2026-12-08）](https://openwall.com/lists/oss-security/2026/12/08/8)：`OUTPUT_CHARSET` 未在 AT_SECURE 程序中净化；CVSS 3.1 **7.8**（`AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H`）；vulnerable commit `c90a2db6`，fix commit `360590d3`（2.45）
- 修复提交 `360590d3`「intl: Ignore OUTPUT_CHARSET in AT_SECURE programs (CVE-2026-136270)」（Ozgun Kultekin）+ 测试提交 `tst-gettext-output-charset-secure`
- [PATCH 0/2] Follow-on hardening patches for CVE-2026-136270（sourceware libc-alpha，2026-12-14）
- [USN-9730-1：GNU C Library vulnerabilities](https://ubuntu.com/security/notices/USN-9730-1)（2026-12-08）
- 相关历史提交：`c90a2db6`（1999-08-22，引入 OUTPUT_CHARSET）、`74955460`（2000-09-26，unsecvars.h）、`f6ad4726`（2000-09，UTF-7 转换器）、`91927b7c`（2020-07，2.32）、`7d4ec75e`（2020-09，2.33）
