---
title: "微信 BADFRIEND 零点击漏洞：好友请求即可在 Android 执行代码"
date: 2026-12-18
slug: wechat-badfriend-candiru
category: 技术/解读
author: FreeLAMP.com
description: "解读 CyberInsider（Amar Ćemanović，2026-12-18）报道的 BADFRIEND 零点击攻击：商业间谍软件厂商 Candiru 疑似针对微信 Android 用户开发了零点击利用，通过好友请求功能即可在受害者设备上执行恶意代码。Citizen Lab 在 2026 年 9 月底追踪 Candiru 基础设施（AdFection 调查的延续）时发现。核心：一条链串起六个漏洞，横跨微信服务端、Android 客户端与第三方库（SQLCipher）；受害者只需打开或切回微信。发现一个暴露在公网的 Candiru 控制面板（托管在以色列服务器），访客输入号码即可对微信用户发起利用——研究者未测试面板功能，但暴露的日志足以复现整条链，对 Google Play 的 8.0.77 与官网 8.0.79 均成功。日志记录了针对以色列、芬兰、中国、也门号码的尝试，但不能证明是否成功入侵；服务器疑用于开发/测试/演示。漏洞链四阶段：①攻击者把头像 URL 改成含恶意文本（微信头像服务器未净化引号，SERVER BUG #1）；②发好友请求，服务端不安全地构造 XML（SERVER BUG #2），把恶意 URL 塞进发给受害者的 XML；③受害者微信本地数据库在 SELECT 上下文执行 SQL 注入（CLIENT BUG #1），且 SQLCipher 的 sqlite3_export 允许在 SELECT 里 INSERT（CLIENT BUG #2，CVE-2026-51936，4 月已修但微信仍用旧版），排队下载三个攻击者文件；④受害者打开微信，下载配置、路径穿越（CLIENT BUG #3）与哈希校验绕过（CLIENT BUG #4）替换 XWeb 浏览器组件，加载恶意 XWeb、跳过安全检查，以微信全部权限执行代码（前提：账号此前用过小程序）。Citizen Lab 未拿到后续 payload，不确定是否进一步控制 Android 系统；面板设计与冗长日志暗示可能有 AI 参与实现（未证实）。处置：10-01 通报腾讯，10-08 客户端更新 + 服务端修复，10-10 确认服务端缓解有效，正式版 8.0.80（10-28）含客户端修复。微信/WeChat 月活超 14 亿。"
published: true
---

# 微信 BADFRIEND 零点击漏洞：好友请求即可在 Android 执行代码

