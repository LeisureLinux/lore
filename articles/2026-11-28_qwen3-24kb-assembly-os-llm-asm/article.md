---
title: "Qwen3 装进 24KB 汇编 OS：比 llama.cpp 快 54%"
date: 2026-11-28
slug: qwen3-24kb-assembly-os-llm-asm
category: 技术/解读
author: FreeLAMP.com
original_source: "Tom's Hardware 报道（2026-11-28）＋ 一手核对开发者 Alexey Fateev（@superalesha / alesha-pro）的原始 X 发布帖（2026-11-25）与 GitHub alesha-pro/llm.asm 仓库说明，并交叉参考软天线/Asia Daily 对测试条件的细节核对。"
description: "解读 Alexey Fateev 的 llm.asm 第二部：把 Qwen3-0.6B 塞进一个 24,252 字节的纯 x86-64 NASM 汇编 OS（asm-llm-os.elf），无 Linux/Windows/C/Rust/libc，74–94ms 进聊天提示符，直接 Long Mode、APIC 唤醒所有核、2MiB 大页映射 614MiB 权重。作者自测 EPYC 7642 上比 Linux llama.cpp 快 31–54%（4 线程 78.89 vs 51.08 tok/s），输出与 PyTorch FP32 64 个贪心 token 完全一致；14.7KB Linux 版已快 18–36%，去 Linux 只是额外约 10%。也讲清边界：测试实际在 KVM/Proxmox 虚拟机里、数字未经独立验证、只支持 Qwen3-0.6B 单一模型单一量化、无网络/存储/内存保护，llama.cpp 在批量 prefill 和多架构上仍完胜。"
published: true
---

11 月 25 日，开发者 Alexey Fateev（GitHub 用户名 `alesha-pro`，X 上 @superalesha）发了一条很炸的帖子：**"我彻底删掉了 Linux，把 Qwen3-0.6B 烧进一个 24KB 的纯 x86-64 汇编 OS，跑得比原生 Linux 上的 llama.cpp 快最多 54%。"**

Tom's Hardware 11 月 28 日报道后，这件事在技术圈刷屏。我把原始发布帖、GitHub 仓库和对测试条件的细节核对都看了一遍——结论是：**这是一件很酷、很硬核的工程作品，但标题里的几个数字需要拆开看。**

## 一、24KB 里到底装了什么

`asm-llm-os.elf` 是一个 Multiboot 内核，**24,252 字节**。Fateev 用 NASM 从零写了从引导、驱动到推理引擎的一切——**没有 Linux、没有 Windows、没有 C、没有 Rust、没有 libc/libm、没有动态链接器或任何运行时依赖**。

连 LLM 计算需要的指数、三角函数、矩阵运算和 tokenizer，都是汇编手写的。

开机后它：

- 直接进 64 位 Long Mode；
- 通过 APIC 唤醒每个 CPU 核；
- 用 **2MiB 大页**把 614MiB 的 Q8_0 权重直接从物理内存映射进来；
- 然后掉进一个基于 **VGA、PS/2 键盘和串口**的多轮 KV-cache 聊天界面。

支持的驱动只有：串口 COM1、80×25 字符 VGA 文本、PS/2 键盘、计时、ACPI 关机。**没有磁盘驱动**——OS 和模型全放内存里，所以能在 **0GB 磁盘的虚拟机**里启动。默认上下文 2048 token，快到上限时清掉对话历史继续。

需要 AVX2、FMA、F16C 指令的 x86-64 CPU（Intel Haswell / AMD Excavator 之后）；内存除 614MiB 模型外，还要约 449MiB 给 KV cache 等。

## 二、启动 74–94 毫秒，快在哪

启动时间是**内核起来到聊天提示符出现**：单 vCPU 73.47ms、16 vCPU 84.88ms、24 vCPU 94.27ms——这就是"74–94ms"的来源。没有一堆系统服务要起，几乎一瞬间就能对话。

在无磁盘的 Proxmox VM（老 Xeon E5-2670 v3、12 核、2GiB RAM）里，从 ISO 启动到提示符不到 5 秒（其中内核本身约 95ms）。

## 三、那个 54%：拆开看

Fateev 在同一台 **AMD EPYC 7642** 上做了对比，llama.cpp 用 Q8_0、`-ngl 0`（纯 CPU），34 个提示 token、64 个生成 token，每个数字取三次平均：

