---
title: "Linux 7.4 网络栈：BIG TCP 混合路径提速 3 倍，pacing 卸载进网卡"
date: 2026-12-22
slug: linux-7-4-networking-tcp-pacing-roccet
category: 技术/解读
author: FreeLAMP.com
original_source: "一手核对：Paolo Abeni《[GIT PULL] Networking for 7.4》（2026-10-22，netdev/net-next tag net-next-7.4）完整变更清单；Phoronix《Linux 7.4 Networking Brings Hardware Pacing Offload, New Drivers & More Performance》（Michael Larabel，2026-10-29）；Network World《Linux 7.4 boosts TCP performance and advances network hardware offload》（Sean Michael Kerner，2026-12-18/21）；TCP ROCCET 补丁 v3 cover letter（Tim Fuechsel / Lukas Prause，lkml.iu.edu 存档，2026-06-03）与 WONS 2026 论文《TCP ROCCET: An RTT-Oriented CUBIC Congestion Control Extension for 5G and Beyond Networks》（arXiv 2510.25281）。"
description: "解读 Linux 7.4 网络栈的五项关键变化。① BIG TCP 混合路径重分段：SmartX 王展的补丁把超大 GSO 批次切成适配下一跳设备上限的较小 GSO 包，而不是打散成 MSS 大小的裸段——虚拟化路径实测 IPv4 15.85→52.62 Gbps、IPv6 15.78→51.93 Gbps（约 3.3 倍），pull request 口径为最高 +70%。② 硬件 pacing 卸载：新增 rtnetlink 属性 pacing_offload，与 sch_fq 集成，Google 的 Willem de Bruijn 主导、idpf 驱动首发，把发包时序交给网卡/SmartNIC；默认不开，需硬件与固件支持。③ bridge VLAN 转发优化：在 FDB 条目里缓存 port-VLAN、泛洪时只看 VLAN 成员，64 字节包实测每秒转发包数 +10%、CPU 周期同幅下降（Nikolay Aleksandrov）。④ TCP ROCCET：CUBIC 变体，用 sRTT 相对最小值的 EWMA 平滑变化率（srRTT）+ 5 RTT 窗口内 ACK 到达率两个指标判断是在填缓冲还是在提吞吐；LAUNCH（慢启动退出）与 ORBITER（拥塞避免）两阶段；真实 5G NR 移动实测中 sRTT 优于 CUBIC，goodput 略低于 CUBIC（CUBIC 靠灌满 RLC 缓冲拿高 goodput），延迟接近 BBRv3。⑤ br_netfilter 在 user namespace 里被禁用、计划 2027 移除——Florian Westphal 的原话是 bug 太多，官方建议改用 nftables；rootless 容器与依赖 iptables 过滤桥接流量的企业要注意。另有 Meta 二代自研网卡 mpnic、Nebula Matrix NIX 骨架驱动、fbnic 支持大 io_uring 零拷贝 RX、mana 加 BQL、RSS key 生成改进等。"
published: true
---

# Linux 7.4 网络栈：BIG TCP 混合路径提速 3 倍，pacing 卸载进网卡

