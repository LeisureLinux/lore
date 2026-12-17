---
title: "VAUR 用 AI 审核 AUR 包：13 万包筛掉 751 个"
date: 2026-12-17
slug: vaur-ai-verified-aur-alternative
category: 技术/解读
author: FreeLAMP.com
description: "解读 It's FOSS（Sourav Rudra，2026-12-17）：Pond（基于 Arch、用 Niri Wayland 合成的发行版）的开发商 Butterfly Interaction Inc. 推出 VAUR（Verified Arch User Repository），作为 AUR 的 drop-in 替代，用 AI 在包送达前先审核。背景：6 月 AUR 有 1,500+ 包遭恶意更新，前一年还出现过带远控木马的假 Google Chrome 包；AUR 的开放性意味着任何人可上传、无人保证安全，用户被要求自己读 PKGBUILD。机制：13 万+包经 AI 审核，751 个被排除；据原文，GPT-6.3 Astra 做第一遍给 1-10 打分，>2 的交 Claude Mythos 5.2 复核——两者并用因 Astra 抓更多不安全包、Mythos 误报更少；风险更高的包即便双模型通过也需人类维护者批准。751 个里没有一个是蓄意恶意软件，但有严重安全洞：syca 替换 sudo 并留下让任意本地用户无密码拿 root 的 helper；shrike-control-center 安装后起一个以 root 运行、监听所有网卡的 web 面板。VAUR 要求包下载绑定固定修订或校验和（跟随移动分支的包是主要例外），保证审核的就是你装的代码。配置：yay 用 --aururl/--aurrpcurl --save 指向 vaur.butterfly.so 并 -Scc --aur 清缓存；paru 在 paru.conf 的 [options] 加 AurUrl 并 -Sccd --aur 清缓存。作者在 CachyOS 上用 yay 实测 fluxer-bin（Safe、严重度 2、Astra 单一审核）。判断：AI 审核是「默认安全」与「用户自审」之间的折中，但 Arch 社区 many actively avoid AI，采纳度存疑。注：模型名按原文转述，未在别处核实。"
published: true
---

# VAUR 用 AI 审核 AUR 包：13 万包筛掉 751 个

> 原文：[This New Linux Distro "Solved" The Malicious AUR Packages Problem With AI](https://itsfoss.com/news/vaur-aur-alternative/)（It's FOSS，Sourav Rudra，2026-12-17）。原文链接经 ItsFoss feed 跳转，本文抓的是跳转后的原文；文中 AI 模型名称按原文转述，未在别处核实。

6 月，Arch User Repository（AUR）有 **1,500 多个包**遭恶意更新；再往前一年，还出现过一个带远程访问木马的假 Google Chrome 包。AUR 的老问题又被称为焦点：**任何人都能上传包，没人保证它写得好或没有恶意代码**，用户被要求在安装前自己读每个构建脚本（PKGBUILD）。

现在，做 Pond（一个基于 Arch、跑 Niri Wayland 合成器的发行版）的 Butterfly Interaction Inc. 推出了 **VAUR**（Verified Arch User Repository），直接把 AUR 换成"AI 审核后再给你"的版本。

## 一、VAUR 是什么

VAUR 是 AUR 的**过滤版**——从 130,000+ 个经过 AI 审核的包里，**751 个被排除**。

审核流程据原文描述是两级：

- **第一遍**：GPT-6.3 Astra 给每个新包或更新包打 1–10 分；
- **第二遍**：分数 >2 的交 Claude Mythos 5.2 复核。

之所以两个模型都用，原文给的理由是：**Astra 抓到更多不安全包，Mythos 误报更少**——一个求召回、一个求精度。风险更高的包，即便两个模型都放行，仍需要**人类维护者批准**。

（这里要插一句：模型名 "GPT-6.3 Astra" / "Claude Mythos 5.2" 是 It's FOSS 原文所载，本文如实转述，未在别处核实其准确性。）

## 二、751 个被排除的包里有什么

有意思的是：**751 个里没有一个是蓄意植入的恶意软件**——但其中一些有严重的安全洞。原文举了两个：

- **`syca`**：替换掉 `sudo`，并留下一个 helper，让**任何本地用户无需密码就能拿到 root**；
- **`shrike-control-center`**：安装后拉起一个**以 root 运行**、监听**本机所有网络接口**的 web 面板。

这两个都不是"作者使坏"，而是"写得烂但被广泛使用"的典型——恰好是 AUR 最头疼的那类包：不是投毒，是水平参差。

VAUR 还有一条硬规则：**包里的下载必须绑定固定修订或校验和**。这样才能保证"被审核的代码 = 你装上的代码"；跟随移动分支（moving branch）的包是主要例外。

## 三、怎么用：换 AUR helper 地址即可

VAUR 的定位是 **drop-in 替代**，运行在 Arch 及其衍生版上，配置就是把 AUR helper 指向它的地址并清旧缓存。

**yay**：

```
yay --aururl https://vaur.butterfly.so --aurrpcurl https://vaur.butterfly.so/rpc --save
yay -Scc --aur
```

**paru**：在 `paru.conf` 的 `[options]` 段加 `AurUrl`：

```
sudo sed -i '/^\[options\]/a AurUrl = https://vaur.butterfly.so' /etc/paru.conf
paru -Sccd --aur
```

如果你在 `~/.config/paru/` 里有自己的 `paru.conf`，用那个路径、去掉 `sudo`。

## 四、作者的实测

作者在 **CachyOS + yay** 上试了一遍：配置后用 `yay -Pg` 确认 VAUR 地址已保存为 AUR 源；`yay -Ss ventoy-bin` 搜索结果和 yay 常规格式一致（Ventoy 的 AUR 构建 467 票，另有一个 CachyOS 仓库副本）。

安装选了 `fluxer-bin`（Fluxer 桌面客户端，一个对标 Discord 的开源聊天应用）：VAUR 页面显示 "Safe"、严重度 2、审核者是 Astra；`yay -S fluxer-bin` 走了清理构建、显示 diffs 的提示，172 MB 下载通过校验和，sudo 密码后 pacman 确认 463.56 MiB 安装，Fluxer 正常启动到登录界面。

## 五、怎么定性

VAUR 的价值主张很清楚：在"自己读每个 PKGBUILD"（AUR 的默认要求，现实里几乎没人做到）和"完全不管"（把风险交给运气）之间，插一层**默认审核**。对大多数用户，"AI 先看一遍 + 高风险人工复核 + 下载绑定校验和"确实比裸奔强——尤其对 `syca` 这种"无恶意但会把系统开个大洞"的包。

但有两个保留：

1. **采纳度存疑**。原文自己也说，Arch 社区里很多人**主动回避任何跟 AI 有关的东西**。VAUR 能不能被这些 power user 接受，取决于它证明自己有多有用，而不是技术多先进。
2. **"Solved" 这个说法要打引号**。标题说"解决了恶意包问题"，但 751 个里没有一个是蓄意恶意软件——它拦下的是低质量/不安全的包，不是针对性投毒。对后者的检测能力，这篇文章没有给出证据。

对使用方的实际建议：如果你是 Arch 系用户又对 AUR 供应链焦虑，VAUR 值得试——反正切换成本就是改个 helper 地址、清一次缓存，随时能切回去。但别把它当成"从此不用看包内容"的免死金牌。

## 参考链接

- 原文：https://itsfoss.com/news/vaur-aur-alternative/
- VAUR：https://vaur.butterfly.so/
- Pond（Niri Arch 发行版）：It's FOSS 此前报道
- AUR：https://aur.archlinux.org/
