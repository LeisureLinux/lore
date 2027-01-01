---
title: "Foxit Admin Console 跨租户漏洞：客户 Entra 密钥被批量登录"
date: 2027-01-01
slug: foxit-admin-console-entra-secrets-breach
category: 安全/云身份
author: FreeLAMP.com
original_source: "一手核对：Foxit 官方安全公告 [Security Advisory: Coordinated Cyberattack Affecting Foxit Systems, Including Foxit Admin Console](https://www.foxit.com/support/security-advisories/)（2026-12-31）；Foxit 新闻稿（Business Wire，2026-12-31）；Foxit 状态页通告（2026-12-31）；Huntress 支持文档 [2026 - December - Foxit](https://support.huntress.io/hc/en-us/articles/59151618217235-2026-December-Foxit)（2026-12-31）；eSentire 安全公告 [Foxit Application Secrets Used to Access Microsoft Cloud Environments](https://www.esentire.com/security-advisories/foxit-application-secrets-used-to-access-microsoft-cloud-environments)（2026-12-31）；The Hacker News（Ravie Lakshmanan，2027-01-01，含 Foxit 在 Reddit 上的补充说明）。"
description: "2026-12-31 Foxit 公告：攻击者利用 Foxit Admin Console 的一个跨租户授权漏洞，读到部分客户的集成设置与凭据——包括 SAML SSO 凭据与用于目录同步的部分 Microsoft Entra ID client secret；并观察到对 Entra ID 应用的未授权登录。时间线：11-24 已有相关未授权活动 → 12-29 14:52 PT 在 Admin Console 发现异常 → 12-30 16:00 PT 发布紧急热修复 → 12-31 封禁已知攻击 IP、开始通知客户。热修复不吊销既有凭据，客户需自行：删除目录同步的 client secret（含旧的和替换的）、不要新建密钥或恢复同步、查服务主体登录日志里的 149.88.98.71（且不要只看这个 IP）、审查应用权限（有 Azure 角色/邮件权限/写权限则按优先级调查）、审查 Entra 审计日志与 Graph 活动日志、在保留期前导出日志；SAML SSO 另待 Foxit 单独指引。攻击活动：Huntress 见 12-31 07:18–07:34 UTC 单 IP 149.88.98.71（UA python-requests/2.34.2）在 100 个租户 591 次登录，两趟：先用 Graph token 试每个密钥是否有效，再对有效的申请 Azure Resource Manager、Key Vault、Storage、Cognitive Services、Machine Learning、Exchange Online 的 token；eSentire 指该 IP 为 Windscribe VPN 出口，并称在能看到 Graph 日志的租户里未见后续 Graph 请求。无 CVE，Foxit 称与早前若干 CVE 无关；受影响客户数未公布。"
published: true
---

# Foxit Admin Console 跨租户漏洞：客户 Entra 密钥被批量登录

