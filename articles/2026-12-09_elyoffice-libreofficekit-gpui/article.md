---
title: "ElyOffice：留下 LibreOffice 引擎，换掉整套界面"
date: 2026-12-09
slug: elyoffice-libreofficekit-gpui
category: 技术/解读
author: FreeLAMP.com
original_source: "一手核对：GitHub 仓库 ELY-Open-Source/ElyOffice 的 README、docs/decisions.md（2026-10-01/03/04 的 LibreOfficeKit 补丁决策与钉版记录）、docs/compatibility.md（0.1.20 内核版本、与 Microsoft Office 网页版 30+18 份文件的交叉核对、已知限制）、docs/standing.md（上游钉版与发布门槛）、docs/gaps.md 与 GitHub Releases 0.1.19/0.1.20；媒体报道核对 MakeUseOf（Afam Onyimadu，2026-12-08 实测）、Techaeris（2026-10-09）与 Repoburst。"
description: "解读 2026 年 10 月发布的免费开源桌面办公套件 ElyOffice（GitHub ELY-Open-Source/ElyOffice，截至 2026-12-10 约 2012 stars，108 forks，MIT）：它不是 LibreOffice 分支，而是保留 LibreOfficeKit 引擎、彻底自绘界面的方案。ElyDoc/ElyTable/ElyShow 通过 LibreOfficeKit 拿到排版、公式与文件格式转换；ElyPDF 用 MuPDF + Tesseract；ElyTree 走 Git CLI；ElyMark 用 pulldown-cmark/RaTeX/mermaid-rs-renderer；界面用 Rust + GPUI（Zed 同款）自绘，按钮、菜单、侧边栏全部重做，只保留 Windows 原生文件选择器、打印对话框与密码提示。MakeUseOf 实测：同字体下页面换行、页数、表格宽度与 LibreOffice 几乎一致，打开速度没有可感知延迟。架构要点：LOK 与 MuPDF 跑在每用户独立 worker 进程，经本地 socket/命名管道 IPC，崩溃与重渲染不阻塞 UI；命令行 ely-doc/ely-table/ely-show/ely-mark 可就地编辑已打开文档，每次编辑一步撤销且不动光标；实验性 R 宏。版本约束：依赖修改版 LibreOffice 26.2.6.3 + patches/libreoffice 231 个补丁（0.1.20），原因是官方文档明确列出了 LOK 在绘制、UnoCommand 投递、样式状态、对话框、空闲任务重入、公式/目录/题注入口等方面的缺口；代价是 LibreOffice 26.8 已发布，某些上游修复不能立刻吃到。兼容性有据可查：0.1.15 内核把 30 份另存文件传 OneDrive 在 Word/Excel/PowerPoint 网页版打开，0 份报修复、30 份可编辑；另有 18 份大/怪/极限文件全部打开，含 400 行带图表、1000×1000 表格、207 页 98.7 MB 演示、12 层嵌套表格；不足是只验证「Office 认不认文件」，未逐项核对版式与公式结果。限制：无 Base/Draw、不支持宏（DOCM 仅受限模式）、无浏览器版、Linux/Windows 无 arm64、部分无障碍与字体渲染问题仍列在已知限制。判断：ElyOffice 的价值不是重新发明文档引擎，而是证明成熟引擎 + 现代原生界面可以拆开卖；能否跟上上游更新是它长期成立的关键。"
published: true
---

如果你给朋友推荐过 LibreOffice，大概听过同一句反馈：免费、开源、能打开 Word，但界面看着像上个时代。有人因此又回到付费的 Microsoft 365。

2026 年 10 月，一个叫 **ElyOffice** 的项目给了另一种答案：不重写排版引擎，也不照搬 LibreOffice 的窗口，而是把引擎留下来，界面全部用 Rust 重画。截至 12 月 10 日，仓库 **ELY-Open-Source/ElyOffice** 约 **2012 个 stars**、108 个 forks，MIT 许可。

它是怎么做到的，又为此付出了什么代价？我把仓库里的决策记录和兼容性文档翻了一遍。

## 一、页面一样，外面全不一样

MakeUseOf 的作者拿自己的文件做了实测：同一个文档在 LibreOffice 和 ElyDoc 里打开，页面看起来几乎一样。装了相同字体的情况下，**换行位置、页数、表格宽度都能对上**。

但页面以外的部分，两套东西毫无关系。

LibreOffice 的侧边栏没了，熟悉的 Format 菜单没了，一连串灰色对话框也没了。ElyOffice 的按钮、菜单和工具栏都是自己画的——用 **Rust 加 GPUI**，也就是 Zed 编辑器那套 GPU 加速 UI 框架。只保留了三个系统原生对话框：Windows 的文件选择器、打印对话框和密码提示。

