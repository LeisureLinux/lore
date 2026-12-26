---
title: "DarkForums 被同行黑吃黑：16.5 万账号被拖，首页换假查封公告"
date: 2026-12-25
slug: darkforums-hacked-dlresv
category: 安全/暗网生态
author: FreeLAMP.com
original_source: "一手核对：[The Darkweb News](https://thedarkwebnews.com/darkforums-hacked-attacker-claims-165-000-accounts-and-wipes-homepage)（2026-12-25）；[Undercode News](https://undercodenews.com/darkforumsru-allegedly-breached-165723-accounts-and-191295-private-messages-claimed-exposed-video/)（2026-12-24）；[FrenchBreaches](https://frenchbreaches.com/en/blog/darkforums-hack-cybercrime-forum-165000-accounts)（2026-12-25）；[Imago/VECERT](https://us.imago.com.ar/en/tecnologia/161470)（接管与封禁）；[Team D4rkn3ttz](https://www.teapawt.net/Team_D4rkn3ttz)（时间线与 ban 公告文本）；[DarkWeb Monitor](https://darkweb.thugs.red/site/1261-darkforums-darkfoxa)（首页快照）；DarkForums 管理员 Knox 于 2026-12-17 的官方声明；[ZeroFox Underground Economist Vol.6 Issue 9](https://www.zerofox.com/intelligence/the-underground-economist-volume-6-issue-9/)（2026-04 ShinyHunters 前次攻击背景）；招行「招行辟谣」2026-12-25 声明（每日经济新闻 / 中新经纬）。"
description: "2026-12-24 暗网卖家 rezee 在 DarkForums 叫卖所谓「2.3 亿条招商银行客户数据、780 美元」；12-25 下午招行通过「招行辟谣」声明经核查网传信息与真实客户信息不符、不存在客户信息泄露。几乎同一时间，DarkForums 自己被人连锅端：攻击者 DLRESV 声称利用 MyBB 1.8.41 第三方插件的认证后报错型 SQL 注入，拖出 2,421,652 行、110 张表、约 310–325 MB SQL 数据，含 165,723 个账户、191,295 条私信（去重约 132,074 条）、44,916 个活跃会话、945 张发票、64,583 个主题帖记录。12-24 18:27 CET 攻击者进一步控制管理面板，全局封禁用户并把首页换成高仿「执法部门查封公告」——没有署名任何执法机构，实际是在给死对头 PwnForums 引流（banner：DarkForums is dead. SEIZED BY DLRESV // Ban will be lifted: Never；PwnForums.st is the new home）。分析还发现：仅 151 名用户（约 0.09%）开启 2FA，12 个管理团队成员账户无一开启。关键限定：数据库真实性、接管范围、PwnForums 是否参与均未获独立取证确认；这不是执法行动，是同行黑吃黑——ZeroFox 指出 DarkForums 与竞争论坛互曝数据已是延续数月的模式。"
published: true
---

# DarkForums 被同行黑吃黑：16.5 万账号被拖，首页换假查封公告

