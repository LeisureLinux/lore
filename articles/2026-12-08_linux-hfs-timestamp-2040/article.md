---
title: "Linux 7.5 修好 HFS/HFS+ 的 2040 年时间炸弹：苹果自己都不管了"
date: 2026-12-08
slug: linux-hfs-timestamp-2040
category: 技术/解读
author: FreeLAMP.com
original_source: "Viacheslav Dubeyko 的 [PATCH v4 0/3] hfsplus: fix timestamp wrapping and support timestamps after 2040 补丁系列原文（2026-11-19/20，含根因、方案、向后兼容与完整测试矩阵）、[PATCH v4 2/3] 完整 diff 一手核对；Phoronix 报道（Michael Larabel，2026-12-08）、fosswire 与 syzbot patch 存档交叉核对。"
description: "解读即将随 Linux 7.5 合入的 HFS/HFS+ 时间戳修复：这两个苹果老文件系统的 Linux 驱动有从 2025 年初就已知的时间戳回绕问题（xfstests generic/258 失败）。HFS+ 的 32 位磁盘字段是自 1904-01-01 起的秒数，只能表示到 2040-02-06；现有驱动把任何低于 HFSPLUS_UTC_OFFSET（1970-01-01）的磁盘时间戳误判为 2040-2106 之间，并用时间戳低 32 位加偏移算磁盘值，导致 1970 年前时间完全错。三补丁：①修正 __hfsp_mt2ut/__hfsp_ut2mt 解析逻辑、把磁盘时间戳当无符号 1904 基准秒，定义 HFS_UTC_OFFSET/HFS_MIN/MAX_TIMESTAMP_SECS 于 include/linux/hfs_common.h，由 hfsplus_fill_super() 设置 sb->s_time_min/max/gran——修好 generic/258 但范围限制到 2040-02-06；②把 2040 年后时间存进内部扩展属性——磁盘写最大值 0xFFFFFFFF（HFSPLUS_EXT_TIMESTAMP_MARK），真实值以大端 64 位自 1970 秒数存 xattr（linux_hfs.create_date_u64/content_mod_date_u64/attribute_mod_date_u64/access_date_u64），sb->s_time_max 设 TIME64_MAX；读路径见标记取 xattr、xattr 不存在（Mac OS X 创建或无 Attributes File）用 HFS_MAX_TIMESTAMP_SECS，写路径在 catalog 树锁下操作、时间未变不重写、重新可表示清陈旧 xattr、xattr 失败不致命只 clamp；内部 xattrs 对 listxattr() 隐藏、不能经 osx.* 改；经典 HFS 用备用 catalog 字段类似处理；③新增 hfsplus_time KUnit 测试。测试：KASAN+lockdep 上 1950、2040-02-06 及后一秒、2050、2106、2200 的文件/目录/硬链接 mtime/atime/创建日期跨挂载保持、fsck.hfsplus OK、两 KUnit 套件与 xfstests generic/001/002/013/020/075/112/236/258 通过。背景：去年 Linux 一度考虑删 HFS/HFS+ 支持、维护者接管持续改进；苹果已在 macOS 10.15 放弃 HFS、macOS 27 弃用 HFS+，上游不处理 2040 翻转——Linux 却要为 2040 年后分区做好准备，补丁在 hfs.git for-next 排队等 7.5。判断：内核维护的长期主义——为连原厂都放弃的老文件系统修到 2200 年。"
published: true
---

12 月 8 日，Phoronix 报了一条乍看很冷门的消息：**Linux 正在修 HFS/HFS+ 文件系统的 2040 年时间戳问题。**

但把补丁原文读完会发现，这是一个很有意思的故事——**苹果自己都已经放弃的文件系统，Linux 内核维护者还在认认真真地给它修 bug，而且一直修到 2200 年。**

## 一、问题：一个从 1904 年开始的 32 位计数器

HFS+ 把时间戳存在 **32 位无符号整数字段**里，含义是**自 1904 年 1 月 1 日以来的秒数**。32 位能表示的范围到 **2040 年 2 月 6 日**为止。

