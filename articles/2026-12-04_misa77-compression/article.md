---
title: "misa77 只拼解压速度：同压缩比下比 LZ4/zstd 快约两倍"
date: 2026-12-04
slug: misa77-compression
category: 技术/解读
author: FreeLAMP.com
description: "解读 2026 年开源的压缩库 misa77（0.9.0，GitHub welcome-to-the-sunny-side/misa77，截至 12-10 约 517 stars、26 forks、MIT，2026-07 建仓）：一个 LZ 系压缩器，目标是一次写入多次读取（write-once, read-many）场景，三条硬指标——极高的单线程内存解压吞吐、相对解压速度有好的压缩比（对应 LZ4/zstd 比的级别解码快约 2 倍）、压缩期恒定内存（与输入大小无关）；明确的取舍是压缩慢。声明对损坏/恶意输入安全（解压优雅终止、不越界、无 UB）。基准（lzbench + TurboBench，i7-14650HX 关睿频、单核 pinned、performance governor）：Silesia 语料上 misa77 -3 压缩 71.9MB/s、解压 5909MB/s、ratio 42.59，对比 lz4 1.11.0 压缩 383MB/s、解压 2551MB/s、ratio 47.32；misa77ec -13 解压 2633MB/s、ratio 24.82，对比 zstd -22 解压 813MB/s、ratio 24.67——即同等比例下解码约 2.5–3 倍。level 6 压缩仅 1.79MB/s、level 13 仅 1.39MB/s（慢到极致）。游戏素材语料（14 游戏 12 引擎、263MB、纹理 33%/几何 15%/关卡 14% 等，含 256KiB/64KiB 分块）结论类似，且 level 12/13 比例优于 zstd。两个级别族：1–6 简单 LZ 无熵编码（对标 LZ4/LZSSE/Lizard），11–13 带熵编码/delta（对标 zstd/brotli）；三种格式 light（1–5）/heavy（6）/entropy（11–13）；作者推荐 level 3/11/12/13；解压在 1–6 无需工作内存、11–13 每次调用 1.4MB scratch。要求：C++20 编译器、CMake≥3.20、小端 64 位系统；CLI 需 POSIX；x86-64 运行时选 AVX2/SSE2、ARM NEON，x86-64 与 ARM64 用手写汇编解码核（不建议 -DMISA77_ASM=OFF）。判断：这是「把取舍做到极端」的教科书案例——解压速度与压缩比的帕累托前沿上又推了一把，适合分发一次、解压无数次的场景（游戏/包管理/只读数据集），但 0.9.0、单作者、基准自测且 AVX2/汇编依赖重，生产采用需自行验证。"
published: true
---

压缩算法的世界里，大家习惯了在「压缩比」和「速度」之间做平衡。**misa77**（0.9.0）做了个极端的选择：**只把解压速度往死里推，压缩慢到离谱也无所谓**。

GitHub 上 `welcome-to-the-sunny-side/misa77`（截至 12 月 10 日约 **517 stars、26 forks**，MIT，7 月建仓）的仓库描述很直白：比 LZ4 和 zstd 在同等压缩比下解压快得多。

## 一、它的三条硬指标

作者把设计目标列得很清楚，面向 **write-once, read-many（一次写入、多次读取）** 场景：

1. **极高的解压吞吐**——单线程、内存内；
2. **相对解压速度有好的压缩比**——对应 LZ4 和 zstd 级别的 level，解码快约 **2 倍**；
3. **压缩期恒定内存**——与输入大小无关。

然后大大方方写下代价：**Slow compression is the obvious tradeoff**（压缩慢是显而易见的取舍）。

另外有个安全承诺：**对损坏或恶意输入保证安全**——解压器会优雅终止，不越界访问、不触发任何未定义行为（UB）。这一点对处理不可信压缩数据的场景（比如网络输入）很关键。

## 二、数据有多夸张

基准用 lzbench 和 TurboBench 跑，测试机是 i7-14650HX（关睿频）、单线程钉在性能核、governor 设为 performance。

**Silesia 语料**（212MB、12 个文件，通用压缩机的标准语料）几个关键数字：

| 编码器 | 压缩 | 解压 | 压缩比 |
|--------|------|------|--------|
| misa77 -3 | 71.9 MB/s | **5909 MB/s** | 42.59 |
| lz4 1.11.0 | 383 MB/s | 2551 MB/s | 47.32 |
| lz4hc -12 | 7.80 MB/s | 2563 MB/s | 36.45 |
| misa77ec -13 | 1.39 MB/s | **2633 MB/s** | 24.82 |
| zstd -22 | 1.51 MB/s | 813 MB/s | 24.67 |

