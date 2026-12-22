---
title: "Pesto：用 LLM 三周写完的 Kubernetes 桌面客户端"
date: 2026-12-22
slug: pesto-kubernetes-desktop-app
category: 技术/解读
author: FreeLAMP.com
description: "Pesto 是 macOS 上的免费开源 Kubernetes 桌面客户端（MIT，0.6.3，16.8MB，macOS 13+ 通用二进制）。作者 Marco Garcês（sysadmin.pt）。最特别的两点：一是它主动在网站上披露「大部分代码是 LLM 写的」——2026-11-06 起三周约 22,000 行 Rust，混用 Claude、DeepSeek、本地 Qwen 3.7，作者负责定需求、审代码、跑测试；二是它的安全设计异常谨慎：直接用你自己的 kubectl/helm 和 kubeconfig（不存任何集群凭据）、改集群前先显示完整命令等确认、删除和 helm uninstall 要手打名字、命令以参数数组执行不经过 shell、secret 值默认不加载（搜索也不索引）、切集群时先关掉所有日志/shell/端口转发。另有 EKS 免 AWS CLI 支持（SSO/assume role+MFA/credential_process/access keys，凭据只在内存）。"
published: true
---

# Pesto：用 LLM 三周写完的 Kubernetes 桌面客户端

> 原文：[pesto.pt](https://pesto.pt/)（Marco Garcês，sysadmin.pt）。一手核对 [GitHub 仓库 sysadmin-pt/pesto-app](https://github.com/sysadmin-pt/pesto-app)、[How pesto was built](https://pesto.pt/built-with-an-llm)、[FEATURE-STATUS.md](https://github.com/sysadmin-pt/pesto-app/blob/main/FEATURE-STATUS.md)。

**Pesto** 是 macOS 上的免费开源 Kubernetes 桌面客户端。MIT，0.6.3，16.8MB，macOS 13+（Apple Silicon + Intel 通用二进制）。GitHub 上 55 星，1 fork，15 个 open issue。

它有两个特别值得说的地方：**安全设计异常谨慎**，以及**它主动披露「大部分代码是 LLM 写的」**。

## 它怎么对待你的集群

这是官网上最认真的一节，五条：

**1. 用你自己的 `kubectl` 和 kubeconfig。** 它在你的机器上跑 `kubectl` 和 `helm` 二进制，用你的 context、auth plugin 和 RBAC。**它自己不留任何集群凭据。**

**2. 跑之前先给你看命令。** 任何会改动集群的操作，都会先显示 context、namespace 和**完整参数**，然后等你确认。**删除和 `helm uninstall` 要你手打名字**（type-to-confirm）。

**3. 不经过 shell。** 命令以**参数数组**执行，不是 shell 字符串。Shell 标签页还会**拒绝那些会把命令指向别的集群或 namespace 的 flag**。

**4. secret 值默认不加载。** secrets 列表获取时**不带 data**。只有你点 Reveal 或打开 YAML 才去取，而且**搜索不会索引 secret 值**。

**5. 切换时关掉一切。** 换集群或改设置时，先关掉打开的日志、shell 和端口转发——**防止一个残留会话最后跑到错误的集群上**。

这五条里没有一条是花哨功能，全是「**我只有一个人，所以宁可保守**」的产物。作者自己在构建说明里也是这么讲的。

## 其他功能

- **浏览**：pods、deployments、nodes、secrets、helm releases、CRD 定义；搜索、namespace 过滤、可排序的列
- **namespace 颜色**：同一 namespace 的行有同样的浅色底
- **Overview**：当前 CPU 和内存（集群 / 每个 node / 最忙的 pod），来自 Metrics Server
- **命令面板**（⌘K）：跳到页面、已加载的资源、namespace、集群、动作
- **日志**：最后 500 行 + 过滤，或实时跟随；支持 previous-container 和 all-containers
- **Shell**：pod 或 node 里开 shell，**内嵌 Ghostty 终端**（`libghostty-vt` 跑在本地 PTY 上）。node shell 用 debug pod，关掉就删
- **YAML**：编辑、重新加载、**预览 diff**、确认后 apply
- **操作**：scale、restart、delete——每个都显示确切命令并等确认
- **端口转发**：绑定 `127.0.0.1`，切集群或改设置时停掉
- **helm**：list、install、upgrade、uninstall
- **命令历史**：最近 30 条，带状态、时间、耗时和**确切参数**，可以复制
- **工具自举**：`kubectl` 或 `helm` 缺失时可以下载并校验 checksum

## EKS 不用装 AWS CLI

这是另一个亮点：**Pesto 自己签 AWS 请求**（用系统 curl），所以不需要 AWS CLI。

- 选一个 AWS profile，登录，**列出该账号所有区域的 EKS 集群**，选一个加进 kubeconfig
- 支持：**SSO**（浏览器可选，PKCE 或设备码）、**assume role + MFA**、`credential_process`、access keys
- 写进 kubeconfig 的 context 用 `pesto eks get-token` 当凭据插件
- **凭据和 SSO token 只存在内存里**
- 每个集群有个按钮直接打开 AWS 控制台对应页面（可选在**按 profile 命名的 Firefox container** 里打开）

## 「大部分代码是 LLM 写的」

这是 Pesto 最不寻常的地方——**它专门做了一个页面讲这件事**，而且放在导航栏里。

作者 Marco Garcês 写的：

> 如果这件事对你有影响，你应该在把它跑在你的集群上之前知道。

具体数字：

- **2026-11-06 开始**这个项目
- **三周后约 22,000 行 Rust**
- **大部分不是他打的字**——「我自己打的很少」
- 混用：**Claude、DeepSeek、本地跑的 Qwen 3.7**，以及几个别的工具，「哪个适合当前任务就用哪个」
- 他的角色：**决定 Pesto 该做什么、读改动、跑起来、错了就打回去**——「而且经常打回去」

他解释为什么这么做：

> 我知道我想要这样一个工具做什么，而我不可能花几个月去学 egui、终端和 AWS 请求签名到能自己写出来的程度。LLM 让我把时间花在**我能判断的部分**：这个工具该做什么，以及它什么时候在做错事。

而且他把这个披露直接和**安全姿态**挂上钩：

> **把它当成一个人的早期版本。** 除了我的集群，它没在别的集群上测过，自动化测试也不覆盖真实集群。
> 也正因为这样，设计上偏向保守——用你自己的 kubectl 和 helm、不带 shell 执行命令、每个改动跑之前完整展示、AWS 凭据只在内存。

**这一段的诚实度相当罕见。** 一个 22,000 行、三周写完、没在真实集群测过的软件，作者主动把「这是 LLM 写的、请谨慎」放在导航栏上，同时用**设计上的保守**来对冲——这个组合比单纯的免责声明有说服力得多。

## 已知限制（官方列的）

- 只支持 macOS 13+（Apple Silicon 和 Intel）
- **不能浏览自定义资源（CRD）的实例**（CRD 定义可以看）
- 指标只有当前时刻，**没有历史**
- YAML 编辑器没有代码补全
- 没有 chart 仓库浏览器
- 没有 Flux / Argo CD 工作流
- 没有镜像扫描
- 没有插件
- 没有分屏视图
- **Azure AKS 和 Google GKE 的集群发现暂时移除了**
- 不支持用 `credential_source` 或 `web_identity_token_file` 的 AWS profile（会明确告诉你）
- **自动化测试覆盖「命令怎么拼、怎么校验」，但不在真实集群上跑**

## 免费，而且不会收费

> 没有付费版本，以后也不会有。

MIT 协议，源码在 [sysadmin-pt/pesto-app](https://github.com/sysadmin-pt/pesto-app)。

**为什么叫 Pesto：** 作者以前做青酱（pesto）在网上卖（pestachio.pt，那个站现在在重建）。域名 `pesto.pt` 空着，于是拿来做这个项目。

**贡献要求**（原文）：欢迎贡献，只有一个硬性要求——**你必须爱披萨，最好上面有一大勺绿酱**。

**网站本身**：没有 cookie，没有追踪。字体用 Geist（SIL OFL）。

## 我的评价

**这个品类其实很拥挤**——Lens、k9s、Headlamp、Freelens、OpenLens、各种 IDE 插件。Pesto 的功能列表没有任何一条是「别人没有的」。

**它真正与众不同的是两件事：**

1. **安全设计的保守度**。五条里的每一条都是「假设我会出错」而不是「假设用户会小心」：不经过 shell、删除要手打名字、secret 默认不加载、切集群先关会话。这些不是功能，是**对一个人维护的软件的合理防御**。

2. **主动披露 LLM 参与**，而且把披露和安全设计绑在一起讲。在 2026 年底，这个组合比它听起来更少见——大多数「LLM 写的」项目要么不说，要么说了不解释，要么说了还用「AI 原生」当卖点。Pesto 是**先说，再告诉你我为什么这样设计**。

**要注意的：**

- **55 星，一个人，三周**。作者自己说「expect bugs」。
- **自动化测试不跑真实集群**——这是最重要的一条限制。
- **macOS 专属**，Windows/Linux 明确写着「还没做」。
- **22,000 行 LLM 代码**——「读改动、跑起来、错了打回去」这个流程能不能真的抓住深层 bug，是没法从外面判断的。

**一句话：** Pesto 的功能不值一提（别的工具都有），**值一提的是它怎么对待「我一个人、三周、LLM 写的」这个现实**——把保守写进设计，把披露放在导航栏。**这可能是 2026 年底一份值得参考的模板。**

## 参考

- [pesto.pt](https://pesto.pt/)（官网）
- [How pesto was built](https://pesto.pt/built-with-an-llm)（LLM 披露页）
- [Features](https://pesto.pt/features)
- [sysadmin-pt/pesto-app](https://github.com/sysadmin-pt/pesto-app)（MIT）
- [FEATURE-STATUS.md](https://github.com/sysadmin-pt/pesto-app/blob/main/FEATURE-STATUS.md)
- [sysadmin.pt](https://sysadmin.pt)（作者）
