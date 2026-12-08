---
title: "Linux 7.5 把 BIG TCP 带进 IP 隧道：吞吐提升 20% 到 39%"
date: 2026-12-07
slug: linux-7-5-big-tcp-ip-tunnels
category: 技术/解读
author: FreeLAMP.com
original_source: "Haishuang Yan（中国移动）《[PATCH net-next v2 0/6] ip tunnels: Enable BIG TCP packets》补丁系列原文（2026-11-26，含逐个 commit 完整性能测试数据与根因说明）、netdev 邮件列表与 lore.kernel.org 存档、Patchew 系列页与 patchwork-bot 合并回执（2026-12-01 由 Willem de Bruijn 合入 netdev/net-next）一手核对；报道核对 Phoronix（Michael Larabel，2026-12-07）。"
description: "解读即将随 Linux 7.5 合并窗口（12 月下旬）进入主线的 BIG TCP IP 隧道支持。中国移动的 Haishuang Yan 提交六补丁系列，让 ipip、gre、gretap、sit、ip6tnl、ip6gre、ip6gretap 支持 BIG TCP 大包（此前仅 vxlan、geneve、bareudp 支持），并覆盖 FOU 与 GUE 封装——FOU/GUE 的 UDP 长度处理早在 commit 47282504ad21 已解决。实现极简：每个驱动在设备 setup 时把 tso_max_size 提升到 GSO_MAX_SIZE，与 vxlan/geneve 一致；默认 gso_max_size 与 gso_ipv4_max_size 仍保持 64KB，故不显式调整则行为不变；vti、erspan、ip6erspan 未纳入。性能实测（KVM 客机 8 vCPU、Intel Core i7-14700 宿主、veth 互联两个 netns、iperf3 TCP、每组三次各 10 秒）：ipip 97.2→130.5 Gbit/s（+36%）；gre 93.0→123.3（+37%）；gretap 106.6→127.5（+20%）；sit 98.0→129.8（+37%，因接收侧 GRO 不构建大于 64KB 的 sit 包，收益来自发送侧）；ip6tnl 83.3→112.8（+39%）。第六个补丁扩展 big_tcp_tunnels.sh 自测脚本（原覆盖 vxlan/geneve/bareudp），验证这些设备在无封装、FOU、GUE 及有无 veth tx checksum offload 下的表现。系列由 AI 编码助手辅助完成，v2 修订说明里提到 Sashiko 修正了 sit 的解释。"
published: true
---

Linux 的大包传输（BIG TCP）这件事，最近在内核里推进得挺快——先有 vxlan、geneve 支持，现在**IP 隧道全家桶也来了**。

提交这组补丁的是**中国移动的 Haishuang Yan**。整个系列已进入 net-next，排队等 **Linux 7.5 的合并窗口（12 月下旬）**。

## 一、先说什么是 BIG TCP

传统 TCP 的路径 MTU 通常是 1500 字节，这限制了单包大小，也意味着大带宽链路上需要极多的包。BIG TCP 允许更大的包（B 段）——通过更大的 TSO/GRO 报文尺寸，能换来**显著的性能提升**。

之前 Linux 只有 **vxlan、geneve** 和 bareudp 这几个 UDP 隧道支持它。而现实中最常见的那些隧道——**IPIP、GRE、SIT、ip6tnl**——统统不支持。

这组补丁就是来补这个洞的。

## 二、覆盖了哪些隧道

补丁系列的说明写得很清楚：**在 vxlan 和 geneve 之后**，本系列让 **ipip、gre、gretap、sit、ip6tnl、ip6gre、ip6gretap** 支持 BIG TCP，同时也覆盖它们的 **FOU 和 GUE 封装**。FOU 和 GUE 的 UDP 长度问题早在 commit `47282504ad21`（"udp: Support BIG TCP GSO packets where they can occur"）就已经解决了。

一共六个补丁：

1. `ipip: Enable BIG TCP packets`
2. `gre: Enable BIG TCP packets`
3. `sit: Enable BIG TCP packets`
4. `ip6_tunnel: Enable BIG TCP packets`
5. `ip6_gre: Enable BIG TCP packets`
6. `selftests: net: big_tcp_tunnels: Cover IP tunnels`

**没纳入的**：`vti`、`erspan`、`ip6erspan`（作者说明是「留着不动」）。

## 三、实现有多简单

这可能是本号写过的改动量最小的功能之一。**每个驱动补丁只改一行**——在设备 setup 时把 `tso_max_size` 提升到 `GSO_MAX_SIZE`，和 vxlan、geneve 的做法一模一样：

```c
	Bump tso_max_size up to GSO_MAX_SIZE so that the admin can use
	BIG TCP with ipip.
```

整个系列加起来：**6 个文件，143 行新增、3 行删除**——而其中 139 行还是自测脚本。真正的驱动代码改动只有 7 行。

有个细节值得注意，作者反复强调：

> 默认的 `gso_max_size` 和 `gso_ipv4_max_size` **仍然保持 64KB**，所以除非管理员显式把它们调高，**行为不会有任何变化**。

这是很地道的内核风格：**能力给你，但默认值不动**。升级内核不会突然改变你的网络行为，需要管理员主动调大那两个 sysctl 才生效。

## 四、性能数据：实测提升 20% 到 39%

作者在每个 commit 里都附了实测数据。测试环境：**KVM 客机 8 vCPU、Intel Core i7-14700 宿主、veth 互联两个 netns、iperf3 TCP、每组三次各 10 秒**。

