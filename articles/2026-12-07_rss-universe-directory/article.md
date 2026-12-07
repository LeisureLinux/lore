---
title: "RSS 生态 2026 现状：168 个工具、15 类，最老的社交网络还活着"
date: 2026-12-07
slug: rss-universe-directory
category: 技术/解读
author: FreeLAMP.com
original_source: "The RSS Universe 目录站（toolbox.rss.here.now，2026-12-07 更新）全文一手核对，含 168 个应用/工具/标准、15 个分类、当日新增 16 条、各工具描述与定价说明；站点自述独立维护、链接全部实测可用。"
description: "专题解读 2026 年 RSS 生态：一份独立维护的活目录收录 168 个工具/标准、15 类、链接全部实测可用（12-07 更新，当日新增 16 条）。分类：Web/托管、自托管、桌面/移动、播客、feed 生成、监控告警、社交互发、搜索发现、标准格式、库/API、浏览器扩展、清单、稍后读、Mastodon/联邦宇宙、社区。自托管亮点：Miniflux（Go 单二进制+PostgreSQL、约 100MB 内存、Fever/Google Reader API）、FreshRSS、Tiny Tiny RSS、Yarr、Fusion（刻意零 AI）、FeedFerret；托管侧 Feedly（AI Leo）、Inoreader、Feedbin、Birchfeed（兼容 Google Reader/FreshRSS/Fever 协议）、SereneReader（无 AI 摘要/无算法/无追踪像素）；标准 RSS 2.0/Atom RFC4287/JSON Feed 1.1/OPML/WebSub/Podcasting 2.0；监控 changedetection.io、Feed Canary（检查 feed 是否真能解析而非只 HTTP 200）；联邦宇宙 Mastodon 账号/标签自带 .rss、Bridgy Fed、MastoFeed、RSS Parrot、FeedEcho。判断：RSS 是最老的社交网络、从未卖掉你的数据，算法时代反而复兴；OPML 让订阅可携带、换阅读器零沉没成本；反 AI/反追踪成新品类卖点。建议换阅读器不痛，OPML 导入导出一分钟。"
published: true
---

12 月 7 日，一个叫 **The RSS Universe** 的目录站更新了它的清单：**168 个应用、工具与标准，分 15 类，所有链接都实测可用。**

这不是新闻，但是个很好的观察窗口——**在算法推荐统治信息流的 2026 年，RSS 这个「最老的社交网络」不但没死，还长出了一个热闹的生态。**

目录站自己的一句话概括很传神：**"RSS is the oldest social network that never sold your data."**（RSS 是最老的社交网络，它从没卖掉你的数据。）

## 一、这份目录里有什么

168 个条目按 15 类组织：

- Web/托管阅读器、自托管阅读器、桌面与移动阅读器、播客阅读器；
- feed 生成与转换、监控与告警、社交跨平台互发、搜索与发现；
- 标准与格式、库/API/开发工具、浏览器扩展、精选清单与目录、稍后读；
- Mastodon 与联邦宇宙、社区与论坛。

12 月 7 日这次更新一次加了 **16 个新条目**——包括 Newsara（托管阅读器）、Feedfold（自托管）、KDE Kasts（播客）、RSS Gizmos 与 RSS4All（feed 生成）、r/rss 与 NetNewsWire Discourse 等社区。

一边是老牌工具持续维护，一边是新工具不断冒出来——这个生态的活跃度超出了很多人的印象。

## 二、自托管侧：小而美，而且刻意「反 AI」

自托管阅读器是这份目录里最有看头的一类：

- **Miniflux**：极简主义者的梦想——一个 Go 单二进制 + PostgreSQL，文本优先的 UI，支持 Fever 和 Google Reader API 给手机客户端用，**内存占用约 100MB**；
- **FreshRSS**：最流行的 PHP 自托管阅读器，分类、标签、过滤器、统计、webhook、扩展、多协议 API；
- **Tiny Tiny RSS**：老牌 PHP 阅读器，插件系统和专用移动客户端，是资深自托管用户的稳定工作流；
- **Yarr**：一个二进制 + 内嵌 SQLite、零配置，可当托盘应用或无头跑，带 Fever API；
- **Fusion**：Yarr 的年轻漂亮版——Go + TypeScript、正经 PWA、Fever API，**刻意不带任何 AI 功能**；
- **FeedFerret**：2026 年的新多用户阅读器，规则引擎、webhook、ntfy/Telegram 告警、Google Reader API。

**Fusion 那个「Deliberately ships zero AI features」（刻意零 AI 功能）值得划重点。** 当所有产品都在往里塞 AI 时，「不加 AI」本身变成了卖点——这反映了一部分用户的真实偏好。

