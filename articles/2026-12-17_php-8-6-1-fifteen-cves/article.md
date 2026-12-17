---
title: "PHP 8.6.1 五分支同发：15 个 CVE，Apache UAF 与 SQL 注入"
date: 2026-12-17
slug: php-8-6-1-fifteen-cves
category: 技术/解读
author: FreeLAMP.com
description: "解读 PHP 8.6.1 / 8.5.14 / 8.4.29 / 8.3.38 / 8.2.37 五个分支同日发布（Phoronix 2026-12-17；一手核对 PHP 官方 ChangeLog-8）。本次 point release 共修 15 个 CVE（均为 GHSA 安全公告），关键项：Apache 模块内部重定向 UAF（CVE-2026-151113，critical）、include 脚本中止后内存破坏（CVE-2026-150630，critical）、gb18030 字符集 MySQL 转义绕过致 SQL 注入（CVE-2026-151070，critical）、legacy 字符集 shell 转义绕过致 mail()/escapeshellcmd() 命令注入（CVE-2026-128988，critical）、进程编译期终止后 JIT 内存破坏（critical）；高危包括中止请求遗留临时文件填满磁盘（CVE-2024-8928）、DateTimeZone::getTransitions() 无限循环 DoS（CVE-2026-150739）。其余 moderate：FPM status 页 XSS（CVE-2026-150387）、mysqlnd greeting/column 越读（CVE-2026-151083）、PDO Firebird BLOB 返回未初始化内存（CVE-2026-151112）、session 文件处理器严格模式泄露路径存在性（CVE-2026-150728）、SOAP WSDL 自引用 schema/无深度限制 group 引用崩溃（CVE-2026-151055/151056）、stale multibyte 状态致 ZTS 挂起（CVE-2026-150185）。另有数十个 bug 修复（多为 UAF/OOB/JIT 相关）。注意 PHP 8.6.1 官方 ChangeLog 日期为 12-03，Phoronix 12-17 报道；升级到各分支最新补丁版即可。"
published: true
---

# PHP 8.6.1 五分支同发：15 个 CVE，Apache UAF 与 SQL 注入