| 线程 | asm OS (tok/s) | llama.cpp (tok/s) | 提升 |
|------|------|------|------|
| 1 | 23.67 | 16.63 | +42% |
| 4 | 78.89 | 51.08 | **+54%** |
| 8 | 118.08 | 80.79 | +46% |
| 16 | 134.94 | 103.03 | +31%（峰值 136.6） |

正确性方面：输出在不同线程数下逐字节一致，64 个贪心 token 与 PyTorch FP32 全部吻合，余弦相似度 0.99965。

**但这里有个关键的、大多数标题没说的是**：Fateev 自己披露，**14.7KB 的 Linux 版推理引擎**（用 `FAST_Q8=1`、INT8×INT8、AVX2+F16C）就已经比 llama.cpp 快 **18–36%**；裸机启动 + 2MiB 大页只是**再挤出约 10%**。换句话说——**大部分优势来自手写的高性能整数算术和内存布局，而不是"删掉 Linux"本身**。"删掉 Linux"带来的是极致的启动速度和体积极限，以及那额外的一成。

## 四、必须说清的三个边界

1. **"bare metal"其实是在虚拟机里测的**。EPYC 测试跑在 QEMU/KVM 上，另一个演示是 Proxmox VE。客户机里确实没有 Linux，但宿主是 Linux KVM——这不是"物理机上裸跑"的已发布测试；
2. **数字全是作者自测，没有独立复现**。仓库给了复现脚本和命令，但截至发稿没有第三方基准；
3. **它是一个"只有一个用途的 OS"**：只支持 Qwen3-0.6B 的一种量化格式，换模型架构要改汇编码而不是改配置；没有网络栈、存储驱动、内存保护。而 llama.cpp 支持数百种架构、多种量化、GPU 后端和批量 prompt——**在批量 prefill 上 llama.cpp 快得多**，这是"专用极致"和"通用平台"的对比，不是同类别的胜负。

还有个小细节：项目表格里那台无磁盘 Proxmox 机器记录的是 55.4 tok/s，而 X 发布帖写的是 78 tok/s——同一配置两个数字，帖子没有解释差异。

## 五、llm.asm 三部曲与其他意义

`asm-llm-os.elf` 是 `llm.asm` 三部曲的第二部：

- 第一部：Linux 上的 Qwen3-0.6B 推理引擎（14,712 字节）；
- 第二部：裸机可启动 OS（约 22–24KB，即本文主角）；
- 第三部：从零训练小型 GPT 的程序（32,944 字节，带盲文 TUI）。

三部加起来 **17,252 行汇编代码**，MIT 许可。仓库还包含 BIOS+UEFI 混合 ISO 构建脚本和 Proxmox 部署指南（Proxmox 里要把 CPU 设为 host 以暴露 AVX2、关掉内存气球）。

怎么跑：

```bash
make os FAST_Q8=1
make os-run MODEL=models/qwen3-0.6b-q8_0.asmbin SMP=16
```

## 六、怎么定性

把它当成"LLM 也能跑在 24KB 汇编 OS 上"的猎奇新闻看，就低估它了。它真正的价值是**一个极端实验**：把 LLM 推理剥到只剩数学、内存和几个字符设备，让人看清楚"跑一个模型到底需要什么"。那种"操作系统只是个可选外壳"的感觉，正是它让人着迷的地方。

但把它当成"llama.cpp 该退休了"的信号，也高估它了。它的快，是**专用化 + 手写优化 + 大页**的胜利，代价是通用性归零；而"裸机"的干净叙事，也还裹着一层 KVM 虚拟机。

对我们这些读者，最好的态度大概是：**为这 24KB 鼓掌，对那 54% 保持好奇但等独立复现，然后去读它的汇编码——那才是真正的宝藏。**

## 参考资料

- Tom's Hardware 原文：https://www.tomshardware.com/tech-industry/artificial-intelligence/ai-enthusiast-deletes-linux-to-run-qwen3-on-a-24kb-pure-x86-64-assembly-os-28-000-times-smaller-than-model-system-boots-in-74-milliseconds-runs-llms-up-to-54-percent-faster
- 开发者原始 X 发布帖：https://x.com/superalesha/status/2125682626056839259
- GitHub 仓库 alesha-pro/llm.asm：https://github.com/alesha-pro/llm.asm
- 软天线对测试条件的详解：https://softantenna.com/blog/llm-asm/
