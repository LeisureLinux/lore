---
title: "FreeBSD 12 月安全更新：一个 setrlimit 判断写错，七个本地提权齐刷刷"
date: 2026-12-02
slug: freebsd-dec-2026-security-update
category: 技术/解读
author: FreeLAMP.com
original_source: "FreeBSD 官方安全公告 FreeBSD-SA-26:101.setrlimit（CVE-2026-127760）与 FreeBSD-SA-26:104.proc（CVE-2026-127763）全文（含 Impact/Workaround/Solution 与各分支修正 commit）、SA-26:101 实际补丁 diff、dev@freebsd 提交通告（Mark Johnston 转述 Maxim Konovalov 的 commit c02b474a4a1b，含根因分析与 Assisted-by 标注）、ZDI-26-1180 公告与 freebsd-announce 邮件列表存档；汇总核对 securityonline.info 报道（Do Son，2026-12-08）。"
description: "解读 FreeBSD 2026-12-02 一次性安全更新：横跨 10 份 SA 公告修 15 个 CVE，其中 7 个是本地提权、只需本地低权限代码执行。核心 CVE-2026-127760（ZDI-26-1180，CVSS 7.8 AV:L/AC:H/PR:L/UI:N/S:C/C:H/I:H/A:H）是 kern_proc_setrlimit() 的释放后使用：进程改自己资源限额时会立刻切换调用线程并释放旧限额的两个引用（进程的和线程的），但内核没校验目标是否就是调用线程自己的进程，于是改别人进程限额也能走这条路径，导致目标旧限额在仍有线程引用时被释放。官方修复把判断从 td == curthread 改为 p == td->td_proc 并加 MPASS 断言；该 commit 由 OpenAI Security Research Team 与 GMO Cybersecurity 的 tsune 报给 ZDI，2026-11-27 报给厂商、12-03 协调公开，且带 Assisted-by: Claude Opus 4.8 标注。同批：CVE-2026-127763 进程代号计数器回绕同类 UAF；CVE-2026-127759 Unix 域套接字 MSG_PEEK 留下悬垂链接；CVE-2026-127762 对已关闭 TCP 套接字调用 listen(2) 的竞争；CVE-2026-127758 ptrace(2) 下 PT_SC_REMOTE 期间 execve(2) 的 UAF；CVE-2026-127755 arm64 BTI 主机拆大页后未刷新陈旧 TLB 项；CVE-2026-127757 Linuxulator 线程退出码写入新 set-ID 应用。非内核部分：pam_xdg(8) 未用 O_NOFOLLOW 删用户运行时目录可被符号链接利用（CVE-2026-127761）、snmp_vacm(3) 下单个 UDP 包可崩 bsnmpd(1)（CVE-2026-127756）、FreeBSD 15.1 更新 MIT Kerberos 到 1.22.3 关闭六个漏洞（远端 KDC/kadmind 崩溃、伪造 PAC 或 CAMMAC 票据、lockdown_keys 绕过）。修复版本 15.2-STABLE、15.2-RC1-p1、15.1-RELEASE-p8、14.5-STABLE、14.5-RELEASE-p5、14.4-RELEASE-p14。官方对内核漏洞明确无可用 workaround；媒体整理的临时缓解含 sysctl security.bsd.unprivileged_proc_debug=0、compat.linux.setid_allowed=0、限制 UDP 161、移除 pam_xdg。官方确认无在野利用、无公开 exploit。"
published: true
---

12 月 2 日，FreeBSD 项目一次性格外了 **10 份安全公告，修掉 15 个 CVE**。其中 **7 个是本地提权漏洞**——不需要用户点击任何东西，本地能跑低权限代码就可能拿到 root。

这批更新里最有代表性的是一个叫 **CVE-2026-127760** 的漏洞，它出在一个我们几乎每天都在用的系统调用上，而根因是**一行判断写错了**。

## 一、主角：一个 `setrlimit(2)` 的释放后使用

先说背景。FreeBSD 里每个进程都有一组**资源限额**（rlimit），可以用 `setrlimit(2)` 改。改**别的**进程的限额有两条路：`kern.proc.rlimit` 这个 sysctl（`limits(1)` 就用它）和 Linux 兼容层的 `prlimit64(2)`。每个线程都持有对进程限额的一份引用。

漏洞的机制，官方公告写得很清楚：

> 当一个进程修改**自己的**限额时，内核会立刻把调用线程切换到新限额，并**释放旧限额的两个引用**：进程的那个和调用线程的那个。**内核没有检查目标是否就是调用线程自己的进程**，所以这条路径在修改**另一个进程**的限额时也能走到。目标的旧限额于是可能在它某个线程仍在引用它的时候被释放。

