---
title: "SamWaf：一个 Go 写的轻量级 WAF，给个人站长和小团队"
date: 2026-12-20
slug: samwaf-lightweight-waf
category: 技术/解读
author: FreeLAMP.com
description: "解读 SamWaf：一个用 Go 编写的轻量级、开源 Web 应用防火墙（WAF），面向个人站长、小公司和小工作室。核心卖点：单文件部署、零外部依赖、内置加密 SQLite、独立引擎（不寄生 Nginx/IIS）、原生 HTTP/2 + HTTP/3 (QUIC) + WebSocket、反向代理 + 三种负载均衡策略（加权轮询/IP hash/最少连接）、CC 频率限制、IP/URL 黑白名单、可视化攻击日志。适合不想买云 WAF、不想装 ModSecurity、想要本地化私有防护的个人和小团队。Apache 2.0 开源，1697 stars。"
published: true
---

# SamWaf：一个 Go 写的轻量级 WAF，给个人站长和小团队

> 来源：[samwafgo/SamWaf](https://github.com/samwafgo/SamWaf) · [SamWaf 文档](https://doc.samwaf.com)

SamWaf 是一个用 **Go 语言**写的轻量级、开源 Web 应用防火墙（WAF）。它把「网站防护」这件事从云厂商的订阅服务里解放出来，变成一个**单文件、私有化、本地加密**的独立引擎。

作者 samwafgo 在 README 里解释了动机：之前用过 Nginx / Apache / IIS 插件型 WAF，耦合高、难维护；云 WAF 对中小企业太贵；他想要一个**数据本地加密、不上传云端**的工具，并且让站长能直观看到「谁在访问、发了什么请求」。

## 为什么叫「轻量」

SamWaf 的「轻量」体现在几个层面：

**部署层面：单文件。** 下载一个可执行文件就能跑，不需要装 PHP、不需要 Redis、不需要 MySQL（这些是可选的）。默认用内置的**加密 SQLite** 存日志和规则，零外部依赖。

**架构层面：独立引擎。** 它不寄生在 Nginx 或 IIS 上，自己就是一个反向代理。你可以把它放在 Nginx 前面、后面，或者完全替代 Nginx 的反代角色。

**协议层面：够新。** 支持 HTTP/1.1、HTTP/2、**HTTP/3（QUIC）**、WebSocket 转发。这意味着如果你的站点是 H3 的，SamWaf 不会成为瓶颈。

**资源层面：确实省。** Go 编译的单二进制，内存占用低，适合跑在 VPS 或者树莓派上。

## 功能清单

SamWaf 的功能不算少，下面列几个核心的：

**反向代理 + 负载均衡。** 支持加权轮询、IP hash、最少连接三种策略，自动剔除不健康的后端节点。你可以按路径规则做不同的后端转发（不同 path 走不同 upstream），还能做 301/302 重定向。

**CC 防护。** 按 IP 或 URL 维度做频率限制，被限流的请求直接返回自定义页面。配合 IP 黑名单和 URL 黑名单，基础防护够用。

**攻击日志。** 可视化地看到被拦截的攻击请求，包括 WAF 规则命中的、CC 限流命中的、IP 黑名单命中的。每个日志条目可以展开看原始请求。

**规则系统。** 支持手动添加防护规则（正则匹配），也支持脚本规则。作者提供了一些常见攻击模式（SQLi、XSS、命令注入等）的预置规则。

**静态站点托管。** 除了反代，它也能直接托管静态文件，相当于一个轻量的静态服务器。

**TCP/UDP 代理。** 不只是 HTTP，也能做 TCP/UDP 层转发，适合代理数据库、游戏服务器之类的 TCP 服务。

**IPv6 支持。** 原生支持 IPv6 监听。

## 管理界面

SamWaf 自带 Web 管理界面，主要页面包括：

- **概览**：今日访问、拦截数、当前在线、资源使用
- **主机管理**：添加/编辑代理站点
- **攻击日志**：按时间/类型过滤，展开看详情
- **CC 防护**：配置频率限制
- **IP 黑名单/白名单**
- **URL 黑名单/白名单**
- **规则管理**：手动规则 + 脚本规则
- **日志选择**：按条件筛选日志

界面是中文优先的，对国内用户友好。

## 和 Nginx + 云 WAF 的关系

SamWaf 不是要替代云 WAF（比如阿里云盾、Cloudflare）。它的定位是**你站在防火墙前面的第一道门**。

典型用法：

```
公网 → SamWaf（反代 + WAF） → 你的 Nginx/Apache → 你的应用
```

或者更简单：

```
公网 → SamWaf（反代 + 静态托管） → 你的静态站点
```

它适合的场景：
- 你有一个 VPS，上面跑了几个小站，不想买 Cloudflare Pro
- 你的站偶尔被 CC 攻击或扫漏洞，想要个基础的防护层
- 你不想把访问日志传给云厂商
- 你同时需要 HTTP/3 支持但 Nginx 版本太老

它不适合的场景：
- 你的站日 PV 百万级，需要 L7 DDoS 清洗（那需要云 WAF）
- 你需要零配置（SamWaf 需要手动配置规则）
- 你需要企业级合规审计

## 部署

**Docker：**
```bash
docker run -d --name samwaf \
  -p 80:80 -p 443:443 -p 8443:8443 \
  -v /data/samwaf:/data \
  samwaf/samwaf:latest
```

**直接跑：**
下载对应平台的二进制文件，放一个目录，跑起来。默认监听 80/443，管理界面在 8443。

数据默认存在本地加密 SQLite 里，备份就是拷一个文件。

## 评价

**优点：**

1. **真的轻。** 一个二进制、零依赖、加密 SQLite。比「Nginx + ModSecurity + 一堆 Lua 脚本」的组合简单一个量级。
2. **HTTP/3 原生支持。** 在 WAF 这个品类里，能原生跑 QUIC 的不多。
3. **私有化彻底。** 数据不出本机，日志加密存储。对个人站长来说，这比云 WAF 的「数据在你家机房」承诺更实际。
4. **Go 写的。** 性能、跨平台、单二进制分发，都是 Go 的天然优势。
5. **Apache 2.0 开源。** 可以放心商用。

**不足：**

1. **社区规模有限。** 1697 stars，138 open issues。和 ModSecurity（10k+ stars）比差一个量级，遇到 bug 等修复的时间可能长。
2. **规则生态薄。** 预置规则覆盖常见攻击，但和 ModSecurity 的 CRS（Core Rule Set）比，规则数量差很多。需要自己写正则的场景会比较频繁。
3. **文档以中文为主。** 英文 README 有，但深度文档（比如规则语法、API）主要看中文。
4. **单人维护风险。** 主要贡献者就是作者一个人。如果作者不活跃了，项目维护是问题。

## 适合谁

- **个人站长 / 博客作者**：VPS 上跑几个站，想要一个免费的、本地化的 WAF
- **小工作室**：给客户做站，不想每个客户都买 Cloudflare
- **自托管爱好者**：想要一个完整的、可审计的 Web 防护层
- **需要 HTTP/3 的用户**：老版本 Nginx 跑不了 QUIC，SamWaf 可以补上

## 参考

- [samwafgo/SamWaf](https://github.com/samwafgo/SamWaf)
- [SamWaf 文档](https://doc.samwaf.com)
- [Gitee 镜像](https://gitee.com/samwafgo/SamWaf)
- [Docker Hub](https://hub.docker.com/r/samwaf/samwaf)
