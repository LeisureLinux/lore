---
title: "Linux CVE-2026-157642：IPv6 分片让防火墙读错端口"
date: 2026-12-29
slug: linux-ipv6-bunkerbuster-firewall-bypass
category: 安全/内核漏洞
author: FreeLAMP.com
original_source: "一手核对：Ikotas Labs 公告（日文 https://ikotaslabs.com/news/2026-12-28/ ，英文 https://ikotaslabs.com/en/news/2026-12-28 ，2026-12-28）；CVE 记录 CVE-2026-157642（cveawg API，标题「netfilter: nf_conntrack_reasm: do not set transport header to fragment header」）；主线修复提交 e048a66805d8（作者 Pablo Neira Ayuso，Pablo Neira Ayuso 署名，Reported-by: Ryosuke Iwahashi）；linux-cve-announce 2026-12-22 公告（受影响/修复版本表）；Ubuntu CVE 页面（优先级 Medium，2026-12-22 发布 / 12-27 更新）。"
description: "2026-12-28 日本 Ikotas Labs 披露 Linux 内核 IPv6 漏洞 BunkerBuster（CVE-2026-157642）：net/ipv6/netfilter/nf_conntrack_reasm.c 中 nf_ct_frag6_reasm() 在重组 IPv6 分片后把 transport_header 重置成分片头的位置，一旦分片头前面还有 IPv6 扩展头，套接字层的传输层偏移就错位——防火墙（ip6tables/nftables 的 conntrack 路径）按错误偏移读到的端口与 TCP 栈最终读到的真实端口不是同一个，攻击者构造分片 + 扩展头让防火墙以为命中了允许的流量，而端口实际被规则 drop 的服务仍能收到连接。3.13（2014 年，commit 6aafeef03b9d）引入，潜伏约 12 年。Ikotas Labs 在 Ubuntu 24.04 LTS 与 Arch Linux 上、从公网 IPv6 复现：ip6tables 显式 drop 到 2222 端口（OpenSSH）的 TCP，直连超时，走 BunkerBuster 则拿到 SSH 版本串、完成密码登录并执行 id（uid=1001）。修复提交 e048a66805d8 改为不再在分片阶段设置 transport header，重组去掉 frag_hdr 后若 transport_header 曾被设置且指向 memmove 区域则按 sizeof(struct frag_hdr) 调整，并顺带修正 CHECKSUM_COMPLETE 的校验长度。已修复版本 6.6.166 / 6.12.123 / 6.18.69 / 7.3.10 / 7.4；Ubuntu 定级 Medium。服务自身认证仍生效，风险主要落在「靠防火墙隔离、认证薄弱或只允许内网访问」的服务上。"
published: true
---

# Linux CVE-2026-157642：IPv6 分片让防火墙读错端口