翻译成人话：这条代码路径原本是给「改自己」准备的**性能优化**（顺手把当前线程也切过去，不用等下次进内核再懒同步）。但作者忘了加一个「目标是不是我自己」的判断，于是**改别人限额时也会走进这条优化路径**，结果把别人的旧限额提前释放掉——而那个进程里可能还有线程正指着它。

**这就是一个释放后使用（use-after-free）。** 官方对影响的表述很克制，但意思很明确：**「一个无特权的本地用户可能可以利用这个释放后使用来提权。」**

ZDI 给的评分是 **CVSS 7.8**（`AV:L/AC:H/PR:L/UI:N/S:C/C:H/I:H/A:H`），编号 **ZDI-26-1180**。

### 修复有多小

实际的补丁 diff 只有三行：

```c
+	MPASS(td == curthread);
 	if (which >= RLIM_NLIMITS)
 		return (EINVAL);
...
-	if (td == curthread && PROC_COW_CHANGECOUNT(td, p) == 1) {
+	if (p == td->td_proc && PROC_COW_CHANGECOUNT(td, p) == 1) {
```

**判断条件从「目标线程是不是当前线程」改成了「目标进程是不是当前线程所属的进程」**——正是那个漏掉的校验。另外加了一条 `MPASS` 断言，让以后再犯类似错误时能在调试版内核里立刻暴露。

Mark Johnston 在 dev@freebsd 的转交说明里，把根因讲得比公告还清楚：

> 它在目标进程的写时复制代号恰好比当前线程领先一代时就会走这条路径，**但从不检查目标是不是线程自己的进程**。另一个进程的限额可以通过 `kern.proc.rlimit` sysctl、Linux `prlimit64(2)` 和 Linux fork 路径设置。在这种远程更新下代号仍可能对上；`lim_cowsync()` 于是同步并释放了**调用线程**的引用，可两个引用都是从**目标**的旧限额上摘掉的。目标的一个线程仍通过 `td_limit` 指向那块限额——它在还活着的时候被释放了。

## 二、这条 bug 的来历不普通

有两件事值得单独说：

**第一，报告方。** 官方公告的致谢写得很具体：

> **Credits: tsune of GMO Cybersecurity by Ierae, Inc. working with TrendAI Zero Day Initiative**
> **Credits: OpenAI Security Research Team**

ZDI-26-1180 的披露时间线是：**2026-11-27 报给厂商，12 月 3 日协调公开**。也就是说从报告到公开只有六天——**响应相当快**。

**第二，修复 commit 的标注。** Maxim Konovalov 的那个 commit 末尾有一行：

```
Assisted-by: Claude Opus 4.8
```

**这个内核提权漏洞的修复，是 AI 辅助完成的。** 放在今天这个语境下颇具意味——本号最近写了不少「AI 辅助攻击」和「AI 辅助写代码」的话题，而这里是一个**用 AI 帮忙修掉的、能让本地用户拿到 root 的内核漏洞**。FreeBSD 的做法是照常要求标注来源，而不是假装没有发生。

## 三、同批的另外六个本地提权

这批公告的主题惊人地一致——**全是内存管理和引用计数上的低级错误**：

| CVE | 位置 | 问题 |
|-----|------|------|
| **CVE-2026-127763** | `setrlimit(2)` | 进程代号计数器**回绕**：睡眠中的线程可能无限期持有旧代号，回绕后旧值看起来像新的，于是释放了仍在用的限额——**同类 UAF** |
| **CVE-2026-127759** | Unix 域套接字 | 用 `MSG_PEEK` 读数据时内核在队列里留下**悬垂链接**，GC 读到已释放内存，可能释放还活着的套接字 |
| **CVE-2026-127762** | TCP 套接字 | 对**已关闭**的套接字调用 `listen(2)`，而 TCP 还在往它的缓冲区写——**竞争条件**破坏套接字队列 |
| **CVE-2026-127758** | `ptrace(2)` | 调试器在信号停止期间通过 `PT_SC_REMOTE` 执行 `execve(2)` 时的释放后使用 |
| **CVE-2026-127755** | arm64 BTI | 拆分大页后**没有刷新陈旧的 TLB 项**，泄露已释放内存；仅影响 arm64 且启用分支目标标识的主机 |
| **CVE-2026-127757** | Linuxulator | 线程退出码被写入一个**新的 set-ID Linux 应用** |

其中 CVE-2026-127763 官方公告的 Revision History 还留了一条细节：**v1.1（2026-12-06）更正了 FreeBSD 15.1 和 15.2 的补丁**——而且官方特别注明，**SA-26:104 的补丁必须在 SA-26:101 之后应用**。

## 四、内核之外的三件事

