---
title: "Collabora Office 26.04.6.3：签名 SBOM 与本地翻译"
date: 2026-12-03
slug: collabora-office-26-04-6
category: 技术/解读
author: FreeLAMP.com
original_source: "一手核对：Collabora 官方博客《Collabora Office for Web 26.04.6.3: the presentation release》（Richard Brock，2026-12-03）、官方 26.04 Release Notes（26.04.6.3 条目，2026-12-03）、开发者博客《Machine translation in Collabora Online and Collabora Office 26.04.6》（Andras Timar，2026-11-05）全文，并对照 It's FOSS 报道（Sourav Rudra，2026-12-04）与 fossforce 等二手报道。"
description: "解读 Collabora Office for Web（原 Collabora Online）26.04.6.3 点发布：①签名 SBOM——SPDX 3.0.1 与 CycloneDX 1.6 两种格式，容器镜像 SBOM 电子签名并进公共透明日志，还带 VEX 文档记录哪些已知漏洞受影响；服务器与 Linux 包已有，Windows/macOS 安装器及 snap/flatpak 仍未。驱动来自美国 EO 14028、欧盟 CRA（2027-12 起）、德国 BSI TR-03183-2。②自托管翻译——Writer 翻译后端从只有 DeepL（且需管理员配置、文本发云 API）扩展为 provider 框架，新增 AGPL-3.0 的 LibreTranslate，官方 Dockerfile 构建时打包语言模型、容器可完全离线运行（模型经英语中转，至少两种语言）；用户在选项对话框可自配 provider，密钥只应用不上传。③服务器每打开文档内存最多降 55%（共享预加载进程的写时复制优化）。④Impress Slide Sync 预览（跨演示文稿链接式导入幻灯片、可一键同步或保留本地改动）、协作者头像定位、文本框编辑显示姓名与 Take over 接管倒计时；Writer 一键 Review Mode（自动开修订+审阅选项卡、他人收到通知）、语法检查新增法语 Grammalecte；Calc 把粘贴到空单元格记为修订、公式引用高亮、超大表格过滤更快。"
published: true
---

12 月 3 日，Collabora 发布了 **Collabora Office for Web 26.04.6.3**——浏览器版办公套件（原 Collabora Online，企业自托管）的一个点发布。

ItsFoss 的标题抓住了两条最硬的干货：**签名 SBOM** 和**可自托管的机器翻译**。但把官方博客、发布说明和开发者博客通读一遍，这一版的信息量比标题大得多——**服务器内存最多降 55%**，Impress 还拿了一个叫 Slide Sync 的新能力。

## 一、签名 SBOM：不只是「有清单」，而是「可验证的清单」

软件物料清单（SBOM）就是把产品里每个组件以机器可读的形式列出来。这版的关键不在于「有了」，而在于三个细节：

**1）两种格式。** 同时提供 **SPDX 3.0.1** 和 **CycloneDX 1.6**。

**2）容器镜像的 SBOM 是电子签名的。** 签名进入一个**公共透明日志**，任何持有 Collabora 公钥的人都能验证——这意味着清单本身可以被独立审计，而不是「我说有就有」。

**3）还带 VEX 文档。** 容器镜像附带 VEX（Vulnerability Exploitability eXchange），记录哪些已知漏洞**确实影响**、哪些**不影响**这个产品。SBOM 告诉你「里面有什么」，VEX 告诉你「这些漏洞跟我有没有关系」——后者对运维判断该不该紧急升级非常关键。

覆盖范围要说清楚：**服务器包和 Linux 包有 SBOM；Windows 和 macOS 桌面安装器还没有，snap/flatpak 包也暂缺**——官方明确说这是进行中的工作。别读成「所有平台都有了」。

推动这件事的是合规：**美国 2021 年行政令 14028**、**欧盟《网络韧性法案》(CRA) 2027 年 12 月起要求 SBOM**、**德国 BSI 指南 TR-03183-2** 规定了内容要求。供应链透明正在从「加分项」变成「入场券」。

## 二、翻译：从「只能用 DeepL」到「可完全离线」

Writer 的翻译命令原本只有一个后端 DeepL，还得管理员在服务器上配好。问题在于：**DeepL 会把文本发到它的云 API**——那些禁止把文档传给外部服务的组织，等于没有可用选项。

这版把翻译改成了 **provider 框架**：

