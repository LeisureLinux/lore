---
title: "OpenCL 3.1.3：cl_khr_cooperative_matrix 正式落地，OpenCL 进 ML 推理"
date: 2026-12-18
slug: opencl-3-1-3-cooperative-matrix
category: 技术/解读
author: FreeLAMP.com
description: "Khronos Group 2026-12-18 发布 OpenCL 3.1.3 规范。核心新特性是 cl_khr_cooperative_matrix 扩展：让多个 work-item 协作完成矩阵运算，映射到硬件的矩阵加速单元（tensor core / matrix engine），支持 SPIR-V SPV_KHR_cooperative_matrix 模块、FP16/FP32/FP64/整数格式，通过 clGetDeviceCooperativeMatrixInfoKHR 查询设备能力。这是 OpenCL 对标 Vulkan VK_KHR_cooperative_matrix 的关键一步，让 OpenCL 也能高效跑 ML 推理和 HPC 矩阵运算。扩展仍标记为 unratified，驱动和编译器支持待跟进。"
published: true
---

# OpenCL 3.1.3：cl_khr_cooperative_matrix 正式落地，OpenCL 进 ML 推理

> 原文：[OpenCL 3.1.3 Released With Cooperative Matrix Extension](https://www.phoronix.com/news/OpenCL-3.1.3-Released)（Phoronix，Michael Larabel，2026-12-18）。一手核对 [Khronos OpenCL-Docs GitHub](https://github.com/KhronosGroup/OpenCL-Docs) 和 [Khronos 博客](https://www.khronos.org/blog/opencl-cooperative-matrix-extensions-are-here)。

Khronos Group 在 2026-12-18 发布了 **OpenCL 3.1.3** 规范。这版点更新不多，但带了一个意义重大的新扩展：**cl_khr_cooperative_matrix**。这是 OpenCL 第一次正式支持「协作矩阵」运算——让多个 work-item 组队完成矩阵乘累加，直接映射到 GPU 的 tensor core 或 matrix engine 硬件单元。

## 为什么这个扩展重要

现代 GPU 里有专门的硬件做矩阵乘累加（NVIDIA 叫 tensor core，AMD 叫 matrix core，Intel 叫 AMX）。这些硬件的吞吐是标量 ALU 的 10-100 倍，但只有用特定的「协作」指令才能喂饱它们。

以前的 OpenCL 代码写法是：每个 work-item 独立做一次乘加。要跑满 tensor core，开发者得自己管理 tile 切分、sub-group 同步、数据搬运——又复杂又容易写错。

cl_khr_cooperative_matrix 把这个抽象做进了规范：

- **sub-group 级别**的矩阵 load / store / multiply-add 操作
- 一组 work-item **协作**加载、计算、累积矩阵块
- 编译器/驱动负责把协作操作映射到具体硬件单元
- 应用只需要声明矩阵形状和精度

这跟 Vulkan 的 `VK_KHR_cooperative_matrix`（2023 年引入）是同一个思路。Vulkan 那边已经被 GPU 厂商广泛采用，OpenCL 现在跟上。

## 具体能力

**SPIR-V 兼容。** OpenCL 3.1.3 实现可以接受使用 `SPV_KHR_cooperative_matrix` 的 SPIR-V 模块。这意味着为 Vulkan cooperative matrix 写的 SPIR-V 理论上可以在 OpenCL 实现上跑（前提是 OpenCL 实现也支持该扩展）。

**设备查询。** 新增 `clGetDeviceCooperativeMatrixInfoKHR`，可以查询：
- 支持的矩阵尺寸组合（如 16x16x16、32x8x16 等）
- 支持的数据类型（FP16、FP32、FP64、int8、int32、uint32 等）
- 饱和行为（saturation）
- 哪些 size/type 组合实际可用（取决于硬件）

**精度覆盖。** 规范定义了浮点（FP16/FP32/FP64）和整数（signed/unsigned）格式。ML 推理常用 FP16 或 int8，科学计算可能需 FP64。具体哪些组合可用由硬件决定。

**后续扩展。** Khronos 博客提到还有一个配套扩展正在开发中：让 OpenCL C 语言直接支持 cooperative matrix 语法（不要求手写 SPIR-V），对应的 Clang frontend RFC 已发布在 LLVM Discourse。

## 和 Vulkan 的关系

| | Vulkan | OpenCL |
|---|---|---|
| 扩展名 | `VK_KHR_cooperative_matrix` | `cl_khr_cooperative_matrix` |
| 引入时间 | 2023 | 2026-12（3.1.3 规范） |
| 中间表示 | SPIR-V (`SPV_KHR_cooperative_matrix`) | 同（接受相同 SPIR-V） |
| 协作粒度 | Invocation (subgroup) | work-item (sub-group) |
| 硬件映射 | 各厂商 driver | 各厂商 driver |
| 当前状态 | 广泛采用 | **unratified**（驱动支持待跟进） |

OpenCL 和 Vulkan 共享 SPIR-V 这个中间层是 Khronos 生态的设计意图。cooperative matrix 走同一条路意味着跨 API 的代码复用是可能的。

## 实际影响

**短期（现在）：** 扩展标记为 **unratified**，没有主流驱动（NVIDIA/AMD/Intel）已经支持。规范落地到驱动支持通常需要 1-2 年。

**中期：** 一旦 NVIDIA（CUDA → OpenCL 桥接）和 Intel（oneAPI / Level Zero → OpenCL）跟进，OpenCL 的 ML 推理能力会上一个台阶。OpenCL 一直是跨厂商 compute 的「最大公约数」，cooperative matrix 让它在矩阵密集负载上不再明显落后于 Vulkan Compute。

**长期：** 跨厂商矩阵运算的标准化可以降低 ML 应用的可移植性成本。不再需要为 NVIDIA 写 cuBLAS、为 Intel 写 oneMKL、为 AMD 写 ROCm BLAS——一个 OpenCL cooperative matrix 内核理论上可以跨厂商跑。当然，实际性能差距取决于各厂商驱动的实现质量。

## 和 HPC 的关系

矩阵乘累加不只是 ML 的事。科学计算（CFD、分子动力学、气候模拟）里大量使用 GEMM（通用矩阵乘）。OpenCL cooperative matrix 对 HPC 的意义是：跨厂商的 HPC 矩阵库（比如基于 OpenCL 的 BLAS 实现）可以充分利用 tensor core，而不需要手写厂商特定的内联汇编或库调用。

## 参考

- [OpenCL 3.1.3 - Phoronix](https://www.phoronix.com/news/OpenCL-3.1.3-Released)
- [Khronos: OpenCL Cooperative Matrix Extensions Are Here](https://www.khronos.org/blog/opencl-cooperative-matrix-extensions-are-here)
- [OpenCL-Docs GitHub (PR #1533)](https://github.com/KhronosGroup/OpenCL-Docs/pull/1533)
- [Igor's Lab: OpenCL 3.1.3 分析](https://www.igorslab.de/en/opencl-3-1-3-new-matrix-extension-ai-scientific-computing-hardware-acceleration/)