> 原文：[Candiru targeted WeChat users with zero-click Android exploit](https://cyberinsider.com/wechat-android-zero-click-badfriend-candiru-spyware/)（CyberInsider，Amar Ćemanović，2026-12-18）。机理细节来自 Citizen Lab 的研究，图为其发布的漏洞链概览。

商业间谍软件厂商 **Candiru** 疑似针对**微信 Android 用户**开发了一个零点击利用，代号 **BADFRIEND**：攻击者只要发一个好友请求，就能在受害者设备上执行恶意代码——受害者所要做的，只是**打开微信或把它切到前台**。

这是 Citizen Lab 在 2026 年 9 月底追踪 Candiru 基础设施时发现的——正是他们此前 **AdFection** 调查的延续。微信与 Weixin 合计月活**超过 14 亿**（腾讯数据），这让这条链的潜在影响面相当大。

## 一、整条攻击链：六个漏洞、四个阶段

Citizen Lab 发布的漏洞链概览如下（原图，点击可放大）：

![BADFRIEND 漏洞链四阶段：从污染头像 URL 到以微信权限执行代码（Citizen Lab）](assets/badfriend-exploit-flow.png)

六个漏洞横跨**微信服务端、Android 客户端与第三方库**，按四个阶段串起来：

**阶段 1 · 攻击者污染自己的头像 URL**。微信的头像服务器**没有净化引号**（SERVER BUG #1），攻击者把公开头像 URL 改成含恶意文本的字符串（形如 `URL + "fromusername=" + SQL_INJECTION + "qtticket="`），服务端把它原样存进攻击者资料数据库。

**阶段 2 · 发好友请求**。服务端**不安全地构造 XML**（SERVER BUG #2），把那条恶意 URL 塞进发给受害者的 XML 包；受害者微信客户端把 URL 里的 SQL 注入串**当成发件人名字**接收下来。

**阶段 3 · 受害者端触发 SQL 注入**。受害者微信在查询发件人信息时，本地内部客户端数据库在 **SELECT 上下文里执行了注入**（CLIENT BUG #1）。更关键的是第二个客户端 bug：注入串里调用 `sqlcipher_export`，允许在 SELECT 上下文里做 **INSERT**（CLIENT BUG #2）——于是攻击者能让数据库排队下载三个自己创建的文件。

> 这里的 `sqlcipher_export` 涉及 **SQLCipher**（微信用的数据库加密库）。对应的 **CVE-2026-51936 其实在 2026 年 4 月就已修复**，但**微信仍在用旧版本**——一个"上游早修了、下游没跟"的典型供应链滞后。

**阶段 4 · 代码执行**。受害者打开微信时触发下载：配置文件被写入，利用**路径穿越**（CLIENT BUG #3）覆盖微信自带的 **XWeb** 浏览器组件，并用**哈希校验绕过**（CLIENT BUG #4）跳过完整性检查——因为哈希是攻击者自己算的、和恶意文件匹配。随后加载恶意 XWeb，以**微信应用的全部权限**执行代码。

一个前置条件要注意：这条执行路径针对**此前用过小程序（mini app）的账号**——XWeb 组件正是小程序功能用到的，所以有它的设备才走得通最后一步。

## 二、暴露的控制面板：谁都能"发起攻击"

Citizen Lab 发现一个**暴露在公网上**的 Candiru 控制面板，托管在一台以色列服务器上。它的界面看起来允许**任何访问者输入一个号码、就对那个微信用户发起利用**。

研究者没有测试面板的实际功能，但**界面暴露的日志**足够他们重建并成功复现整条链——对 Google Play 上的微信 **8.0.77** 和官网下载的 **8.0.79** 都成功了。

日志记录了针对**以色列、芬兰、中国、也门**号码的发起尝试，但**无法据此判断那些设备是否被成功攻陷**。研究者认为这台服务器更像是用于**开发、测试或产品演示**，而不是某个 Candiru 客户的实战设施。

一个有意思的细节：面板的设计和**异常冗长的日志**让研究者怀疑**可能有 AI 参与了实现**——但他们无法确认 AI 是否参与了漏洞发现或漏洞链构造。这点只作参考，不要当成结论。

## 三、未解问题与处置

**未解**：Citizen Lab 没能拿到 Candiru 在利用成功后的**后续 payload**，因此无法判断攻击是否还包含**进一步控制整个 Android 系统**的利用——目前能确认的是"以微信权限执行代码"，不是"拿到整机 root"。

**处置时间线**：

- **10 月 1 日**：Citizen Lab 向腾讯通报；
- **10 月 8 日**：腾讯实施服务端修复，并发布更新的 Android 客户端；
- **10 月 10 日**：研究者确认服务端缓解生效；
- **10 月 28 日**：首个包含客户端修复的常规版本 **微信 8.0.80** 发布。

Citizen Lab 敦促用户**升级到最新版微信**，以获得全部安全修复。

## 四、怎么定性

BADFRIEND 有几个值得记的点：

- **零点击 + 超大用户基数**：不需要受害者点任何东西，只要打开 App；14 亿月活意味着哪怕极小比例的暴露面，绝对数量也很大。
- **一条链串起服务端与客户端**：两个服务端 bug（头像 URL 净化、XML 构造）+ 两个客户端 bug（SQL 注入、sqlcipher_export 滥用）+ 两个落地 bug（路径穿越、哈希绕过）——这是**系统性**问题，不是单点疏漏。
- **老漏洞的供应链滞后**：SQLCipher 的洞 4 月就修了，微信还带着旧库跑了半年——**依赖库的更新追踪**是大厂 App 也容易踩的坑。
- **商业间谍软件的"泄漏"面**：一个暴露在公网的测试面板，让整条链被完整复现——攻击者工程上的疏忽，反而成了研究者的突破口。

对普通用户，行动项只有一个：**把微信更新到 8.0.80 或更高版本**。对安全从业者，这条链值得作为"**不可信输入跨信任边界**"的经典案例：一个头像 URL 从服务端存储到客户端渲染，一路经过多个解析与信任环节，任何一环的净化缺失都会被串成利用链。

## 参考链接

- CyberInsider 原文：https://cyberinsider.com/wechat-android-zero-click-badfriend-candiru-spyware/
- 我们此前的 AdFection 间谍软件解读（同一 Citizen Lab 调查线）：https://freelamp.com/articles/2026-10-15_adfection-zero-click-spyware-targeted-ads/
- 我们此前的 AdFection 企业防御清单：https://freelamp.com/articles/2026-10-16_adfection-enterprise-defense-checklist/
- SQLCipher：https://www.zetetic.net/sqlcipher/
