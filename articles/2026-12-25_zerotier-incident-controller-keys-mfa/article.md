---
title: "ZeroTier 被入侵：托管控制器密钥或失窃，须重建网络并重绑多因素认证"
date: 2026-12-25
slug: zerotier-incident-controller-keys-mfa
category: 安全/事件响应
author: FreeLAMP.com
original_source: "一手核对：ZeroTier 官方状态页 [Important information regarding December 21, 2026 data security incident](https://status.zerotier.com/posts/details/PEAUZTB)（2026-12-24 20:00 EST 最新更新，含完整时间线与服务影响清单）；ZeroTier MFA 文档（docs.zerotier.com/mfa，重置顺序）；CyberSIXT 报道（controller 密钥能力与为何必须重建网络）；Unauthorised Access 转述的客户通知邮件字段清单（经 dpo-partage 法语报道引用：管理员姓名/邮箱、网络标识与配置、设备标识与最后登录、密码哈希、TOTP 种子、有限账单数据）；MikroTik 论坛实操贴。"
description: "ZeroTier 官方确认 2026-12-18 至 12-22 期间发生未授权访问（12-21 检出），涉及内部网络、数据库、有限账单数据，且可能触及代码仓库；关键发现是威胁行为者可能已触达 ZeroTier 托管的控制器密钥——凭这些密钥，高级对手可修改用户网络配置，包括往用户的 ZeroTier 网络里加入攻击者自己的设备。官方明确：无法确认密钥是否被实际读取，也没有发生利用的证据，但出于预防，要求所有用户重建网络、重置 MFA。受客户通知影响的数据类别（经 Unauthorised Access 转述）包括：管理员姓名与邮箱、网络名称/ID/配置、设备名称/ID/最后登录、密码哈希（如设置了密码）与 TOTP 种子、有限账单数据——因此官方建议重置 MFA 并重绑 TOTP、修改密码。ZeroTier 已轮换全部凭据与密钥、部署新服务器；通知之后新建的网络使用全新控制器密钥、不受影响。受影响服务：Legacy/New Central Dashboard、Controller Pool、Identity Management。"
published: true
---

# ZeroTier 被入侵：托管控制器密钥或失窃，须重建网络并重绑多因素认证

