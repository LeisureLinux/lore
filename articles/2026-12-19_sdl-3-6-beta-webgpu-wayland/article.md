---
title: "SDL 3.6 Beta：WebGPU、OpenXR、Wayland 改进和 OpenHarmony 支持"
date: 2026-12-19
slug: sdl-3-6-beta-webgpu-wayland
category: 技术/解读
author: FreeLAMP.com
description: "SDL 3.5.2 今天发布，这是 SDL 3.6 的 beta 预览版。SDL 3.6 的核心变化：SDL GPU API 新增 WebGPU 后端、OpenXR 支持、2D 渲染新 API、新系统光标、GameSir 手柄 HIDAPI 支持。Linux/Wayland 方面：SDL_HINT_VIDEO_WAYLAND_MODE_SCALING 默认改为 letterbox（不再拉伸）、新增 Wayland session ID 和 window ID 属性、自定义 border inset。另外 SDL 3.6 首次支持 OpenHarmony 平台（华为发起的分布式 OS 框架）。SDL 是 Steam Runtime 和大量跨平台游戏的重要底层库。"
published: true
---

# SDL 3.6 Beta：WebGPU、OpenXR、Wayland 改进和 OpenHarmony 支持

> 原文：[SDL 3.6 Beta Released With New APIs, Wayland Improvements](https://www.phoronix.com/news/SDL-3.6-Beta)（Phoronix，Michael Larabel，2026-12-19）。一手核对 [SDL3 GitHub Release](https://github.com/libsdl-org/SDL/releases)。

SDL 3.5.2 今天发布，Phoronix 定性为 **SDL 3.6 的 beta 预览**。SDL 是跨平台硬件/软件抽象层，Steam Runtime 和大量跨平台游戏都依赖它。3.6 这版加了 WebGPU 后端、OpenXR 支持、一批 2D 渲染 API、新手柄支持，还有几个对 Wayland 用户有用的改进，以及**首次支持 OpenHarmony**。

## GPU API：WebGPU 和 OpenXR 进来了

SDL 的 GPU API 是它跨平台图形抽象的核心。3.6 加了两样东西：

**WebGPU 后端。** SDL GPU API 现在可以走 WebGPU 而不是只走 Vulkan/Metal/DirectX。这意味着在支持 WebGPU 的浏览器里（或者通过 WebGPU 原生绑定），SDL 游戏可以跑。对跨平台开发者来说，多一个后端意味着多一个不需要写额外适配代码的平台。

**OpenXR 支持。** SDL GPU API 现在支持 OpenXR，这是跨平台 VR/AR 框架。SDL 游戏可以走 SDL 的 GPU 抽象同时兼容 VR 设备，不需要单独写 OpenXR 集成代码。

**2D 渲染新 API。** 一批面向 2D 渲染的 API 添加，具体包括 2D 变换、纹理操作相关的改进。对做 2D 游戏和 UI 的人来说，这减少了手动管理的量。

**新系统光标。** 一批新的系统标准光标加入，跨平台 UI 的一致性更好。

## 手柄：GameSir 三兄弟

**GameSir G7 Pro、G7 Pro 8K、Tarantula 8K** 通过 HIDAPI 支持加入。GameSir 是国内做游戏手柄的厂商，G7 Pro 是它的 Xbox 兼容无线手柄，8K 系列是它的旗舰。另外一批手柄相关的 API 和类型/提示添加，包括手柄连接状态、震动反馈等。

## Wayland 改进（Linux 用户注意）

这部分对 Linux 桌面用户最实用：

**Mode scaling 默认改为 letterbox。** `SDL_HINT_VIDEO_WAYLAND_MODE_SCALING` 默认行为从「拉伸填充」改为「letterbox（信箱模式，保持比例留黑边）」。这意味着在高分辨率 Wayland 桌面（4K）上跑 1080p 游戏，不再被拉伸变形，而是居中显示加黑边。对大多数用户来说这是更好的默认值。

**Wayland session ID 保存/恢复。** 新增 `SDL_PROP_GLOBAL_VIDEO_WAYLAND_SESSION_ID_STRING`，可以跨 Wayland 桌面会话保存和恢复窗口状态。换 workspace 或者锁屏再解锁，窗口位置不会乱。

**Wayland window ID。** 新增 `SDL_PROP_WINDOW_CREATE_WAYLAND_WINDOW_ID_STRING` 和 `SDL_PROP_WINDOW_WAYLAND_WINDOW_ID_STRING`，给 Wayland 顶层窗口一个稳定标识符。这对做窗口管理集成的应用有用。

**自定义 border inset。** 新增 `SDL_PROP_WINDOW_CREATE_WAYLAND_ENABLE_INSETS_BOOLEAN`，允许在 Wayland 上启用自定义窗口边框内缩。配合 CSD（客户端绘制装饰）使用。

## OpenHarmony 支持

SDL 3.6 首次加入 **OpenHarmony** 平台支持。OpenHarmony 是 OpenAtom 基金会（华为发起）的分布式 OS 框架，主要跑在智能设备上。SDL 支持 OpenHarmony 意味着 SDL 游戏和跨平台应用可以在 OpenHarmony 设备上跑，这是华为鸿蒙生态里一个重要的兼容性里程碑。

## 为什么 SDL 的版本号这么绕

SDL 3.5.2 是「SDL 3.6 的 beta」——版本号看起来矛盾，但这是 SDL 的惯例：在 N+1 正式版出来之前，N 系列的最后一个 minor 就是 N+1 的 beta。所以 SDL 3.5.2 = SDL 3.6 beta。正式版 SDL 3.6.0 之后才会把版本号正过来。

## 对游戏开发者的意义

SDL 3.6 的 GPU API 变化（WebGPU + OpenXR）是这一版最大的架构性更新。WebGPU 后端意味着 SDL 在浏览器端的图形能力跟上了 WebGPU 的普及（Chrome/Edge 已支持）；OpenXR 意味着 VR 游戏不需要绕过 SDL 的 GPU 抽象。这两件事对跨平台游戏开发者来说都省了相当多的适配工作。

Wayland 的 letterbox 默认值变化对 Linux 用户最直观：不再被拉伸变形的游戏画面。如果你之前手动设过 `SDL_HINT_VIDEO_WAYLAND_MODE_SCALING=letterbox`，现在不用设了。

## 参考

- [SDL 3.6 Beta - Phoronix](https://www.phoronix.com/news/SDL-3.6-Beta)
- [SDL3 GitHub](https://github.com/libsdl-org/SDL)
- [OpenHarmony 官网](https://www.openharmony.cn/)
