---
title: "EasyDNS 泄露客户 AWS 密钥：把长期凭证交给第三方的代价"
date: 2026-11-30
slug: easydns-breach-aws-keys-bYOK
category: 技术/解读
author: FreeLAMP.com
original_source: "The Hacker News 报道（Swati Khandelwal，2026-11-30）＋ 一手核对 easyDNS 官方两篇公告（11-26 紧急通告、11-27 数据泄露公告及 11-30 更新）、OWASP 密码存储速查表、AWS Well-Architected 第三方访问指引。"
description: "解读 easyDNS 数据泄露：11-26 发现自家 AWS 账号被未授权登录、客户为 easyRoute53 集成存的 BYOK AWS 密钥被滥用；泄露还包括联系人信息、循环计费的卡后四位/有效期/邮编、以及 easyMail 的未加盐 SHA-256 密码哈希（弱密码可被离线破解）。讲清什么没泄露（控制面板密码、REST API key、DYN token、安全问题/恢复码）、四步应对（立刻轮换 AWS key、查 CloudTrail/IAM/账单、改 easyMail 及复用密码、完成强制重置）、未加盐 SHA-256 为何不符合 OWASP、以及最核心的教训——AWS 建议用 IAM 角色+临时凭证而非长期 access key 给第三方。easyDNS 已把 easyMail 升级到 SHA512-CRYPT（唯一盐、5 万轮）。"
published: true
---

11 月 26 日（周三）上午，加拿大域名注册商兼 DNS 服务商 **easyDNS** 发现自己 AWS 账号被未授权登录，同时收到客户报告：**他们为 easyRoute53 集成存在控制面板里的 AWS 密钥被滥用了**。CEO Mark E. Jeftovic 当天用大写标题发紧急通告："PLEASE ROTATE YOUR AWS KEYS IMMEDIATELY."（请立即轮换你的 AWS 密钥。）11 月 27 日发布完整泄露公告，11 月 30 日又更新了进展。The Hacker News 11 月 30 日报道。

## 一、泄露了什么

按 easyDNS 官方公告，因客户而异，可能包括：

- 姓名、邮箱、通讯地址、电话和传真；
- 有限的计费数据——注意**他们从不存信用卡号**（用 Stripe/PayPal），但循环计费用户可能泄露**卡后四位、有效期、邮编、账单姓名地址电话**；
- 如果启用了 **easyMail**：邮箱地址 + **邮箱密码哈希（SHA-256，未加盐）**。

官方特别强调**没有泄露**的东西：控制面板密码及其哈希、REST API key（用 Argon2id 哈希）、动态 DNS 的 DYN token（加盐 SHA-256）、账户安全问题/答案与恢复码。控制面板密码仍会在下次登录时强制重置，作为预防。

公告还明确澄清：**此事与近期 PHP2Shell 漏洞（CVE-2026-109618/109619）无关**——可别把两件事混起来。域名、DNS、邮件、SSL 证书、web 转发、web hosting 的运营都没受影响。

## 二、为什么 AWS 密钥是这次的核心

这些密钥存在的原因是 **easyRoute53**——一项把注册商和 Amazon Route 53 之间 DNS 记录保持同步的服务。按其集成文档，客户要把 **AWS access key ID 和 secret access key 贴进控制面板**，服务才能把 DNS 变更推到客户的 AWS 账户。

**一把被盗的 key，在客户吊销或轮换之前就是一把能用的凭证。** 它能碰到多深，取决于这把 key 的权限：只授权 Route 53 的就只能动 DNS 记录；权限更宽的，能碰它被允许的一切。

公告记录了客户报告的"未授权使用"，公司也怀疑有不止一把 key 被攻陷，但两篇公告都**没有描述任何客户 AWS 账户内的具体活动**——密钥被用来干了什么，仍是悬而未决的问题。

## 三、四步应对（给受影响客户）

1. **立刻轮换控制面板里存的 AWS key**：新建 key → 更新用它的应用 → 停用并删除旧 key。
2. **检查该 key 所属的 AWS 账户有无未授权活动**：按 AWS 的事件响应指引，查 CloudTrail 历史、查有没有你没建过的 IAM key/role/policy、查所有区域的资源、查账单。
3. **改 easyMail 密码**，以及你在其他服务里复用同一密码的地方。
4. **完成下次登录时的控制面板强制重置。**

## 四、未加盐 SHA-256 为什么是个问题

easyDNS 承认 easyMail 密码以**未加盐 SHA-256** 存储，并警告弱密码可能被破解。

问题在于 SHA-256 是**为速度设计的**——这恰恰是密码存储最忌讳的。OWASP 的密码存储速查表写得很直接：

> 快速哈希算法（如 SHA-256）不适合密码存储，因为它们让攻击者能快速进行海量猜测。

攻击者拿到哈希后，可以拿着候选密码列表离线猛猜；**没有唯一盐**，预计算表（彩虹表）对所有用户通用，跨用户撞库也更容易。OWASP 推荐 Argon2id（或 scrypt/bcrypt/PBKDF2）并加唯一盐。

easyDNS 在 11 月 30 日的更新里说：从周日起，easyMail 密码已改用 **SHA512-CRYPT、唯一盐、50,000 轮**。但新方案只保护今后的密码——**已经泄露的那批哈希该改的密码还得改**。

## 五、最核心的教训：别把长期密钥交给第三方

这次事件的根子，是一句很朴素的安全原则：**easyRoute53 依赖"交给外部公司的一把常驻密钥"——这正是 AWS 反复警告的模式。**

AWS Well-Architected 的第三方访问指引明确建议：让外部服务通过 **IAM 角色和临时凭证**访问，而不是长期 access key——因为临时凭证**不会留下一个暴露了就一直有效的常驻秘密**。长期 key 一旦泄露，在吊销前始终有效；临时凭证天然带过期时间，把窗口压到最小。

对其他服务的启示：

- 盘点你的 DNS/监控/CI 等集成里，有多少是靠"把 access key 贴进别人控制面板"跑起来的；
- 能换成 IAM role + AssumeRole / OIDC 联合身份 / 临时凭证的，尽快换；
- 必须保留长期 key 的，最小权限、单独专用、定期轮换，并监控其使用。

## 六、怎么定性

easyDNS 的通报其实写得挺坦诚——CEO 亲自署名、主动说"我们不会淡化这件事"、逐项列出泄露与未泄露的数据、承认邮箱哈希的弱点、并在几天内改掉了散列方案。这是值得肯定的危机沟通。

但这件事真正的价值不在"又一家公司被黑"，而在于它演示了一个**结构性的风险模式**：为了让 SaaS 集成能干活，我们把长期云凭证交给第三方，等于把自己的一把钥匙复制一份放在别人家。钥匙丢了，问题不是那家公司的，是你自己 AWS 账户的。

**轮换密钥、查 CloudTrail、改密码——今天就该做。然后回头想想，那把"常驻密钥"到底该不该存在。**

## 参考资料

- The Hacker News 原文：https://thehackernews.com/2026/11/easydns-breach-exposes-customer-aws.html
- easyDNS 数据泄露公告（含 11-30 更新）：https://easydns.com/blog/2026/11/27/easydns-data-breach/
- easyDNS 紧急轮换通告：https://easydns.com/blog/2026/11/26/urgent-rotate-aws-keys-stored-in-easydns-cp-immediately/
- AWS 事件响应指引：https://repost.aws/knowledge-center/potential-account-compromise
- AWS Well-Architected 第三方安全访问：https://docs.aws.amazon.com/wellarchitected/latest/framework/sec03-bp05.html
- OWASP 密码存储速查表：https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
