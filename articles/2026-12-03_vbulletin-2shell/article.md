---
title: "vBulletin 2Shell 漏洞：一个 POST 拿下论坛，补丁公告却只字未提"
date: 2026-12-03
slug: vbulletin-2shell
category: 技术/解读
author: FreeLAMP.com
original_source: "CVE-2026-137330 记录（CNA: VulnCheck，2026-12-02）、VulnCheck 官方公告、发现者 Duarte Santos 的 vBulletin2Shell 技术分析（含完整 PoC）、ZeroPath 深度技术拆解（Gaurav Sarraf，2026-12-02）、vBulletin 官方 11-19 补丁公告一手核对；报道核对 The Hacker News（Swati Khandelwal，2026-12-03）、BleepingComputer（Bill Toulas）与 hol.org 的在野利用跟踪。"
description: "解读 CVE-2026-137330（vBulletin2Shell）：自托管 vBulletin 论坛未认证 RCE，CVSS 9.8（3.1）/9.3（4.0），CWE-502。一个未认证 POST 到 /ajax/render/contententry_editor，用 [ATTACH=CONFIG] 标签让 BBCode 解析器把伪造附件的 settings 送进无类限制的 unserialize()；POP 链经 vB_Mail_Transport_PhpMailer_Smtp 加载 Guzzle、FileCookieJar 析构→PumpStream::__toString()→HandlerStack::resolve() 执行 constant(base64_encode(shell_exec('id')))，把结果塞进 JSON 的 Undefined constant 错误回传（解码得 uid=33(www-data)）。可读论坛配置与数据库（私信、邮箱、密码哈希）。核心角度：11-19 补丁公告只说修搜索和私信 API 信息泄露、只字未提代码执行，管理员若判断不急就暴露五天，直到 12-01 研究员公开 PoC。修复装对应分支 Patch Level 1（补丁让 unserialize 拒绝所有对象）、旧版升 6.2.4 PL1、Cloud 自动修；WAF 拦路由是未验证的临时手段。状态：CISA KEV 未收录、无确认真实攻陷，但 VulnCheck canary 与多家观测到扫描/利用。检测查 access.log 的 POST contententry_editor 与响应里的 Undefined constant+长 base64。历史上 CVE-2019-16759、CVE-2020-17496 都是同一模板渲染路径的预认证 RCE。"
published: true
---

12 月 3 日，The Hacker News 报道了一个已经在补丁里躺了五天、但直到最近才「出圈」的漏洞：**CVE-2026-137330**，代号 **vBulletin2Shell**。

它是自托管 vBulletin 论坛的**未认证远程代码执行（RCE）**——**一个不需要账号的 POST 请求，就能在服务器上跑系统命令**。CVSS 9.8（3.1）/ 9.3（4.0）。

但这篇报道真正值得讲的，不是漏洞本身有多猛，而是**它藏在一次「轻描淡写」的补丁公告里**。

## 一、补丁公告没提 RCE，管理员因此多暴露了五天

先把时间线摆出来（来自研究员 Duarte Santos 和 VulnCheck）：

- **11 月 13 日**：Santos 私下向 vBulletin 报告漏洞；
- **11 月 19 日**：vBulletin 发布 **Patch Level 1**，覆盖 6.2.2、6.2.3、6.2.4 三个分支；
- 但那份公告的描述是——修复**搜索和私信 API 中可能暴露用户信息的问题**。**只字未提代码执行，也没有提供任何变通方案**；
- **11 月 24 日**：Santos 向 VulnCheck 申请 CVE；
- **12 月 1 日**：Santos 公开完整技术分析和**可用的 PoC**；
- **12 月 2 日**：VulnCheck 发布 CVE 记录；
- **12 月 3 日**：媒体集中报道。

看懂问题了吗？**补丁早在 11 月 19 日就发布了，但因为它被描述成一个「信息泄露」小问题，很多管理员读完公告可能判断「不急，等维护窗口再打」——结果在公开 exploit 面前裸奔了五天。**

 hol.org 的分析直接点破：一个认真读了公告、觉得可以等等的管理员，「在公开 exploit 面前暴露了五天」。

