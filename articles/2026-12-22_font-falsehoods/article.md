---
title: "Font-Falsehoods：程序员对字体的 46 个误解"
date: 2026-12-22
slug: font-falsehoods
category: 技术/解读
author: FreeLAMP.com
description: "RoelN/Font-Falsehoods 是「程序员相信的谬误」系列里的字体版，46 条。作者 Roel Nieskens（Pixelambacht，Wakamai Fondue 作者，做过 Font Awesome / Google Fonts Noto Emoji）。核心误解：字体不是在哪都一样（FreeType/CoreText/DirectWrite 各不同）；16px 不等于看起来一样大（em 是设计单位，不是视觉尺寸）；行高不由字号决定（取决于字体自己的 ascent/descent/linegap）；.ttf 不一定装 TrueType 轮廓、.otf 不一定装 CFF；WOFF/WOFF2 是压缩容器不是字体格式；字形和字符不是一对一（连字、组合字符、ZWJ emoji）；字宽不可加（kerning、连字、shaping）；@font-face 一行不够；FOUT/FOIT 都不是不可避免（font-display: optional + size-adjust）；字体授权是雷区（系统字体不能上传服务器、桌面授权≠Web 授权、子集化也要许可）；字体解析器是攻击面。"
published: true
---

# Font-Falsehoods：程序员对字体的 46 个误解

