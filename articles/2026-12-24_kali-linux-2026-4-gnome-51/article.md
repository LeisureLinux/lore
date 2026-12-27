---
title: "Kali Linux 2026.4：GNOME 51、148 个包更新与免内核无线注入"
date: 2026-12-24
slug: kali-linux-2026-4-gnome-51
category: 发行版/安全工具
author: FreeLAMP.com
original_source: "原文：[Kali Linux 2026.4 Release (Security Updates & GNOME 51)](https://www.kali.org/blog/kali-linux-2026.4-release/)（Kali 官方博客，2026-12-24）。附文中的升级命令、版本校验输出、5 个新工具的包名与 NetHunter/无线注入细节均取自该文。"
description: "Kali Linux 2026.4 于 2026-12-24 发布，官方定位「主要就是包更新」。要点：滚动发行，基于 Debian testing，安全更新全部来自 Debian（ruby3.3、libseccomp、xrdp、lightdm、nodejs、openjdk-*、php8.4、rails、nginx 等）；官方专门回应了「为什么 Kali 还没升级到最新版 X」这类机器人 bug 报告——Kali 不自行修安全漏洞，Debian 修了、进 testing、才进 Kali QA 流水线。桌面升到 GNOME 51（合成器优化、录屏减少缓冲拷贝、截图键盘精确选区、DNS 搜索域、Remote Login 支持 socket 激活的 SSH、GNOME Remote Desktop 支持智能卡重定向与 Kerberos、移除 WEP 支持、文件管理器大目录响应改善、图片查看器暴露更多元数据），顶部面板应用菜单完全重做（分类+子分类图标）。树莓派内核 6.12.34→6.12.119，DKMS 驱动（broadcom/realtek）同步更新；Kali 内核本身 7.1.5→7.2.15，共 148 个包更新。新增 5 个工具：cryptolyzer、koi、rekono、scrappy、zeditor。NetHunter 全部应用支持圆屏，TicWatch Pro 3 系列首次可通过 NetHunter Store 安装更新；Nothing Phone 3 免自定义内核实现无线注入（只重建 qca_cld3_wcn7750.ko 并以 Magisk 模块覆盖），Galaxy A13 用自定义内核实现 monitor/injection/per-frame PHY。"
published: true
---

# Kali Linux 2026.4：GNOME 51、148 个包更新与免内核无线注入