这不是第一个 vBulletin 预认证 RCE，也不会是最后一个——CISA 的 KEV 目录里 vBulletin 只有两条记录：**CVE-2019-16759** 和 **CVE-2020-17496**，都是**同一条访客模板渲染路径**上的预认证代码执行，第二个还是第一个修复的绕过。历史在押韵。

## 二、一个 POST 怎么变成 shell

漏洞的技术细节，Santos 和 ZeroPath 的分析都写得很清楚。

**入口**是 `/ajax/render/contententry_editor`——vBulletin 允许访客通过 ajax render 路由渲染几乎任何模板，POST 字段会变成模板变量。这条路由也可以作为 `routestring` 参数出现在 query string 或请求体里。

**攻击链**（简化）：

1. 未认证访客 POST 到该路由，带 `conversation[rawtext]=[ATTACH=CONFIG]n1[/ATTACH]` 和一个伪造附件；
2. `[ATTACH=CONFIG]` 标签让 BBCode 解析器（`bbcode::parseWysiwyg()`）去读附件的 `settings`；
3. 在 `includes/vb5/template/bbcode.php` 里，这些 `settings` 被送进 PHP 的 `unserialize()`——**没有任何类限制**。这是根因（CWE-502，反序列化不可信数据）；
4. 攻击者构造一个两对象数组：先用 `vB_Mail_Transport_PhpMailer_Smtp` 触发自动加载器把内置的 Guzzle 库加载进来；再用 `GuzzleHttp\Cookie\FileCookieJar` 作为 POP gadget——析构时经 `PumpStream::__toString()` 走到 `HandlerStack::resolve()`；
5. `resolve()` 把攻击者指定的函数栈应用到 `handler` 字符串上，实际执行的是：

   ```php
   constant(base64_encode(shell_exec("id")))
   ```

6. 因为 `constant()` 收到的不是一个真实常量名，PHP 抛出「Undefined constant」错误——**而错误信息里带着 base64 编码的命令输出**，vBulletin 把它原样塞进 JSON 响应返回。

研究员演示里那串 base64 解出来是：`uid=33(www-data) gid=33(www-data)`——**命令以 Web 服务器用户身份执行**。

这里要准确：**这不是 root**。但 `www-data` 能读论坛的配置文件，配置文件里有数据库凭证——于是私信、成员邮箱、密码哈希全部失守。

## 三、PoC 是真的，交互 demo 是假的

有一处需要替读者区分清楚：

Santos 网站上那个「交互式 shell」演示是**客户端模拟**，不是真连着什么服务器——The Hacker News 也明确指出了这一点。

但**同一页面给出的那条自包含 HTTP 请求，是真实可用的 exploit**。ZeroPath 把它完整收录在分析中，URL 解码后的 gadget 链清清楚楚。也就是说：**这不是概念验证，是开箱即用的攻击脚本**。

## 四、现在有人在打吗

这是全篇最需要谨慎拿捏的部分，各方说法不一：

- **CISA**：截至 12 月 4 日，评估仍是「proof of concept」而非活跃利用，漏洞**未进入 KEV 目录**；
- **VulnCheck**：自己的 canary 蜜罐在 **12 月 3 日观测到利用**并将其列入自己的 KEV 列表；
- **DugganUSA**：12 月 3 日拦截到来自 4 个地址的 **21 次**对攻击路由的请求；
- **Huntback**：12 月 4 日报告一个僵尸网络运营者已经有了带无害 `id` 命令的扫描器，首轮扫了 **21,114 台**服务器——只是因为地址列表来自另一场行动，没扫到 vBulletin 论坛；
- **EPSS**：12 月 4 日为 **1.9%**——对一个有一键 public exploit 的漏洞来说，低得反常。

目前**没有确认的真实论坛被攻陷**。hol.org 的判断很到位：把这当作「运气正在耗尽」，而不是「可以继续等」的理由。

