---
title: "Oracle VirtualBox 走向终点：整个开发团队被裁，创始人已离职"
date: 2026-12-14
slug: oracle-virtualbox-apparent-end
category: 技术/解读
author: FreeLAMP.com
original_source: "Phoronix 报道（Michael Larabel，2026-12-14）＋ Flathub 仓库内 VirtualBox 开发者 Klaus Espenlaub 的评论 ＋ LinkedIn 上多位前 Oracle VirtualBox 工程师的离职状态。"
description: "解读 Oracle VirtualBox 的终结信号：Oracle 尚未正式宣布 EOL，但多重证据指向同一方向——①Flathub 上 VirtualBox 维护者 Klaus Espenlaub 在 PR 评论里说\"你@的这些人都已经更新不了官方 VirtualBox 仓库了\"；②数小时后一个新注册的 GitHub 账号评论称\"别指望上游有任何回应，Oracle 裁掉了整个开发团队并抛弃了项目\"；③GitHub 提交活动自 9 月底（Q3 末）骤降，此后基本只有单人维护的打包库更新；④Knut St. Osmundsen——VirtualBox 自 2002 年 InnoTek 时代起的 owner 与架构师、跟随项目从 Sun 到 Oracle 共 24 年——10 月起已不在 Oracle（LinkedIn 显示其现任职于一家安全公司）；⑤负责 VirtualBox Linux 内核模块的 Oracle 工程师 Vadim G（5 年以上）11 月起离职，另有数名开发者处于 open to work 状态。背景：KVM 与开源虚拟栈的 GPU 支持已拿走 VirtualBox 多年前的差异化优势，7.2 系列只剩点版本（现 7.2.22）。Oracle 可能走向 Solaris 式的\"长期维护模式\"或直接弃坑。"
published: true
---

# Oracle VirtualBox 走向终点：整个开发团队被裁，创始人已离职