> 原文：[Kali Linux 2026.4 Release (Security Updates & GNOME 51)](https://www.kali.org/blog/kali-linux-2026.4-release/)（2026-12-24）

**官方自己给这一版的定性是：「主要就是包更新」——但拆开看，这版有两件事值得单独说。**

一件事是**安全更新的来源逻辑**，Kali 在这篇里专门写了一段回怼机器人 bug 报告；另一件事是**无线注入的两条新路线**，一个不需要自定义内核，一个需要但手法很讲究。

## 一、先把「更新从哪来」这件事说透

Kali 是**基于 Debian testing 的滚动发行版**。这一版带过来的安全更新包括：`ruby3.3`、`libseccomp`、`xrdp`、`lightdm`、`nodejs`、`openjdk-*`、`php8.4`、`rails`、`nginx`、内核等。

然后官方写了一段很有意思的话：

**最近开始收到 bug 报告问「Kali 什么时候能升到 X 版本，好修那一堆 CVE？」——很高兴有人在意，但这些 bug 报告显然是机器人写的。**

紧接着是给机器和人看的澄清：

- **Kali 的安全更新来自 Debian**。**Debian 没修的，Kali 也没有修**。
- Debian 修好并**进入 Debian testing** 之后，才进入 **Kali 的 QA 流水线**。
- 包**可能在队列里堵一段时间**，但重要安全更新会被盯着，尽快进 `kali-rolling`。
- 官方也承认「我们会漏」，所以那些 bug 报告**也不完全没用**——真发现有漏，去 bug tracker 提。

**这段是整个发布通告里最有信息量的一段**：很多人把「Kali 没升」当成 Kali 的问题，实际上它是一个**下游的下游**（Debian → Kali），**漏洞修复的时钟不在 Kali 手上**。

## 二、GNOME 51

桌面这一版上到 **GNOME 51**。官方挑出来的变化：

| 类别 | 变化 |
|---|---|
| 合成器 | 多次优化，**重负载下动画更顺** |
| 录屏 | **减少不必要的缓冲区拷贝** |
| 截图 | 支持**用键盘精确选区**——做安全评估时记录发现，这条最实用 |
| 网络 | 设置里可配置 **DNS 搜索域**；**移除对 WEP 的支持** |
| 远程 | **Remote Login 支持 socket 激活的 SSH 服务**；**GNOME Remote Desktop 新增智能卡重定向 + Kerberos 认证** |
| 文件管理器 | 大目录响应更好、选择行为改善、只读/不可访问目录视觉标记更清楚 |
| 图片查看器 | 暴露更多元数据：相机设备、软件、作者、版权 |

中间两条（**智能卡重定向 + Kerberos**、**socket 激活 SSH**）对做渗透/红队的人来说不是小改动——前者把 RDP 远程登录接进了企业认证体系，后者意味着 SSH 服务可以按需起停。

### 顶部面板的应用菜单完全重做

GNOME Shell 顶栏的应用菜单换了新布局：**每个分类和子分类都有图标**，**子分类直接显示在对应分类里面**，找工具和发现相邻工具都更容易。

**对一个自带几百个工具的发行版来说，这个改动比「动画更顺」实际得多。**

## 三、内核：树莓派 6.12.34 → 6.12.119

| 项 | 内容 |
|---|---|
| 树莓派内核 | **6.12.34 → 6.12.119**（6.12 分支最新） |
| 配套 DKMS | `broadcom` 与 `realtek` 同步更新 |
| Kali 内核整体 | **7.1.5 → 7.2.15**（`uname -v` 显示 `#1 SMP PREEMPT_DYNAMIC Kali 7.2.15-1kali1 (2026-11-03)`） |
| 本版总计 | **148 个包更新** |

**背景说明值得抄下来**：Kali 的树莓派内核**基于 Raspberry Pi OS 内核**，在上面打少量 Kali 专属补丁。**明年考虑迁到 6.18 分支**——最大的坎一如既往是**修 DKMS 驱动**（「除非我们决定放弃它们」）。

这次升级的功臣是用户 **@ReginaSomnia**：在 Kali bug tracker 上提了这个需求，之后帮着测试和修 DKMS 构建。**官方直接点了名。**

## 四、5 个新工具

| 工具 | 干什么 |
|---|---|
| `cryptolyzer` | 分析密码学协议与配置 |
| `koi` | 多会话反弹 shell 管理器 |
| `rekono` | 自动化攻击面发现 |
| `scrappy` | 从 PDF 文档里生成定向词表 |
| `zeditor` | 高性能、多人协作的代码编辑器 |

**`scrappy`（从 PDF 造词表）和 `koi`（多会话 shell 管理）是这个清单里最贴 Kali 职业习惯的两个。**

## 五、NetHunter：手表终于能用了

这一版的 NetHunter 有三块：

**1. 所有 NetHunter 应用支持圆屏。** @19flesh91 做的；@nate 补上了 **TicWatch Pro 3 上的键盘支持**。**TicWatch Pro 3 系列首次可以通过 NetHunter Store 安装和更新应用。**

**2. Wardriving 和 EvilTwin 修了 bug 并改进。**

**3. 新季度播客（Episode 4）**：@yesimxev 主持，嘉宾 Jim O'Gorman（@elwood），前 OffSec 主力之一。

### 无线注入的两条新路线（技术含量最高的部分）

**路线一：Nothing Phone 3——不改内核**

@19flesh91 **完全避开了自定义内核**：手机保留原厂 GKI 镜像和全部原厂厂商模块，**只换一个——Wi-Fi 驱动 `qca_cld3_wcn7750.ko`（qcacld-3.0，WCN7750）**。

做法：从 Nothing 公开的内核源码重建这个模块，打上 monitor mode 与注入补丁，再用 **Magisk 模块覆盖**上去。

注入的设计来自 **@Loukious**（他给 Poco F7 做的）：核心是**一个隐藏的 helper vdev，配一个 self-peer 负责发包**。但 Poco 那个预编译模块在 Nothing 原厂系统上加载不了——**符号 CRC 不一致**，所以得移植到 Nothing 的代码树上再微调。

**唯一缺点：钉死在一个固件版本上。**

**路线二：Samsung Galaxy A13（Exynos）——改内核，但很讲究**

@alpistesec 给 A13 的内部 Wi-Fi 射频加了 monitor mode、注入和 **per-frame PHY**，走自定义内核：

| 能力 | 实现 |
|---|---|
| Monitor mode | 在 SCSC 驱动上做一个 promiscuous netdev（`mon0`），映射到固件的 discovery/monitor vif |
| 调信道 | `MLME_SET_CHANNEL_REQ` |
| 注入 | 走驱动的 `SEND_FRAME`（MLME）TX 路径 |
| Per-frame PHY | 数据帧在 radiotap 里带信道、dBm、TSFT、MCS/宽度 |

**两处很干净的边界**：

- monitor mode 和注入**跑在原厂系统上，不分发任何 blob**。
- per-frame PHY 需要给三星的专有 `mx140` 固件打一个小补丁——**该补丁按设备校准因此不再分发**；改写器**只把你自己的原厂固件做 delta 修改，带哈希校验和备份**。

**这种「不重分发厂商固件，只在你自己的镜像上打差量」的处理方式，是这几年移动端安全研究里最值得抄的合规姿势。**

### 新内核列表（10 个设备）

Pixel 4a 5G（LineageOS 23.2）、Moto G 5G 2024（LineageOS 23.2）、Nothing Phone 3（Android 15）、OnePlus 9 / 9 Pro（Android 17）、OnePlus Nord N30 5G（crDroid 12）、Poco X3 Pro（LineageOS 22.2）、Realme C3 / Narzo 10A（Android 13）、Galaxy A04e（Android 14）、Galaxy A13（Android 14）、Galaxy A70（LineageOS 20）。

## 六、文档更新与致谢

文档与工具文档的更新：**Installing NetHunter on the TicWatch Pro 3**（新版）、Burp、NetExec、SharpHound、Wfuzz、WPScan、**Building Windows C# Tools and Payloads from Kali Linux**。

社区致谢：@hack-ita（帮着维护 kali.org/tools/）、Diego Saavedra（Win-KeX）。

## 七、怎么升级

```bash
sudo tee /etc/apt/sources.list.d/kali.sources << 'EOF'
Types: deb
URIs: http://http.kali.org/kali/
Suites: kali-rolling
Components: main contrib non-free non-free-firmware
Signed-By: /usr/share/keyrings/kali-archive-keyring.gpg
EOF

sudo apt update && sudo apt -y full-upgrade
cp -vrbi /etc/skel/. ~/
[ -f /var/run/reboot-required ] && sudo reboot -f
```

校验：

```bash
grep VERSION /etc/os-release
# VERSION="2026.4"
uname -v
# #1 SMP PREEMPT_DYNAMIC Kali 7.2.15-1kali1 (2026-11-03)
```

官方还提醒：等不及的可以用 **weekly 镜像**（每周自动构建），但**那是自动化构建、没走过标准发布镜像的 QA**——欢迎提 bug 报告。

## 参考

- 原文：[Kali Linux 2026.4 Release (Security Updates & GNOME 51)](https://www.kali.org/blog/kali-linux-2026.4-release/)（2026-12-24）
- GNOME 51 官方发布公告（文中引用）
- NetHunter 无线注入两个方案的技术链接（原文内嵌）