> 原文：[RoelN/Font-Falsehoods](https://github.com/RoelN/Font-Falsehoods)（Roel Nieskens，2017-09 建，最后更新 2018-01，139 星）。作者是 Roel Nieskens（Pixelambacht），Wakamai Fondue 的作者，做过 Font Awesome 的图标字体工程和 Google Fonts 的 Noto Emoji。

**Font-Falsehoods** 是「程序员相信的谬误」（falsehoods programmers believe）系列里的字体版，一共 **46 条**。作者刻意不给解释——这个格式的用意是勾起你的好奇心，让你自己去查。

我把它读了一遍，挑出最值得解释的几条，按类分组讲。每条标题是中文转述，括号里是原文。

## 渲染：字体不是在哪都一样

**字体在哪都渲染得一样**（`Fonts render the same everywhere`）／**字体应该在哪都渲染得一样**

同一条字体文件，在 Linux（FreeType）、macOS/iOS（CoreText）、Windows（DirectWrite）上渲染出来的样子不一样。原因包括：hinting 的处理、次像素定位、gamma 校正、stem darkening、抗锯齿算法。浏览器还有自己的一套（Chrome 用 Skia，Safari 走 CoreGraphics）。

而「应该一样」这条更根本——**渲染一致从来不是目标**。字体设计者、操作系统、屏幕厂商各有各的优化目标。

**同字号（比如 16px）的字体看起来一样大**

`font-size: 16px` 设的是 **em 大小**，不是视觉大小。em 是字体的设计单位（UPM），跟 x-height（小写字母高度）、cap-height（大写字母高度）没有固定比例。

Roboto 和 Playfair Display 都设 16px，前者看起来小、后者看起来大——因为它们的 x-height 比例差很多。所以「两个字体同字号就同视觉大小」是错的。

**字号决定行高**

CSS 里 `line-height: normal` 用的是**字体自己的度量**：`hhea` 表的 ascent / descent / lineGap，或者 `OS/2` 表的 `sTypoAscender` / `sTypoDescender` / `sTypoLineGap`（浏览器各有各的选法）。

两个不同字体设同一个 `font-size`，默认行高可以差很多。这就是为什么换字体之后布局会跳。

**大写 M 就是一个 em 宽**

这是金属活字时代留下的说法。em 是**设计单位**，不是「M 的宽度」。不同字体的 M 宽度差很远——很多衬线体的 M 比 1em 宽，有些无衬线体比 1em 窄。

**浏览器合成的假粗体假斜体，跟真的一样**

浏览器合成的假粗体是**描边偏移**（stroke offsetting），假斜体是**倾斜变换**（skew）。真粗体是重新设计的字形（笔画粗细、字宽、字怀都会调），真斜体是一套单独画的字形（不是简单倾斜，很多衬线体的斜体是完全不同的造型）。两者差别肉眼可见。

**字体只能是单色**

彩色字体早就不止一种方案：`COLR`/`CPAL`（分层矢量）、`SVG `（内嵌 SVG）、`sbix`（位图）、`CBDT`/`CBLC`（Google 的位图方案，Noto Color Emoji 用的）。还有次像素抗锯齿——严格说每个像素的 RGB 通道是独立着色的。

**Hinting 已经不需要了**

HiDPI 之后 hinting 的重要性下降了很多，但 Windows 的 ClearType 在小字号下仍然用 hinting。而且 hinting 在某些栅格化器里会影响**垂直度量**，不只是让边缘更清楚。

## 格式：扩展名骗人

**`.ttf` 装的是 TrueType 轮廓**／**`.otf` 装的是 OpenType（CFF）轮廓**

OpenType 是**容器**（sfnt），里面装什么轮廓是另一回事：

- `glyf` 表 = TrueType 轮廓（二次贝塞尔）
- `CFF ` / `CFF2` 表 = PostScript 轮廓（三次贝塞尔）

`.ttf` 里装 CFF、`.otf` 里装 TrueType 轮廓，**都是合法的**。扩展名是命名习惯，不是格式规范。真正的判断要看表。

**WOFF 和 WOFF2 是字体格式**

WOFF 和 WOFF2 是**压缩容器**：WOFF = sfnt + zlib，WOFF2 = sfnt + Brotli + 表变换。里面那个还是 sfnt（TrueType/OpenType）。所以「WOFF 是一种字体格式」不准确——它是**传输封装**。

**位图字体已经不存在了**

`sbix`（Apple）、`CBDT`/`CBLC`（Google）、`EBDT`/`EBLC`（嵌入位图 strike）。**emoji 字体基本都是位图**。而且 TTF 里可以嵌入位图 strike 作为小字号的回退。

**一个字体文件包含所有样式和字重**

通常是**一个样式一个文件**（Regular、Bold、Italic 各自一个文件）。可变字体（variable font）是例外——一个文件里有一条或多条设计轴。但即使可变字体，也不是「所有」样式，而是轴上连续的插值。

**字体不会有 bug，它就是一堆轮廓**

字体是个复杂二进制：一堆表、偏移量、索引、还有一个**基于栈的 hinting 虚拟机**（TrueType bytecode）。能出的问题包括：表损坏、度量写错、`GSUB`/`GPOS` 规则非法、`cmap` 子表格式不对、偏移越界、name 表乱码。

## 字符 ≠ 字形

这一组是最容易踩的。

**每个字形在哪个字体里码点都一样**

字形 ID（GID）是**字体内部的**，随便分配。Unicode 码点通过 `cmap` 表映射到 GID。同一个字符在不同字体里的 GID 毫无关系。GID 1 在 Arial 里是 `.notdef`，在别的字体里可能是任何东西。

**每个字形正好代表一个字符**

连字：`ffi` 三个字符 → **一个字形**。阿拉伯语的 lam-alef 连字也是两个字符 → 一个字形。

**每个字符正好由一个字形代表**

组合字符（base + 重音 = 多个字形）、变体选择符（U+FE0F）、emoji 的 ZWJ 序列（一家四口是多个码点 + 零宽连接符 → 一串字形）。一个字符对应多个字形，很正常。

**屏幕上任何一个字形都能对应回源码里的字符**

反向映射是**有损的**。看到屏幕上的一个字形，你没法确定它对应源码里的哪个（或哪几个）字符。连字、上下文替代（`calt`）、阿拉伯语的词首/词中/词尾形、印度系文字的音节重排——都会打断这个对应关系。

**把字形挨着放就能渲染文字**

这就是 shaping（排版整形）要解决的问题，也是 HarfBuzz 存在的原因。要处理：kerning（字距，`GPOS`）、连字（`GSUB`）、阿拉伯语的连接形式、印度系文字的**音节重排**（字形顺序和字符顺序不一样）、双向文本（RTL）、标记定位（mark attachment）。

**a 的宽度加 b 的宽度等于 ab 的宽度**

有 kerning 就不成立（AV、To、We 这些字对会收紧），有连字也不成立（fi、fl）。**这条直接打破所有「用单字宽度相加来估算文本宽度」的代码**——包括那些做文本截断、省略号、tooltip 宽度计算的。

## 排版特性与 Web 交付

**OpenType 特性比如连字应该一直开着**

`liga`（标准连字）在拉丁文里默认开，但 `dlig`（自由连字）不该默认开；阿拉伯语的 `rlig`（必需连字）是**强制**的；`calt`（上下文替代）在某些场景会破坏代码显示。还有 `smcp`（小型大写）、`onum`（旧式数字）——都是**按需**而不是默认。

**连字能让任何文字更好看**

代码、ID、序列号、密码——这些场景下连字是灾难。

**写一条 `@font-face` 规则就够把字体交付好了**

差得远。至少还要：`font-display`（不然就是 FOIT）、`unicode-range`（按需加载）、`size-adjust` / `ascent-override`（对齐回退字体减少布局偏移）、preload（带 crossorigin）、服务器上的 CORS 头、正确的 `format()` 提示。

**FOUT 不可避免**／**FOIT 不可避免**／**FOUT 是 bug 不是特性**

`font-display` 有四个值：`auto`、`block`（FOIT）、`swap`（FOUT）、`fallback`、`optional`。**`optional` 给的是零布局偏移**——100ms 内没加载完就用回退字体，之后不再替换。

再加上 CSS 的字体度量覆盖（`size-adjust`、`ascent-override`、`descent-override`、`line-gap-override`），可以把回退字体调到跟 webfont 度量一致，FOUT 的跳动就基本消失。

**字体会让网站变慢**

可以很慢，也可以不慢：子集化（`pyftsubset`、`unicode-range`）、WOFF2（Brotli）、preload、`local()`。但反面也成立——**默认情况下字体是渲染阻塞资源**，如果它在首屏用到了。

**大家的回退字体都一样**

Android 有 Roboto，iOS 有 San Francisco，Windows 有 Segoe UI，Linux 有 DejaVu/Liberation/Noto。用户还能自己改。所以「用系统字体就不会有差异」是幻觉。

**字体是交付图标的好办法**

无障碍（读屏器会把私有区字符念成乱码或者不念）、加载失败就一个图标都没有、渲染不一致、单个图标不好单独调样式。Font Awesome 自己都转向 SVG 了。

**字体可以像其他资源一样放 CDN**

字体跟图片不一样，**受 CORS 约束**。还有授权问题（CDN 镜像字体可能违反许可）和隐私问题（字体 CDN 能看到用户 IP——德国法院就判过 Google Fonts 的 CDN 违反 GDPR）。现代浏览器的缓存分区也让「共享 CDN 缓存」这个好处打折。

**不管用户偏好、显式设字号是好习惯**

**这条最反直觉，也最重要。** 用户改浏览器默认字号是有原因的（视力、阅读习惯）。写死 `font-size: 16px` 就把这个偏好盖掉了。正确做法是用 `rem`/`em` 相对根字号，尊重用户的设置。

## 授权：雷区

**字体是免费的**／**总会有人去检查字体许可**

大量字体是商业授权的。免费的也有各种许可（OFL、Apache 等），条款各不相同。

**系统自带的字体可以随便上传到我的服务器**

**不行。** 微软的 Windows 字体许可禁止再分发；苹果的系统字体类似。你能在自己机器上用，不能把它当 webfont 发到服务器上。

**桌面授权意味着我可以在网站上用这个字体**

**桌面授权 ≠ Web 授权。** 把字体文件发给浏览器就是分发。很多字体厂商分桌面授权、Web 授权（按 PV/月流量计费）、App 授权、嵌入授权。

**任何字体都可以子集化**／**任何字体都可以修改**

OFL 允许修改，但**改过的版本不能再用保留字体名（Reserved Font Name）**。有些厂商的许可干脆禁止修改或子集化。子集化在技术上就是「修改字体文件」。

**我可以在项目里把字体分享给所有人**

看许可。OFL 允许再分发，但要求许可文件跟着走，且禁止单独出售字体本身。

## 安全与渲染归属

**字体是安全的，没有安全威胁**

字体解析器是经典的攻击面：FreeType 的历史 CVE 一大把，Windows 的字体驱动（`atmfd`）也是。原因就是上面说的——字体是个复杂二进制，有偏移、有表、还有一个 hinting 虚拟机。

**字体渲染由操作系统负责**／**由应用自己负责**

**两个都对，而这正是问题所在。** 在 Web 上浏览器自己做栅格化（Chrome 的 Skia、Safari 的 CoreGraphics），不走系统的字体栈。在桌面应用里则看具体实现。所以「OS 会处理」和「应用会处理」都是半真半假。

**所有现代浏览器都支持 webfont**

基础的 WOFF2 确实都支持。但可变字体、COLRv1 彩色字体、`size-adjust` 这些新特性，各家支持程度不一样。

## 评价

**为什么这份清单值得读：** 字体是每个前端都会碰、但很少有人真正理解的东西。这 46 条里的每一条，背后都是一个真实踩过的坑——有的会导致布局跳动，有的会导致法律风险，有的会导致安全漏洞。

**我最喜欢的三条：**

1. **字宽不可加**——这条直接打破所有「单字宽度相加估算文本宽度」的代码。kerning 和连字让这个假设不成立。
2. **显式设 font-size 是好习惯**——这条最反直觉。几乎所有 CSS reset 都在这么干，而它是在覆盖用户的无障碍设置。
3. **.ttf 装 TrueType 轮廓、.otf 装 CFF**——扩展名骗人这件事，比大多数人想的更常见。

**一个遗憾：** 作者说「我会尽快补解释」，但仓库 2018 年之后就没再动过。所以这份清单至今还是**纯条目**——每条都要你自己去查。**好处是逼你去查；坏处是对新手不友好。**

**如果你想深入：** 作者的 Wakamai Fondue（[wakamaifondue.com](https://wakamaifondue.com)）能把一个字体文件拆开告诉你「这个字体能做什么」——`GSUB`/`GPOS` 特性、可变轴、彩色图层、字符集。看完这份清单再去玩一遍，理解会快很多。

## 参考

- [RoelN/Font-Falsehoods](https://github.com/RoelN/Font-Falsehoods)（46 条，139 星）
- [falsehoods programmers believe（系列总目录）](https://github.com/kdeldycke/awesome-falsehood)
- [Wakamai Fondue：字体能力检查器](https://wakamaifondue.com)
- [Pixelambacht（作者博客）](https://pixelambacht.nl/)
- [OpenType 规范](https://learn.microsoft.com/en-us/typography/opentype/spec/)
