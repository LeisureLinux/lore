---
title: "Servo 0.9：Google Docs 能加载，Speedometer 提速 55%"
date: 2026-12-11
slug: servo-0-9-gdocs-speedometer
category: 技术/解读
author: FreeLAMP.com
original_source: "Phoronix 报道（Michael Larabel，2026-12-11）＋ Servo 官方博客《Servo 0.9.0 (or November in Servo): popovers, smarter forms, and Google Docs》（2026-12-11）与 GitHub v0.9.0 Release notes（2026-12-11）。"
description: "解读 Rust 浏览器引擎 Servo 0.9.0（收录 11 月 585 次提交、67 位贡献者）：Google Docs 在开启实验 web platform features 后能加载（关键修复是基础的 PerformanceResourceTiming.workerStart）；Speedometer 3.1 从 0.6.0 的 7.66 提到 11.84（+55%），单轮 10.65s 降到 2.68s，平均内存 2833MB 降到 1063MB、峰值 4883MB 降到 1255MB；popover 属性全套（light dismiss、Esc 关闭、modal 阻塞、::backdrop）、:user-valid/:user-invalid/:required/:in-range 等表单伪类、focus ring 默认改用 :focus-visible、CSS random() 函数、align-content 扩展到块容器与表格单元、text-underline-offset、dominant-baseline 部分支持、@property 注册变量可在过渡中平滑动画；文本整形后端默认切到纯 Rust 的 HarfRust（本地测试与 HarfBuzz 同速）；Embedding API 继续加厚（WebDriver 导航等待、Android 软键盘自管、C API 支持外部刷新驱动做广播图形、embedder 可选 TLS 后端、磁盘 HTTP 缓存 WIP）。"
published: true
---

# Servo 0.9：Google Docs 能加载，Speedometer 提速 55%

