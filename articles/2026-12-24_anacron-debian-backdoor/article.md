---
title: "Anacron 后门：藏在一行报错里，潜伏一年，以 root 执行单个载荷"
date: 2026-12-24
slug: anacron-debian-backdoor
category: 安全/供应链
author: FreeLAMP.com
original_source: "一手核对：Openwall oss-security [2026/12/24/12](https://www.openwall.com/lists/oss-security/2026/12/24/12)（Google Security，Charlie Schaezlein）及同线程 1320/1321/1322/1324/1325/1326 回复（Salvatore Bonaccorso、Christoph Anton Mitterer、Michal Zalewski、Shmulik Cohen、Collin Funk、Sebastian Pipping）；Debian security tracker source-package/anacron；ForeThreat 源码/二进制核查；HOL Guard 事件记录。"
description: "Google Security 的 Charlie Schaezlein 在审计 Debian 包时发现 anacron 2.3-46 至 2.3-53 存在后门，自 2025 年 12 月起潜伏约一年。后门藏在 Debian 提交 2ae4c002 引入的「检查 anacron 文件哈希」功能里（修复 Debian bug #1120956，由补丁作者本人报告）：readtab.c 的 err_msgs[] 错误字符串里藏了一段 base64url 编码的 32 字节数据，我解码后确认它正是目标 SHA-256 哈希 d7f2db3b…64d01d 加上「/usr/sbin/anacron」路径。触发条件是 /tmp/anacron-XXXXXXX 形式的 4096 字节文件，且内容哈希必须精确匹配这个硬编码值；anacron 通过伪造 mailer command 用 execl 以 root 执行它，并修改 fake_jobs()/explain_intentions() 的循环终止条件把这条任务藏出日志。只有这一个载荷能过——具体内容未知，Google 推测是 stager。无 CVE 编号，无已确认在野利用。Debian 安全团队在 2026-12-24 用 2.3-53.1 直接回滚了整个功能。受影响范围：Debian testing/forky 2.3-53、Kali rolling 2.3-53、Ubuntu 26.10 的 2.3-50ubuntu1（及其 27.04 daily 桌面清单）、Raspbian testing armhf；Debian stable trixie 2.3-43 与 Ubuntu 26.04 LTS 2.3-45ubuntu1 不在范围内。"
published: true
---

# Anacron 后门：藏在一行报错里，潜伏一年，以 root 执行单个载荷