> 原文：[PHP 8.6.1 Released With Latest Critical Security Fixes](https://www.phoronix.com/news/PHP-8.6.1-Released)（Phoronix，Michael Larabel，2026-12-17）。CVE 编号与条目按 [PHP 官方 ChangeLog-8](https://www.php.net/ChangeLog-8.php) 一手核对；Phoronix 只说了"15 个 CVE"和严重性，没给编号。

12 月 17 日，Phoronix 报道 PHP 发布了一轮 point release：**PHP 8.2.37、8.3.38、8.4.29、8.5.14、8.6.1** 五个受支持分支同时更新，共修 **15 个 CVE**，其中多个是 critical。

（一个时间点说明：PHP 官方 ChangeLog 里 8.6.1 标注的日期是 **12 月 3 日**，Phoronix 的报道是 12 月 17 日——升级时以"各分支最新补丁版"为准，不必纠结日期。）

## 一、五个 critical 类问题

按官方 changelog 逐条核对，Phoronix 提到的 critical 项对应如下：

| 问题 | GHSA | CVE |
|------|------|-----|
| Apache 模块内部重定向时的 use-after-free | GHSA-6mvj-rw88-vq2q | **CVE-2026-151113** |
| Apache 模块：include 的脚本中止后内存破坏 | GHSA-q3c8-9r63-7m6r | **CVE-2026-150630** |
| MySQLnd：`gb18030` 字符集字符串转义绕过 → SQL 注入 | GHSA-2pc2-jj6q-5rph | **CVE-2026-151070** |
| shell 转义绕过（legacy 字符集）→ 经 `mail()` / `escapeshellcmd()` 命令注入 | GHSA-8w5p-3fr7-83xp | **CVE-2026-128988** |
| JIT：进程在编译期被终止后的内存破坏 | （Core 下多项 JIT 修复） | — |

这五个里最值得展开的是两类：

**Apache 模块的两个（UAF + 内存破坏）** 直接指向 mod_php 场景——内部重定向（`internal redirect`，常见于 `ErrorDocument`、`rewrite` 到脚本）和"被 include 的脚本中途中止"两条路径下，Apache SAPI 会踩到已释放/被破坏的内存。在仍用 mod_php 的服务器上，这类问题通常意味着**远程请求可触发的崩溃甚至代码执行**。

**两个"转义绕过"是应用层的坑**：`gb18030`（MySQL 侧）和 legacy 字符集（shell 侧）的转义失效，意味着**应用层以为自己转义过了、实际上没有**——前者导致 SQL 注入，后者经 `mail()` / `escapeshellcmd()` 导致命令注入。这类漏洞的危险在于它打破的是"我调用了转义函数就安全"这个假设：**用 PHP 8.6.0 及更早版本 + 特定字符集的应用，需要重新审视自己的输入处理**。

## 二、两个 high 类问题

- **中止请求遗留的临时文件可填满磁盘**（GHSA-626f-5vcj-8h2p，**CVE-2024-8928**）：请求被中止后临时文件没清理，攻击者反复触发就能把存储撑满——一个低成本 DoS。
- **`DateTimeZone::getTransitions()` 无限循环**（GHSA-2cjx-4p9f-p5vq，**CVE-2026-150739**）：一个 date 扩展里的 DoS 向量。

## 三、其余 moderate 项

- **FPM status 页 XSS**（GHSA-q8fm-p8fx-h6r6，CVE-2026-150387）：status 值被当 HTML 插入；
- **mysqlnd 在 greeting 与 column definition 包中的越读**（GHSA-588p-2r25-9crr，CVE-2026-151083）；
- **PDO Firebird BLOB 读取返回未初始化内存**（GHSA-jh9v-8282-q3w8，CVE-2026-151112）；
- **Session 文件处理器在 strict 模式下泄露路径存在性**（GHSA-8mvj-9vcm-2r68，CVE-2026-150728）；
- **SOAP WSDL 两处崩溃**：自引用 schema 属性（CVE-2026-151055）与无深度限制的 group 引用（CVE-2026-151056）；
- **stale multibyte 状态导致 ZTS 构建请求挂起**（GHSA-m3cg-vcm6-v2vc，CVE-2026-150185）。

Phoronix 说的"另有数十个 bug 修复"，从 changelog 看主要是 **Core / Opcache / JIT 下的大量 UAF、越界写、NULL 解引用**（如 `clone()` 与 JIT 配合时的内存破坏、`proc_open()` 管道 UAF、多个 DOM 扩展 UAF、mbstring 整数溢出导致的堆越界写等）——数量之大本身就说明这轮清理的广度。

## 四、怎么定性

几个值得记的点：

**第一，一次覆盖五个分支的"全版本"更新。** 8.2 到 8.6 一起发补丁，意味着这些漏洞在多个分支里都存在（或至少被一并回移）。**任何还在受支持分支上的 PHP 都应该升级**——不要因为"我用的是老分支"就以为没事，8.2.37 这类补丁版正是给老分支用户的。

**第二，转义绕过类漏洞提醒我们"API 正确调用 ≠ 安全"。** `gb18030` 和 legacy 字符集下的转义失效，是那种会让审计过代码的人也中招的漏洞：你确实调用了转义函数，只是它在特定字符集下没生效。这类问题只有靠升级底层修复，应用层很难自己补。

**第三，mod_php 用户要格外当心。** 两个 critical 都在 Apache 模块，如果你还在用 mod_php（而非 php-fpm），这两个 UAF/内存破坏的暴露面更直接。

**第四，呼应去年的 php2shell 教训。** 我们过去写过一整组 php2shell 系列（CVSS 9.2 的 RCE、发行版打补丁差异、AI 辅助攻击等）。那一轮的核心是"你不知道自己跑的是哪个版本"；这一轮 15 个 CVE 再次印证：**PHP 应用层的安全，很大程度取决于你能不能及时把底层补丁装上**。配置再讲究，跑在没打补丁的 8.6.0 上，这些 critical 都在。

## 五、建议

- **立即升级**到对应分支最新补丁版（8.2.37 / 8.3.38 / 8.4.29 / 8.5.14 / 8.6.1）；
- 用 mod_php 的主机优先安排——两个 critical 直指 Apache SAPI；
- 检查应用里有没有依赖 `gb18030` / legacy 字符集的转义逻辑，升级后回归测试输入处理；
- 用 FPM 的关注 status 页 XSS（CVE-2026-150387），确认 status 页面不被公网访问；
- 关注磁盘与 FPM 中止请求场景，`CVE-2024-8928` 的临时文件问题在文件存储紧张的机器上尤其要注意。

## 参考链接

- Phoronix 原文：https://www.phoronix.com/news/PHP-8.6.1-Released
- PHP 官方 ChangeLog-8（CVE/GHSA 一手）：https://www.php.net/ChangeLog-8.php
- PHP 下载：https://www.php.net/downloads.php
- 我们此前的 php2shell 系列解读：https://freelamp.com/articles/2026-10-21_php2shell-cve-2026-109618-109619-root-cause-distro-patching/
