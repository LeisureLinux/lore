---
title: "RabbitMQ OAuth2 漏洞：不登录也能造管理员 token，AMQP 一起沦陷"
date: 2026-11-30
slug: rabbitmq-oauth2-token-proxy-ghsa
category: 技术/解读
author: FreeLAMP.com
original_source: "The Hacker News 报道（Swati Khandelwal，2026-11-30）＋ 一手核对 RabbitMQ 官方安全公告 GHSA-cfvg-5q96-8mhm（含 PoC 全文与 CVSS v4 评分）与修复 PR #17937。"
description: "解读 RabbitMQ 严重漏洞 GHSA-cfvg-5q96-8mhm（CVSS 4.0 9.1、CVE 待分配）：按文档的 OAuth2 管理界面配置部署时，管理插件在 /js/oidc-oauth/token-endpoint/<id> 暴露 token 代理且无调用者认证——不实现 is_authorized/3，代理给缺 secret 的请求自动注入management.oauth_client_secret 并原样透传 scope。匿名 POST grant_type=client_credentials 即可以 broker 自己的 confidential client 身份向 IdP 换管理员 scope 的 JWT；该 token 管理 API 和 AMQP SASL PLAIN 密码位都认（audience 校验不绑定监听面），可跨 vhost 读写删消息并创建持久化管理员账号。研究员 shanz0ng 在官方 4.4.0-management 镜像上验证。影响 4.4.0-4.4.1 前、4.3.3-4.3.8 前、4.2.9-4.2.13 前；修复 4.4.1/4.3.8/4.2.13（4.2 社区支持已结束，仅 Broadcom 商业提供）。临时缓解：删 management.oauth_client_secret 或在管理端口前加认证；补丁不撤销已造的账号和 token，公告未给排查已铸造 token 的方法。"
published: true
---

11 月 27 日，RabbitMQ 维护者发布了安全公告 **GHSA-cfvg-5q96-8mhm**（Critical，CVSS 4.0 **9.1**，CVE 待分配）。The Hacker News 11 月 30 日报道。

一句话概括：**按官方文档配置 OAuth2 登录的 RabbitMQ，任何能访问管理端口的人，不用任何凭证就能造出一个管理员 token——而且这个 token 连 AMQP 数据面都认。**

## 一、问题出在 token 代理

RabbitMQ 管理插件里有个 OAuth2 的 **token endpoint 代理**，用于把登录流程里的 token 请求转发到身份提供商（IdP）。问题在受影响版本里，这个代理有三个要命的设计：

1. **路由不要求认证**：`/js/oidc-oauth/token-endpoint/<resource-server-id>` 注册时没有认证上下文；
2. **代理没实现 `is_authorized/3`**：管理插件里每个认证资源都有这个回调，它没有——所以**匿名可达**；
3. **自动注入 client secret + 原样透传 scope**：如果调用者没提供 client secret，`inject_client_secret` 会把配置里的 `management.oauth_client_secret` 补上；其他参数（包括 `scope`）**原样转发**。

结果就是：**broker 以它自己的 confidential OAuth2 client 身份，替任意匿名网络访客向 IdP 申请 token**。如果 IdP 比较宽松（官方 OAuth2 指南的示例就给管理员 scope），一个不带 `Authorization` 头的 POST：

```bash
curl -s -X POST "http://HOST:15672/js/oidc-oauth/token-endpoint/rabbitmq" \
  -d "grant_type=client_credentials" -d "client_id=my_spa_client"
```

就返回一个签了名的 JWT，scope 由攻击者挑。

研究员 **shanz0ng**（报告里注明"submitted with AI assistance"）在官方 `rabbitmq:4.4.0-management` Docker 镜像上完整验证：

1. 无凭证铸造 token；
2. `/api/whoami` 显示 `tags:["administrator"]`；
3. `PUT /api/users/poc` 创建一个持久化管理员账号（201 Created）；
4. 把同一个 JWT 放进 **AMQP SASL PLAIN 的密码位**（`\x00user\x00<jwt>`），握手成功，任意 vhost 上 declare/publish/consume/purge/delete 全部可用。

关键点：**audience 校验只解析 resource server，不绑定监听面**——所以管理面铸造的 token，数据面也接受。

## 二、什么部署受影响

只有在**按文档的 OAuth2 管理界面配置**时才中招：management 和 oauth2 插件都启用、配了 `management.oauth_client_secret`。官方强调**没有操作员配置错误**——受影响的就是文档推荐的那个配置。

影响范围：

- **4.4.0**（< 4.4.1）
- **4.3.3 ~ < 4.3.8**
- **4.2.9 ~ < 4.2.13**

这个有问题的代理是**新加的**——4.3.3（7 月）为了修 Safari 上的 OAuth2 登录失败问题引入，所以 4.3 和 4.2 的受影响区间都从 7 月的版本开始。在此之前，7 月还披露过两个 OAuth 漏洞，其中一个就让未认证调用者读到同一个 client secret 并换取管理员 token。

## 三、修复与缓解

**修复版本**：4.4.1、4.3.8、4.2.13（11 月 16 日发布，比公告公开早 11 天）。修复 PR #17937 把代理**限制为只转发 `authorization_code` 和 `refresh_token` 两种 grant type**——正是管理登录实际需要的。

注意：**4.2 分支没有社区修复**——4.2.13 只通过 Broadcom 提供（卖商业 RabbitMQ 支持），4.2 的社区支持 7 月 31 日就结束了。

暂时不能升级的，公告给了两个选项：

- **删掉 `management.oauth_client_secret`**——但文档提醒某些 IdP 登录或刷新 token 需要这个 secret，删了可能弄坏流程；
- **在管理端口前加一层认证**。

一个容易被忽略的点：**补丁只是收窄代理的转发范围，不会撤销之前滥用产生的东西**——通过漏洞创建的管理员账号**不会被更新移除**。而公告**没有解释操作员如何判断是否已经有 token 被铸造过**。这意味着升级之后，还得自己做一遍账号和凭证的排查。

## 四、同批还有六个公告

这不是孤立事件——同一天 RabbitMQ 一共发了 **7 个安全公告**，除这个 Critical 外，还包括管理 API 的一个高危 CSRF、两个中危、三个低危。升级到 11 月 16 日那批版本会一并覆盖。

## 五、怎么定性

这个漏洞的教训不在 OAuth2 协议本身，而在**代理这种"中间人"组件的权限设计**：

- 它替客户端持有 secret；
- 它转发客户端提供的参数；
- 但它忘记了一个最基本的问题——**"谁在调用我"**。

一个本该只对已认证登录流程开放的端点，因为没实现认证回调，变成了"任何人都能让 broker 以自己身份去申请 token"的公开服务。再叠加"token 在数据面也被接受"这个跨监听面的信任问题，就从管理面沦陷升级成**整个消息总线的读写删全控**。

对运维的提醒：升级之外，**管理端口不要暴露在不受信网络**，OAuth2 的 IdP 也不要给 SPA client 过宽的默认 scope——这两条能同时降低这类漏洞的爆炸半径。

## 参考资料

- The Hacker News 原文：https://thehackernews.com/2026/11/critical-rabbitmq-oauth2-flaw-could.html
- RabbitMQ 官方公告 GHSA-cfvg-5q96-8mhm（含 PoC）：https://github.com/rabbitmq/rabbitmq-server/security/advisories/GHSA-cfvg-5q96-8mhm
- 修复 PR #17937：https://github.com/rabbitmq/rabbitmq-server/pull/17937
- RabbitMQ 安全公告索引：https://www.rabbitmq.com/security