**PAM 侧的符号链接删除（CVE-2026-127761）。** `pam_xdg(8)` 以 root 身份删除用户运行时目录时**没有使用 `O_NOFOLLOW`**。本地用户可以把目录换成指向系统文件的符号链接，从而**擦掉系统文件或获得 root**。

**SNMP 的远程崩溃（CVE-2026-127756）。** 当 `snmp_vacm(3)` 启用时，**一个 UDP 包就能让远程的 `bsnmpd(1)` 崩溃**。这是本批里最「远程可打」的一个。

**MIT Kerberos 升级（CVE-2026-111423、-71199、-107884、-118380、-107364、-71200）。** FreeBSD 15.1 把 MIT Kerberos 更新到 **1.22.3**，一次关闭六个漏洞，涉及**远程 KDC 或 `kadmind(8)` 崩溃、伪造 PAC 或 CAMMAC 票据数据，以及 `lockdown_keys` 绕过**。注意：**FreeBSD 14.x 用的是 Heimdal Kerberos，不受影响**——只有 15.1 受影响。

## 五、怎么修

修复版本（12 月 2 日当天全部就绪）：

- **15.2-STABLE**、**15.2-RC1-p1**
- **15.1-RELEASE-p8**
- **14.5-STABLE**、**14.5-RELEASE-p5**
- **14.4-RELEASE-p14**

三种更新方式，官方都给了：

```bash
# base system packages 安装的
pkg upgrade -r FreeBSD-base

# 二进制发行版
freebsd-update fetch
freebsd-update install

# 源码补丁（注意：SA-26:104 必须在 SA-26:101 之后应用）
fetch https://security.FreeBSD.org/patches/SA-26:101/setrlimit.patch
```

**然后重启。**

关于临时缓解，需要说清楚：**官方对内核漏洞明确写了「无可用 workaround」（No workaround is available）。** 媒体整理出来的那几条（`sysctl security.bsd.unprivileged_proc_debug=0` 阻断用户 `ptrace(2)`、`compat.linux.setid_allowed=0` 阻断 Linux set-ID 应用、限制 UDP 161 到可信主机、从 PAM 规则里移除 `pam_xdg`）是**针对特定漏洞的权宜之计**，不是通用方案。

## 六、一点判断

这批公告里有三个值得记住的点：

**第一，这是「优化引入的漏洞」的典型样本。** `kern_proc_setrlimit` 的问题不是「忘了检查」，而是**代码里本来没有这个检查**——它是在引入「线程自己同步限额」这个优化时引入的，而优化路径的适用条件（目标是自己）从未被写成断言。**优化和正确性检查被混在了一起**，于是随着时间推移，边界条件被别的调用路径（sysctl、prlimit64、Linux fork）悄悄突破。ZDI 的措辞是「缺乏对对象存在性的验证」——这是很克制的说法，但指向的正是这类设计问题。

**第二，同类错误扎堆出现，说明有系统性问题。** 七个本地提权里有两个是 `setrlimit` 的近亲（一个漏判目标、一个计数器回绕），其余几个是「悬垂链接」「没刷新 TLB」「没加 O_NOFOLLOW」——**都是引用计数和生命周期管理上的疏漏**。这类问题往往不是孤立的笔误，而是**代码里缺少某类断言或检查习惯**。加一条 `MPASS` 断言能在调试版内核里立刻抓到问题，这比事后打补丁更有价值。

**第三，「AI 参与修内核漏洞」已经发生了。** `Assisted-by: Claude Opus 4.8` 这一行，是这条新闻里最值得记录的历史性细节。**发现是人和专业团队（OpenAI Security Research、GMO Cybersecurity、ZDI）完成的，修复有 AI 参与**——而这个洞本身是能让本地用户拿到 root 的。从时间线上看：11-27 报告、12-03 协调公开、12-02 补丁就绪。**六天。**

最后是执行层面：官方确认**没有在野利用**，也**没有公开的 exploit 代码**。但这七个漏洞的利用条件都只是「本地低权限代码执行」——对于暴露了 shell、跑着多租户服务、或者有提权链组合的主机，这已经足够危险。**升级并重启，别等。**

## 参考链接

- FreeBSD-SA-26:101.setrlimit（CVE-2026-127760）：https://www.freebsd.org/security/advisories/FreeBSD-SA-26:101.setrlimit.asc
- FreeBSD-SA-26:104.proc（CVE-2026-127763）：https://www.freebsd.org/security/advisories/FreeBSD-SA-26:104.proc.asc
- 修复 commit 与根因分析（dev@freebsd）：https://www.mail-archive.com/dev-commits-src-all@freebsd.org/msg97674.html
- ZDI-26-1180：https://www.zerodayinitiative.com/advisories/ZDI-26-1180/
- freebsd-announce 存档：https://lists.freebsd.org/archives/freebsd-announce/2026-December/000371.html
