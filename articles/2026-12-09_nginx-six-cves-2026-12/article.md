---
title: "NGINX 一次修六个漏洞：PHP-FPM、TLS 1.3、HTTP/3 全在列"
date: 2026-12-09
slug: nginx-six-cves-2026-12
category: 技术/解读
author: FreeLAMP.com
description: "解读 NGINX 2026-12-09 发布的安全版本 1.30.9（stable）与 1.31.11（mainline）修复的六个 CVE。F5 将六个漏洞评为中危、CVSS 3.1 从 4.4 到 6.5：CVE-2026-137663（0.8.21–1.31.10，丢弃请求体时创建子请求导致 use-after-free，触发于 ssi / mirror / auth_request / add_before_body / add_after_body，worker 崩溃）、CVE-2026-141128（1.13.0–1.31.10，TLS 1.3 keepalive 连接中 KeyUpdate 等 post-handshake 消息在发送缓冲满时挂起写 handler，连接转入 keepalive 后被调用导致段错误，CVSS 6.5 为本次最高，覆盖所有 TLS 1.3 服务）、CVE-2026-141132（1.23.0–1.31.10，underscores_in_headers on 配合 fastcgi_pass / uwsgi_pass / scgi_pass 构造头名触发缓冲区溢出，典型场景是 PHP-FPM 为接受 X_API_KEY 开启该指令）、CVE-2026-141133（0.7.44–1.31.10，root / alias 使用含 NUL 字符的变量时路径截断但长度照算，$document_root 把 worker 未初始化内存送回客户端，memN0ps / Unit 42 发现）、CVE-2026-141135（1.25.0–1.31.10，HTTP/3 quic 监听器上启用 ssl_stapling 或 ssl_ocsp 时握手会额外连接 OCSP 响应器，worker 连接槽不足时 ngx_drain_connections() 可回收仍在握手的 QUIC 连接导致 UAF，修复 commit c8cc6db 把连接可复用时点从「创建时」推迟到「流初始化、握手与 OCSP 验证完成之后」，该问题自 1.25.0 的 dc82bed89 引入）、CVE-2026-141138（1.21.4–1.31.10，ngx_http_mp4_module 处理带 start / end 参数的特制 MP4 文件时越界写最多 8 字节，需攻击者能上传或放置文件，模块默认不编译但多数发行版包包含）。四个可远程未认证崩 worker、一个内存泄露、一个需本地文件。这是三周内第三次安全发布（11-18 修 nginx2root 等 5 个 critical、11-23 修 CVE-2026-132779、12-09 这六个）；截至 12-09 六个漏洞均未进 CISA KEV、GitHub 无 exploit 仓库，Ubuntu/Debian tracker 尚无记录。修复版本 1.30.9+ / 1.31.11+；发行版包若未跟进须单独确认 backport；升级后必须完全重启或热替换二进制，nginx -s reload 只重载配置、旧二进制继续运行。临时缓解：ssl_protocols TLSv1.2、underscores_in_headers off、避免在 root / alias 用变量或不暴露 $document_root、quic 监听上 ssl_stapling off 与 ssl_ocsp off、注释 mp4 或限制上传；请求体 UAF 无配置开关可绕，只能升级。判断：六个漏洞全部是「特定配置可达」，但 PHP-FPM、TLS 1.3、HTTP/3 恰好是当下最常见的三类部署，逐条对照自己的 nginx -T 比看 CVSS 分数更有用。"
published: true
---

12 月 9 日，NGINX 同时发布 stable **1.30.9** 和 mainline **1.31.11**，一次修复六个安全漏洞。

F5 把这六个都评为中危，CVSS 3.1 从 **4.4 到 6.5**。没有满分大漏洞，但覆盖面很讨厌：四个能让远程未认证攻击者搞崩 worker，一个能把 worker 的未初始化内存回给客户端，一个需要攻击者能往服务器上放文件。

更值得注意的时机：**这是三周内第三次安全发布**。11 月 18 日修了包括 nginx2root 在内的五个严重漏洞，11 月 23 日修了 `ssl_early_data` 的 CPU 消耗问题，这是第三次。而且六个漏洞各有各的配置触发条件——所以「我升到最新版没有」比「这个 CVE 分高不高」更值得先回答。

## 一、六个漏洞与触发配置

官方公告给的版本区间是硬信息，先列全：