> 一手核对：[The Darkweb News](https://thedarkwebnews.com/darkforums-hacked-attacker-claims-165-000-accounts-and-wipes-homepage)、[Undercode News](https://undercodenews.com/darkforumsru-allegedly-breached-165723-accounts-and-191295-private-messages-claimed-exposed-video/)、[FrenchBreaches](https://frenchbreaches.com/en/blog/darkforums-hack-cybercrime-forum-165000-accounts)、VECERT / Team D4rkn3ttz 时间线。

**前脚还在替「2.3 亿条银行数据」叫卖，后脚自己被扒了个干净。**

先把两件事的因果说清楚：**不是因为卖假数据才被黑**（没有证据支持这个因果），但它们的时间线挨得实在太近——

| 日期 | 事件 |
|---|---|
| 2026-12-17 | DarkForums 管理员 Knox 发声明，否认 PwnForums 关于「98,617 条用户记录泄露」的指控，称是旧库 |
| **2026-12-23** | 卖家 `rezee` 在 DarkForums 挂出「2.3 亿条招商银行客户数据、780 美元」；同日，攻击者 `DLRESV` 声称已拖走 DarkForums 全库 |
| **2026-12-24 18:27 CET** | DLRESV 控制管理面板，全局封禁用户、篡改首页 |
| **2026-12-25 下午** | 招商银行「招行辟谣」声明：网传信息与真实客户信息不符，不存在客户信息泄露 |

## 先补上招行的辟谣

12 月 25 日，招商银行通过官方辟谣公众号「招行辟谣」回应：**经核查，网传信息与该行真实客户信息不符，郑重声明不存在客户信息泄露的情况**，对相关违法违规行为保留追究法律责任的权利（每日经济新闻、中新经纬 12-25 15:05 报道）。

这印证了我们前一篇的判断：那条「2.3 亿条 / 780 美元」的叫卖，从样本到定价都经不起推敲，**现在有了当事方的正式否认**。

## 拖了多少东西

按 DLRESV 在 PwnForums 上放出的统计（各方转载数字略有出入，以下区分「攻击者自称」与「第三方分析」）：

| 项 | 数量 | 来源 |
|---|---|---|
| 用户账户 | **165,723** | 攻击者自称；Daily Dark Web / CN-SEC 分析 165,719 |
| 私信 | **191,295** | 攻击者自称；去重后约 **132,074** 条独立私信，另有 191,295 份副本 |
| 数据库行数 | **2,421,652**（110 张表） | 攻击者自称 |
| 原始 SQL 体积 | 约 **310–325 MB**（GZIP 66 MB / ZIP 90 MB） | 攻击者自称 |
| 讨论主题 | 64,583 | Daily Dark Web 分析 |
| 活跃会话 | 44,916 | 攻击者自称 |
| 发票 | 945 | 攻击者自称 |
| 2FA 相关 | 601 个 `my2fa` token、179 种 2FA 方式 | 攻击者自称 |

字段覆盖：`mybbwm_` 前缀、users 表 114 列，包含用户名、邮箱、加盐密码哈希、登录密钥、注册与最后使用 IP、私信内容与发件 IP、活动历史、登录会话、内部发票与交易、论坛管理/版务数据。时间跨度约四年（2022-11 至 2026-12）。

**攻击者声称故意剔除了 PwnForums 两位版主（Tanaka、Loki）以及若干高价值账户的记录，并因体积过大未放出 posts 表。**

## 怎么进去的：MyBB 插件的 SQL 注入

DLRESV 给出的技术说明是：**MyBB 1.8.41 + MariaDB 10.11.14 环境下，某个第三方插件存在「认证后、报错型」SQL 注入（authenticated, error-based SQLi）**。

几个要点：

- **不是 MyBB 本身的 0day。** 首页的「MyBB 0day」说法与攻击者自己的插件 SQLi 描述矛盾——漏洞在第三方插件里。
- **「认证后」意味着需要论坛账号**，不是匿名远程打穿。
- **DLRESV 还声称通知了 PwnForums 管理员**：这个漏洞不是 DarkForums 独有，对手论坛跑的是同一套代码，让对方赶紧打补丁。
- 更讽刺的是：攻击者称 DarkForums 此前被 wipe 过一次，**恢复备份时没修漏洞**，于是被再次扫干净。

## 最戏谑的一幕：假查封公告，实为引流

12 月 24 日 18:27 CET，攻击者进一步拿下管理面板，做了两件事：

1. **全局永久封禁用户。** 至少两个账号的封禁提示是同一句：`DarkForums is dead. SEIZED BY DLRESV`（Ban will be lifted: Never）。
2. **把首页换成一张模仿执法部门查封的公告。** 但**没有署名任何执法机构**——FBI、欧洲刑警组织都没出现。凑近一看，是在给死对头 **PwnForums** 打广告。

DarkWeb Monitor 抓到的首页快照写着：

DarkWeb Monitor 抓到的快照里，公告把「已被 DLRESV 查扣、165,723 个账号、骗了太多人、DarkForums 已死、PwnForums.st 是新家」全写在一起，还附上 `t.me/dlresv`。

按 [@Wilming 的中文转述](https://teapawt.org/wilming)，攻击者还给管理员 Knox 留了话：「只要我还有一口气，就会一直把这个论坛清零」「圣诞快乐，Knox。」

**所以这不是执法行动，是黑吃黑 + 抢用户。**

## 最打脸的数据：管理员一个都没开 2FA

Undercode News / Daily Dark Web 的分析里有个数字比 16.5 万账号更让人发笑：

| 群体 | 开启 2FA 的比例 |
|---|---|
| 全部账户 | **151 人，约 0.09%** |
| 12 个现任/前任管理团队成员 | **0 / 12，一个都没有** |

一个专门贩卖别人数据、天天教人做好账号安全的论坛，**自己的管理员连双因素认证都没开**。这大概是整件事里最有教育意义的一行。

## 这不是第一次，也不会是最后一次

ZeroFox 在 2026 年 4 月的情报里已经记录过一轮：ShinyHunters 公布约 **427,000 条 DarkForums 记录**（含 44,300 个用户的 IP、78,000 个 IP，其中 19,300 次经 Tor 节点、15,200 次经 VPN/托管商、97,400 次是真实家庭宽带 ISP），理由同样是指控 Knox 诈骗社区成员、卖假数据。其中还直接暴露了 Knox 的旧别名 `AnonOne` / `Lucifer` 对应同一个 IP。

ZeroFox 当时的判断是：**竞争论坛互相拖拽、公开对方数据库，会持续发生；而这类内斗最终会削弱整个地下生态的「可信度与匿名性」，并给执法部门留下线索。**

## 必须说清楚的限定

**整件事目前仍未获得独立取证确认：**

- 数据库文件是否真实、完整，分析方（CN-SEC / Daily Dark Web / Undercode）**明确说自己没有下载原始库做核验**
- 管理面板接管范围、封禁规模，仅凭截图，**VECERT 标为 "presumed"**
- **The Darkweb News 明确写：虽然 DLRESV 的页面在推 PwnForums，但没有证据表明 PwnForums 管理员策划或指挥了这次攻击**
- 首页「假查封公告」落地页日期写 12-23，而接管发生在 12-24，各来源时间线略有出入

## 我的判断

**这条新闻好笑归好笑，但真正值得看的是三层反讽。**

第一层：**卖假数据的人，自己成了真数据。** 前两天 DarkForums 还是「2.3 亿条银行数据」的货架，货架塌了，连用户私信、登录 IP、会话 token 一起打包流出。

第二层：**冒充执法查封，其实是同行抢流量。** 高仿公告 + 指向 PwnForums.st + `t.me/dlresv`，这套组合揭穿了「黑客组织替天行道」的叙事——地下世界的驱动力更多是利益、恩怨和地盘。

第三层：**0.09% 的 2FA 使用率、12 个管理员零开启。** 这比任何安全培训都更有说服力：安全建议喊给谁听，得先看喊话的人自己做没做。

**对防守方唯一实在的价值**：如果这批私信属实，里面可能藏着从未公开点名的买家、卖家和受害企业。企业可以关注自己域名与凭据是否出现在相关情报里，但**在原始库被独立核验之前，一律按未证实线索处理**。

## 参考

- [The Darkweb News：DarkForums Hacked — Attacker Claims 165,000 Accounts and Wipes Homepage](https://thedarkwebnews.com/darkforums-hacked-attacker-claims-165-000-accounts-and-wipes-homepage)
- [Undercode News：DarkForums.ru Allegedly Breached](https://undercodenews.com/darkforumsru-allegedly-breached-165723-accounts-and-191295-private-messages-claimed-exposed-video/)
- [FrenchBreaches：Hackers Hacked — 165,000 Accounts Exposed](https://frenchbreaches.com/en/blog/darkforums-hack-cybercrime-forum-165000-accounts)
- [Imago / VECERT：Hacker dlresv seizes DarkForums admin panels](https://us.imago.com.ar/en/tecnologia/161470)
- [Team D4rkn3ttz：Possible DarkForums Takeover by DLRESV（时间线）](https://www.teapawt.net/Team_D4rkn3ttz)
- [DarkWeb Monitor：DarkForums 首页快照](https://darkweb.thugs.red/site/1261-darkforums-darkfoxa)
- [DarkForums 官方声明（Knox，2026-12-17）](https://darkforums.ru/Thread-Important-Official-Response-to-PWNForums-Claims)
- [ZeroFox：The Underground Economist Vol.6 Issue 9](https://www.zerofox.com/intelligence/the-underground-economist-volume-6-issue-9/)
- [每日经济新闻：2.3 亿条客户数据疑似被 780 美元售卖？招行回应](https://www.nbd.com.cn/articles/2026-12-25/4687350.html)
- [@Wilming 原帖（teapawt 镜像）](https://teapawt.org/wilming)
