---
title: "Linux 内核 7.5 引入 in-kernel QUIC：19 版打磨才合入"
date: 2026-12-02
slug: linux-kernel-7-5-in-kernel-quic
category: 技术/解读
author: FreeLAMP.com
original_source: "Phoronix 报道（Michael Larabel，2026-12-01）＋ 一手核对 Xin Long 的 patch series cover letter（LWN 存档 v12/v13）、Hardware Busters 对合并与性能数据的整理、以及系列所引 RFC（9000/9001/9002/9221/9287/9368/9369）。"
description: "解读 Linux 7.5 将引入的 in-kernel QUIC 实现：Xin Long（Red Hat）的 v19 补丁系列 11-30 由网络维护者 Paolo Abeni 合入 netdev/net-next，15 个 patch、约 8600 行，首个 RFC 早在 2024 年 3 月，历 19 版评审。设计上把 TLS 1.3 握手留在 user space（经 GnuTLS/libquic，内核消费者走 net/handshake netlink 交给 tlshd 守护进程），内核接管数据包保护、流、连接 ID、路径管理（含 PLPMTUD）、包号空间、定时器与 New Reno 拥塞控制；应用得到 IPPROTO_QUIC socket，用熟悉的 socket/bind/connect/accept/sendmsg/recvmsg，并可用 ALPN 让多进程共享同一 UDP 端点。已接入 Samba（Stefan Metzmacher，客户端+服务端）、tlshd、curl（Moritz Buhl 分支 --http3-only）、httpd-portable、NetPerfMeter。性能上仍不及 TCP：100GbE、64KB 消息，9000 MTU 下 8.0 vs 11.4 Gbit/s，1500 MTU 下约 3.5 vs 10.8。模块仍标 EXPERIMENTAL，7.5 稳定版预计 2027 年 2 月底。"
published: true
---

12 月 1 日，Phoronix 报道了一个让人眼前一亮的合并：**Linux 内核要原生支持 QUIC 了**——不是用户态库，而是内核里的传输层实现，排队进入 **Linux 7.5**。

补丁作者是 **Xin Long**（Red Hat），系列标题很朴素：`net: introduce QUIC infrastructure and core subcomponents`。

## 一、19 版磨了两年半

11 月 30 日，这个系列被网络维护者 **Paolo Abeni** 合入 `netdev/net-next` 树——也就是网络子系统为下个合并窗口准备的蓄水池。

- 落地的是 **v19**，11 月 23 日提交；
- **15 个 patch**、约 **8,600 行**新代码；
- 第一次公开 RFC 发到 netdev 列表是 **2024 年 3 月**——走了两年半、十九轮评审。

按 Phoronix 的说法，7.5 合并窗口在 12 月下旬，**稳定版预计 2027 年 2 月底**发布。

## 二、为什么要放进内核

QUIC 是 2021 年 IETF 标准化的 UDP 基础协议，靠它跑的就是 HTTP/3。它在单个连接上多路复用大量流、没有 TCP 的队头阻塞、默认加密、建连更快——所以主流浏览器和 CDN 早就在用了。

但**到此前为止，Linux 上所有 QUIC 栈都在用户态**：浏览器里、Web 服务器里，或者 quiche、ngtcp2、msquic 这样的库里。

问题在于：**内核子系统用不上。** 内核里的 SMB 或 NFS 客户端，没法去借另一个进程里的用户态库。新代码给了它们一个正式的 **`IPPROTO_QUIC` socket 类型**，文件共享协议可以用相对小的改动迁到 QUIC 上。

顺带的收益是：QUIC 走标准 Socket API 语义、支持 **ALPN 分派**（让不同进程按应用协议共享同一 UDP 端点）、减少系统调用开销、为 **zero-copy**（如 `sendfile()`）和**未来加密硬件卸载**留出门。

## 三、握手留在用户态，其余交给内核

这是整个设计最值得记住的一点——**分工**：

- **TLS 1.3 握手消息的构造与解析留在 user space**，由 GnuTLS 这类库（配合 libquic）处理；
- 密钥协商完成后，**内核接管其余全部**：数据包保护（加解密）、流管理、连接 ID、路径管理（含 PLPMTUD）、包号空间、定时器、以及 **New Reno 拥塞控制**；
- 内核消费者（SMB/NFS）需要握手时，走**已有的 `net/handshake` netlink 接口**，交给 **`tlshd` 守护进程**——这套机制本来就用于内核 TLS + NFS。