问题出在现有驱动的处理逻辑上。补丁作者 **Viacheslav Dubeyko** 写得非常详细：

> 当前 HFS+ 驱动把任何**低于 `HFSPLUS_UTC_OFFSET`（1970-01-01）**的磁盘时间戳，都当成**2040 年到 2106 年之间**的时间。而且它通过「时间戳低 32 位 + 偏移」来计算磁盘值。结果是：**任何 1970 年 1 月 1 日之前的时间都被完全错误地转换**，xfstests 的 `generic/258` 因此失败。

这个 bug **从 2025 年初就已知**，终于要在 Linux 7.5 里解决。

## 二、三组补丁，分两步走

补丁系列有三部分，思路很清晰：

### 第 1 步：先把「回绕」修对（但只能到 2040）

第一个补丁修正 `__hfsp_mt2ut()` 和 `__hfsp_ut2mt()` 的逻辑：**把磁盘时间戳当作自 1904 年起、以 1904 为基准的无符号秒数**。

新增 `HFS_UTC_OFFSET`、`HFS_MIN_TIMESTAMP_SECS`、`HFS_MAX_TIMESTAMP_SECS` 到 `include/linux/hfs_common.h`，由 `hfsplus_fill_super()` 设置 `sb->s_time_min`、`s_time_max`、`s_time_gran`。

**结果**：修好了 `generic/258`——**但支持范围被限制在 2040 年 2 月 6 日之前**。

### 第 2 步：2040 年之后的时间存进扩展属性

第二个补丁才是真正的「续命」方案：

- 磁盘上的 32 位字段**存最大值 `0xFFFFFFFF`**（记作 `HFSPLUS_EXT_TIMESTAMP_MARK`，即「看 xattr」的标记）；
- **真实时间**以**大端 64 位**（自 1970-01-01 起的秒数）存进 catalog 记录的**内部扩展属性**：

  ```
  linux_hfs.create_date_u64
  linux_hfs.content_mod_date_u64
  linux_hfs.attribute_mod_date_u64
  linux_hfs.access_date_u64
  ```

- `sb->s_time_max` 提升到 `TIME64_MAX`。

**读路径**：看到磁盘上是标记值，就去 xattr 取真实值；**如果 xattr 不存在**（比如这条记录是 Mac OS X 创建的、或者卷根本没有 Attributes File），就用 `HFS_MAX_TIMESTAMP_SECS`（2040-02-06）作为回退。

**写路径**：`hfsplus_cat_write_inode()` 在 **catalog 树加锁**的状态下存时间戳（和 `__hfsplus_setxattr()` 保持一致的锁顺序：catalog tree → attributes tree）；时间戳没变就不重写 xattr；当时间重新能被 32 位字段表示时，**清除过期的 xattr**；**xattr 操作失败不是致命错误**——时间会被 clamp，其余 catalog 记录照样保存。

还有几个很细的考虑：

- **创建日期**：`hfsplus_create_cat()` 对 2040 年之后创建的记录把创建日期存进 xattr；`getattr()` 把真实创建时间报告为 `btime`；硬链接记录继承隐藏目录的创建日期；
- **内部 xattr 对 `listxattr()` 隐藏**，也不能通过 osx 命名空间读取或修改；
- 顺便修了一个 Attributes File 在 sync 中途创建时**没被写进卷头**的问题。

**经典 HFS**（非 HFS+）的做法类似，但**用的是备用 catalog 字段**，而不是 xattr。

### 第 3 步：加测试

第三个补丁新增 **`hfsplus_time` KUnit 测试套件**，检查时间转换逻辑和扩展时间戳支持。

## 三、兼容性：Mac OS X 会怎么看

这套方案是**向后兼容的**，这一点在补丁说明里专门强调：

> Mac OS X 看到的是 **clamp 后的 timestamp（2040 年 2 月 6 日）和一个扩展属性**。如果 xattr 不存在（例如记录由 Mac OS X 创建），驱动就把磁盘上的最大值读成 2040 年 2 月 6 日。

