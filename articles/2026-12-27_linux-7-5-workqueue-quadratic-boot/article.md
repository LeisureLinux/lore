---
title: "Linux 7.5 workqueue：640 vCPU 启动少等 175 毫秒"
date: 2026-12-27
slug: linux-7-5-workqueue-quadratic-boot
category: 内核/性能
author: FreeLAMP.com
original_source: "一手核对：Phoronix（Michael Larabel，2026-12-26）；lkml 原补丁 [PATCH v2] workqueue: Skip unrelated pools in workqueue_online_cpu()（Saurabh Sengar，`20261208053648.701672-1-ssengar@linux.microsoft.com`）含 v1→v2 变更；上一轮优化 [PATCH] workqueue: Skip redundant unbound updates during CPU bringup（Tejun Heo 已 applied 到 wq/for-7.4-fixes）；Google 侧 [PATCH] workqueue: Skip non-freezable workqueues in freeze and thaw（Samuel Wu，Tejun 回「Applied to wq/for-7.5」）。"
description: "Linux 7.5 合入两笔 workqueue 改动。第一笔来自微软的 Saurabh Sengar：workqueue_online_cpu() 每上线一个 CPU 就遍历所有 worker pool 并逐个拿 wq_pool_attach_mutex，导致绑定池的遍历在启动时呈二次复杂度；改为只走「即将上线的 CPU 自己的池」+ unbound 池哈希。在 640 vCPU 的 Hyper-V guest 上，池遍历从每次上线 277 µs（639 次共 177.1 ms）降到 7.5 µs（共 4.8 ms），smp_init() 从 1005 ms 降到 830 ms，省 175 ms。v2 采纳 Tejun Heo 意见用 scoped_guard() 把 mutex 贯穿两个循环；净改动只有 +5/−10 行。第二笔来自 Google 的 Samuel Wu：freeze/thaw 时跳过不带 WQ_FREEZABLE 标志的工作队列（更新它们是 no-op 却要逐个拿 wq->mutex），Pixel 9 上 thaw_processes 延迟降 4~5%（约 0.7 ms）。值得注意这是微软同一人的第二轮：上一轮「Skip redundant unbound updates during CPU bringup」已进 7.4，把 smp_init() 从 2008 ms 砍到 1054 ms（47.5%）。"
published: true
---

# Linux 7.5 workqueue：640 vCPU 启动少等 175 毫秒