这里要先把一个常见误解挡掉：**ElyOffice 不是 LibreOffice 的分支**。它不会把 LibreOffice 的 `.uno` 命令照样搬过来再加几个按钮。它是把 LibreOffice 当成一个「排版与格式转换的服务」，自己另写了一套界面和交互。

所以标题里的「留下引擎，换掉界面」不是修辞，是它的架构本身。

## 二、引擎在独立进程里

ElyOffice 把功能拆成七个应用，装在一个安装包里：

| 应用 | 干什么 | 底层引擎 |
|------|--------|----------|
| ElyDoc | DOCX / ODT 文字文档 | LibreOfficeKit |
| ElyTable | XLSX / ODS / CSV 表格 | LibreOfficeKit |
| ElyShow | PPTX / ODP 演示 | LibreOfficeKit + 系统原生媒体 |
| ElyPDF | 阅读、批注、签名、OCR | MuPDF + Tesseract |
| ElyMail | Gmail / Outlook / IMAP / POP3 | 自写 IMAP/POP3 + SQLite FTS5 |
| ElyTree | Git 图形客户端 | Git CLI |
| ElyMark | Markdown 即时渲染 | pulldown-cmark、RaTeX、mermaid-rs |

关键设计在 README 里写得很直白：**LibreOfficeKit 和 MuPDF 跑在独立的每用户 worker 进程里**，通过本地 socket 或命名管道跟界面通信。引擎崩溃、重排版、硬活儿都留在那边，主线程只负责画图。

这解释了两件事。第一，为什么它换掉整套 LibreOffice 界面还能保留文件兼容性——真正读写文件和排版的还是 LibreOffice 内核。第二，为什么它自称打开速度快：界面线程不等内核，滚动、编辑、保存时 UI 不会被拖住。

不过 MakeUseOf 的实测也给了个克制结论：作者没有掐表，日常使用中「没有感觉到影响体验的延迟」；而仓库自己的兼容文档里有更硬的数字——Windows 测试机上交替热打开 `big.docx`，ElyDoc 中位 1.10 秒，Word 也是 1.10 秒，**持平，没有更快**。这种不乱吹的写法，在我看来比「秒开」两个字可信得多。

## 三、为什么钉在 LibreOffice 26.2.6.3

这是整套方案最值得看的部分。

ElyOffice 依赖的是**修改版 LibreOffice 26.2.6.3**，0.1.20 版本带了 `patches/libreoffice` 下的 **231 个补丁**。而 LibreOffice 26.8 已经发布。为什么不跟上？

仓库的 `docs/decisions.md` 给了相当细的答案。这些补丁不是「顺手改改」，而是在补 LibreOfficeKit 作为嵌入式引擎时的真实缺口。举几个例子：

- **macOS 图块绘制**：LOK 在 macOS 上的图块绘制本身有问题，项目自己写了补丁；
- **UnoCommand 投错窗口**：`postUnoCommand` 原来发给桌面的活动框架，打开多个文档时，关掉一个之后命令可能落空，甚至落到另一个文档上——补丁改成发给本文档的框架；
- **属性状态缺失**：LOK 原本不发当前字符样式、段前段后距、页面尺寸、页边距、分栏、页眉页脚、图片环绕方式这些状态，界面侧的侧栏和属性栏根本无从同步，补丁一一补发；
- **空闲任务重入崩溃**：Aqua 后端的 `AnyInput` 用 `nextEventMatchingMask` 窥探事件时会转动 run loop，导致请求在内核空闲任务中途执行，实测出现过表格删列与排版任务交错后的段错误，约三成全量测试可复现；补丁把机制改成 worker 报告是否有待处理请求，只在顶层让出时执行；
- **目录、题注、公式没有非对话框入口**：内核里这些功能只有对话框，补丁给 `.uno:InsertMultiIndex`、`.uno:InsertCaptionDialog`、`.uno:InsertObjectStarMath` 增加了程序化参数，让自绘界面可以不弹 LibreOffice 的对话框就插入。

看完这份清单就明白：ElyOffice 不是「懒得升级」，而是它依赖的这批能力还没全部在上游稳定。代价也很实诚——**上游 26.8 的某些修复，它没法立刻拿到**。MakeUseOf 也把这一点列为这套方案的主要风险。

有意思的是，仓库还专门维护了一份「适合向上游贡献」的补丁清单。如果这些补丁真的被合并，ElyOffice 反过来会改善它想替代的那个套件。

## 四、文件兼容性有没有真凭实据