> 一手核对：[Foxit 官方公告](https://www.foxit.com/support/security-advisories/)（2026-12-31）、Foxit 新闻稿（Business Wire）、[Huntress 支持文档](https://support.huntress.io/hc/en-us/articles/59151618217235-2026-December-Foxit)、[eSentire 公告](https://www.esentire.com/security-advisories/foxit-application-secrets-used-to-access-microsoft-cloud-environments)。

**2026 年 12 月 31 日，Foxit 确认遭到一次协同攻击：攻击者利用 Foxit Admin Console 的一个「跨租户授权漏洞」，拿到了部分客户的集成设置与凭据。**

**这不是「PDF 软件又出洞了」。是「一个多租户 SaaS 的控制台，握着客户的 Entra 密钥，而它的隔离破了」。**

## 一、Foxit 说了什么

**官方公告的关键句：**

官方公告原文的意思是：攻击者利用 Foxit Admin Console 的**跨租户授权漏洞**，访问了**某些客户的集成设置与凭据**。Foxit 正在遏制事件、监控生产系统并调查全貌，并已为该漏洞发布**紧急热修复**。

**拿到了什么（按新闻稿口径）：**

| 类别 | 内容 |
|---|---|
| **SAML SSO 凭据** | SAML 单点登录的凭据 |
| **Entra ID client secret** | 一部分用于**目录同步**的 Microsoft Entra ID client secret |
| 其它 | 客户集成设置 |

**以及一句同样重要的：**

还有一句同样重要的：Foxit 还观察到**对 Microsoft Entra ID 应用的未授权登录**；但到目前为止，**没有证据显示攻击者直接登录过受影响客户的 Foxit Admin Console**。

**这句区分很关键：不是「客户的 Foxit 后台被登进去了」，是「客户的 Entra 应用的密钥被别人拿去用了」。**

## 二、时间线：11 月 24 日就开始了

| 时间 | 事件 |
|---|---|
| **11-24** | 有一批未授权活动，调查中**已把它们与本事件关联**起来 |
| **12-29 14:52 PT** | 在 **Foxit Admin Console** 里检测到异常活动，判定来自威胁行为者 |
| **12-30 16:00 PT** | **发布紧急热修复**，修掉跨租户漏洞 |
| **12-31** | 封禁攻击所用的已知 IP；**开始通知客户** |

**注意 12-30 那个热修复的位置——它在 12-31 的批量登录之前。** 而 Huntress 看到的登录攻击发生在 **12-31 07:18 UTC**，即热修复之后约 9 小时。**为什么？**

> **Foxit 明确写着：「热修复不吊销既有凭据。」**

**漏洞被堵上了，但被偷走的密钥还在有效期内。** 这大概是这次事件最该被记住的一句话。

## 三、攻击的模样：16 分钟、100 个租户、591 次登录

**Huntress（托管安全服务商）在 12-31 看到的：**

Huntress 的原话大意：12 月 31 日 07:18 到 07:34 UTC，**一个地址**（`149.88.98.71`，User-Agent `python-requests/2.34.2`）用 client secret 登录了**100 个不同租户**里的 Foxit 应用——**16 分钟 591 次登录**。
>
> 「它跑了两趟：**先**给每个租户申请一次 Microsoft Graph token 来**测试这个密钥还有没有效**（07:18–07:26 UTC）；**然后**对有效的那些，去申请 Azure Resource Manager、Key Vault、Storage、Cognitive Services、Machine Learning 和 Exchange Online 的 token（07:27–07:34 UTC）。」

**eSentire 的观察几乎同一时刻（07:18–07:35 UTC）**，并补了两点：

- 那个 IP 是 **Windscribe VPN 的出口**；
- **密钥有效的每一个租户，Entra 都签发了 Graph token**；密钥过期的则登录失败、不签发。

**被引用的规模数字（都只是各家的客户范围，不是总数）：**

| 来源 | 数字 |
|---|---|
| Huntress（首次扫描） | **对 100 个租户尝试，其中 75 个登录成功**；随后复核发现更多受影响租户 |
| Huntress（THN 引用其 fleet 口径） | **400 次尝试、237 次成功登录** |
| Foxit | **未公布受影响客户数** |

**一个必须说清的限定**（eSentire 与 Huntress 都强调了）：**「申请到 token」不等于「读到了数据」。** eSentire 说，**在能看到 Microsoft Graph 活动日志的租户里，登录之后没有看到应用发出 Graph 请求。** 但它也承认：**只有一部分受影响组织开了 Graph 日志。**

## 四、Foxit 让客户做的事（这份清单写得比多数公告细）

**因为热修复不吊销凭据，Foxit 把动作全部压给了客户，而且步骤给得很具体：**

### ① Entra ID 目录同步（**即使没看到异常也要做**）

- **删掉用于 Foxit 目录同步的 client secret**（Entra 管理中心 → 应用注册 → 证书和密码），**连「替换用的」和「更老的」Foxit 密钥一起删**；
- **在 Foxit 确认安全之前，不要新建密钥，也不要恢复同步**；
- **查未授权登录**：Entra → 登录日志 → **服务主体登录**，按目录同步那个应用过滤，查有没有来自 `149.88.98.71` 的登录——**「但不要把检查范围限制在这个 IP 上」**；
- **查应用权限**：**如果它持有 Azure 角色、邮件权限，或任何写权限，按最高优先级处理**；
- **查行为**：Entra 审计日志 + **Microsoft Graph 活动日志**；若应用持有 Azure 角色，再查 **Azure 活动日志**。看数据访问、新凭据、权限变更。

### ② SAML SSO

**删掉目录同步密钥不会关掉 SAML 登录**——SAML 部分 Foxit 说会另行给出指引，**现在要自己与 IdP 管理员先审一遍配置与凭据**。

### ③ 其它

- **在保留期到期之前导出并保存审计与登录日志**；
- 怀疑某个凭据泄露：在对应服务里吊销它、暂停集成、**联系 Foxit 支持后再重连**；
- **如果你管多个客户，即使没收到告警，也把每个客户的 Admin Console 集成查一遍。**

**Foxit 在 Reddit 上的补充说明把「查什么」讲透了：**

> 「看看这个应用能碰到什么。审查它的 API 权限与管理员同意、任何 Entra 目录角色、任何 Azure 角色分配。**如果它只有目录读权限（User.Read.All、Group.Read.All、GroupMember.Read.All），可能暴露的就是目录数据，比如用户与组列表。如果它有 Azure 角色或邮件权限，那就值得做完整调查。**」

**这一段是这次事件最实用的部分**——**它把「要不要慌了」量化成了「你的应用拿了什么权限」。**

## 五、为什么这种事一次能打穿一堆租户

**把技术链条拆开看，这次是三个普通事实的乘积：**

**1. client secret 是一种「不需要人、也不需要 MFA」的口径。**

**应用凭据流（client credentials flow）：应用拿 secret 直接换 token。** **没有登录页、没有 MFA、没有用户。** 所以**密钥一泄露，唯一的挡板就是「删掉它」**。

**2. 多租户 SaaS 的 Admin Console 是一座「客户的密钥金库」。**

**Foxit Admin Console 要帮客户做目录同步，就必须存着客户的 Entra 应用密钥。** 于是**它自己的隔离一旦破（跨租户授权漏洞），泄露的就是「别的客户的钥匙」**——**跨租户越权在这个场景里，等于「多客户凭据泄露」。**

**3. 吊销和修补是两件事。**

**Foxit 堵了漏洞，但没能（或没来得及）吊销那些已被读走的密钥。** **于是 12-31 的登录在漏洞修补之后照样成功。** **这条在事后看来几乎必然——热修复改的是代码路径，改不了别人手里的字符串。**

## 六、还缺的信息

- **影响的客户总数**：未公布；
- **密钥具体怎么被读到的细节**（跨租户漏洞的具体形态）：未公布；
- **有没有数据真的被读取**：**未确认**（eSentire 在能看到 Graph 日志的租户里未见后续请求，但日志并非全覆盖）；
- **有没有 CVE**：**没有**；Foxit 说调查至今**未发现与 CVE-2026-149298、CVE-2026-149300、CVE-2026-109618、CVE-2026-109619 有关**；
- **攻击归属**：未指明。

## 七、我的判断

**这次事件值得记的不是「Foxit 被打」——而是一个多租户 SaaS 的经典风险形状被演示了一遍：**

**1. 「控制台存着别人的凭据」本身就是最高危的设计。** 帮客户做目录同步 → 必然要保存客户的 Entra 密钥 → **那么控制台的一个跨租户越权漏洞，直接等价于「批量客户凭据泄露」**。**越是「帮你打通外部系统」的产品，越是在替客户托管钥匙。**

**2. 「申请到 token」不等于「读到了数据」，但也别把它当安慰。** eSentire 说得对（能看到日志的租户里没看见后续 Graph 请求），但**「只有一部分租户有日志」这件事才是真正的坏消息**——**没日志，你就永远不知道有没有被读。** 这解释了为什么 Huntress 会把「**没开 Graph 活动日志，现在开也看不到过去**」单独列成一条问答。

**3. 攻击者的两趟式打法本身是检测点。** 16 分钟内 100 个租户、一个 IP、UA `python-requests/2.34.2`、**先试探再拿 token**——**从「单 IP 打多个租户」这个模式入手做告警，比事后清理便宜得多**。

**4. 热修复不吊销密钥，这条应该写进应急手册。** **打补丁解决「它能不能再进来」，删密钥解决「它已经进来的那串钥匙」。** 顺序错了，就是 12-31 那 591 次登录。

**给在自己 Entra 里用着 Foxit 的人，三条立即动作：**

1. **删掉那个目录同步的 client secret**（连旧的和替换的一起删），**在 Foxit 说 OK 之前别建新的、别恢复同步**；
2. **查服务主体登录日志**里的 `149.88.98.71` 和**任何其它异常登录**（别只看这个 IP）；
3. **看这个应用拿了什么权限**：**有邮件权限、有 Azure 角色、有任何写权限，就别当小事** —— **按全量调查去做**。

## 参考

- [Foxit 官方安全公告：Security Advisory: Coordinated Cyberattack Affecting Foxit Systems, Including Foxit Admin Console](https://www.foxit.com/support/security-advisories/)（2026-12-31）
- [Foxit 新闻稿（Business Wire）](https://www.businesswire.com/news/home/20261231559500/en/Foxit-Provides-Notice-of-Coordinated-Cyberattack-Affecting-Foxit-Systems)（2026-12-31）
- [Foxit 状态页：Foxit Data Security Incident](https://status.foxit.com/)（2026-12-31）
- [Huntress：2026 - December - Foxit](https://support.huntress.io/hc/en-us/articles/59151618217235-2026-December-Foxit)（2026-12-31：100 租户 / 75 成功、IOC、处置清单）
- [eSentire：Foxit Application Secrets Used to Access Microsoft Cloud Environments](https://www.esentire.com/security-advisories/foxit-application-secrets-used-to-access-microsoft-cloud-environments)（2026-12-31：IP 归因 Windscribe、Graph 日志观察）
- [The Hacker News：Foxit Confirms Admin Console Breach, Urges Microsoft Entra Users to Revoke App Secrets](https://thehackernews.com/2027/01/foxit-confirms-admin-console-breach.html)（Ravie Lakshmanan，2027-01-01，含 Foxit Reddit 说明）