## 五、怎么修、怎么查

**修复**：

- 下载与你所在分支匹配的 **Patch Level 1**（6.2.2 / 6.2.3 / 6.2.4），把文件覆盖到现有安装上，无需升级脚本；
- 更早的版本没有补丁，按厂商建议升级到 **6.2.4 Patch Level 1**；
- **vBulletin Cloud** 由厂商自动修补，客户无需操作；
- 补丁的核心是让 `unserialize()` **拒绝所有对象**，从根上切断这条链（以及其他类似的链）。

注意一个操作性陷阱（The Hacker News 特别点出）：**「版本号更高」不等于「安全」**——未打补丁的 6.2.4 分支依然脆弱。页面源码里的 generator meta 标签只显示版本号、不显示 patch level，要在管理后台确认。

**临时缓解**（如果一时不能打补丁）：

Santos 建议用 WAF 拦截对 `/ajax/render/contententry_editor` 的 POST，并同时拦截 query string 和请求体里的 `routestring=ajax/render/contententry_editor`。**厂商没有提供任何变通方案，这条 WAF 规则也没人独立验证过是否覆盖所有路径**——只能当以天计的权宜之计。

**检测**：

```bash
grep "contententry_editor" access.log | grep POST
```

- 查日志里对该路由的 POST（访客在正常情况下没什么理由大量 POST 这里）；
- 也搜 `routestring=ajax/render/contententry_editor`——注意放在请求体里的那个形式**不会出现在 access log**，需要 WAF 或能抓 body 的反向代理；
- 如果 WAF/代理/APM 抓得到响应体，找 `unexpected_error` + `Undefined constant "` + 一长串 base64 的组合——解出来就是攻击者跑的命令；
- 如果发现打补丁前有可疑请求：检查 Web 目录里有没有新 PHP 文件，**轮换论坛配置文件里存的数据库密码**——跑过 exploit 的论坛，应视为数据库已经失守。

## 六、一点判断

这个漏洞最值得记住的，不是 POP 链有多精巧，而是**一次不完整的补丁沟通，把五天的安全窗口变成了五天的暴露窗口**。

厂商在 11 月 19 日就把 bug 修好了，技术上毫无问题；但公告只写了「搜索和私信 API 的信息泄露」，没提 RCE、没给变通方案。基于这份公告做风险排序的管理员，做出「延后处理」的决定是完全理性的——**错误的不是管理员，是那份没说清严重性的公告**。

三个教训：

1. **补丁公告必须按最高影响定性**——如果修复里包含代码执行，就不能只写成「信息泄露」；
2. **「已修复」不等于「已安全」**——只有补丁真正装到那台服务器上才算，版本号和 patch level 要分开看；
3. **对公开 exploit 的响应要按小时计**——VulnCheck 蜜罐和多家扫描数据表明，从 PoC 公开到被大规模扫描，窗口只有一两天。

如果你的组织还在跑自托管 vBulletin：**现在就去后台确认 patch level，别看页面上的版本号**。这一个 POST 的距离，比你以为的近。

## 参考链接

- CVE 记录：https://www.cve.org/CVERecord?id=CVE-2026-137330
- VulnCheck 公告：https://www.vulncheck.com/advisories/vbulletin-before-6.2.2-patch-level-1-6.2.3-patch-level-1-and-6.2.4-patch-level-1-unauthenticated-rce-via-php-object-injection-vbulletin2shell
- ZeroPath 技术拆解：https://zeropath.com/blog/cve-2026-137330-vbulletin2shell-php-object-injection-rce
- The Hacker News 报道：https://thehackernews.com/2026/12/critical-vbulletin-flaw-gets-public.html
- BleepingComputer 报道：https://www.bleepingcomputer.com/news/security/critical-vbulletin-flaw-lets-attackers-run-commands-without-logging-in/
- 在野利用跟踪分析：https://hol.org/blog/cve-2026-137330-vbulletin-rce