| CVE | 问题 | 受影响版本 | 什么配置才碰到 |
|-----|------|-----------|----------------|
| CVE-2026-137663 | 丢弃请求体时 use-after-free | 0.8.21–1.31.10 | 用了 `ssi`、`mirror`、`auth_request`、`add_before_body` / `add_after_body` 等子请求功能 |
| CVE-2026-141128 | TLS 1.3 keepalive 连接段错误 | 1.13.0–1.31.10 | 任何启用 TLS 1.3 的服务 |
| CVE-2026-141132 | `underscores_in_headers` 缓冲区溢出 | 1.23.0–1.31.10 | 该指令为 on 且用 `fastcgi_pass` / `uwsgi_pass` / `scgi_pass` |
| CVE-2026-141133 | `$document_root` 内存泄露 | 0.7.44–1.31.10 | `root` / `alias` 用变量且 `$document_root` 会回给客户端 |
| CVE-2026-141135 | HTTP/3 配合 OCSP 的 use-after-free | 1.25.0–1.31.10 | 有 `quic` 监听并启用 `ssl_stapling` 或 `ssl_ocsp` |
| CVE-2026-141138 | MP4 模块缓冲区溢出 | 1.21.4–1.31.10 | `mp4` 指令服务的文件攻击者能上传 |

注意受影响区间最深的是 `$document_root` 那条——回到 0.7.44（2009 年）。**任何低于 1.30.9 的版本，至少中 CVE-2026-137663 或 141133 之一**，没有「老版本天然安全」这回事。

## 二、覆盖面最广的一条：TLS 1.3 keepalive

CVE-2026-141128 是六个里 CVSS 最高的（6.5），也是唯一一条**只需要启用 TLS 1.3 就够**的。

原理是这样的：TLS 1.3 客户端可以在握手完成后发 post-handshake 消息，比如 `KeyUpdate`。这类消息要求 NGINX 在读的同时执行写操作。如果恰好这时 socket 的发送缓冲区满了，NGINX 会挂起一个写 handler。等请求处理完、连接转入 keepalive 状态，这个挂起的 handler 才被调用——但它面对的已经是一条承载 keepalive 数据的连接，worker 直接段错误。

这就是「远程、无需账号、发个连接就能崩 worker」的类型。它没有配置开关可关，除非把 TLS 1.3 整个退到 TLS 1.2——那是以握手更慢、默认配置更弱为代价的交换，能升级就别这么干。

前两条（137663 和 141128）由 Wiz 的 Sagi Tzadik 发现。

## 三、PHP-FPM 用户要盯的两条

**CVE-2026-141132** 的配置画像非常具体：`underscores_in_headers on`，再把请求转发给 FastCGI、SCGI 或 uwsgi 后端。

很多 PHP-FPM 站点为了接受 `X_API_KEY` 这类带下划线的自定义头，专门把这个指令打开——NGINX 默认是 off 的。攻击者构造一个头名，NGINX 在把它拼成后端参数时发生缓冲区溢出。你为了一个 API key 打开的功能，成了崩 worker 的入口。

**CVE-2026-141133** 则是多租户和动态路由配置的坑：`root` 或 `alias` 用变量拼路径时，变量值里的 NUL 字符会让路径被截断，但 NGINX 仍按原始长度计算。缓冲区剩下的部分是 worker 的未初始化内存——如果 `$document_root` 被写进响应头返回给客户端，这些内存就跟着出去了。

这是六个里唯一一条「读」而非「崩」的，CWE 是信息泄露。发现者是 Palo Alto Networks Unit 42 的 memN0ps。

## 四、用户点名的两条：HTTP/3 OCSP 与 MP4

**CVE-2026-141135（HTTP/3 + OCSP 释放后使用）**

触发面是同时满足两件事：有 `quic` 监听（HTTP/3），并且开了 `ssl_stapling` 或 `ssl_ocsp`。

握手过程中，NGINX 可能需要额外建立一条到 OCSP 响应器的连接。这时如果 worker 的自由连接槽不够，`ngx_drain_connections()` 会回收一条它认为可以复用的连接——问题在于，那条仍在握手中的 QUIC 连接早被标成了「可复用」。连接被释放后，握手继续用它，于是 use-after-free，worker 崩溃。

修复 commit `c8cc6db`（标题就是「QUIC: disabled connection reuse while in SSL handshake」）把可复用时点从「连接创建时」推迟到「流初始化之后」，也就是握手与 OCSP 验证都完成时才允许回收。这个错误是 1.25.0 的 commit `dc82bed89` 引入的，所以受影响版本从 1.25.0 起算。

临时缓解：在 `quic` 监听的 server 上关掉 `ssl_stapling` 和 `ssl_ocsp`——代价是客户端得自己去取 OCSP 状态。

