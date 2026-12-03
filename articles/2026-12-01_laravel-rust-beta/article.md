---
title: "Laravel Rust Beta 发布：PHP 版没倒闭，吞吐先快了 18 倍"
date: 2026-12-01
slug: laravel-rust-beta
category: 技术/解读
author: FreeLAMP.com
original_source: "一手核对：Laravel 官方博客《Introducing Laravel Rust》《A letter to the Laravel community》《Laravel Rust: 18× the throughput of Laravel PHP》《Laravel Rust is here, and Laravel Cloud now runs your framework》（均为 2026-12-01）四篇全文，含 Taylor Otwell 致社区信、Sam Rose 基准测试方法/数据表、官方发布说明与入门命令。"
description: "解读 Laravel 2026-12-01 发布的 Laravel Rust 首个 Beta：全新开源全栈框架，基于 Axum 与 Tokio，把 Laravel 的路由、类型化验证、模型/关系、队列、工作流、邮件、广播、Inertia 等搬到 Rust，不是简单的 PHP 版移植。官方基准：同一应用在 Laravel Cloud 上峰值成功吞吐 1774 RPS 对 PHP 版 97 RPS（18 倍）；稳态 50 RPS 时 CPU 约 4% 对 52%、内存约 16M 对 134M；冷构建 3 分 01 秒对 27 秒是代价。Taylor 明确 PHP 版不进维护模式、继续周更、两边并行开发，Rust 版预计 6-8 周后稳定。"
published: true
---

12 月 1 日，Laravel 创始人 Taylor Otwell 发了一篇《Introducing Laravel Rust》，第一句话就很直白：**Laravel Rust 的第一个 Beta 发布了**。

网上的幽默说法是：PHP 主流框架发布 Rust 版本框架，等于「正式宣布 PHP 倒闭」。

但把官方四篇公告读完会发现，事实和段子之间差了整整一篇文章——**PHP 版没倒闭，而且 Taylor 亲口说它不会进维护模式**。

## 一、这不是一个「Rust 版 Laravel」的移植

先把定位说准：**Laravel Rust 是一个全新的开源全栈框架**，不是把 PHP 代码编译成 Rust，也不是给现有 Laravel 应用换一层皮。

官方的说法是：它不是盲目照搬（not a blind port），而是用 Rust 的方式「重新想象」Laravel（reimagined in idiomatic Rust）。

底层栈是 **Axum + Tokio**，整个框架从 HTTP handler、中间件、数据库查询、HTTP 客户端、Redis、队列、S3、SQS 到 WebSocket 全部异步；像 bcrypt 密码哈希和本地磁盘 I/O 这类阻塞操作，会被丢到 Tokio 的阻塞线程池里。

功能上，它把 Laravel 那套「开箱即用」搬了过来：

- 路由、中间件、会话、认证与授权
- 带类型化字段校验的 Form / JSON 输入结构体
- 模型、关系、查询构造器、迁移、分页、Redis
- 队列（支持 job 链与批次）、调度器，以及 **durable workflows**（可持续工作流）
- 邮件、通知（含 SMS 与 Slack）、事件广播与 Reverb WebSocket
- 完整 Inertia 支持（React / Vue / Svelte）
- OpenTelemetry 自动追踪、测试 fakes、并行测试

Taylor 在致社区的信里说得更满：现在 Laravel Rust 与 Laravel PHP **已接近功能对等**，剩下的小缺口会在未来几周内补齐。

## 二、为什么是现在？因为代码越来越多地不是人写的

Taylor 给出的理由，比「Rust 性能好」更值得琢磨。

他在社区信里提了一个诚实的问题：Laravel 当年是为了让**人手写代码**时感觉愉悦、 expressive、人道而创建的。但如果将来人在规模上不再手写、也不再读代码，那一个围绕「人体工学」设计的框架，位置在哪里？PHP 的位置又在哪里？

他的回答是：**语言是实现细节，Laravel 是一套哲学**——约定、强护栏、经过实战考验的开箱即用底座。这套哲学可以用 PHP 表达，也可以用 Rust 表达。

于是他花了两个月（大量使用云端 AI agent 提速）做出 Laravel Rust。官方博客里有一句更直接的话：框架是面向「人类将越来越少地在规模上手写或阅读代码」这个世界构建的——在那个世界里，**强护栏、严格的编译器、开箱即用的约定，比以往任何时候都重要**。

这也解释了那些看起来「过度设计」的特性：

**类型化验证结构体。** 请求输入必须声明「谁可以提交」（`anyone`、`authenticated` 或自定义授权函数），不声明就编译不过；handler 只会在校验通过后运行；`..input` 只填充结构体声明的字段，天然挡住批量赋值漏洞。

**编译期检查。** 数据库列名、关系、表单输入、授权检查、密钥值，都在代码上线前由编译器核对。URL 用宏从 handler 函数生成，改路径不会留下写死的字符串。

**SQL 注入在构造上被排除。** `db::query!` 宏里写的 `{active}`、`{...roles}` 看着像字符串插值，实际在编译期被展开成真正的绑定参数，列表按元素展开，结构体可展开成批量 `VALUES` 插入。

**没有隐式 N+1。** 关系不会在背后偷偷懒加载，需要用 `with` 主动声明加载什么。

**内置 agent skills。** 每个新应用都自带编码 agent 的指引，教它怎么写、怎么测试地道的 Laravel Rust 代码。

一句话：这不是「PHP 思维写成 Rust」，而是「AI 时代把护栏交给编译器」。

## 三、18 倍是怎么测出来的

