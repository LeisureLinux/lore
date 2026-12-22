---
title: "Bluetooth 7.0 HDT：7.5 Mbps 蓝牙能串 720p 视频，规范已发布"
date: 2026-12-22
slug: bluetooth-7-0-hdt-video
category: 技术/解读
author: FreeLAMP.com
description: "Bluetooth Core Specification 7.0 于 2026-11-02 发布，核心新特性是 LE HDT PHY：把 Bluetooth LE 最大比特率从 2 Mbps 提升到 7.5 Mbps，使用 π/4 QPSK / 8PSK / 16QAM 三种相干调制 + 卷积码 + 打孔。Argenox 在伦敦 Bluetooth Summit 上用自研 Firestorm 电台和 BlueNox 协议栈演示了 720p30 H.264 视频 + 立体声音频串流（7.5 Mbps 链路）。7.0 还引入 LE Isochronous Parameter Update（动态调带宽/时延）和 Transient Application Key（免配对加密，新 Security Mode 4）。消费级产品预计 2027 年推出，CES 2027 可能公布标准化无损音频。"
published: true
---

# Bluetooth 7.0 HDT：7.5 Mbps 蓝牙能串 720p 视频，规范已发布

> 规范原文：[Bluetooth Core Specification 7.0](https://www.bluetooth.com/specifications/specs/core-specification-7-0/)（Bluetooth SIG，2026-11-02）。一手核对 [HDT 技术概览](https://www.bluetooth.com/bluetooth-high-data-throughput-technical-overview/)、[Core 7.0 特性概览](https://www.bluetooth.com/bluetooth-core-7-0-feature-overview/)、[Argenox 演示博客](https://argenox.com/blog/argenox-demonstrates-bluetooth-high-data-throughput)、[CNX Software 详细拆解](https://www.cnx-software.com/2026-12-17/bluetooth-hdt-live-video-streaming/)。

Bluetooth SIG 在 2026-11-02 发布了 **Core Specification 7.0**，核心新特性是 **LE HDT（High Data Throughput）PHY**——把 Bluetooth LE 的最大比特率从 2 Mbps 拉到 **7.5 Mbps**，翻了将近 4 倍。12 月中旬，Argenox 在伦敦 Bluetooth Summit 上用自研硬件演示了 **720p 视频串流**，这是 Bluetooth LE 第一次跑视频。

## HDT PHY：从 GFSK 到 16QAM

以前的 Bluetooth LE PHY 全部基于 **GFSK**（高斯频移键控），每个符号只编码 1 bit。HDT 引入了三种**相干调制**：

| HDT 速率 | 有效比特率 | 调制 | 每符号位数 | 编码率 | 是否必须 |
|---------|-----------|------|-----------|--------|---------|
| HDT2 | 2 Mbps | π/4 QPSK | 2 | 1/2 | 必须 |
| HDT3 | 3 Mbps | π/4 QPSK | 2 | 3/4 | 必须 |
| HDT4 | 4 Mbps | 8PSK | 3 | 2/3 | 必须 |
| HDT6 | 6 Mbps | 16QAM | 4 | 3/4 | 可选 |
| HDT7.5 | 7.5 Mbps | 16QAM | 4 | 15/16 | 可选（需先支持 HDT6） |

固定符号率 2 Msym/s（符号周期 0.5 μs），在 2.4 GHz ISM 频段，和现有 LE 共用信道。相干调制意味着收发两端做频率/相位锁定，比 GFSK 的非相干解调在同等条件下误码率更低。卷积码（1/2 码率）+ 打孔实现不同有效编码率。

**灵敏度要求**（10% BLER）：HDT2 需 ≤ -75 dBm，到 HDT7.5 降到 ≤ -62 dBm。调制阶数越高，抗噪声能力越弱——这是 16QAM 在 7.5 Mbps 下灵敏度损失 13 dB 的原因。

**EVM（误差矢量幅度）要求**：HDT2 控制头 -10 dB，HDT7.5 控制头 -22 dB。对射频前端精度要求更高。

## 协议栈怎么切到 HDT

HDT 不是自动启用的。设备之间通过 **HDT Configuration Exchange**（`LL_HDT_CONFIG_REQ` / `LL_HDT_CONFIG_RSP`）交换能力：支持哪些速率、payload window 能力、安全参数。然后走标准的 **PHY Update** 流程（扩展了 `LL_PHY_REQ` / `LL_PHY_RSP` / `LL_PHY_UPDATE_IND`），从 GFSK PHY 切到 HDT PHY。

切到 HDT 后还需要交换 **Physical Channel Address (PCA)** 信息，标识 HDT 流量在物理信道上的位置。

**自适应速率**：不是协商一个固定速率，而是协商一个**速率范围**。运行中 Controller 可以根据信道条件、实现策略和应用需求在范围内动态选速率。两个方向可以独立选不同速率。

HCI 层新增 `HCI_LE_Set_HDT_Default_Parameters`（0x00BC），Host 可以设首选 MIC 长度、首选包格式、首选 ACL 速率。

## Argenox 的 720p 演示

**硬件：** Argenox 自研的 **Firestorm** 多协议电台平台 + 逻辑电路（因为目前 Nordic / TI / Silicon Labs / Espressif 的主流 LE 控制器都不支持 HDT，只能用自研 radio）。

**软件：** Argenox 自研的 **BlueNox** 协议栈，跑在 Zephyr RTOS 上。BlueNox 目前支持 Bluetooth Classic、LE、LE Audio，正在做 Bluetooth 认证。支持 Linux / Windows / STM32F4 / 任意通过 HCI 连接 TI CC256x 控制器的 host。

**演示链路：**

```
视频文件/摄像头 → Linux SoC (H.264 编码)
  → USB → Firestorm 电台
  → Bluetooth LE (标准配对连接)
  → 切到 HDT 7.5 Mbps
  → Firestorm 电台（接收端）
  → USB → Linux SoC (解码)
  → HDMI 显示器
```

**演示参数：** 720p30 H.264 视频 + 2×128 kbps 立体声音频，7.5 Mbps 链路。Argenox 称方案支持 1080p 及以上，但更高分辨率需要更高效的编码（H.265 / AV1），因为 HDT 是 codec-agnostic 的，上限就是 7.5 Mbps。

**和 WiFi 的关系：** Argenox 没有做 WiFi 对比测试。HDT 视频串流的卖点是**设备直连**（不需要路由器/热点）、**低功耗**（适合电池供电的小设备）、**免基础设施**。

**消费级产品：** 预计 **2027 年**出现。目前没有任何芯片商公布支持 HDT 的商用 SoC。

## 7.0 的其他两个新特性

### LE Isochronous Parameter Update (IPU)

已建立的 Connected Isochronous Stream (CIS) 现在可以**动态更新参数**（带宽、时延、传输方式、调度），不需要拆掉 CIG 重建。对 LE Audio 来说，这意味着可以在通话中从单声道切到双声道、从 16kHz 切到 48kHz，不中断音频流。

### Transient Application Key (TAK)

**免配对加密。** 高层应用（比如你的 app 自己的认证协议）建立 128-bit 共享密钥，提供给 Bluetooth Host，Host 用它做 Link Layer 加密。不需要 Bluetooth 的 SMP 配对流程，不需要 bonding，不需要 Long-Term Key。

- 新增 **Security Mode 4**：加密但不配对、不绑定
- Host 在发起 Encryption Start 后**丢弃 TAK**，不保留
- 高层应用自己管理密钥生命周期
- 适用场景：一次性/临时安全连接（比如扫码连打印机、NFC 碰一下连耳机），不需要持久信任关系

## 标准化无损音频：2027 年

Bluetooth SIG 在日本东京的记者会上预告：**CES 2027（2027 年 1 月）** 将公布新一代高端无线音频标准。规格书 2027 年正式发布。

- 目标：标准化无损音频、高解析度音频、多声道环绕、空间音频
- 不再需要 Sony LDAC / Qualcomm aptX Lossless 等私有 codec
- 需要耳机/音箱和手机/平板/笔记本**两端都支持** 7.0
- 当前 LE Audio 用 LC3 codec 在 2 Mbps 下平衡音质和功耗；HDT 的 7.5 Mbps 给无损编码留出了带宽空间

另外还有一个 **HDT PHY for LE Audio** 的 Change Request（CRr00_PR，draft 状态），在 ASCS（Audio Stream Control Service）里把 HDT 作为可选 PHY 加进去。

## 和 WiFi / 专有 codec 的对比

| | Bluetooth HDT | WiFi (802.11n 2.4G) | Sony LDAC | Qualcomm aptX Lossless |
|---|---|---|---|---|
| 最大比特率 | 7.5 Mbps | ~150 Mbps | 990 kbps | ~2 Mbps (SBC 1.2x) |
| 设备直连 | 是 | 需要 AP | 是（BT） | 是（BT） |
| 功耗 | 低 | 高 | 中 | 中 |
| 标准化 | 是（BT SIG） | 是（IEEE） | 否（Sony） | 否（Qualcomm） |
| 720p 视频 | 可以（H.264） | 轻松 | 不行 | 不行 |

HDT 的 7.5 Mbps 和 WiFi 没法比吞吐，但它的优势是**功耗**和**直连**。一个耳机 + 手机的组合用 HDT 串无损音频，比开 WiFi 热点省电一个量级。

## 参考

- [Bluetooth Core Specification 7.0](https://www.bluetooth.com/specifications/specs/core-specification-7-0/)
- [HDT 技术概览](https://www.bluetooth.com/bluetooth-high-data-throughput-technical-overview/)
- [Core 7.0 特性概览](https://www.bluetooth.com/bluetooth-core-7-0-feature-overview/)
- [High Data Throughput (VSr03_PR draft)](https://www.bluetooth.com/specifications/specs/high-data-throughput/)
- [HDT PHY for LE Audio (CRr00_PR)](https://www.bluetooth.com/specifications/specs/hdt-phy-for-le-audio-crr00_pr/)
- [Argenox 演示博客](https://argenox.com/blog/argenox-demonstrates-bluetooth-high-data-throughput)
- [Argenox YouTube 演示](https://www.youtube.com/watch?v=tFcWuXdOPwE)
- [CNX Software 详细拆解](https://www.cnx-software.com/2026-12-17/bluetooth-hdt-live-video-streaming/)
- [The Verge 报道](https://www.theverge.com/tech/1056913/bluetooth-high-data-throughput-hdt-argenox-video-streaming)
- [AV Watch（日本）：CES 2027 预告](https://av.watch.impress.co.jp/docs/news/2148454.html)
- [heise：HDT 标准与音频](https://www.heise.de/en/news/Bluetooth-7-0-HDT-standard-promises-major-audio-quality-gains-11515287.html)