> 一手核对：[Ikotas Labs 公告（EN）](https://ikotaslabs.com/en/news/2026-12-28)（2026-12-28）、[CVE-2026-157642 记录](https://www.cve.org/CVERecord?id=CVE-2026-157642)、主线修复提交 [`e048a66805d8`](https://github.com/torvalds/linux/commit/e048a66805d89abb1694a6cdb3353a0ec2322792)、[linux-cve-announce 公告](https://lists.openwall.net/linux-cve-announce/2026/12/22/533)。

**防火墙和你自己内核的 TCP 栈，从同一个包的两个不同位置读了「端口」。于是防火墙以为它放行了正常流量，TCP 栈拿到的是被它挡住的那个端口。**

日本安全公司 **Ikotas Labs** 把这个漏洞命名为 **BunkerBuster**，编号 **CVE-2026-157642**，**12 月 28 日公开**。

## 一、漏洞在哪：一个「把传输层指针拨回到分片头」的赋值

出问题的函数是 `net/ipv6/netfilter/nf_conntrack_reasm.c` 里的 `nf_ct_frag6_reasm()` —— **netfilter 的 IPv6 分片重组**。

提交说明只有三句话，但每句都指着要害：

> `nf_ct_frag6_reasm()` **把 transport header 重置成分片头**，这在 **IPv6 扩展头位于分片头之前**时会让整个栈对不上号。

问题就出在那句 `skb_reset_transport_header(skb)`：**重组完成后，内核让 `transport_header` 指向分片头（frag header），而不是真正的 L4 头。**

**在没有扩展头的时候，这没影响**（分片头后面就是 TCP/UDP 头）。**但 IPv6 允许在分片头之前插扩展头**——一旦插了，这个「指向分片头」的偏移就是错的：**从那个位置往后读 16 位端口，读到的是分片头里的字节，不是 TCP 头里的端口。**

## 二、为什么这就成了防火墙绕过

netfilter 判规则时，**要读 protocol 和 destination port**；它读到的正是这个错位的 `transport_header` 后面的字段。

而**包被送到真正的 TCP 栈时**，它按自己方式解析重组后的数据包，**读到的是真实的端口**。

于是出现两个「真相」：

| 谁在读 | 读到的端口 |
|---|---|
| **防火墙（conntrack 路径）** | 从错位偏移读到的、**由攻击者构造的**那个值 → 可以做成「允许通过的流量」 |
| **TCP 栈（真正的服务）** | 真实的 dest port → **被规则 drop 的那个服务** |

**结果就是公告里那句话：规则还在生效，但保护的服务被连上了。**

## 三、他们实际打成功了：从公网 IPv6 连进被 drop 的 SSH 端口

Ikotas Labs 给了 PoC 视频，环境写得很具体：

- **服务器**：Ubuntu 24.04 LTS（他们说 **Arch Linux 上也复现了**）
- **防火墙**：`ip6tables`，**允许** ICMPv6 与已有连接相关的流量，**显式 drop** 到 TCP **2222** 端口的流量（OpenSSH 在听）
- **客户端**：外部 IPv6 环境

对照结果：

| 方式 | 结果 |
|---|---|
| 直接 TCP 连接 2222 | **超时**（规则生效） |
| 走 BunkerBuster | **OpenSSH 返回了版本 banner**，随后**用密码认证登录成功**，执行 `id` → **UID 1001** |

**规则没有被改、没有被关，服务也被连上了。**

## 四、修复：别再拿分片头当传输层头

上游修复提交 [`e048a66805d8`](https://github.com/torvalds/linux/commit/e048a66805d89abb1694a6cdb3353a0ec2322792)，作者 **Pablo Neira Ayuso**（netfilter 维护者），**Reported-by: Ryosuke Iwahashi**（Ikotas Labs），提交说明里写着这个修复**「大量基于 Ryosuke Iwahashi 的补丁」**——**上游是在他们提交的补丁基础上改的。**

核心改动两处：

```diff
-	skb_network_header(skb)[fq->nhoffset] = skb_transport_header(skb)[0];
+	fhdr = (struct frag_hdr *)skb->data - 1;
+	skb_network_header(skb)[fq->nhoffset] = fhdr->nexthdr;
 	memmove(skb->head + sizeof(struct frag_hdr), skb->head, ...);
-	skb_reset_transport_header(skb);
+	/* Adjust transport_header if it points to the memmove'd area. */
+	if (skb_transport_header_was_set(skb) &&
+	    skb_transport_header(skb) < skb->data)
+		skb->transport_header += sizeof(struct frag_hdr);
```

```diff
-	skb_set_transport_header(skb, fhoff);
 	hdr = ipv6_hdr(skb);
-	fhdr = (struct frag_hdr *)skb_transport_header(skb);
+	fhdr = (struct frag_hdr *)(skb->data + fhoff);
```

**三句话总结这个 patch：**

1. **不再用分片头给 `transport_header` 赋值**（`skb_set_transport_header(skb, fhoff)` 和 `skb_reset_transport_header(skb)` 都删了）
2. 需要 `nexthdr` 时，**从 `skb->data + fhoff` 直接算**，不绕道 transport header
3. **如果 `transport_header` 本来就设过、而且指向那段被 `memmove` 挪走的区域，就按 `sizeof(struct frag_hdr)` 把它挪回去** —— 这样「原本正确」的偏移不会被破坏

顺带还修了一处校验和：`CHECKSUM_COMPLETE` 下 `csum_partial()` 的长度从 `skb_network_header_len(skb)` 换成新引入的 `unfrag_len = -skb_network_offset(skb)`。

**v2 的说明里写着这一版是「按 sashiko 的意见把 transport_header 限制在确实指向被 memmove 区域时才调整」**——也就是说这个 commit 经过了自动审查工具的反馈。

## 五、影响范围：3.13 引入，约 12 年

CVE 公告（linux-cve-announce，12-22）写的引入点是 **3.13，commit `6aafeef03b9d`（让重组后的 skb 直接穿过 netfilter，而不是原始分片 skb）**——**2014 年初的代码。**

修复版本：

| 线 | 修复版本 |
|---|---|
| 6.6 | **6.6.166** |
| 6.12 | **6.12.123** |
| 6.18 | **6.18.69** |
| 7.3 | **7.3.10** |
| 7.4 | **7.4** |

（CVE 记录里还列了两个更早已移植过的分支起点 `3.10.23` / `3.12.4`。）

**Ubuntu 的定级是 Medium**（页面标注 12-22 发布、12-27 更新）。

**触发条件（公告原话拆开）：**

1. **必须是 IPv6 分片**，**从外部送到未修复的 Linux 主机**
2. **必须由内核的 connection tracking 做重组**（就是 `nf_conntrack_reasm` 这条路）——也就是说「防火墙走 conntrack 路径」是前提
3. 暴露面**取决于防火墙允许了什么**（能命中的规则集合）
4. **服务自身的认证仍然有效**——它不是「无认证绕过」，是「网络层隔离失效」

**Ikotas Labs 在联系页里也点了同一件事**：想确认「外部到底能到达哪些服务、访问控制是不是按预期工作」，欢迎找他们做测试。

## 六、我的判断

**这个漏洞最值得学的不是「又出了个洞」，而是它的形状：两个组件对同一份数据的解析坐标不一致。**

- **防火墙规则里的 `--dport 2222` 是「网络层的承诺」**：只要这条规则在，2222 就不可达。
- **但这个承诺的实现依赖「conntrack 重组后 `transport_header` 指向哪里」。**
- **当 `transport_header` 被重置成分片头、而分片头前面还有扩展头时，这个承诺就悄悄失效了。**

**这是 2026 年一连串「双解析器失配」类漏洞的又一例**（前面是 qdisc 的类 ID、MPTCP 之外的 RSS 分片、Vim 的 modeline）。**共同点都是：安全判断用的是解析器 A，实际执行用的是解析器 B，而 A 对输入的假设比 B 窄。**

**第二条值得记的是「12 年」这个数字。** 这个 bug 是 2014 年的 `6aafeef03b9d` 带进来的——**而且它一直都在 `net/ipv6/netfilter/` 这个「几乎没人当热点看」的目录里。** 天花板不是「有没有人写过审计」，而是「**有没有人去问『这个字段在这条路径上还指向它该指的东西吗』**」。

**第三条是个现实提醒：** 这个洞**不能无认证登录**（PoC 也是走 SSH 密码认证），所以别把它吹成「一台机器被瞬间接管」。**但它的真正危险在另一边**——被防火墙挡着、**又因此被当作「安全边界」的服务**：管理端口（SSH、数据库、监控、打印机管理页），内网面板，只靠 `drop` 规则保护的那些东西。**这些场景里，「网络层隔离还有效」恰恰是你唯一的防线。**

**做三件事：**

1. **升级**到 6.6.166 / 6.12.123 / 6.18.69 / 7.3.10 / 7.4，或用发行版带 CVE-2026-157642 编号的内核更新。
2. **在升级前，如果 IPv6 不需要**：干脆别在公网面开 IPv6（`net.ipv6.conf.default.disable_ipv6=1` 之类），这是最直接的减面。
3. **复核「靠防火墙隔离」的假设**：把「只靠 drop 规则保护、自身认证又弱」的服务清单拉出来，逐个确认认证强度——**因为今天这条 drop 规则可能已经不再等于不可达。**

## 参考

- [Ikotas Labs：Ikotas Labs Discovers BunkerBuster, an IPv6 Firewall Bypass in the Linux Kernel](https://ikotaslabs.com/en/news/2026-12-28)（2026-12-28，含 PoC 视频 /news/2026-12-28/video01.mp4）
- [CVE-2026-157642 记录](https://www.cve.org/CVERecord?id=CVE-2026-157642)（标题 `netfilter: nf_conntrack_reasm: do not set transport header to fragment header`）
- 主线修复提交 [`e048a66805d8`](https://github.com/torvalds/linux/commit/e048a66805d89abb1694a6cdb3353a0ec2322792)（Pablo Neira Ayuso，Reported-by: Ryosuke Iwahashi，Fixes `6aafeef03b9d`）
- [linux-cve-announce：CVE-2026-157642](https://lists.openwall.net/linux-cve-announce/2026/12/22/533)（受影响 / 修复版本表）
- [Ubuntu：CVE-2026-157642](https://ubuntu.com/security/CVE-2026-157642)（Medium）
- Ikotas Labs 同期其他披露：RootRelic（rsyslog 提权，2026-12-28）、FakeReply（D-Bus，2002 年起，2026-12-12）、kernelCTF 第三次通关（2026-12-18）