> 一手核对：[Phoronix](https://www.phoronix.com/news/Linux-7.5-Workqueue)（Michael Larabel，2026-12-26）、lkml 原补丁 [PATCH v2] workqueue: Skip unrelated pools in workqueue_online_cpu()、上一轮进 7.4 的同类补丁、Google 的 freeze/thaw 补丁。

**Linux 7.5 的 workqueue 拉取里合了两笔改动，一笔给多核启动，一笔给手机休眠。两笔都只有一个特点：把「明明不用做的事」删掉。**

## 问题：启动时，每个 CPU 都要巡视整个机房

微软的 Saurabh Sengar 在补丁里把问题描述得很干净：

> `workqueue_online_cpu()` 会遍历**每一个** worker pool，并且对**绑定在其他 CPU 上的池**也照拿 `wq_pool_attach_mutex`。对每个 CPU 都这么来一遍，绑定池的遍历就变成了启动时的二次复杂度。

`workqueue_online_cpu()` 是内核在某个 CPU 上线（热插拔或开机时把别人拉起来）时调用的回调。原来的循环是「先把所有池过一遍，再判断这个池跟我有没有关系」——**判断的成本已经付了，锁也已经拿了**。

改法很朴素：**只走跟我有关的池。**

```c
scoped_guard(mutex, &wq_pool_attach_mutex) {
        for_each_cpu_worker_pool(pool, cpu)
                rebind_workers(pool);

        hash_for_each(unbound_pool_hash, bkt, pool, hash_node)
                restore_unbound_workers_cpumask(pool, cpu);
}
```

三个细节值得说：

- `for_each_cpu_worker_pool(pool, cpu)` 这个 per-CPU 迭代器**天生会跳过 BH 池**——原来那行 `if (pool->flags & POOL_BH) continue;` 就不用写了。
- 原来要遍历的「所有未绑定池」，其实跟 `unbound_pool_hash` 里的是同一批（持 `wq_pool_mutex` 期间 hash 和 IDR 一致），所以直接走 hash 遍历。
- **v2 才变成现在这样。** v1 是在两个循环里各自拿放 `wq_pool_attach_mutex`；Tejun Heo 在评审时让把它提出来，用 `scoped_guard()` 一次性贯穿两个循环。所以最终 diff 只有 **+5 / −10 行**——比 v1 的 +8/−9 还小。

## 实测：640 vCPU 的 Hyper-V 虚拟机

| 指标 | 改前 | 改后 | 变化 |
|---|---|---|---|
| 池遍历（639 次上线） | **177.1 ms** | **4.8 ms** | **−172.3 ms** |
| 每次上线开销 | 277 µs | **7.5 µs** | −97% |
| `smp_init()` | **1005 ms** | **830 ms** | **−175 ms** |

`smp_init()` 就是内核启动时把次级 CPU 一个个拉起来的那个函数。

**为什么值得为一台 640 vCPU 的虚拟机改 5 行代码**：因为这一项开销是**随 CPU 数二次增长**的。补丁说明最后一句是：开销随 CPU 数二次增长，**机器越大省得越多**——而核数只会一年比一年多。

## 这不是微软第一次来修这里

**同一作者、同一函数、上一轮已经进 7.4 了。** 上一笔补丁叫 `workqueue: Skip redundant unbound updates during CPU bringup`，Tejun 直接 applied 到 `wq/for-7.4-fixes`。

它解决的是另一段冗余：在 `workqueue_init_topology()` 之前，所有 CPU 共用同一个 SYSTEM pod（覆盖全部 possible CPU），所以未绑定工作队列的 effective cpumask 和 per-pod cpumask **本来就是一样的**，每次 CPU 上线去更新一次纯属白做——但在那之前每上线一个 CPU 都会遍历 640 个 possible CPU × 8 个 unbound workqueue，合计 **3,271,680 次 `unbound_wq_update_pwq()` 调用**。

| 指标 | 改前 | 改后 | 变化 |
|---|---|---|---|
| `smp_init()`（v7.3 内核，同台 640 vCPU VM） | **2008 ms** | **1054 ms** | **−47.5%** |

**两轮加起来：2008 ms → 830 ms，一个 640 vCPU 的 VM 光是 smp_init 就省了一秒多。** 而且两轮都是「这个操作本来就是 no-op，所以别做了」——**不是优化算法，是删掉不必要的重复**。

## 同一批拉取里的第二笔：Pixel 9 的休眠

来自 Google 的 Samuel Wu，标题也在说同一件事：`workqueue: Skip non-freezable workqueues in freeze and thaw`。

道理一样：`wq_adjust_max_active()` 对**不带 `WQ_FREEZABLE` 标志**的工作队列本来就是 no-op（它们的 `saved_max_active`/`saved_min_active` 从不变化），但 freeze 和 thaw **两个**路径都要为链上每个 wq 拿一次 `wq->mutex` 再调它。既白做，还增加锁竞争。

改动就是两处 4 行：

```c
if (!(wq->flags & WQ_FREEZABLE))
        continue;
```

效果（Pixel 9，v7.3 内核）：**`thaw_processes` 延迟在系统休眠时稳定降 4~5%，约 0.7 ms。**

**这条对普通用户的体感意义可能比那 175 ms 更大**——休眠唤醒是天天发生的事，而且 0.7 ms 是每次挂起/恢复都要交的固定税。

## 我的判断

**这条新闻的正确定位是「一句大实话」：内核启动慢，很多时候不是算法不行，是代码替每个 CPU 都做了一遍对它自己无效的事。**

三个值得记住的点：

1. **二次复杂度往往藏在「先遍历全体、再筛选」的写法里。** 把判别条件写在循环体外，用正确的迭代器（`for_each_cpu_worker_pool` 自带跳过 BH 池），复杂度就掉回线性。这跟 2026 年那一串「8~21% 提升大目录列举」「18x 的 landlock 优化」是同一类活。
2. **Tejun Heo 的评审意见是全文技术含量最高的一步**：把 mutex 从「每个循环各一次」变成 `scoped_guard()` 一次贯穿——**锁的粒度不是越多越好，覆盖范围越连贯越好**。
3. **微软两年内连修两轮，都是自己 VM 场景下的实测数据**（640 vCPU Hyper-V guest）。**这类补丁的驱动力从来不是社区情怀，是云厂商自己的开机队列**——但省下来的时间，全世界用同等核数的人都拿到。

**如果你在跑大核数服务器或高 vCPU 虚拟机，Linux 7.5 值得为一个「启动快 0.2 秒」而升级吗？** 单独看 175 ms 不值。但跟 7.4 那 954 ms 合起来看，**一台机器每次开机少等一秒多**，批量重启/弹性扩容时就是实打实的差别。

## 参考

- [Phoronix：Microsoft Helps Optimize Linux Boot Process For Many-Core Systems](https://www.phoronix.com/news/Linux-7.5-Workqueue)（Michael Larabel，2026-12-26）
- [PATCH v2] workqueue: Skip unrelated pools in workqueue_online_cpu()（Saurabh Sengar，2026-12-08，含 v1→v2 diff）
- [PATCH] workqueue: Skip redundant unbound updates during CPU bringup（同作者，已进 `wq/for-7.4-fixes`）
- [PATCH] workqueue: Skip non-freezable workqueues in freeze and thaw（Samuel Wu，2026-11-15，Tejun Heo：Applied to wq/for-7.5）