把 `gso_max_size` 从 65536（64KB）提到 **196608（192KB）**：

| 隧道 | 64KB 时 | 192KB 时 | 提升 |
|------|---------|----------|------|
| **ipip** | 94.2 / 97.4 / **97.2** Gbit/s | 133.7 / 128.5 / **130.5** | **+36%** |
| **gre** | 92.9 / 94.2 / **93.0** | 130.6 / 128.6 / **123.3** | **+37%** |
| **gretap** | 105.5 / 106.6 / **106.6** | 124.7 / 129.7 / **127.5** | **+20%** |
| **sit** | 96.0 / 95.4 / **98.0** | 136.9 / 131.0 / **129.8** | **+37%** |
| **ip6tnl** | 93.0 / 90.8 / **83.3** | 134.8 / 123.4 / **112.8** | **+39%** |

**sit 那一行有个特别之处**，作者专门解释：

> 在接收侧，GRO **不会**构建大于 64KB 的 sit 包，所以收益来自发送侧——当底层能卸载 GSO 时。

也就是说 sit 的 +37% 是**单向**的：发送端能发大包，接收端收不到大包。这意味着对 sit 来说，收益依赖两端是否都启用相关卸载。

## 五、第六个补丁：为这些隧道补上自测

前五个是功能，第六个是**测试**。它扩展了 `big_tcp_tunnels.sh`——这个脚本原本只覆盖 vxlan、geneve 和 bareudp。

扩展后的脚本要验证 BIG TCP 包能通过这些设备，包括：
- **无封装**、**FOU**、**GUE** 三种情况；
- **有和没有** veth tx checksum offload 两种配置。

作者特别说明了 sit 的例外：**「sit 只在启用 checksum offload 的情况下检查，因为它在接收时不使用 gro_cells」**——这和上面性能数据的解释是一致的。

## 六、一个有意思的细节：这次也是 AI 辅助的

补丁系列的说明里有一句：

> **This work was done with the help of an AI coding assistant.**（这项工作是在 AI 编码助手的帮助下完成的。）

而 v2 的修订说明更具体：

> 补丁 3-5：在 changelog 里提到 GUE。
> 补丁 6：测试 sit 上的 GUE 和 IPv6 underlay 上的 GUE；模块加载不了时跳过 FOU 和 GUE；**修正 sit 的解释（Sashiko）**；为 FOU 和 GUE 打开外层 UDP 校验和（Alice）。
> 收集 Alice 对补丁 1-5 的 Reviewed-by（补丁 6 变了）。

**「修正 sit 的解释（Sashiko）」——又是 Sashiko。** 这正是本号上一篇文章里那个 Google 的 AI 审查工具：**它不只找内核漏洞，也给内核补丁提意见**。

这个细节把这周的两篇串起来了：**AI 审查工具发现漏洞、人来修、修的过程里 AI 还在旁边纠错**。

顺便说，这一系列的审阅者 Alice Mikityanska 是 Fastmail 的内核工程师——她同时为五个补丁给了 `Reviewed-by`，并且亲自上手改了补丁 6 的 FOU/GUE 外层 UDP 校验和设置。

## 七、一点判断

这组补丁本身技术含量不高，但**它的位置很有意思**。

BIG TCP 的价值在于：当你的链路 MTU 很大（比如 9000 字节的裸纤、或者新的数据中心互联）而两端操作系统都还把包限制在 1500 时，**大包能力就浪费了**。之前只有 UDP 隧道支持，意味着**大量基于 IPIP/GRE 的企业 VPN、云厂商的 overlay 网络、以及 K8s 集群间的自定义隧道，都在用小包跑大带宽**。

现在这个缺口补上了，而且补得极其克制——**7 行驱动代码，默认值不动，收益要管理员主动开启**。

三点实际建议：

**第一，这是给「知道要调 sysctl 的人」的补丁。** 默认 64KB 不变，意味着**升级内核不会自动让你变快**。想吃到这 20-39%，得自己把 `gso_max_size` 和 `gso_ipv4_max_size` 调大——而且要确保**路径上每一跳**（不只是两端）都支持，否则中间设备会把大包切碎。

**第二，注意 sit 的单向性。** 接收侧不聚合大包，意味着如果你的对端不支持，你可能只得到发送侧的好处——**不对称**。实测时两端都在同一台宿主上，真实网络里未必成立。

**第三，留意 FOU/GUE 这两个封装。** 它们是很多新型 overlay 网络（尤其是 eBPF 加速的方案）在用的，作者说它们的 UDP 长度处理早在 `47282504ad21` 就解决了，所以这次能顺带覆盖——**但前提是底层 UDP 路径已经支持 BIG TCP GSO 包**。

最后一个小观察：这组补丁的 git 版本号是 **2.43.0**（net-next 树），作者身份是 `yanhaishuang@cmss.chinamobile.com`。**运营商工程师向主线提交网络性能补丁**，这个比例正在提高——这大概也是「AI 辅助 + 更低的贡献门槛」带来的副作用之一。

## 参考链接

- 补丁系列原文：https://lore-kernel.gnuweeb.org/lkml/20261126025015.10416-5-yanhaishuang@cmss.chinamobile.com/t/
- Patchew 系列页：https://patchew.org/linux/20261124013124.3693-1-yanhaishuang@cmss.chinamobile.com/20261124013124.3693-7-yanhaishuang@cmss.chinamobile.com/
- Phoronix 报道：https://www.phoronix.com/news/IP-Tunnels-BIG-TCP-Packets