官方基准由 Laravel 的 Sam Rose 完成，测了六个框架：Laravel Rust、Laravel PHP、Django、Rails、Rocket、Beego。

方法：用 k6 在 20 分钟内把负载从 1 RPS 线性拉到 2000 RPS，请求是只读的 `/api/v1/chirps` 列表（80%）和单条查询（20%）；每个框架都按自身习惯写同样的「chirps」应用；部署在 Laravel Cloud 的 Pro 4 GiB 实例配 MySQL Pro 4 GiB，k6 跑在同区域另一台 Pro 8 GiB 实例上。

结果（取「无 HTTP 失败的最佳 10 秒窗口」）：

| 框架 | 成功吞吐 (RPS) | p50 (ms) | p95 (ms) | p99 (ms) | 内存 |
|------|---------------|----------|----------|----------|------|
| **Laravel Rust** | **1,774** | 65 | 112 | 137 | 179M |
| Rocket | 1,623 | 110 | 173 | 213 | 146M |
| Beego | 1,596 | 275 | 685 | 940 | 159M |
| Rails | 253 | 121 | 264 | 283 | 252M |
| Django | 183 | 689 | 946 | 987 | 147M |
| Laravel PHP | 97 | 1,995 | 2,634 | 2,707 | 481M |

**1774 ÷ 97 ≈ 18 倍**，这就是「18 倍」的出处。注意它是**峰值吞吐**，而且是「最佳 10 秒窗口」的比较，不是每个请求都快 18 倍。

更有意思的是稳态数字：在 50 RPS 下六个框架都扛得住，延迟差别不大，差异全在资源占用上——

| 框架 | p50 (ms) | CPU | 内存 |
|------|----------|-----|------|
| Laravel Rust | 62 | 4.2% | 16M |
| Rocket | 60 | 4.4% | 11M |
| Beego | 58 | 5.2% | 18M |
| Rails | 69 | 20.5% | 119M |
| Django | 60 | 28.1% | 111M |
| Laravel PHP | 78 | 52.4% | 134M |

PHP 版在 50 RPS 时 CPU 已经到 52%，Rust 版约 4%。Sam Rose 的原话是：最后归结为钱—— interpreters 也能扛住，只要你有钱堆服务器；但 18 倍的吞吐很难忽视。

还有两个数字：

- **冷构建**：Laravel Rust 在 Cloud 上中位数 **3 分 01 秒**，PHP 版 **27 秒**。这是 Rust 的代价——类型检查、生命周期检查、借用检查都在编译期做。不过本地增量构建的极端案例里，Rust 反而最快（小改动后重建中位数 1.1 秒）。
- **休眠唤醒**：开启 scale to zero 后，Rust 版中位恢复时间 **154ms**，PHP 版 **712ms**；p95 是 257ms 对 886ms。九大区域各测 100 次、共 5400 个样本。

## 四、那么 PHP 到底「倒闭」了吗？

没有。而且这是官方反复强调的重点。

Taylor 在《A letter to the Laravel community》里专门写了一节「What about PHP?」：

> Laravel PHP 不会消失，也不会进入维护模式。

他接着说：数百万应用和企业每天都在依赖 Laravel PHP，这些应用不会被丢下慢慢腐烂；周更会继续，新特性和新便利会持续发布。Rust 那边探索出的新能力，也会持续带回 PHP 版。**两个框架并行开发**。

同一天，Laravel 也宣布 PHP 版获得 **Agent Kit 和 Converse**（可在 Slack、Telegram、GitHub 或自建应用里调用 AI agent）。Laravel Cloud 同时开放了 Rails、Django、Go、Node 等框架——这些动作放在同一天发布，指向的是一个更大的方向：Laravel 从「PHP 框架」变成「Web 开发哲学 + 工具平台」。

更实际的一点是：**你不用二选一**。官方基准末尾明说，在 Laravel Cloud 上，PHP 应用和 Rust 应用可以在同一个组织里并行运行、连同一个数据库（同区域即可）。你可以把大部分业务留在 PHP，只把最忙的那部分搬到 Rust，或者按节奏逐步迁移。

至于成熟度：Laravel Rust 目前是 Beta，官方计划收集 **6-8 周**反馈后宣布稳定。文档标着 0.x，1.0 之前可能有破坏性变更——生产环境请自己掂量。

## 五、怎么看待这个幽默

「PHP 倒闭」是个段子，但段子背后有个真问题：**当代码主要由 AI 生成时，选语言的理由会变。**

解释型语言的卖点一直是「让人少写点代码」。如果人不再写代码，LLM 不知疲倦地写多少都行，那还要不要为一门替人省事的语言付出可测量的运行时代价？Sam Rose 把这个问题写进了基准的结尾，但没有替任何人下结论——他承认利用几十年 PHP 经验完全合理，只是说：如果你需要，熟悉的概念在 Rust 里也现成了。

Taylor 的说法更温和：语言是哲学的实现细节，今天是 PHP 和 Rust，将来也许还有别的语言。

所以更准确的标题大概是：**PHP 没倒闭，但 Laravel 不再只属于 PHP**。至于「18 倍」，那是在特定应用、特定负载、特定窗口下测出来的——真要迁移，先拿自己的业务跑一遍基准。

## 参考链接

- 官方发布说明：https://laravel.com/blog/introducing-laravel-for-rust
- Taylor Otwell 致社区信：https://laravel.com/blog/a-letter-to-the-laravel-community
- 官方基准与方法：https://laravel.com/blog/laravel-rust-benchmark
- Laravel Cloud 与新框架公告：https://laravel.com/blog/laravel-rust-and-laravel-cloud-for-every-framework