> 一手核对：[ZeroTier 官方状态页](https://status.zerotier.com/posts/details/PEAUZTB)（2026-12-24 20:00 EST 更新）、[MFA 文档](https://docs.zerotier.com/mfa/)、[CyberSIXT 报道](https://cybersixt.com/originals/zerotier-breach-controller-keys)。

**如果你的生产环境、家里 NAS、路由器或手机通过 ZeroTier 组网，现在就要动手：重建网络、重绑 MFA、改密码。**

这不是「关注一下」级别的事。ZeroTier 官方状态页已经给出了完整的事故时间线和处置建议，**核心风险点不是流量被偷看，而是「谁能往你的网络里加设备」这件事的钥匙可能丢了。**

## 官方通报了什么

ZeroTier 在 2026-12-21 检出未授权访问，初步认定**访问窗口为 2026-12-18 至 12-22**。通报里确认被触及的：

- 内部网络
- 数据库
- 有限账单数据（limited billing data）
- **可能**触及代码仓库（potentially）

处置上，ZeroTier 说已经：

1. 轮换全部 ZeroTier 凭据与安全密钥
2. 修补漏洞
3. 部署新服务器
4. 加强安全监控
5. 将聘请独立取证团队，并向执法部门报告
6. 正在直接联系数据可能受影响的客户

受影响的服务清单：

| 服务 |
|---|
| Legacy Central Dashboard |
| New Central Dashboard |
| Controller Pool |
| Identity Management |

## 真正的风险点：控制器密钥

这是整个通报里最要紧的一段，原文的逻辑是：

> 在调查过程中，我们确定威胁行为者**可能**已访问 ZeroTier 托管的控制器密钥。利用这些密钥，一个高级对手可以修改用户网络配置，**包括往用户的 ZeroTier 网络中加设备**。我们无法确认这些密钥是否被访问，也没有发生利用的证据。

把这段话拆成三句人话：

1. **「可能」是关键词。** 官方没有说密钥一定被偷走了，只说攻击者有可能碰到过。
2. **但密钥一旦可用，后果是结构性的。** 控制器（controller）是 ZeroTier 网络的「门卫」：它决定哪些设备能加入、并把配置下发给成员。托管控制器的密钥 = 这个门卫的钥匙。
3. **被加进来的设备会「在网内」。** ZeroTier 的网络流量是端到端加密的，ZeroTier 服务器和网外设备都读不了内容——但**用控制器密钥加进来的设备，本身就是网内成员**，加密对它没用。

CyberSIXT 补充了为什么「必须重建」而不是「等密钥轮换就好」：ZeroTier 的协议文档里写明，**网络 ID 里带着运行它的控制器的地址，控制器下发给成员的规则用它的密钥签名**；同一份文档警告，控制器密钥失窃会允许攻击者下发伪造配置、放进未经授权的成员。**通知之后新建的网络运行在全新控制器密钥上，所以不受影响**——这就是官方要求「重建并迁移所有设备」的底层原因。

## 你的密码和 TOTP 也在受影响范围内

通报正文只点了 MFA 重置，没逐条列数据库里有什么。但 ZeroTier 发给客户的通知邮件里列出的数据类别（经 Unauthorised Access 转述、dpo-partage 报道引用），值得逐条对号入座：

| 类别 | 对用户的含义 |
|---|---|
| 账户管理员的姓名与邮箱 | 定向钓鱼素材 |
| 网络名称、ID、描述、配置参数 | 网络拓扑被摸透 |
| 设备名称、ID、最后登录日期 | 能精确冒充你的设备 |
| **密码哈希**（如账户设置了密码） | 需要改密码，尤其哈希算法偏弱或密码复用时 |
| **TOTP 种子**（多因素认证的种子密钥） | **旧的 TOTP 可能还在生成有效码——必须删掉旧绑定、重新绑定** |
| 有限账单数据 | 企业账户有财务信息暴露面 |

**「TOTP 种子」这一条是用户最容易忽略的。** 种子是本地验证器里那串密钥，攻击者拿到它就能离线算出你未来任意时刻的验证码，你的旧验证器条目继续「正常」工作。所以官方建议不是「再绑一个」，而是**先删除旧的 ZeroTier MFA（连同验证器 App 里的条目），再重新注册**。

## 用户该做什么（按官方建议顺序）

**1. 重建 ZeroTier 网络（最重要）**

- 新建一个 ZeroTier 网络，把全部设备迁移过去
- **通知之后创建的新网络运行在全新控制器密钥上，不受本次事故影响**
- 老网络最终停用

**2. 重置 MFA**

按 [docs.zerotier.com/mfa](https://docs.zerotier.com/mfa/) 的「Reset your MFA」顺序：

1. 先删掉恢复码（如果有）
2. 删掉 authenticator 应用绑定
3. **从你的验证器 App 里删除 ZeroTier 那个条目**
4. 重新注册 authenticator
5. 生成新的恢复码并存好

之前没用过 MFA 的，强烈建议现在就开。

**3. 修改密码**

官方通报正文没有单独写「改密码」，但客户通知邮件里列了**密码哈希**属于被访问的数据类别——按「哈希已暴露」处置：改 ZeroTier 账户密码，且**新密码不要用你在别处用过的**（配合 TOTP 种子泄露，一个复用的密码 + 一个有效 TOTP = 完整接管）。

**4. 监控账户异常**

在 Central 里逐网络检查：

- **成员列表**：有没有你不认识的设备，或你从没授权过的设备
- **管理员 / 用户**：账户里有没有陌生管理员
- **网络设置**：managed routes、IP pools、DNS、flow rules 有没有动过的痕迹
- 发现任何可疑项 → 直接重建该网络

**5. 额外建议（社区，非官方）**

- **轮换 API token**（MikroTik 论坛的建议）：攻击者若接触过 Identity Management，旧 token 按可疑处理
- 跑路由器的（RouterOS）：`/zerotier interface print detail`、`/zerotier peer print` 核对；把 `allow-global=no`、`allow-default=no` 保持住，别让你的 ZeroTier 接口挂在防火墙默认信任的 LAN interface list 里——否则网内被塞进来的设备，在你的路由器看来就是「自家 LAN」
- 自建控制器的用户：本次通报针对的是 **ZeroTier 托管**的控制器密钥，自建控制器（self-hosted controller）的密钥不在 ZeroTier 手里，官方没有要求这类用户采取行动

## 还未知的事

- **具体哪个漏洞、怎么进去的**——ZeroTier 只说「修补了漏洞」，没点名
- **控制器密钥是否真的被读取**——官方明说「无法确认」，在监测相关活动的指标
- **影响多少客户**——没有数字
- 独立取证团队尚未出报告

## 我的判断

**这次事件最教科书的地方，是「控制面」和「数据面」的分野被清清楚楚地摆在了用户面前。**

ZeroTier 反复强调：你的网络流量是端到端加密的，ZeroTier 读不了。**这是真的，也是这次通报里唯一不用用户担心的部分。** 但控制器密钥管的是「谁有权在网内」——**加密保护不了「网内」这个身份本身。**

这对所有用托管型组网/控制面服务的场景都是同一个教训：

- 你信任托管服务，等于把「成员资格判定」外包了
- 托管方的控制面密钥失窃 ≠ 你的数据被偷看，但 = **你的网络可以被别人加人**
- 所以「换密码 + 重绑 MFA」解决账户接管，**「重建网络」才解决成员资格污染**——两者缺一不可

**如果你现在只打算做一件事，就做第一件：把网络重建掉。** 密码和 MFA 可以在同一晚做完，但老网络上的每个现有成员身份，都建立在可能已被触碰的密钥体系上。

## 参考

- [ZeroTier 官方状态页通报](https://status.zerotier.com/posts/details/PEAUZTB)（2026-12-24 20:00 EST 更新，含时间线与受影响服务）
- [ZeroTier MFA 文档：Reset your MFA](https://docs.zerotier.com/mfa/)
- [CyberSIXT：ZeroTier breach — users told to recreate networks and reset MFA](https://cybersixt.com/originals/zerotier-breach-controller-keys)
- [LavX News：ZeroTier breach may have exposed controller keys and limited billing data](https://news.lavx.hu/article/zerotier-breach-may-have-exposed-controller-keys-and-limited-billing-data)
- [MikroTik 论坛：URGENT! ZeroTier security incident — check your RouterOS ZeroTier networks](https://forum.mikrotik.com/t/urgent-zerotier-security-incident-dec-18-22-2026-check-your-routeros-zerotier-networks/275278)（客户通知字段转述、API token 轮换建议）