托管侧也有类似信号：**SereneReader** 明确写着「无广告、无 AI 摘要、无算法相关性、无追踪像素」——把「没有什么」写进了产品说明。

另一边，**Feedly** 有 AI 助手 Leo、**Readwise Reader** 做 AI 笔记、**Glanced** 做 AI 摘要和重复故事合并——**AI 与反 AI 在这个生态里同时存在，让用户自己选**。

## 三、底座：那些「无聊但重要」的标准

目录专门有一类「Standards & formats」，作者的注释是：**"The boring stuff that makes everything else work."**（让其他一切运转起来的无聊东西。）

包括：

- **RSS 2.0 规范**（RSS Advisory Board 维护）与 **W3C Feed Validator**；
- **Atom**（RFC 4287）——RSS 那个规范更严谨的表亲；
- **JSON Feed 1.1**——Manton Reece 和 Brent Simmons 做的「同样思路、不用 XML」的订阅格式；
- **OPML**——每个阅读器都用它导入导出订阅，「你的订阅是可携带的」；
- **WebSub**——W3C 的实时推送标准，有新内容 hub 立刻 ping 订阅者；
- **Podcasting 2.0**——开放的 RSS 命名空间，支持文字稿、章节、赞助，且向后兼容。

这套标准才是 RSS 生命力的来源：**它不是一个产品，而是一组任何人都能实现的开放格式**。所以工具可以死、可以换，但订阅关系和数据始终在你手里。

## 四、几个有意思的细分工具

**监控类**：

- **changedetection.io**：监视网页、feed 和 JSON 的变化，支持 85+ 种告警渠道，可自托管；
- **Feed Canary**：专门盯你的 feed——检查 XML/JSON **是否真的还能解析**，而不只是 URL 返回 200。这个区别很实在：很多 feed 挂了但 HTTP 状态仍是 200；
- **Nosey**：GitHub Actions 框架，把 feed 变成每日 AI 排序摘要，去重、用 Gemini 排序、发 Markdown 或邮件，免费额度下 $0/月。

**Mastodon/联邦宇宙类**——这是 2026 年最值得关注的一块：

- **Mastodon 自带 feed**：每个账号和标签页都发布 RSS，在 URL 后加 `.rss` 即可订阅，**不需要账号、token 或第三方服务**；
- **Bridgy Fed**：联邦宇宙、开放 Web 与 Bluesky 之间的桥；
- **MastoFeed**：把 RSS/Atom 通过 OAuth 自动发到 Mastodon 账号；
- **RSS Parrot**：反向操作——提到一个站点/Substack/播客/Bluesky 主页，它就生成一个 Mastodon 账号，把新内容 toot 出来；
- **FeedEcho**：自托管的跨平台互发工具，把 feed 新条目转发到 Mastodon、Bluesky、micro.blog 或邮箱。

**浏览器扩展和稍后读**类别里还有把 feed 塞进 Stream Deck 按键的插件（Feed Key）、把博客/播客/Newsletter/YouTube/PDF/EPUB/Kindle 高亮统一成搜索库的 RecapOne 等。

## 五、一点判断

这份目录最有价值的地方，不是「哪个阅读器最好」，而是它展示了 RSS 的三个结构性优势：

**第一，可携带性。** 目录末尾特意写着：换阅读器不痛——每个正经阅读器都支持 OPML 导入导出，**一分钟搞定**。「别让沉没成本把你困在一个不喜欢的阅读器里」——这在算法时代几乎是奢侈的承诺。

**第二，数据主权。** 「最老的社交网络，从未卖掉你的数据」——当社交媒体把信息流变成广告投放系统，RSS 的「 dumb pipe（哑管道）」特性反而成了优点：**它只负责送达，不负责算计你**。

**第三，生态韧性。** 168 个工具、开放标准、自托管选项、联邦宇宙桥接——没有任何一个单点能决定 RSS 的死活。产品可以倒闭，协议还在；服务可以涨价，自己搭一个就行。

**当然也要说句公道话**：RSS 的门槛依然在——你要主动挑源、管理订阅、处理失效的 feed。它不是算法推荐的替代品，而是**一种需要你付出一点主动性、换取数据主权和注意力自主权的选择**。

如果你正在用某个算法信息流，不妨试着用 OPML 搭一个自己的 RSS 阅读器——**哪怕只是看看，那些你真正订阅的东西，和算法喂给你的东西，到底有多大差别。**

## 参考链接

- The RSS Universe 目录：https://toolbox.rss.here.now/
- OPML 规范：https://opml.org/
- JSON Feed：https://jsonfeed.org/
- Miniflux：https://miniflux.app/