- **新增 LibreTranslate**，一个 AGPL-3.0 许可的开源翻译服务器，基于 Argos Translate 模型；
- 官方提供 **Dockerfile**：构建时把语言模型打包进镜像，容器**可以完全不联网运行**（compose 里就跑在 collabora/code 镜像旁边的内网里）；
- 用户在**选项对话框**里就能配置自己的 provider——服务器 URL、密钥、证书校验。密钥显示为掩码占位符，只应用、不上传；管理员可以用 `allow_user_settings` 开关控制用户能否自配；
- 语言代码细节也处理了：比如繁体中文，LibreTranslate 服务端叫 `zt`，其他世界用 `zh-Hant`，客户端按服务端列表里的代码来传。

一个现实提醒：LibreTranslate 在 CPU 上翻译，长段落可能要几秒，所以超时放宽到 **30 秒**（DeepL 是 10 秒）；模型都经英语中转——两种非英语语言互译会 pivot 通过英语。

语法检查也扩充了：句子检查器现有 LanguageTool、德语 Duden，新增**法语 Grammalecte**，加上引擎内置的 Lightproof。远程检查器的 Docker Compose 示例现在都在前面加了 HTTPS。

## 三、服务器内存最多降 55%：靠「共享」而非「省着用」

官方给的数字：**每个打开的文档，服务器内存占用最多降低 55%**（厂商测试中）。

原理值得说，因为它不是常见的「优化数据结构」：**每个打开的文档跑在自己的进程里，这个进程是从一个共享的、预加载好的进程复制（fork）出来的**。通过在复制之前更聪明地预留内存，更多内存在各文档间保持共享，而不是每开一个文档就复制一份。

翻译成人话：一千个并发用户的繁忙服务器上，同样内存能塞更多文档、托管成本更低。这是为「多租户自托管」这个核心场景做的优化，很对路。

## 四、演示文稿是这版的重头戏

官方博客的副标题直接叫「the presentation release」。

**Slide Sync（预览）** 解决一个真实痛点：品牌页过期、「最新功能」还是去年的、案例数据贴错了——同一份演示文稿要经过市场、销售、法务、管理层多人编辑，到客户手里时可能已经不对了。

Slide Sync 的做法是**模块化 + 链接式**：市场维护品牌和产品页、法务维护合规措辞、销售维护案例，然后你从演示文稿导航器里「从其他演示文稿导入幻灯片」，勾选**「保持与源文件链接」**——链接的幻灯片会带一个链接标记；源文件变了，你点一下就能更新，也可以保留自己改过的版本。**没有任何东西会在未经你允许的情况下自动更新**。「保持原始设计」勾上会保留来源样式，不勾则让 Impress 尝试合并格式（可能有意外的布局）。目前是预览功能。

协作细节也补了一串：幻灯片导航器显示每位协作者所在的幻灯片和头像；文本框编辑时其他人能看到谁在编辑，这个人离开后你可以 **Take over** 接管，倒计时结束才转移，对方还可以拒绝。

Writer 新增 **Review Mode**，与「查看」「编辑」并列：选它就自动打开修订模式并切到「审阅」选项卡，接受/拒绝一键可达；有人对整篇文档开启修订时，其他协作者会收到一条提示，写明是谁开的。文档比较现在还能识别字符和段落的格式变化、表格内的编辑。**Calc** 则把粘贴到空单元格记为修订、编辑时公式引用按颜色高亮、超大表格过滤更快。

## 五、一点判断

这三个看似不相关的改动——SBOM、离线翻译、内存共享——其实指向同一件事：**Collabora 在把「主权办公套件」这条路走深。**

自托管办公套件的核心卖点从来不只是「免费」，而是**数据留在自己的服务器、供应链透明可审计、不依赖任何外部云服务**。签名 SBOM + VEX 回应的是「我怎么相信你给我的东西里没有埋雷」；离线 LibreTranslate 回应的是「我连翻译都不能发给第三方」；内存降 55% 回应的是「自建要算成本」。三者组合起来，是给政企、教育和受监管行业的完整答卷。

当然，SBOM 还没覆盖 Windows/macOS 安装器和 snap/flatpak，Slide Sync 还是预览——这条路没走完，但方向清楚。

## 参考链接

- 官方发布博客：https://www.collaboraonline.com/blog/collabora-office-for-web-26-04-presentation-release/
- 官方 26.04 发布说明：https://www.collaboraonline.com/collabora-online-26-04-release-notes/
- 机器翻译开发者博客：https://www.collaboraonline.com/blog/machine-translation-in-collabora-online-and-collabora-office-26-04-6-any-provider-your-own-settings-and-an-open-source-option/
- It's FOSS 报道：https://itsfoss.com/news/collabora-office-web-26-04-6-release/