这几行值得逐条读：

- **misa77 -3** 解压 5909 MB/s，是 LZ4 的 **2.3 倍**——而且压缩比（42.59）只比 LZ4（47.32）差一点；
- **misa77ec -13** 和 **zstd -22** 的压缩比几乎一样（24.82 vs 24.67），但解压快 **3.2 倍**；
- 代价在压缩端：misa77 -3 压缩 71.9MB/s（LZ4 是 383），到 -13 只剩 **1.39 MB/s**——一分钟压不满 100MB。

作者自己的总结：level 3–6 在解码速度上碾压 LZ4 一族，尤其 level 6 比例更小、解码快约 2 倍（但编码慢得多）；level 11–13 达到 zstd 11–22 的压缩比，解码快 2.5–3 倍。

**游戏素材语料**也测了（14 个游戏、12 种引擎、263MB，纹理 33% / 几何 15% / 关卡 14% 等，还做了 256KiB 和 64KiB 分块——因为游戏常把数据压成小块）。结论和 Silesia 类似，而且 level 12/13 在这个语料上的压缩比比 zstd 更好。

## 三、两组 level，三种格式

misa77 其实是**两组压缩器打包在一个库里**：

- **level 1–6**：简单 LZ，无熵编码、无预处理，对标 LZ4、LZSSE、Lizard；
- **level 11–13**：LZ + 熵编码、delta coding 等，对标 zstd、brotli。

注意 level 不是越高解码越快——作者明确说解码吞吐**不随 level 单调变化**。他推荐用 **level 3、11、12、13** 中的某一个：

- **level 3**：默认，解码最快；
- **level 11**：熵编码、压缩较快；
- **level 12**：熵编码、比例更好；
- **level 13**：整体最佳比例（压缩 1.39MB/s、内存 164MB）。

格式分三种：level 1–5 用 **light**、level 6 用 **heavy**、level 11–13 用 **entropy**。解压在 level 1–6 不需要工作内存，11–13 每次调用分配 1.4MB scratch。

## 四、工程要求

要编译这个库：

- **C++20 编译器**（GCC / Clang 均可）；
- **CMake ≥ 3.20**；
- **小端 64 位系统**；
- CLI（`misa`）需要 POSIX（Linux / macOS）。

x86-64 上运行时选择 AVX2/SSE2，ARM 有 NEON 路径；x86-64 和 ARM64 上 GCC/Clang 用**手写汇编解码核**——作者强烈建议别用 `-DMISA77_ASM=OFF` 关掉它（那样会用 C++ 解码器，慢）。

这些要求说明它是认真做性能的库，但也意味着**可移植性不如 zstd**（zstd 到处都能跑）。

## 五、判断

misa77 是个「把取舍做到极端」的教科书案例，值得从两个角度看：

**技术上**，它在解压速度的帕累托前沿上又推了一把。「一次写入、无限次读取」的场景确实存在而且重要——游戏资源包、软件包分发、只读数据集、容器镜像层，这些数据的解压发生在每一台客户端、每一次启动，而压缩只发生一次（在开发者或构建服务器上）。在这种场景里，把压缩从 300MB/s 降到 70MB/s、换来解压从 2500 提到 5900，是划算的买卖。安全承诺（对恶意输入无 UB）也补上了实用化的一个关键前提。

**但要冷静的地方**：

- **0.9.0、单作者、7 月才建仓**——离生产级稳定还有距离，API 和格式都可能变；
- **基准是作者自己跑的**，虽然用的是公认的 lzbench/TurboBench 和可复现语料，但第三方独立复现和更广硬件（尤其 ARM）的数据还没有；
- **重度依赖 AVX2/手写汇编**，在不支持这些的平台优势可能缩水；
- 压缩慢到 1.39MB/s 的 level 13，只适合离线预处理，不能放进实时路径。

我的建议：如果你的项目正好是「压缩一次、解压无数次」，而且能接受前期验证成本，值得把 misa77 放进候选名单实测一下；如果是通用场景，zstd 的成熟度、生态和可移植性仍然是更稳的默认选择。**压缩算法没有 universal winner，只有场景匹配**——misa77 把这句话演绎到了极致。

## 参考链接

- GitHub 仓库：https://github.com/welcome-to-the-sunny-side/misa77
- 基准数据（BENCHMARKS.md）：https://github.com/welcome-to-the-sunny-side/misa77/blob/main/misc/BENCHMARKS.md
- 格式说明（format.md）：https://github.com/welcome-to-the-sunny-side/misa77/blob/main/docs/format.md
- lzbench：https://github.com/inikep/lzbench/
- TurboBench：https://github.com/powturbo/TurboBench
