---
title: "Linux 内核 qdisc 0-day：潜伏 17 年，补丁只有 17 行"
date: 2026-12-27
slug: linux-qdisc-lpe-17-years
category: 安全/内核漏洞
author: FreeLAMP.com
original_source: "一手核对：作者原文 [Linux - qdisc] Linux universal LPE in qdisc（nasm，2026-12-26，https://nasm.re/posts/linux-lpe/）；配套篇 [Ubuntu - Apparmor] Bypassing restrict_unprivileged_userns with fork + setns（2026-12-25）；补丁 [PATCH] net/sched: reject re-grafting existing qdiscs onto another TX queue（Alexis GUERIN (nasm)，lore.kernel.org message-id 7A-L0Vts7lD_…@proton.me，Reviewed-by: Jamal Hadi Salim）；Fixes commit 6ec1c69a8f64（Patrick McHardy，2009-09-06）。"
description: "2026-12-26 研究者 nasm（Alexis GUERIN）公开 Linux 内核 qdisc 的 0-day 本地提权：__tc_modify_qdisc() 走 handle 查找时只做数字检查 q->parent == tcm->tcm_parent，用 Rtnetlink RTM_NEWTFILTER 挂未知 classifier 名吊住子 qdisc 引用（16 线程），删父 qdisc 后在另一个 TX 队列上重建同 classid 的父并把子按 handle 再挂过去，graft 不更新子 qdisc 的 dev_queue → sch_tree_lock() 会拿旧队列的 root 锁，而数据面走新队列的锁，两侧不再互斥 → drr_delete_class() 的 kfree 与 drr_enqueue/dequeue 竞争，做出 drr_class UAF 与 stale active list，两条 qdisc 的 active 链表指向同一 class → 同一 skb 双次释放 → 页级 double-free → Dirty Pagetable 覆写 /etc/passwd 页 → su 得 root。引入 commit 6ec1c69a8f64（2009 年，classful multiqueue dummy scheduler）；需 userns + CAP_NET_ADMIN；作者称 3.8 至当前 upstream 均受影响，实测 Ubuntu 26.04（7.0.0-56-generic）、NixOS、6.8、6.15、upstream；Ubuntu 的 AppArmor userns 限制可用 fork + setns 绕过（setns 走 userns_install() 不触发 apparmor_userns_create 钩子）。补丁 net/sched/sch_api.c 抽出 qdisc_select_dev_queue() 并对跨 TX 队列 re-graft 返回 -EINVAL（+17/−10），获 Jamal Hadi Salim Reviewed-by；截至发稿无 CVE，已报 Red Hat。缓解：关闭未授权 userns（Debian 系 kernel.unprivileged_userns_clone=0，RHEL 系 user.max_user_namespaces=0）。"
published: true
---

# Linux 内核 qdisc 0-day：潜伏 17 年，补丁只有 17 行