也就是说：

- **Linux 写的 2040 年后的文件**：Mac 会认为是 2040-02-06，但不会损坏；
- **Mac 写的文件**：Linux 读到的是 2040-02-06，符合实际情况（因为 Mac 自己也没法表示更晚的时间）。

这是一种很务实的妥协：**在格式层面extensions 是 Linux 私有的，但不会破坏其他系统的读取**。

## 四、测试有多扎实

补丁作者的测试矩阵值得原样看：

> 在 **KASAN 和 lockdep 内核**上测试了文件、目录和硬链接的 mtime、atime 和创建日期——包括 **1950 年、2040 年 2 月 6 日及其后一秒、2050 年、2106 年、2200 年**，跨重新挂载后都能保持；`fsck.hfsplus` 报告卷状态 OK；`hfsplus_time` 和 `hfsplus_unicode` 两个 KUnit 套件通过；xfstests 的 `generic/001、002、013、020、075、112、236、258` 全部通过。

**「2040 年 2 月 6 日及其后一秒」**这个测试点特别有意思——这正是 clamp 边界和 xattr 路径的分界处。

## 五、背景：苹果走了，Linux 留下来了

这条新闻的真正底色，是文件系统的「生命周期错位」：

- **去年**，Linux 开发者一度在讨论**删掉 HFS/HFS+ 支持**（代码老、用户少、维护成本高）；
- 后来**维护者站出来接手**并持续改进——从那以后就一直有修复和小增强流进来；
- **苹果这边**：macOS **10.15** 就放弃了对 HFS 标准的支持，**macOS 27** 又弃用了 HFS+；
- 结果就是：**上游实现根本不处理 2040 年翻转**，而 Linux 内核决定——**如果你打算在 2040 年之后继续用 HFS/HFS+ 分区，我们会准备好。**

补丁目前在 **hfs.git 的 `for-next` 分支**排队，等待进入 **Linux 7.5**。Phoronix 的最后一句带着一点感慨：

> 我们会看到 HFS/HFS+ 文件系统是否能在 2040 年之后继续留在主线内核里。

## 六、一点判断

这条新闻看起来很冷门，但它把开源维护的几个特质浓缩在了一起：

**第一，长期主义。** 为一个「20 多年前的代码、原厂已放弃、用户所剩不多」的文件系统，把时间戳修到 **2200 年**——这在商业软件里几乎不会发生。它背后的逻辑是：**只要还有人在用，数据的可读性就必须被保护**，哪怕那个「人」在十四年后才出现。

**第二，格式兼容的工程美学。** 这套方案没有改 HFS+ 的磁盘格式（那会让所有其他系统无法读取），而是**用 Linux 私有的内部 xattr 做扩展层**，并精心设计了对 Mac 的回退行为。**「在不破坏别人的前提下把自己需要的信息存下来」**——这是文件系统工程里最难也最讲究的部分。

**第三，Y2K 的另一种形态。** 2040 年的这个 32 位溢出，本质上和 Y2K 是同一类问题：**用有限位数表示时间，然后忘了它会有用完的一天。** 区别在于 Y2K 惊动了全世界，而这个 1904 基准的 32 位计数器只是在 xfstests 里悄悄失败了很多年，直到有人把它当成正经 bug 修掉。

最后一句实用提醒：**如果你有 HFS/HFS+ 格式的旧硬盘（老 Mac 的外置盘、Time Machine 老归档、工业设备里的小分区），别指望 2040 年再处理**。现在就能读的数据，趁现在迁出来——Linux 会准备好 2040 年之后的补丁，但**硬件和介质可不一定**。

## 参考链接

- Phoronix 报道：https://www.phoronix.com/news/HFS-File-Systems-Year-2040
- [PATCH v4 0/3] 补丁系列说明：https://patchew.org/linux/20261120011238.789758-1-slava@dubeyko.com/
- [PATCH v4 2/3] store timestamps after February 2040 in xattrs：https://lkml.indiana.edu/2611.2/15162.html