> 一手核对：[Paolo Abeni《[GIT PULL] Networking for 7.4》](https://lists.openwall.net/linux-kernel/2026/10/22/1687)（2026-10-22，tag `net-next-7.4`）、[Phoronix 报道](https://www.phoronix.com/news/Linux-7.4-Networking)（Michael Larabel，2026-10-29）、[Network World 报道](https://www.networkworld.com/article/4262743/linux-7-4-boosts-tcp-performance-and-advances-network-hardware-offload.html)（Sean Michael Kerner，2026-12-18）、[TCP ROCCET 补丁 v3 cover letter](https://lkml.iu.edu/2606.0/05467.html)（Tim Fuechsel / Lukas Prause，2026-06-03）与 [WONS 2026 论文](https://arxiv.org/abs/2510.25281)。

Linux 7.4 是 2026 年最后一个主要内核版本，**近 24000 个提交、约 3500 名贡献者，其中 1000 多名是新面孔**。Linus Torvalds 在 12 月 20 日的发布通告里说，最后一周被网络和 GPU 驱动更新占满了——这一周相当大，但没什么特别吓人的东西，只是「一如既往」，所以没有理由推迟 7.4 的发布。

对做网络的人来说，这一版有**五项值得单独看的变化**。下面按「对你有没有用」排序。

## 一、BIG TCP 混合路径：15.85 → 52.62 Gbps

这是本次最实用的一条，因为它修的是**虚拟化环境里天天遇到的场景**。

### 问题出在哪

BIG TCP 让内核一次处理更大的 TCP 数据块（GSO 批次），减少 CPU 开销，最终还是要切成小包发出去。

但现实是：**一条路径上不是每个网卡都支持 BIG TCP。**

SmartX 的王展在补丁里说得很直白：**BIG TCP 是按网络设备逐个协商的，所以同一条路径上 BIG TCP 和非 BIG TCP 端口可以共存。**

**之前的行为：** 当一个批次超过下一跳网卡的 TSO 上限时，内核会把它**打散成一个个 MSS 大小的裸段**——即使那张网卡完全有能力自己分段较小的批次。

结果就是：卸载能力白白丢掉了，CPU 全花在软件分段上。

### 7.4 怎么修

把符合条件的超大批次**切成能塞进下一跳设备上限的较小 GSO 包**，而不是 MSS 大小的裸段——**保留了硬件分段的能力**。

pull request 里的口径是「混合 BIG TCP / 非 BIG TCP 路径吞吐最高提升 **70%**」。王展在虚拟化路径上的实测更夸张：

| 场景（veth 虚拟网卡启用 BIG TCP，客机内未启用） | 之前 | 之后 |
|---|---|---|
| IPv4 TCP 吞吐 | 15.85 Gbps | **52.62 Gbps** |
| IPv6 TCP 吞吐 | 15.78 Gbps | **51.93 Gbps** |

**约 3.3 倍。**

### 谁该关心

- **虚拟化宿主**：veth / tap 设备开了 BIG TCP、客机没开——这正是最常见的组合
- **容器网络**：同上，CNI 的 veth 对就是典型混合路径
- **云主机之间的东西向流量**

## 二、硬件 pacing 卸载：发包时序交给网卡

### 什么是 packet pacing

pacing（节拍发送）的作用是**把包摊开发**，而不是一股脑 burst 出去打爆网络缓冲。Linux 的 `sch_fq` 调度器一直在做这件事，但**是主机 CPU 在算「什么时候该发这个包」**。

### 7.4 的变化

新增一个 rtnetlink 属性 **`pacing_offload`**，与 `sch_fq` 集成：

- 主机不再等到「包该发了」才动手
- **驱动直接把计划发送时间交给网卡**，由 NIC / SmartNIC 控制时序和间隔

这项工作是 Google 的 **Willem de Bruijn** 主导的（11 个提交），首发接进的是 Intel 的 **IDPF**（Infrastructure Data Path Function）驱动。

**两个前提：**

1. **默认不开启**
2. **需要底层网卡硬件和固件支持**

所以短期内这是给云厂商和 SmartNIC 用户准备的，不是桌面用户的开关。

## 三、bridge VLAN 转发：+10% Mpps，CPU 同幅下降

Linux bridge 是连接虚拟机及其网络的常用件。7.4 优化了 VLAN 流量的转发路径：

- **把 port-VLAN 信息直接缓存进 bridge 的 FDB（转发数据库）条目**
- 泛洪时**只考虑 VLAN 成员**

这样在标准单播转发路径上**省掉两次哈希查找**。

内核开发者 Nikolay Aleksandrov 用 **64 字节 VLAN 包**实测：**每秒转发包数约 +10%，转发消耗的 CPU 周期同幅下降。**

64 字节小包正是转发性能测试的最严苛场景——这条收益对虚拟化和 NFV 环境是实打实的。

## 四、TCP ROCCET：给蜂窝网络的 CUBIC 变体

拥塞控制在 Linux 7.0 那一版就有大改进，7.4 继续。新增 **TCP ROCCET**（RTT-Oriented CUBIC Congestion Control Extension）。

### 要解决的问题

CUBIC 在探测可用带宽时会**把网络缓冲灌满**，结果就是 bufferbloat——包在队列里排队，延迟飙升。

Tim Fuechsel 在补丁里说：

Tim Fuechsel 在补丁里说：这在**移动网络的大缓冲区**下尤其成问题。

### ROCCET 怎么判断「是在填缓冲还是在提吞吐」

它加了**两个指标**：

1. **srRTT**：sRTT（内核用 EWMA 平滑过的 RTT）相对**历史最小 sRTT** 的变化率，再做一次 EWMA 平滑
2. **ACK 到达率**：在 **5 个 RTT 的窗口**内采样，与同期累计 cwnd 之和比较

逻辑很直接：**如果 CUBIC 增大了发送速率或窗口，但 ACK 到达率没变——说明连接被瓶颈链路容量卡住了，再发只是在填缓冲。** 这时 ROCCET 降速。

### 两个阶段

- **LAUNCH**（扩展版慢启动）：ROCCET **不用 HyStart**，因为在蜂窝网络里 HyStart 会过早进入拥塞避免。它用 srRTT + ACK 到达率的组合判断退出点——100 ms 窗口内 ACK 数与累计 cwnd 之差超过 10 段、且 srRTT 超过 100%，就退出慢启动。**初始慢启动期间忽略丢包**（5G 的 L2 DRX / HARQ 重传会误报）。
- **ORBITER**（拥塞避免）：只看 srRTT。5 个 RTT 内 ACK 数偏离累计 cwnd 超过 20%，且相对 RTT 变化超过 100%，就生成 ROCCET CE 降窗。**CE 之后 100 ms 内不增不减**——因为缓冲还没排空。

### 实测结果（要诚实看）

论文和补丁的口径一致，**有好有坏**：

| 指标 | ROCCET vs CUBIC |
|---|---|
| sRTT（延迟） | **更好**——ROCCET 的 sRTT 全部低于 CUBIC 的 25% 分位 |
| goodput（吞吐） | **略低**——中位数比 CUBIC 低约 10 Mbps |
| vs BBRv3 | goodput 分布接近，延迟略优 |

**为什么 goodput 反而低？** 论文自己解释了：CUBIC 把管道灌满、RLC 缓冲从不空，所以能榨出每一分可用 goodput——**而这是 ROCCET 检测不到的**。换句话说，ROCCET 是主动放弃了「靠排队换来的吞吐」。

真实 5G NR-NSA 网络跑了 **285 次测量**（每次 20 秒、交替拥塞控制、筛掉载波带宽不足 90 MHz 的样本），结论是 ROCCET 明显改进了 CUBIC，性能至少与 BBRv3 持平。

### 怎么启用

ROCCET 是**发送端 only** 的修改，编译成独立模块（`CONFIG_TCP_CONG_ROCCET`，**默认 n**）：

```bash
# 加载后按连接启用
sysctl -w net.ipv4.tcp_congestion_control=roccet
```

**注意：这是 CUBIC 的变体，不是替代品。** 普通有线/数据中心场景继续用 CUBIC 或 BBR 就行；ROCCET 的目标场景是**大缓冲的蜂窝网络**。

## 五、br_netfilter 被判死刑：2027 移除

这条对运维影响最直接。

### 它是什么

`br_netfilter` 这个老模块让 **iptables / ip6tables 规则能作用于穿过 Linux bridge 的流量**——它把桥接包当路由包处理，从而能用 iptables 过滤和连接跟踪。

### 问题

**重新配置挂在 bridge 上的网络设备，在某些条件下会让内核崩溃。**

netfilter 开发者 Florian Westphal 的原话很不留情面：

netfilter 开发者 Florian Westphal 的原话很不留情面：**br_netfilter 的 bug 太多了**，要排上移除计划，并在 user namespace 里禁用这个功能。

### 7.4 做了什么

**在「非初始 user namespace 拥有的 network namespace」里禁用该功能**——也就是某些 **rootless 容器**部署用的那些 netns。

**完整的移除排在 2027 年。** 内核文档建议**改用 nftables**。

### 谁要提前动手

- **rootless 容器用户**：如果你的方案依赖 iptables 过滤桥接流量，升级后可能直接失效
- **企业网络**：任何靠 iptables 过滤 bridge 流量的地方，都得在 2027 年前迁到 nftables

## 其他值得一提的

来自 pull request 的清单：

**驱动：**

- **Meta 二代自研网卡 `mpnic`**（出自 Mesa 项目）——一代是 `fbnic`
- **Nebula Matrix NIX 驱动骨架**（`nbl`）首次进内核
- `fbnic`（Meta 一代）支持**大 io_uring 零拷贝 RX 缓冲区**
- **Microsoft vNIC (`mana`) 加 BQL 支持**
- nVidia/Mellanox：data direct 基础设施从 IB 移到 core，为 netdev 支持做准备；每条卸载 TC 规则占用的内存减少
- Intel `i40e`：XDP metadata 支持 RX hash 和 VLAN tag；`ice`：通过 DPLL 子系统暴露 E825 TSPLL 状态
- Qualcomm PPE 驱动支持 IPQ5424；Synopsys STMMAC 支持 RK3568 SGMII、Allwinner H616 EMAC1、UltraRISC DP1000、Qualcomm sa8255p

**核心：**

- **RSS key 生成改进**：让流分散到所有 RX 队列——之前的随机 key 可能让某些队列一直闲置
- 继续拆 `rtnl_lock` 依赖：per-netns ARP/ND 邻居表、hsr/netkit/sit/vlan/vxlan 的 RCU 保护配置与无 rtnl_lock 的 `fill_info()`
- 新增 ethtool 命令列出接口的前置端口（含 SFP  cages 和模块），用 `phy_port` 表示
- BIG TCP 支持 bareudp 隧道
- 移除 `IPV6_ADDRFORM` socket 选项，禁止有 bug 的 TCP 状态转换

**无线：** WiFi Aware 与 WiFi 8 相关工作继续推进；Realtek `rtw88` 支持 RTL8723BS（替换 staging 里那个简陋的 `rtl8723bs`）；联发科蓝牙驱动支持 MT7928、Qualcomm 蓝牙支持 QCC2072。

## 我该做什么

**升级优先级：**

| 场景 | 建议 |
|---|---|
| 虚拟化宿主 / 容器网络 | **值得升**——BIG TCP 混合路径那条是数倍级收益 |
| 云厂商 / SmartNIC | pacing offload 需要硬件+固件配合，等供应商支持 |
| rootless 容器 | **先测 br_netfilter 依赖**，升级后可能失效 |
| 企业网络（iptables 过滤桥接） | **2027 年前必须迁 nftables** |
| 蜂窝/5G 网关 | ROCCET 值得试，但注意 goodput 会略降 |

**验证 BIG TCP 是否生效：**

```bash
# 看设备的 GSO 上限（BIG TCP 设备通常远大于 64KB）
ethtool -k <iface> | grep -E 'tcp-segmentation-offload|tx-checksum'
cat /sys/class/net/<iface>/gso_max_size
```

**验证 ROCCET：**

```bash
# 需要内核编译时开了 CONFIG_TCP_CONG_ROCCET
sysctl net.ipv4.tcp_available_congestion_control   # 看有没有 roccet
```

## 参考

- [Paolo Abeni《[GIT PULL] Networking for 7.4》](https://lists.openwall.net/linux-kernel/2026/10/22/1687)（2026-10-22）
- [Phoronix：Linux 7.4 Networking Brings Hardware Pacing Offload, New Drivers & More Performance](https://www.phoronix.com/news/Linux-7.4-Networking)（Michael Larabel，2026-10-29）
- [Network World：Linux 7.4 boosts TCP performance and advances network hardware offload](https://www.networkworld.com/article/4262743/linux-7-4-boosts-tcp-performance-and-advances-network-hardware-offload.html)（Sean Michael Kerner，2026-12-18）
- [TCP ROCCET 补丁 v3 cover letter](https://lkml.iu.edu/2606.0/05467.html)（Tim Fuechsel / Lukas Prause，2026-06-03）
- [WONS 2026 论文：TCP ROCCET — An RTT-Oriented CUBIC Congestion Control Extension for 5G and Beyond Networks](https://arxiv.org/abs/2510.25281)（Lukas Prause, Mark Akselrod）
- [9to5Linux：Linux Kernel 7.4 Officially Released](https://9to5linux.com/linux-kernel-7-4-officially-released-this-is-whats-new)（Marcus Nestor，2026-12-20）