> 一手核对：作者原文 [Linux - qdisc] Linux universal LPE in qdisc（nasm，2026-12-26）、配套篇 [Bypassing restrict_unprivileged_userns with fork + setns](https://nasm.re/posts/apparmor_bypass/)、[补丁全文](https://lore.kernel.org/all/7A-L0Vts7lD_c6_kIqAQGoW8RGKzQuxep8SUXWWuK09qoRSjTYP5xUEJ1MXu4r2g5pjlQlepGd_voPVshvTt4YrIlkDbPXfRDnI679Hiw5s=@proton.me/)、Fixes commit `6ec1c69a8f64`。

**先说结论：这不是一个新漏洞被修好了，是一个 2009 年写下去的设计前提被推翻了。**

2026 年 12 月 26 日，研究者 **nasm**（署名 Alexis GUERIN）公开了一个 Linux 内核 qdisc（队列调度）子系统的 0-day 本地提权。规矩很标准：

| 项 | 内容 |
|---|---|
| 前置条件 | `kernel.unprivileged_userns_clone=1` + `user.max_user_namespaces > 0` + 编译了 `CONFIG_USER_NS` |
| 权限要求 | **userns 内拿到 `CAP_NET_ADMIN`**（补丁说明原文：`An attacker with CAP_NET_ADMIN in a user namespace can reach this path.`） |
| 影响范围 | 作者称 **3.8 到当前 upstream 的所有发行版**都受影响 |
| 源头 | 2009-09-06 的 commit `6ec1c69a8f64`「新增带分类的多队列哑调度器」（Patrick McHardy） |
| 补丁 | `net/sched/sch_api.c`，**+17 / −10 行**，`Reviewed-by: Jamal Hadi Salim` |
| CVE | 截至发稿**尚未分配**，已报给 Red Hat |
| 已实测 | Ubuntu 26.04（`7.0.0-56-generic`）、NixOS、v6.8、v6.15、upstream |

**为什么是 17 年？看那条被信任了 17 年的检查。**

## 一、根因：只比了一个数字

qdisc 是一棵树。把 `mq`（多队列）当根，每个 TX 队列一个类，类下面再挂实际调度器：

```
root mq 30:
  ├── class 30:1 (txq0) -> default
  └── class 30:2 (txq1) -> X = drr 2:
        └── class 2:1
              └── Z = drr 3:
```

现在要往 `X` 的 `2:1` 上再挂一个子 qdisc。`__tc_modify_qdisc()` 的流程是：

```c
p = qdisc_lookup(dev, TC_H_MAJ(clid));   // 找到 X
q = qdisc_leaf(p, clid, extack);          // 找到 Z
...
if (!q || !tcm->tcm_handle || q->handle != tcm->tcm_handle) {
        ...
        q = qdisc_lookup(dev, tcm->tcm_handle);   // 按 handle 在整个 dev->qdisc_hash 里找
        if (!q)
                goto create_n_graft;
        if (q->parent != tcm->tcm_parent)         // ← 唯一的归属检查：数字比较
                return -EINVAL;
        ...
        qdisc_refcount_inc(q);
        goto graft;
}
```

**关键点在第 6 行：`q->parent != tcm->tcm_parent` 只是一次数值比较。**

`qdisc_lookup()` 在 `dev->qdisc_hash` 里按 handle 找非 root qdisc。**一个已经从父节点摘掉的 qdisc，在被真正销毁之前仍然留在那张 hash 表里**——如果还有别人拿着它的引用，它可以活得比父节点还久。

**于是只要「数字对得上」，内核就会把一个 qdisc 挂到另一个 TX 队列的树上。**

## 二、完整的攻击链（四步）

### 第 1 步：把 Z 的引用吊住

怎么让 Z 在父节点 X 被删之后还活着？作者用了一个很巧的手段：

> 对 Z 发 `RTM_NEWTFILTER`，`TCA_KIND = "drrpin00"`（一个不存在的 classifier 名），内核会走 `request_module("cls_drrpinNN")`，返回 `-ENOENT`，顺手把 Z 的引用释放掉。

**单次只是「拿一下再放」，但只要开 16 个线程持续轰炸，Z 的 refcount 就会一直被拽在 > 0。**

### 第 2 步：删掉父节点，Z 变成孤儿但没死

对 X 发 `RTM_DELQDISC`，内核遍历子节点调 `qdisc_put(Z)`：

```
AFTER:
mq 30:
  ├── 30:1 (txq0) -> default
  └── 30:2 (txq1) -> default
Z 仍然活着，仍然在 dev->qdisc_hash 里：
  Z->handle    = 3:
  Z->parent    = 2:1     (0x00020001)
  Z->dev_queue = txq1
  0 < Z->refcnt < 17
```

### 第 3 步：在另一个 TX 队列上重建 X，把 Z 挂回去

**在 tx0 上**（不是 tx1）用同样的 classid 重建 `X = drr 2:`，再拨同样的 class `2:1`。这时候注意：

- 新建的 X **不知道 Z 的存在**，它的 leaf 是 `NULL`
- 所以流程走到 `qdisc_lookup(dev, tcm->tcm_handle)` → 命中那个孤儿 Z
- `Z->parent == tcm->tcm_parent` —— **数字完全一样，检查通过**
- `qdisc_refcount_inc(Z)` → `goto graft` → Z 被挂到 tx0 上的 X

**但 graft 路径不会更新 `Z->dev_queue`。** 作者原话：

> `qdisc_replace` 实际上只把孩子链接到父节点，仅此而已。整个过程里只有 `new->depth` 在 `qdisc_graft` 中被覆写——**结果是我们得到一个合法的 Z，它指向旧的 dev_queue（tx1），却属于 tx0**。

```
mq 30:
  ├── 30:1 (txq0) -> X = drr 2:   X->dev_queue = txq0
  │     └── class 2:1 -> Z = drr 3:
  │            Z->parent    = 2:1
  │            Z->dev_queue = txq1    ← 还是旧队列！
  │            Z->refcnt    = 1
  │              └── class 3:1
  └── 30:2 (txq1) -> default leaf
```

### 第 4 步：两把锁保护同一个对象 → UAF

这是整个漏洞的爆炸点。对非 `MQROOT` 的 qdisc（比如 `sch_drr`），`sch_tree_lock()` 是**通过 `dev_queue->qdisc_sleeping` 去解析该拿哪把 root 锁**的。

于是：

- **控制面**（删 class）拿的是 **txq1** 的 root 锁（因为 `Z->dev_queue` 还是 txq1）
- **数据面**（入队/出队）走的是 **txq0** 的树，拿的是 **txq0** 的锁

**两把不同的锁保护同一个 `struct drr_class`——等于没有保护。**

补丁说明把后果写得干净：

> `drr_delete_class()` 清空子队列、从 clhash 摘掉、解锁、立即用 `kfree()` 释放 `struct drr_class`——与 `drr_enqueue()` / `drr_dequeue()` 对同一个类的访问竞争，产生 use-after-free。

## 三、从 UAF 到 root：stale active list → Dirty Pagetable

作者的利用写得不含糊，路径是 **page-level double-free**，比常见的「重排一个对象」更狠：

1. 并发删 `3:1` 同时立刻在另一个 qdisc W 里建 `4:1` —— **`kmalloc-128` 复用 `drr_class` 的槽位**
2. Z 的 active 链表上还留着**指向旧 `3:1` 的指针**（`list_del_init` 与 `list_add_tail` 打起来了）
3. 于是 **Z 和 W 的 active 链表指向同一个 `drr_class`**，两条路径各自 dequeue 同一个 `skb`
4. **同一个 skb 被释放两次** → 用 pipe page tee 进 UDP 包，得到干净的页级 UAF
5. 上 **Dirty Pagetable**（改写 PTE 页）→ 覆写 `/etc/passwd` 那一页，塞进一个后门 root 用户 → `su` 拿 shell

日志里最后是这么结尾的：

```
[+] target page overwritten: va=0x730200401000 pool=1/1022 entry=1 wave=4
[+] root shell ready (user=nasmbackdoor su=/usr/bin/su)
# id
uid=0(root) gid=0(root) groups=0(root)
```

**要跑通它所花的功夫并不少**，值得记两个细节，因为它说明了这种竞态类漏洞为什么难：

- **用 GSO 包当「闸门」**：在 tx0 上持续发 GSO 包让 `X'->running == true`，这样目标包入队后 `qdisc_run()` 看到已经在跑就跳过 dequeue，**队列得以积累、`drr_enqueue()` 得以和删除并发**
- **跨 namespace 发 UDP frag**：Linux 在 IP 转发路径会覆盖 `skb->priority`（`ip_fwd_update_priority` + `rt_tos2priority`），**所以必须从另一个 namespace 往 W 的 veth 发**，`SO_PRIORITY` 才不被改掉
- **时机靠读 stats 校准**：用 guard class 的 GSO 包群把 drain 推迟，读 tclass stats 判断 W 开始排 class 4:1 的那一刻再触发

## 四、补丁：17 行，两个动作

```c
+static struct netdev_queue *qdisc_select_dev_queue(struct net_device *dev,
+                                                   struct Qdisc *p,
+                                                   struct tcmsg *tcm)
+{
+       if (p && p->ops->cl_ops && p->ops->cl_ops->select_queue)
+               return p->ops->cl_ops->select_queue(p, tcm);
+       if (p)
+               return p->dev_queue;
+       return netdev_get_tx_queue(dev, 0);
+}
```

然后在那条「按 handle 复用已有 qdisc」的分支里加一道门：

```c
+       if (q->dev_queue != qdisc_select_dev_queue(dev, p, tcm)) {
+               NL_SET_ERR_MSG(extack,
+                       "Cannot move an existing qdisc to a different TX queue");
+               return -EINVAL;
+       }
```

**动作一：把原来内联在三处、写法重复的「选哪个 TX 队列」抽成一个函数。**
**动作二：禁止跨 TX 队列 re-graft。**

补丁说明里还交代了它的分寸感：

> 重新把一个已经存在的 qdisc 挂回**它自己被选中的那个队列**（比如同一个 mq class 上的重新挂载）不受影响。

**所以这不是过度收紧，只堵了那一条被证明能走的缝。**

`Fixes: 6ec1c69a8f64` —— **一行 Fixes 落回 2009 年。**

## 五、Ubuntu 的 AppArmor 限制也被绕过（另一篇）

这是这件事最麻烦的部分。

Ubuntu 默认开着 `kernel.apparmor_restrict_unprivileged_userns=1`（还有个 `_unconfined=1`），目的就是**在本挖洞需要 userns 的情况下先把路封掉**。nasm 在 12 月 25 日（比主贴早一天）另发了一篇专门讲怎么绕：

**用 `fork` + `setns`。**

思路的核心在源码注释里：

```
// setns(userns) calls userns_install() -> set_cred_user_ns(), which sets full
// caps for the namespace but never invokes userns_create
```

**AppArmor 的限制挂在「创建 user namespace」这条路径上**（`apparmor_userns_create()` 钩子）。而 `setns()` 带着一个现成的 userns fd 进去，走的是 `userns_install()` → `set_cred_user_ns()`，**这个钩子根本不触发**。

他给的做法是：子进程 `unshare(CLONE_NEWUSER)` 后在管道上等；父进程作为该 ns 的 owner（`cap_capable()` 认它有全部权限）替子进程写 `setgroups`/`uid_map`/`gid_map`；然后**父进程打开 `/proc/<pid>/ns/user`，杀掉子进程，再 `setns(nsfd, CLONE_NEWUSER)`** —— 它就拿到了一个「完全权限的 userns」，而整个过程没触发过一次 `userns_create`。

作者注明：**这个 setns 绕过「不需要任何带 userns 允许的已装二进制」，而且在两个 AppArmor 开关都开着的情况下都能用。**

## 六、怎么处置

**这不是一个「装上补丁就好」的问题——现在还没有补丁进树。** 补丁是 12 月 26 日发到 netdev 的，拿到 Jamal Hadi Salim 的 `Reviewed-by`，但截至发稿未合入。

**在补丁落地前，能做的只有一件事：断掉那条需要 userns 的路。**

| 发行版系 | 命令 |
|---|---|
| Debian / Ubuntu | `sysctl -w kernel.unprivileged_userns_clone=0` |
| RHEL / Alma / Rocky 系 | `sysctl -w user.max_user_namespaces=0` |

⚠️ **两个重要限定：**

1. **这治的是「未授权用户拿到 userns」这条路，不是漏洞本身。** 补丁说明写得很直白：**任何已经在 userns 里持有 `CAP_NET_ADMIN` 的进程**照样能走到这条路径——**容器、rootless Podman、Flatpak 沙箱这类本来就需要 userns 的场景，关掉它会把功能一起关掉**。
2. **关掉 userns 也挡不住「本来就有特权」的攻击者。** 这是**本地提权**，攻击者得先在机器上有个普通账号（或有个能跑代码的服务）。**共享托管、多用户服务器、给学生开 ssh 的机器，才是这枚雷真正要命的地方。**

**另外值得说一句：** 网上流传的「临时缓解」都没验证过，**关 userns 会影响容器和沙箱**——这一步要在能接受功能损失的机器上做，别在跑生产容器的宿主上白天动手。

## 七、我的判断

**这个洞的技术含量不在「17 年」，在它推翻的前提。**

- **17 年前的代码假设「handle 唯一的 qdisc 一定是自己的」**。`q->parent != tcm->tcm_parent` 这行检查看起来天经地义——一个 parent 只有一个 handle，谁会把同一个 handle 挪到另一个队列上去？**但 `mq` 多队列调度器引入后，同一个 classid 可以在每个 TX 队列上各存在一份。** 数字相同不等于归属相同，这个前提从 2009 年起就不再成立了。
- **它的放大链特别干净**：一次数值检查绕过 → 一个陈旧指针 → 两把不同的锁 → UAF → 两条 active 链表指向同一个对象 → **同一份内存被释放两次** → 页级 UAF → Dirty Pagetable → root。**没有一处是「运气好撞上的」，每一步都有确定的因果关系。**
- **AppArmor 那一篇更值得抄**：一个「限制」做到最后是**挂在创建路径上的钩子**，那**任何绕过创建、直接拿现成对象的路径都从旁边绕过去了**。`setns` 是个经典例子——这类「用钩子做限制，但对象可以被搬运」的模式，值得在所有 LSM 策略上重新过一遍。

**处置优先级：** 如果你跑共享主机 / 多用户机器 → **现在就关 userns**，然后等补丁。如果你跑容器平台 → **测一遍关掉会不会挂**，再决定。

## 参考

- 原文：[Linux - qdisc] Linux universal LPE in qdisc（nasm，2026-12-26，含完整 RCA、利用链与日志）
- 配套：[Ubuntu - Apparmor] Bypassing restrict_unprivileged_userns with fork + setns（2026-12-25）
- 补丁：[PATCH] net/sched: reject re-grafting existing qdiscs onto another TX queue（Alexis GUERIN (nasm) `<kernelresearch@proton.me>`，`Reviewed-by: Jamal Hadi Salim`）
- `Fixes: 6ec1c69a8f64`（Patrick McHardy，2009-09-06，mq 多队列哑调度器）
- 社区讨论：netcup 论坛关于「userns/qdisc 本地提权」的讨论帖（含演示视频与暂缓措施）
