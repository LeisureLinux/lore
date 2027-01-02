---
title: "localhost 自带无数子域名：RFC 6761 早在 2013 年就定好了"
date: 2027-01-02
slug: localhost-subdomains-rfc6761
category: 网络/标准化
author: FreeLAMP.com
original_source: "一手核对：RFC 6761《Special-Use Domain Names》（S. Cheshire / M. Krochmal，Apple Inc.，2013-02）§6.3；RFC 6265《HTTP State Management Mechanism》§8.5「Cookies do not provide isolation by port」与 §5.3 host-only cookie；RFC 4291 §2.5.3（IPv6 回环地址 ::1）；RFC 6890（127.0.0.0/8 Loopback）；Chromium 源码 net/dns/host_resolver_manager.cc（ServeLocalhost）与 net/base/url_util.cc（IsLocalHostname / IsNormalizedLocalhostTLD）；Firefox 源码 netwerk/dns/nsHostResolver.cpp（IsLoopbackHostname，bug 1220810）；WebKit bug 160504（Safari 依赖系统解析器，macOS 26 起支持 *.localhost）；MDN《Secure contexts》（potentially trustworthy origins 列表）；本机实测（2027-01-02，Debian，systemd-resolved）。"
description: "核实一篇流传的 localhost 子域名小贴士：①*.localhost 解析到回环是 RFC 6761 §6.3 定的（2013-02，Standards Track），原文对解析器是 SHOULD 而非 MUST，所以浏览器各自在解析器里硬编码——Chrome 的 ServeLocalhost 在任何 DNS 任务前返回回环，判断条件是 IsLocalHostname（localhost 或以 .localhost 结尾）；Firefox 用 IsLoopbackHostname 硬编码；Safari 走系统解析器，macOS 26 (Tahoe) 才支持 *.localhost，之前只能逐个写 /etc/hosts，官方 ASP.NET 文档也注明 Safari on macOS 不支持。②Cookie 确实不按端口隔离（RFC 6265 §8.5 原文），但 localStorage / IndexedDB / Service Worker 的作用域是 origin（scheme+host+port），端口本来就隔离——真正会串的只有 Cookie。解法：用 app.localhost 之类子域名 + host-only cookie（不写 Domain 属性），别写 Domain=.localhost。③安全上下文：http://app.localhost 属 potentially trustworthy（MDN 列表含 .localhost 后缀），可用 Service Worker / crypto.subtle / 剪贴板等受限 API，不必配 HTTPS。④冷知识核对无误：127.0.0.0/8 是 RFC 1122 / RFC 6890 登记的 Loopback，2^24 = 16,777,216 个地址（1677 万）；IPv6 回环只有 ::1/128 一个（RFC 4291 §2.5.3）。附本机实测（curl app.localhost → 127.0.0.1、绑定 127.0.0.2 可用）与落地注意事项（容器里没有 systemd-resolved 可能解析失败、/etc/hosts 不支持通配）。"
published: true
---

# localhost 自带无数子域名：RFC 6761 早在 2013 年就定好了