12 月 11 日，Servo 0.9.0 发布，收录 11 月的 **585 次提交、67 位贡献者**。（Michael Larabel，[原文链接](https://www.phoronix.com/news/Servo-0.9-Released)。）我们 11 月 25 日写过 0.8（588 次提交，视频字幕 + Flutter Web 跑通），这一轮的数字密度没掉下来，但质量信号明显更"应用向"：Phoronix 标题挑的两件事——**Google Docs 能加载** 和 **Speedometer 3.1 提速 55%**——都不是小修，而是"能不能用"级别的门槛。

## 一、Google Docs 能加载：一个"能不能当日常浏览器"的分水岭

Google Docs 是 Web 应用里最"重"的那一档：大量 Web Worker、复杂的事件流、动态加载的字体和样式、深层的 iframe/组件结构。一个浏览器引擎能不能加载它，基本是**日常可用性**的试金石。

0.9 里让它跑起来的关键修复很具体：一个基础的 `PerformanceResourceTiming.workerStart`（@mrobinson，#49566）。这类"看似不起眼的基础 API 补全"往往就是卡住一个整类应用的那块短板——Docs 加载过程中依赖它做时序判断，缺了就卡死。

需要说清楚：这是**开启实验 web platform features 之后**能加载，不是默认行为。Servo 的下载页对日常使用仍有保留（别拿它登录网银），所以这个里程碑更准确的表述是：**兼容性栈向"真实办公场景"又迈了一步**，不是"可以替代 Chrome"。

## 二、Speedometer 3.1：55% 不是小数字

官方博客给了同机器（同一台笔记本）的纵向对比：

| 版本 | 分数 | 单轮耗时 |
|------|------|---------|
| 0.6.0（9 月） | 7.66 | 10.65 s |
| 0.9.0（12 月） | 11.84 | 2.68 s |

**分数 +55%，单轮耗时约 4 倍**。这不是单点优化，是几个月持续性能工作的累计：跨文档共享、`matches` / `querySelector` 解析结果缓存、修复多图片页面上 selector 缓存无界增长（曾经能涨到 GB 级）等。

内存是另一条更硬的线：平均 2833 MB → 1063 MB，峰值 4883 MB → 1255 MB。对一个"还在 tech demo 阶段的引擎"，**峰值内存砍掉 74%** 这个数字比跑分更有说服力——它说明底层（layout list、样式、selector 缓存、文档间状态）真的在收敛，而不是靠堆内存把应用撑起来。

## 三、UI 层：popover 全套 + 表单伪类 + focus ring 修正

0.9 的 UI 层是"把标准里最常用但最容易被忽略的几块补齐"：

- **popover 属性全套**（#49432 / #49611 / #49640 / #49975 / #50044 / #50148）：菜单、tooltip 这类东西以前必须自己写 JS，现在原生支持。light dismiss（点外部关闭）、Esc 关闭、modal 对话框阻塞页面其余部分、`::backdrop` 可样式化背景遮罩。
- **表单验证伪类**（#49512 / #49509 / #49505 / #49767）：`:user-valid`、`:user-invalid`、`:required`、`:optional`、`:in-range`、`:out-of-range`、`:default` 全部可用。`<input>` 的 `showPicker()` 也接上了（#50032），`<datalist>` 这类组合件第一次能完整工作。
- **focus ring 默认改用 `:focus-visible`**（#49423 / #50178）：只在键盘导航时显示焦点圈，鼠标点击不再到处一圈——这是 Chromium 用户早已习惯、其他引擎长期缺失的细节。
- **`:focus-within`**（#49440）：父级随子级聚焦而变样式，表单卡片高亮这类需求的标准做法。

## 四、CSS：random() 与一批"标准里早就该有"的能力

- **`random()` 函数**（@Loirooriol，#49830）：CSS 原生的伪随机，以前只能用 JS 或 ``var(--x)`` 模拟。
- **`align-content` 扩展到块容器与表格单元**（#49749 / #49862）：垂直居中内容这个高频需求，以前只能在 flex/grid 容器上做。
- **`text-underline-offset`**（#49158 / #50015）：下划线与文字的间距，可读性细节。
- **`dominant-baseline` 部分支持**（#50196）：`auto` / `text-top` / `text-bottom` / `middle`，SVG 文本对齐的关键。
- **`@property` 注册变量可平滑动画**：过渡和动画里注册过的自定义属性不再跳变。
- **RTL 页面修复**：滚动从右侧开始、列表缩进正确。

## 五、给嵌入者：这才是 Servo 的主线

Servo 的价值定位始终是"应用里嵌一个 Web 引擎"，0.9 在 embedding 这条线上继续加厚：

- **WebDriver 导航等待更可靠**（#49817 / #49977 / #50006 / #50039 / #50150 / #50183）：history 回退、脚本触发的导航、新窗口，等待不再漏。
- **Android 库自管软键盘**（#49494 / #50087 / #50108 / #50287）：加载状态、标题、URL 更新变成简单回调。
- **文本整形后端默认切到 HarfRust**（#50059 / #38707 / #50194）：纯 Rust 移植的 HarfBuzz，本地测试与原版同速，HarfBuzz 仍可通过 Cargo feature 选回。
- **`inputmode` 支持**（#50071 / #50244）：文本框可以请求数字/邮箱等软键盘。
- **IME 文本可直接提交**（#49400）：修复 OpenHarmony 上 v0.8.0 断掉的 IME 输入。
- **磁盘 HTTP 缓存（WIP）**（#49033）：embedder 可开启，servoshell 桌面版退出时落盘、OpenHarmony 退后台时落盘。
- **C API 支持外部刷新驱动**（#49403）：embedder 可以自带刷新时序，**做广播图形**这种场景第一次可行。
- **embedder 可禁用 aws-lc-rs、自选 TLS 后端**（#49693）。

OpenHarmony 的支持在这一轮继续加码（HAP 包、IME、退后台缓存），这条线值得单独留意——它是 Servo 在 Android/iOS 之外第三个移动端落点。

## 六、怎么定性

0.8 是"588 次提交 + Flutter 跑通"，0.9 是"585 次提交 + Google Docs 能加载 + 内存峰值砍 74%“。两件事放在一起看：Servo 的月度节奏稳住了（每月 580+ 提交、60+ 贡献者），并且**从"能不能跑 Flutter 这种 Canvas 应用"推进到了"能不能跑 Google Docs 这种真实办公应用"**。

Speedometer 3.1 的 55% 提升和内存峰值 74% 下降，是 0.9 里最容易被低估的两条——它们说明 Servo 的底层（layout、样式、selector 缓存、跨文档状态）真的在工程化收敛，而不是靠"加功能"堆数字。

离"可用的 CEF 替代品"仍有距离（官方下载页仍提示别登录网银，GitHub 上仍标注 tech demo），但"第二个选择"这个定位在 0.9 之后，**第一次有了可量化的支撑**：不是"它在开发"，而是"它的跑分和内存数据已经能拿出来比"。

## 参考链接

- Phoronix 原文：https://www.phoronix.com/news/Servo-0.9-Released
- Servo 官方博客《Servo 0.9.0 (or November in Servo)》：https://servo.org/blog/2026/12/11/servo-0.9.0-release/
- GitHub v0.9.0 Release：https://github.com/servo/servo/releases/tag/v0.9.0
- 我们 11-25 的 0.8 解读：https://freelamp.com/articles/2026-11-25_servo-0-8-october-2026-video-captions-flutter/