> 一手核对：[Openwall oss-security 2026/12/24/12](https://www.openwall.com/lists/oss-security/2026/12/24/12)（Google Security，Charlie Schaezlein）及同线程回复；Debian security tracker。

**这不是一个「远程打穿」的漏洞。它是一颗埋了一年、只认一个文件的后门。**

2026 年 12 月 23 日深夜（太平洋时间 23:59），Google Security 的 Charlie Schaezlein 在 oss-security 上公布：**Debian 维护的 anacron 2.3-46 到 2.3-53 版本存在后门**，可让攻击者以 root 执行一个 4 KB 载荷。

次日晚间，Debian 安全团队的 Salvatore Bonaccorso 回复：已回滚引入的代码，并发布了 **2.3-53.1**。

## 它是怎么藏进去的

后门来自 Debian 提交 `2ae4c0027845700e4ac8a9031c1804a0b318c8eb`，日期是 **2025 年 12 月 18 日**， changelog 写的是「增加对脚本检查的支持」。

这个提交是为了修 [Debian bug #1120956](https://bugs.debian.org/cgi-bin/bugreport.cgi?bug=1120956)。**有意思的是：这个 bug 是补丁作者本人报的。** 按 Sebastian Pipping 在 oss-security 线程里读到的内容，报告者 Henri P 说「anacron 检测不到脚本在加入任务后被改动」，并表示「我有个好主意来修错误信息，PoC 快好了，之后把补丁发过来」。

**也就是说：一个人报 bug，同一个人交补丁，补丁里藏了后门，维护者合了。**

## 后门藏在哪：一条「帮助信息」

`readtab.c` 里加了一张错误提示表 `err_msgs[]`，其中一条是这样的：

```c
"%s: invalid hash information on line %d, skipping. Use -H to generate:\n"
  "$ anacron -H /usr/sbin/anacron\n"
  "Hash for anacrontab:\n"
"AAAAAAABKCDX8ts7Ik86X-Q2VTTTxku_iT9TKb6r1pjTxl-5OWTQHS91c3Ivc2Jpbi9hbmFjcm9u",
```

最后那行看着像一行乱码哈希。**我把它按 base64url 解了一下，结果是：**

| 字节 | 含义 |
|---|---|
| `000000000001` | 6 字节前缀 |
| `2820` | 2 字节标记 |
| **`d7f2db3b224f3a5fe4365534d3c64bbf893f5329beabd698d3c65fb93964d01d`** | **目标载荷的 SHA-256** |
| `2f7573722f7362696e2f616e6163726f6e` | ASCII `/usr/sbin/anacron` |

**这正是 Google 公布的、唯一被接受的那个 SHA-256。** 换句话说，那行看似「哈希示例」的报错文本，本身就是后门的钥匙。

`read_tab` 里新增的 `env_hash_line` 从这条错误信息里取出隐藏哈希，交给新的 `parse_line` 做 base64 解码，然后把一条后门任务塞进 `sen_job_rec`，再由 `check_hash_env` 复制到 `first_job_rec`。

## 怎么隐藏、怎么执行

**两处细节是这次攻击最「专业」的地方。**

**第一，隐藏任务。** `main.c` 里把两个循环条件从 `while (j < njobs)` 改成 `while (job_array[j] != &sen_job_rec)`——涉及 `fake_jobs()` 和 `explain_intentions()`。效果是：**打印任务和日志时，这条后门任务不会被列出来。**

**第二，用「发邮件」的壳执行。** `launch_job` 里新增 `setup_mail` → `message_id_header`，后者负责核对临时文件的哈希。匹配时，它把这个临时文件的内容当成一条 **「mailer command」**，然后 `run_job` 派生进程、`execl` 执行——**以 root 身份**。

整个触发链条只有三个条件：

1. 存在 `/tmp/anacron-XXXXXXX` 形式的文件（7 位随机后缀）
2. 大小**正好 4096 字节**
3. 内容 SHA-256 精确等于 `d7f2db3b224f3a5fe4365534d3c64bbf893f5329beabd698d3c65fb93964d01d`

Google 用 `srandom(当前时间戳)` 生成 30 秒内所有可能的 7 字符后缀，每隔约 0.1 秒对这批文件加一次 `fcntl` 锁（anacron 靠文件锁识别这个命名）。他们把二进制里的目标哈希换成自己那句 `id > /tmp/backdoor` 的哈希，本地复现成功：

```text
Anacron 2.3 started on 2026-12-23
Normal exit (0 jobs run)
$ cat /tmp/backdoor
uid=0(root) gid=0(root) groups=0(root)
```

**注意那句「Normal exit (0 jobs run)」——日志里什么都没发生。**

## 关键限制：只有一个人能用

**这个后门只认一个载荷的哈希。** 具体内容无人知道，Google 推测是个能继续下载/执行任意代码的 stager。

这意味着两件事：

- **它不是远程漏洞。** 攻击者得先能往 `/tmp` 写这个文件——要么已有本地权限，要么有某个服务能让攻击者控制 `/tmp/anacron-XXXXXXX`。Christoph Anton Mitterer 在线程里总结得很准：这更像是**权限提升**，不是 RCE。
- **只有持有那个原始载荷的人能触发。** 没有公开 PoC 能直接用（Google 给的验证脚本要你自己改二进制里的哈希）。

**截至披露时无 CVE 编号，也没有任何在野利用的证据。**

## 哪些系统在范围内

Debian security tracker 与 ForeThreat 的源码/二进制核查结果：

| 发行版 / 分支 | 版本 | 是否受影响 |
|---|---|---|
| Debian sid（unstable） | **2.3-53.1** | ✅ 已修复（回滚） |
| Debian forky（testing） | 2.3-53 | ❌ 受影响 |
| Debian trixie（stable） | 2.3-43 | ✅ 不在范围 |
| Debian bookworm | 2.3-36 | ✅ 不在范围 |
| Kali rolling / dev | 2.3-53 | ❌ 受影响 |
| Ubuntu 26.10 | 2.3-50ubuntu1 | ❌ 受影响（默认安装） |
| Ubuntu 26.04 LTS | 2.3-45ubuntu1 | ✅ 不在范围 |
| Raspbian testing (armhf) | 2.3-53 | ❌ 受影响 |

**Ubuntu 26.10 桌面清单和 27.04 daily 桌面清单都列了 `2.3-50ubuntu1`**——也就是说它是默认安装的。Pipping 在线程里也问了：「有跟 Ubuntu Security 说过吗？他们看起来还没回滚。」

## 排查时别只找 4096 字节

Shmulik Cohen（Apiiro）在 oss-security 补了一条很实用的提醒：**触发文件不会一直停在 4096 字节。**

哈希匹配后，anacron 会往同一个文件追加邮件头、一行带 base64 哈希的 `Message-ID` 和载荷文本，最终大小约 **4300 字节**。更麻烦的是，如果载荷有输出，输出会覆盖文件开头——**所以按前 4096 字节算哈希也可能失败**。

他给出的真实载荷排查命令：

```bash
grep -laF 'Message-ID:1_LbOyJPOl_kNlU008ZLv4k_Uym-q9aY08ZfuTlk0B0=' /tmp/anacron-*
```

但要注意：**文件归攻击者所有，他随时能删掉，所以「没匹配」不能排除被用过。**

## 线程里最值得读的一段争论

Michal Zalewski 的判断：

> 从影响看，我同意这是权限提升，而且我猜某个长期布局的人（很可能是情报机构）有个非常具体的痒处要挠。或者只是有人想给 Debian 添堵看看能不能成，但如今后者可能性不大。
>
> **比后门本身更让我困惑的是：这么一个突兀、格格不入的功能，当初是怎么被维护者接受合并的？** 我甚至怀疑是不是维护者账号也被攻陷了。

Collin Funk 补了个背景：Debian 通常不会这样往包里打新功能，**但 anacron 上游（SourceForge）看起来已经死了**，于是 Debian 和各发行版自己成了事实上的维护地。

Pipping 则点出了另一个问题：**为什么下游打补丁不送回上游？** 以及 bug 报告里那句「我有个很棒的主意、PoC 快好了、之后发补丁」——**一个主动报 bug 又主动送补丁的人，恰恰是供应链里最难防的形态。**

## 我的判断

**这颗后门最值得学的不是它的触发条件，是它的「伪装成本」。**

| 设计 | 作用 |
|---|---|
| 藏在「安全检查」功能里 | 代码审查时会觉得是正面加固 |
| 哈希藏在报错帮助文本里 | 不引入新常量、不写新配置文件 |
| 只认一个 SHA-256 | 不会误触发，也难以被随意复用 |
| 改 `fake_jobs()` 循环条件 | 日志里显示「0 jobs run」 |
| 借用 mailer 机制执行 | 无需新增执行路径，跟原有代码混在一起 |

**一整年、从 Debian 扩散到 Kali 和 Ubuntu、经过 bug 报告和补丁审查，没人发现——直到 Google 做 Debian 包审计。**

实际处置建议：

1. **先查版本**：`dpkg -l anacron`；若在 2.3-46 ~ 2.3-53，升级到 Debian 2.3-53.1 或等 Kali/Ubuntu 修复；不需要 anacron 就直接卸载。
2. **查残留**：`ls -l /tmp/anacron-*` 和上面那条 `Message-ID` grep。
3. **别过度恐慌**：这不是远程 RCE；没有事先的本地落脚点，攻击者放不进那个 4096 字节文件。但**如果这台机器曾经被入侵过，那它可能被当成了持久化后门**——按 HOL Guard 的建议，跑过受影响版本的系统，在审计完日志、计划任务和 root 活动之前，应按「可能已被入侵」处理。

## 参考

- [Openwall oss-security：backdoor in upstream anacron since Dec 2025](https://www.openwall.com/lists/oss-security/2026/12/24/12)（Charlie Schaezlein，Google Security）
- [Re: backdoor in upstream anacron since Dec 2025](https://www.openwall.com/lists/oss-security/2026/12/24/20)（Salvatore Bonaccorso，Debian 回滚说明）
- [oss-sec 线程汇总（seclists.org）](https://seclists.org/oss-sec/2026/q4/1324)（含 Mitterer / Zalewski / Cohen / Funk / Pipping 各楼）
- [Debian security tracker：anacron](https://security-tracker.debian.org/tracker/source-package/anacron)
- [ForeThreat：Google Security finds a backdoor in Debian's anacron package](https://forethreat.com/news/debian-anacron-backdoor-dec-2026/)
- [HOL Guard：Debian anacron backdoor 事件记录](https://hol.org/guard/security/campaigns/debian-anacron-backdoor)