VirtualBox 的死讯还没有正式公告，但证据已经够多了。Phoronix 这篇报道的语气克制，用的是"apparent end（看似终点）"——但把所有线索摆在一起，判断只有两种：**彻底弃坑**，或 **Solaris 式的长期维护模式**。对今天还在用 VirtualBox 的人来说，两种都意味着：**该迁移了**。（Michael Larabel，[原文链接](https://www.phoronix.com/news/Oracle-VirtualBox-Apparent-End)。）

## 一、最先出事的，是那条 Flathub 评论

导火索来自一个不起眼的地方：Flathub 上有人提 PR 想加 VirtualBox 的 flatpak 包。VirtualBox 的资深开发者 **Klaus Espenlaub** 在评论里说（英文原文引用仅此一处）：

> "none of the people you pinged are able to update the official VirtualBox repository any more."

你@的这些人都**已经更新不了**官方仓库了。

这条评论本身只是一句技术事实，但它泄露的信息密度很高：**连维护 flatpak 这种周边生态的人，都已经够不到上游仓库了**——上游仓库的写权限收走了，而收走的原因，几小时后由一个新注册的 GitHub 账号补了一句：Oracle 裁掉了整个开发团队并抛弃了项目，别指望上游有任何回应。

新账号、匿名、无法核实。但结合下面的 LinkedIn 证据，这条评论的可信度不再是"孤证"。

## 二、Git 活动图：9 月底之后断崖

Phoronix 拉了两年的 GitHub 提交数据：**9 月底（Q3 末）之后，提交活动骤降**。此后基本只剩一个人，做打包库（bundled library）更新这类基础维护——没有新功能、没有重构、没有驱动更新。

一个仍在积极维护的项目，提交模式不会是这样。**"单人 + 只动打包库"是典型的"项目进入维护模式、团队已经散了"的形状。**

## 三、人员：创始人走了，内核模块负责人也走了

Phoronix 逐个查了 LinkedIn，两条关键离职：

- **Knut St. Osmundsen**——VirtualBox 自 2002 年 **InnoTek 时代**起的 owner 与架构师。他跟随这个项目走过 InnoTek → Sun → Oracle 三次归属，**干了 24 年**。10 月起不再是 Oracle 员工，现在在一家安全公司。
- **Vadim G**——Oracle 5 年以上，负责 VirtualBox 的**内核模块**（重点是 Linux 支持方向）。11 月起离职。

另有数名 VirtualBox 开发者处于 "open to work" 状态。

Osmundsen 这个人物的分量需要单独说：**他不是"一个老员工"，他是这个项目从第一天起就在的人**。InnoTek 2002 年成立时他在，Sun 2008 年收购时他在，Oracle 2010 年收购 Sun 时他还在。他走，等于这个项目**最后一位把完整历史带在身上的人**离开了。

## 四、为什么 Oracle 放弃了它

Phoronix 点得很清楚：**VirtualBox 的差异化优势已经被吃掉了**。

- 2010 年前后，VirtualBox 的核心卖点是 **免费 + 跨平台 + 比商业 VM 软件好用**，尤其是它对 GPU 直通/加速的支持在开源栈里是独一份。
- 2015 年后，**KVM + QEMU + virt-manager** 这条 Linux 原生栈成熟，GPU 直通（VFIO/mediated passthrough）在 Linux 5.x 后基本可用。
- 跨平台桌面 VM 的需求，被 **UTM（macOS/iOS）、GNS3、Vagrant（+ libvirt 后端）** 这类更专注的工具分走。

VirtualBox 7.2 系列已经很久没有功能版本，只有点版本（现 7.2.22）。对一个"没有差异化、没有新功能、只靠惯性跑"的项目，裁团队是 Oracle 最理性的选择——**留 1 个人做打包维护，比养一支团队便宜得多**。

## 五、Solaris 式结局 vs 直接弃坑

Phoronix 给了两种可能：

1. **直接弃坑**——停止所有维护，让 7.2.x 成为最后的版本系列。
2. **Solaris 式长期维护模式**——Oracle 对 Solaris 做过的事：不再开发新功能，只修安全漏洞（OpenSolaris/Illumos 社区接走开源部分），企业客户继续付费拿安全更新。

对 VirtualBox，**第二种更可能**：Oracle 的企业客户里仍有部署 VirtualBox 的场景（尤其是 Oracle Cloud 内部工具链），直接砍掉安全更新对企业客户是违约风险。最可能的终态是：**开源仓库冻结或半冻结，企业版继续拿安全补丁，新功能归零**。

## 六、对使用方的实际建议

- **生产环境**：如果你在用 VirtualBox 跑生产负载，**现在开始评估迁移**。Linux 上迁 KVM/QEMU（virt-manager / libvirt / `systemd-nspawn` 视场景），macOS 上迁 UTM 或 Apple 原生 Virtualization.framework。
- **开发环境**：Vagrant 用户把 provider 从 `virtualbox` 切到 `libvirt`（Linux）或 `hyperv`（Windows），`Vagrantfile` 基本不用改。
- **依赖 VirtualBox 内核模块的场景**（USB 直通、共享目录、guest additions 深度集成的）：这是迁移成本最高的部分。guest additions 没有开源等价物，共享目录和剪贴板共享在 KVM/QEMU 上要换 virtio + spice-vdagent 路线。
- **等待 Oracle 正式公告**：目前没有 EOL 声明。如果后续有正式公告，迁移窗口会更明确；但**不要等**——人员已经散了，安全更新的质量会随维护者减少而下降。

## 七、判断

VirtualBox 的故事，和 Solaris、和 OpenOffice、和 Oracle 手里其他"Sun 遗产"项目是同一个模式：**收购时是战略资产，十年后变成维护成本**。Knut St. Osmundsen 跟了 24 年，从 InnoTek 的小公司到 Oracle 的庞然大物，项目从前沿到惯性，他从 owner 变成"还在的最后一人"，然后在 24 年后离开。

**这不是"一个 VM 软件没了"，这是"Oracle 对 Sun 遗产的最后一轮清退"。** KVM 在 Linux 上已经赢了，Virtualization.framework 在 macOS 上已经赢了，VirtualBox 剩下的只是一块没有技术优势的存量。裁掉团队，是对存量最便宜的处理方式。

## 参考链接

- Phoronix 原文：https://www.phoronix.com/news/Oracle-VirtualBox-Apparent-End
- VirtualBox 官方 GitHub：https://github.com/VirtualBox/virtualbox（2026-10-20 随 7.2.22 发布时正式迁入 GitHub）
- KVM 替代路线参考：https://www.linux-kvm.org/page/User_Guide
- UTM（macOS/iOS）：https://macosutm.github.io/