保留现有 TLS 库、只把传输搬进内核，这个取舍很聪明：既复用了经过检验的密码学实现，又拿到了内核数据通路的性能与可复用性。

一个刻意的设计选择：**没有做成简单的 UDP 上层协议**。因为连接迁移和多路径需要每个 QUIC 关联有不止一个 UDP 端点，而单个 UDP socket 可能承载多条 QUIC 连接——所以把 QUIC 建模得像 TCP/SCTP（跑在 UDP 隧道上），才能让这些场景可扩展。

## 四、已经有真实用户

不是零用户起步：

- **Samba**：Stefan Metzmacher 已经把 Linux QUIC 接进 Samba，**客户端和服务端**都做了；
- **tlshd**：内核 socket 的 QUIC 握手全靠它；
- **curl**：正在把 Linux QUIC 集成进 **HTTP/3**，用 Moritz Buhl 维护的实验分支，测试命令就是 `curl --http3-only <url>`；
- **httpd-portable**：Moritz Buhl 已经跑起一个基于 Linux QUIC 的 HTTP/3 服务器，Firefox 和 curl 都能访问；
- **NetPerfMeter**：最新版支持 Linux QUIC，可做性能评估。

## 五、现在别指望打过 TCP

开发者在这点上很坦诚。他们自己的 iperf 测试（100GbE 网卡、64KB 消息）：

| MTU | 内核 QUIC | kTLS over TCP |
|-----|-----------|---------------|
| 9000 字节 | 约 **8.0 Gbit/s** | **11.4 Gbit/s** |
| 1500 字节 | 约 **3.5 Gbit/s** | **10.8 Gbit/s** |

也就是说，**MTU 越小差距越大**。现阶段集成 QUIC 的理由不是"更快"，而是**"让内核子系统和应用共享同一条 QUIC 数据通路"**——性能优化（zero-copy、加密卸载）是后续的事。

测试覆盖也说得清楚：与 ngtcp2 / quiche / msquic 的互操作、syzkaller 模糊测试、x86_64 / i386 / aarch64 / ppc64le / s390x 多架构验证。

## 六、别忘了它是 EXPERIMENTAL

Xin Long 在 cover letter 里明确写了：**"The QUIC module is currently labeled as EXPERIMENTAL."**

这意味着：

- 发行版**不太会立刻默认打开**它；
- 进 net-next 不等于进 mainline，后面还有 Linus 的合并和整个 RC 周期的测试；
- 即便 7.5 发布，还要**发行版编译时启用 + 应用真正采用**，才能到你手上。

## 七、怎么定性

这件事的意义不在"Linux 终于有 QUIC 了"（用户态早就有了），而在**QUIC 从"每个应用自带一套实现"变成"操作系统的一项基础能力"**。

这有点像当年 TCP 从用户态协议栈走进内核：一旦传输层成了 OS 的公共设施，上面才长出 socket、防火墙规则、`sendfile`、硬件卸载这一整套生态。QUIC 现在走到了同一条曲线的起点。

对开发者的实际含义：**以后做 QUIC 不必先选库，也可以选"用系统的"**。对 SMB/NFS 用户：跨 NAT 和严格防火墙的远程文件访问可能会更顺——但那要等发行版和应用都跟上。

两年半、十九版才合入——这个数字本身也是对"协议进内核有多难"的一个注脚。

## 参考资料

- Phoronix 报道：https://www.phoronix.com/news/Linux-7.5-Networking-QUIC
- Hardware Busters（含性能数据与合并细节）：https://hwbusters.com/news/linux-7-5-is-getting-a-native-in-kernel-quic-stack-after-19-revisions/
- LWN 存档的 cover letter（v13）：https://lwn.net/Articles/1077017
- LWN 存档（v12，含 use cases 全文）：https://lwn.net/Articles/1075554/
- 2024 年最初的 RFC 讨论：https://lists.openwall.net/netdev/2024/09/10/31