> 一手核对：[RFC 6761 §6.3](https://www.rfc-editor.org/rfc/rfc6761.html#section-6.3)（2013-02，Standards Track）、[RFC 6265 §8.5](https://www.rfc-editor.org/rfc/rfc6265.html#section-8.5)、Chromium `net/dns/host_resolver_manager.cc`、Firefox `netwerk/dns/nsHostResolver.cpp`、WebKit bug 160504、MDN《Secure contexts》，以及本机实测。

**一句话回答：说法基本都对，但有三处值得补一个「但是」。**

| 原说法 | 核实结果 |
|---|---|
| `app.localhost`、`a.b.c.localhost` 会解析到回环 | ✅ 对。RFC 6761 §6.3 明确覆盖 `.localhost` 下**任意层级**的名字 |
| 不是浏览器黑科技，是 2013 年的 RFC 6761 | ✅ 对。RFC 6761 发布于 **2013 年 2 月**，Standards Track；但原文对解析器用的是 **SHOULD 不是 MUST**，所以浏览器是「各自实现」 |
| Cookie 不按端口隔离 | ✅ 一字不差，RFC 6265 §8.5 原文就是这么写的 |
| 子域名 + host-only cookie 能避免冲突 | ✅ 对。但要注意 `localStorage` 之类**本来就按端口隔离**，真正会串的只有 Cookie；另外 Cookie 也不要写 `Domain=.localhost` |
| 会被视为安全上下文 | ✅ 对。MDN 的「潜在可信来源」列表里明确有 `.localhost` 后缀 |
| 127.0.0.0/8 有 1677 万个 IP；IPv6 只有 `::1` | ✅ 对。2²⁴ = 16,777,216；IPv6 回环是 `::1/128` 单个地址 |

下面逐条把原文翻出来。

## 一、RFC 6761 §6.3 到底写了什么

RFC 6761 的标题是《Special-Use Domain Names》，作者是 Apple 的 S. Cheshire 和 M. Krochmal，**2013 年 2 月**发布，类别 Standards Track。

第 6.3 节标题是「localhost. 的域名保留考虑事项」，第一句是：

> The domain "localhost." and any names falling within ".localhost." are special in the following ways:

**注意后半句「以及落在 .localhost. 之内的任何名字」——子域名是被明确覆盖的，`a.b.c.localhost` 不是特例，是规范的一部分。**

它列了 8 条注意事项，和我们有关的几条：

| 条目 | 原文要点 |
|---|---|
| 1（用户） | 用户可以把 localhost 名字当普通域名用，**可以假定 IPv4 和 IPv6 查询都会返回各自回环地址** |
| 2（应用） | 应用 MAY 把 localhost 当特殊名，也可以像普通域名一样交给解析 API |
| 3（解析 API / 库） | **SHOULD** 认作特殊名，地址查询一律返回回环地址；**不应该把 localhost 名字发给缓存 DNS 服务器** |
| 4（缓存 DNS） | **SHOULD** 直接给肯定答复（回环地址），其余查询类型直接否定；避免给根服务器增加无谓负担 |
| 7（注册局） | **MUST NOT** 把 localhost 名字当普通域名注册给任何人 |

**关键就是那个 SHOULD。** 它不是 MUST——协议在「解析器应该这么做」和「保证这么做」之间留了余地。**这就是为什么现实中 Chrome 和 Firefox 干脆自己在 DNS 解析器里写死了**（下一节），而不是指望系统解析器。

还有一条容易忽略：第 3 条说**不要把 localhost 名字送去问 DNS**。所以 `app.localhost` 不需要 DNS 记录，不需要改 `/etc/hosts`，也不需要「泛解析」——**在合规的实现里它根本不该产生网络请求**。

## 二、浏览器是怎么做的：源码在说什么

**Chrome（Chromium）**：DNS 解析入口 `HostResolverManager::ResolveHostImpl` 里有这样一段——任何 DNS 任务开始之前，先走一步 `ServeLocalhost`：

```cpp
  // Special-case localhost names, as per the recommendations in
  // https://tools.ietf.org/html/draft-west-let-localhost-be-localhost.
  std::optional<HostCache::Entry> resolved =
      ServeLocalhost(job_key.host.GetHostname(), job_key.query_types,
                     default_family_due_to_no_ipv6);
  if (resolved)
    return resolved.value();
```

它判断的依据在 `net/base/url_util.cc`：

```cpp
bool IsNormalizedLocalhostTLD(std::string_view host) {
  return base::EndsWith(host, ".localhost",
                        base::CompareCase::INSENSITIVE_ASCII);
}

bool IsLocalHostname(std::string_view host) {
  // Remove any trailing '.'.
  if (!host.empty() && *host.rbegin() == '.')
    host.remove_suffix(1);
  return base::EqualsCaseInsensitiveASCII(host, "localhost") ||
         IsNormalizedLocalhostTLD(host);
}
```

**`localhost` 或者以 `.localhost` 结尾（不区分大小写，允许末尾的点）→ 直接返回回环地址，不发 DNS 查询。**

**Firefox** 的做法同构，在 `netwerk/dns/nsHostResolver.cpp`：

```cpp
// Check if we have a localhost domain, if so hardcode to loopback
if (IS_ADDR_TYPE(type) && IsLoopbackHostname(host)) {
  ...
  RefPtr<nsHostRecord> result = InitLoopbackRecord(key, &rv);
  ...
}
```

对应 Mozilla bug 1220810（把 localhost 硬编码到回环）。

**Safari 是那个例外。** WebKit 不自己处理，交给系统解析器；WebKit bug 160504（标题大意是「localhost 子域名不工作」）从 2016 年开到 2025 年。2025-09-19 有人在里面确认：

> macOS 15.7 下 `http://foo.bar.localhost:8000` 失败；macOS 26.0 下可用。

WebKit 工程师 Alexey Proskuryakov 回复说：这项支持其实是在 WebKit 之下的系统框架层实现的。微软的 ASP.NET Core 文档也还写着：多数现代浏览器会自动把 `*.localhost` 解析到本地回环地址，但 macOS 上的 Safari 不支持这个特性。

**所以「现代浏览器通常会」这句要打个补丁：Chrome / Edge / Firefox 会，Safari 要看 macOS 版本（26 及以上才会）。** 老系统上 Safari 用户要么用 `localhost` 本身，要么去 `/etc/hosts` 里逐个写（hosts 不支持通配）。

**本机实测**（2027-01-02，Debian + systemd-resolved）：

```
$ getent ahosts app.localhost
127.0.0.1       STREAM app.localhost

$ curl -s -o /dev/null -w '%{http_code} %{remote_ip}\n' http://a.b.c.localhost:18099/
200 127.0.0.1
```

**注意这里两个名字都是直接通的**——`a.b.c.localhost` 这种三层子域也一样，和 RFC 那句「.localhost 下任意名字」一致。

**但非浏览器工具不保证。** 命令行工具走的是系统解析器：Linux 上有 `systemd-resolved` 通常没问题，**没有 systemd-resolved 的容器镜像里可能直接 `Name or service not known`**（这类实测报告不少）。Node 在 Windows 上也有解析失败的 issue。**所以 CI 容器里别假设 `*.localhost` 一定通。**

## 三、Cookie 才是真正的痛点

这是那条小贴士里最有价值的一条。**RFC 6265 §8.5 讲得很直白**：Cookie 不提供按端口的隔离——如果一个 Cookie 能被跑在某个端口上的服务读到，它同样能被跑在同一台服务器另一个端口上的服务读到（可写也是同理）。

**也就是说 Cookie 不按端口隔离。** `localhost:3000` 设的 Cookie，`localhost:8080` 也能读到、也能改。

**Cookie 的作用域只有两个维度**：域名（domain）和路径（path）。**没有端口，也没有 scheme**——`http://localhost` 和 `https://localhost` 默认共享同一份 Cookie（除非带 `Secure` 属性或 `__Host-` 前缀）。

**这里要补一个反过来的事实，免得你过度纠正：**

| 存储 | 作用域 | 按端口隔离？ |
|---|---|---|
| **Cookie** | 域名 + 路径 | ❌ **不隔离** |
| **localStorage / sessionStorage** | origin（scheme + host + port） | ✅ 隔离 |
| **IndexedDB / Cache Storage** | origin | ✅ 隔离 |
| **Service Worker 注册范围** | origin | ✅ 隔离 |

**所以「多个本地应用串登录态」的锅只该 Cookie 背。** 其余 Web 存储本来就以 origin 为界，`localhost:3000` 和 `localhost:8080` 天然互不可见。

**解法就是那条贴士说的两步：**

1. 给每个应用一个子域名：`app.localhost:3000`、`api.localhost:8080`
2. 设 **host-only cookie**——**不写 `Domain` 属性**。RFC 6265 §5.3 的规则是：设置时没有 `Domain` 属性的 Cookie，只发给「设置它的那个主机」，不会下发给子域。

两个坑：

- **千万别写 `Domain=.localhost`。** 那等于把所有子域（以及 `localhost` 本身）重新串成一份，正好抵消隔离。
- 有些后端框架会默认给 Cookie 加上父域，或者在 session 配置里写死 `cookie.domain`——**上生产前记得改成按环境变量来**。

`Set-Cookie` 对比：

```http
# ✅ 隔离：只属于 app.localhost
Set-Cookie: sid=abc123; Path=/; HttpOnly; SameSite=Lax

# ❌ 串味：Domain 会让 .localhost 下所有子域都带这份 Cookie
Set-Cookie: sid=abc123; Path=/; Domain=.localhost
```

## 四、安全上下文：http://app.localhost 也算

MDN《Secure contexts》里「潜在可信来源」那一节的列表：

- scheme 是 `https`、`wss` 或 `file`
- 主机是 `127.0.0.0/8` 或 `::1/128`
- 主机是 `localhost` 或 `localhost.`
- **主机以 `.localhost` 或 `.localhost.` 结尾**
- scheme 是浏览器认为已认证的（比如扩展用的）

**所以 `http://app.localhost:3000` 会被当成安全上下文**，不必为了用那些受限 API 去给自己签一张 HTTPS 证书。能直接用的包括：`crypto.subtle`（WebCrypto）、Clipboard API、Geolocation、Service Worker、`navigator.credentials`（WebAuthn）、WebUSB / WebSerial / WebHID 等。

**但要说清楚边界**：安全上下文是「信任这个 origin 的传输」，不等于加了 HTTPS、也不等于加了认证。另外**这条是「安全上下文」规范自己的判断，跟 RFC 6761 是两套规则**——一个是「这个域名指向哪里」，一个是「这个 origin 能不能用受限 API」，正好在 `*.localhost` 上交汇。

## 五、冷知识核对

**127.0.0.0/8 的规模**：RFC 6890 的「特殊用途 IP 地址登记表」里，`127.0.0.0/8` 登记为 Loopback，引用 RFC 1122 §3.2.1.3（分配日期 1981 年 9 月）。地址数 2²⁴ = **16,777,216**，即 1677 万——贴士里的数字是对的。

**不是只有 127.0.0.1 能用**：整个 `/8` 都是回环。本机试一下：

```
$ python3 -m http.server 18100 --bind 127.0.0.2 &
$ curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.2:18100/
200
```

**IPv6 只有 `::1`**：RFC 4291 §2.5.3 定义的回环地址就是 `0:0:0:0:0:0:0:1` 这一个，前缀 `/128`。整个 128 位地址空间里，回环只分了一个地址——IPv4 分了 1677 万个。

**为什么不对称**：IPv4 回环 `127.0.0.0/8` 是 1980 年代的历史遗产（当时地址空间宽裕、也用 `127.x.y.z` 区分不同本地服务）；IPv6 设计时一个 `::1` 就够了——想区分不同本地服务，用**端口**就行，没必要去耗地址段。

## 六、落地时的注意点

- **不用改 `/etc/hosts`**，也不用配 DNS 记录——按 RFC 6761 这些名字不该被发往 DNS。但**在非浏览器环境（容器、CI、某些运行时）里，先测一下再依赖**。
- **别把 `Domain` 写进 Cookie**；需要跨子域共享时才写，且清楚代价。
- **反代 / 生产映射**：本地用 `app.localhost`，线上对应 `app.example.com`——Cookie 的域名策略和 CORS 的 `allow_origin` 都要跟着这个子域模型写，别用「线上一个域名、本地多端口」这种两套模型。
- **框架的 host 白名单**：有些 dev server（或 OAuth 回调校验）会把「允许的 host」写死 `localhost`，加 `*.localhost` 要改配置。
- **Safari / macOS < 26**：要么退回 `localhost:port`，要么在 hosts 里逐个写死。
- **别忘了 `127.0.0.1` 和 `localhost` 是两个不同的 origin**——Cookie 也是两份。混用会带来又一种「登录态忽然没了」。

## 七、一句话

**这条贴士的每一句都站得住**，值得记住的是它的来源：一行 RFC 条文（2013 年）加上浏览器的硬编码实现。**它不是浏览器的黑科技，而是一个早就标准化好、只是平时没人提的边角约定**——用它的成本几乎为零，却能顺手把「本地多应用 Cookie 互相覆盖」这个老问题一次解决。

---

**来源**：[RFC 6761 §6.3](https://www.rfc-editor.org/rfc/rfc6761.html#section-6.3)；[RFC 6265 §8.5](https://www.rfc-editor.org/rfc/rfc6265.html#section-8.5)；[RFC 4291 §2.5.3](https://www.rfc-editor.org/rfc/rfc4291.html#section-2.5.3)；[RFC 6890](https://www.rfc-editor.org/rfc/rfc6890.html)；Chromium `net/dns/host_resolver_manager.cc`、`net/base/url_util.cc`；Firefox `netwerk/dns/nsHostResolver.cpp`（bug 1220810）；WebKit bug 160504；MDN《Secure contexts》；本机实测 2027-01-02。