**CVE-2026-141138（MP4 模块缓冲区溢出）**

`ngx_http_mp4_module` 处理带 `start` 或 `end` 参数的特制 MP4 文件时，会在堆缓冲区末尾之外写入最多 8 字节。

这条和前面的不同：**攻击者得先能把一个自己构造的文件放到服务器上**。所以暴露面是允许用户上传视频的站点——用户上传、CMS 媒体库、对象存储回源都可能中招。

还有个容易误判的点：这个模块在 NGINX 上游源码里**默认不编译**，但大多数发行版打包的 NGINX 都把它编进去了。`nginx -V` 里看 `--with-http_mp4_module` 才能确认。

## 五、还有一条没有配置开关能绕

CVE-2026-137663 是丢弃请求体时的 use-after-free：当 NGINX 决定丢弃一个不需要的请求体，而此时创建了子请求，子请求会继承「正在丢弃」状态；它被 finalize 时二次丢弃请求体、二次减少引用计数，导致请求还在使用中就被释放。

能触发子请求的模块很常见：SSI、`mirror`、`auth_request`、addition 模块的 `add_before_body` / `add_after_body`。结果是 worker 崩溃。

这一条**没有配置层的 workaround**——除非把用到子请求的功能全拆掉，否则升级是唯一解法。

## 六、怎么查自己中没中

先看版本，再看实际生效的配置：

```bash
nginx -v
sudo nginx -T 2>/dev/null | grep -nE \
 'ssi on|mirror |auth_request |add_(before|after)_body|ssl_protocols|underscores_in_headers|(fastcgi|uwsgi|scgi)_pass|^\s*(root|alias) .*\$|listen .*quic|ssl_stapling|ssl_ocsp|^\s*mp4;'
```

`nginx -T` 会 dump 出完整有效配置，跨 include 目录，比逐个文件 grep 靠谱。Gixy 0.2.67 以后也有 `nginx_cves` 检查，会把版本和配置条件合起来判断，只报「既 vulnerable 又配置可达」的项。

截至 12 月 9 日，六个漏洞都还没进 CISA 的 KEV 目录，GitHub 上也没有公开 exploit 仓库，Ubuntu 和 Debian 的安全 tracker 当时还没建条目——这不代表不严重，只意味着发行版 backport 要再等一段时间。用发行版包的，别只看版本号，得确认 vendor 有没有真的把补丁合回去。

## 七、升级时最容易踩的一步

**升级后必须完整重启 NGINX，或者热替换二进制。**

`nginx -s reload` 只是重新读配置并启动新 worker，旧 master 和已经映射的二进制还在跑。安全修复在二进制里，不换 executable 等于没修。正确做法：

```bash
sudo nginx -t && sudo systemctl restart nginx
# 或者做二进制热替换（nginx -s reload 不具备这个语义）
nginx -V 2>&1   # 确认输出里的版本已经是 1.30.9 / 1.31.11
```

`nginx -V` 是最后一道确认，别省。

## 八、判断

这六个漏洞的共同点是**没有一个能脱离配置成立**。不开 HTTP/3，141135 就够不着；没开 `underscores_in_headers`，141132 就是纸面风险；不用 TLS 1.3，141128 也无从触发。

但反过来看，这几项配置恰好是当下最普遍的三类部署：PHP-FPM 配上自定义头、全站 TLS 1.3、上 HTTP/3 抢性能。所谓「特定配置」在今天的互联网上，覆盖面一点都不小。

三周三次安全发布也说明了另一件事：NGINX 这段时间的漏洞密度在上升。与其每次盯着 CVSS 分数排队，不如把 `nginx -T` 的那条 grep 做成常规巡检——知道自己开了什么，比知道别人报了什么更有用。

**升级到 1.30.9 或 1.31.11，然后完整重启**。用 PHP-FPM、TLS 1.3 和 HTTP/3 的，别拖。

## 参考链接

- NGINX 安全公告总页：https://nginx.org/en/security_advisories.html
- 官方 CHANGES（1.31.11）：https://nginx.org/en/CHANGES
- 1.30.9 发布说明与 commit 列表：https://github.com/nginx/nginx/releases/tag/release-1.30.9
- 1.31.11 发布说明：https://github.com/nginx/nginx/releases/tag/release-1.31.11
- HTTP/3 OCSP 修复 commit c8cc6db：https://github.com/nginx/nginx/commit/c8cc6db
- 逐漏洞分析与临时缓解：https://www.getpagespeed.com/server-setup/nginx/nginx-1-30-9-1-31-11-security-release