「页面看起来一样」只是肉眼印象。仓库里的 `docs/compatibility.md` 做了一件我更看重的事：**拿文件去 Microsoft Office 网页版里验**。

2026 年 11 月 10 日，项目用 0.1.15 的内核把 30 份由 Ely 内核打开后另存的文件传到 OneDrive，逐份在 Word、Excel、PowerPoint 网页版打开：

| 类型 | 份数 | 报「需要修复」或打不开 | 以编辑模式打开 |
|------|------|------------------------|----------------|
| DOCX | 10 | 0 | 10 |
| XLSX | 10 | 0 | 10 |
| PPTX | 10 | 0 | 10 |

样本不是空文件：DOCX 里有公式、修订、目录、批注、30 页带图表；XLSX 里有透视表、动态数组、2000 行折线图、1000×1000 的宽表；PPTX 里有动画、视频、207 张带图幻灯片。第二天又补了 18 份「大、怪、极限」文件，包括 400 行每行一张图的表格、12 层嵌套表格、10 万行带公式的表格——**18 份全部打开，0 份报修复或损坏**。

这里必须补一句边界：这套测试只回答「Office 认不认这份文件」，**没有逐项核对版式、字体、公式结果和动画是否一致**。作者自己也标了没核对桌面版 Office。所以别把它读成「和 Microsoft Office 完全一致」。

同样值得肯定的是文档的坦白：已知限制里直接写了屏幕阅读器在表格和演示中只能读到当前段落、Windows 上微软雅黑粗体个别字偏细、Windows 安装包未签名、Linux 和 Windows 没有 arm64 版。这种写法比一味报喜有用得多。

## 五、它到底改变了什么

ElyOffice 不是第一个给 LibreOffice 换界面的项目。2025 年 11 月，Collabora 发过桌面版 Collabora Office，界面用 JavaScript 和 CSS——和它的浏览器版同一套技术。

ElyOffice 走的是另一条路：**原生应用 + 无账号 + 离线优先**。七个应用都能断网启动，文件留在自己的文件夹里，没有强制同步；软件本身也不需要登录。每个应用可以单独更新，也可以一次装齐。

代价是砍掉了一部分传统办公套件的能力。没有 Base（数据库），没有 Draw（绘图），不支持宏——DOCM 文件只能在受限模式下打开，最多存一份副本。也没有浏览器版。如果你的工作依赖宏，这个项目现在直接出局。

MakeUseOf 作者对「一个人扛太多」有所保留，这点我同意。但他补了一句我更认同：**他更信文档而不是开发速度**，而 ElyOffice 愿意把自己的限制写清楚。翻完 `decisions.md` 和 `compatibility.md`，这个印象是成立的——从 231 个补丁的逐条理由，到「打开速度持平而未快过」这种措辞，都在说明它知道自己站在哪里。

## 六、判断

ElyOffice 最值钱的地方，不是「又一套Office」，而是它把一个长期绑在一起的东西拆开了：**文档引擎是一回事，界面是另一回事**。

LibreOffice 十几年攒下的文件格式兼容性和排版能力，被它当成一个可调用的底座；上面那层用 Rust 和 GPUI 重做，跑得像原生程序。这不是重新发明 Word，而是给老引擎换一副新壳——而且这副壳不是为了好看，是为了把侧边栏、菜单、对话框这些「旧时代交互」整个拿掉。

这条路的难点也很清楚：**界面可以自己画，引擎却必须跟住上游**。26.2.6.3 加 231 个补丁，是它当前的能力来源，也是它未来的债。能不能在 LibreOffice 继续往前走的时候把这个补丁序列维护下去，决定它是长期可选的桌面方案，还是一次漂亮的架构演示。

如果你被「界面过时」劝退过，又不想把文件交给 Microsoft 365，值得拿一份自己最复杂的文档去试——尤其是宏、公式、目录、修订这些功能密集的文件。别只看首页截图， Compatibility 文档里那些「限制」条目，才是决定是否迁移的地方。

## 参考链接

- GitHub 仓库：https://github.com/ELY-Open-Source/ElyOffice
- 官网：https://office.elygpui.com
- 决策记录：https://github.com/ELY-Open-Source/ElyOffice/blob/main/docs/decisions.md
- 兼容清单：https://github.com/ELY-Open-Source/ElyOffice/blob/main/docs/compatibility.md
- 发布页：https://github.com/ELY-Open-Source/ElyOffice/releases
- MakeUseOf 实测：https://www.makeuseof.com/this-new-office-suite-is-rethinking-libreoffice/
- Techaeris 报道：https://techaeris.com/2026/10/09/elyoffice-launches-6-native-office-apps/
