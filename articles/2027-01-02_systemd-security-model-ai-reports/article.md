---
title: "systemd 安全模型成文：哪些不算漏洞，以及 Poettering 为什么现在写"
date: 2027-01-02
slug: systemd-security-model-ai-reports
category: 系统/安全
author: FreeLAMP.com
original_source: "一手核对：systemd 仓库 docs/SECURITY_MODEL.md（commit 55b44f17c7c84343ca77d55bc65edcc1b954c637，2027-01-01T07:47:59Z 合入 main；共 1634 行）；PR systemd/systemd#45694《docs: add a beginning of a security model file》（poettering 2026-12-29 开，2027-01-01 合并）；Phoronix（Michael Larabel，2027-01-01）；Freewares.org《systemd writes down what counts as a security bug》（Lounes Hareb，2027-01-01，引 Poettering 公告帖）；TechGefrickel（Andreas Vilsmeier，2027-01-01，指出文档本身未提 AI 动机）。"
description: "2027 年 1 月 1 日 Lennart Poettering 把 docs/SECURITY_MODEL.md 合入 systemd main（PR #45694，1634 行，自称 living document）。文档先分三个词：security boundary（边界被越＝漏洞）、hardening（有缺口只是普通 bug）、safety（防误操作，不防对抗）。信任模型：内核、root（UID 0 + initial userns 全 capability，容器内 root 不算）、配置、管理员的决定；目录可信度 /usr /etc 全信，/var 与 /run 信（例外：镜像树、无特权用户拥有的目录、/run/user/UID、/var/tmp），ESP/XBOOTLDR 不可信（可离线改，每次访问都要认证），/home 只信拥有者，/tmp /var/tmp /dev/shm 不可信。反直觉条款：UID 是边界而进程/会话/终端不是（同一用户的服务互不隔离）；SUID 是边界但脆弱；把权限限定到特定命令行不是边界；环境变量与命令行不适合放密钥（/proc 可见、进程树继承）；用组做「负权限」不支持；删用户不等于吊销 UID（残留 SUID 二进制/进程/fd），别复用 UID。最常被误报的两条：本地用户读到配置文件内容不算漏洞（配置不是秘密，且 D-Bus/Varlink 能查到命令与环境变量；密钥应走 LoadCredential=/LoadCredentialEncrypted=/SetCredentialEncrypted=），以及删除用户后残留对象不算漏洞。DoS 分级：无特权者能崩 PID 1 或让系统不可用＝漏洞；慢/多占资源＝普通 bug（二次复杂度算法算低危漏洞）；/tmp 可猜名字算低危漏洞，写满不算。明确不算漏洞：内存安全错误、assertion、实验性组件、第三方误用。动机：Poettering 在公告里说抱有一点天真的希望——也许一两个 AI agent 读了它，别再来灌无效报告；但文档/commit/PR 本身没提 AI（Phoronix 是推测）。"
published: true
---

# systemd 安全模型成文：哪些不算漏洞，以及 Poettering 为什么现在写

> 一手核对：[systemd/docs/SECURITY_MODEL.md](https://github.com/systemd/systemd/blob/main/docs/SECURITY_MODEL.md)（commit `55b44f1`，2027-01-01 07:47:59 UTC 合入 main）、[PR #45694](https://github.com/systemd/systemd/pull/45694)、[Phoronix 报道](https://www.phoronix.com/news/systemd-Security-Model)、Freewares.org 的公告引述。

**2027 年 1 月 1 日，Lennart Poettering 把一份 1634 行的 `docs/SECURITY_MODEL.md` 合进了 systemd 的 main 分支。** 一句话说清它干了什么：**把「systemd 认为什么是安全漏洞、什么不是」从维护者脑子里的判断，写成了一份可以被引用的文档。**

对普通用户：它不改任何代码、不修任何洞、不需要你升级。**对报漏洞的人和打包的人：它是一份「先看这个再来」的说明书。**

## 一、这份文档是什么，不是什么

PR #45694 在 **2026 年 12 月 29 日**由 poettering 打开，**2027 年 1 月 1 日**合并。作者在 commit message 里自己承认：

他写道，这份 markdown 文档想记录 systemd 里各种安全边界背后的思路，以及什么算漏洞、什么不算。他说自己试着写全，但 systemd 的接口面太大了，所以这确实是一份「活文档」。

文件开头就把这点写死了：**它不完整，没提到的东西，既不意味着是边界，也不意味着不是边界。** 读者对象写明了三类：搞 systemd 的开发者、部署它的管理员与发行版、以及**任何打算报漏洞的人**。

**先定义三个词，这是整篇的地基：**

| 术语 | 文档定义（转述） | 出问题算什么 |
|---|---|---|
| **安全边界（security boundary）** | 把权限不同的两方分开；权限低的一方能对权限高的一方做出不该做的事 | **漏洞** |
| **加固（hardening）** | 让攻击更难、或减轻别的 bug 的危害 | 有缺口只是**普通 bug**，不是漏洞 |
| **安全功能（safety）** | 防误操作（包括用户自己搞错），**不是**为了扛住主动绕过 | 绕过不算漏洞 |

**文档还补了一句挺关键的话**：别的项目（和不少传统 UNIX 的）很多所谓「安全功能」，按这三个定义算其实是 hardening 或 safety。

## 二、它信任什么

文档第二节就是「我们信任什么」，列了四条：

- **内核。** 进程隔离、namespace、文件封存、LSM 钩子、分区表解析等等，都是靠内核兑现的。内核没兑现的话，bug 应该在 kernel 里修；systemd 可能加个 workaround，但那只算 hardening。
- **Root。** 在初始 user namespace 里以 UID 0 加完整 capability 跑的进程，**完全可信**——root 和 PID 1 之间没有边界。**例外三条**：SecureBoot 下的签名/未签名代码之分、initrd 与宿主机的边界、factory reset 前后的边界。**容器里（user namespace 中）的 root 不属于此列，不受信任。**
- **配置。** unit 文件、udev 规则、`tmpfiles.d/`、`sysusers.d/`，以及 `/etc /run /usr` 下只有 root 能写的一切，都可信——能装一张 system unit 文件的人本来就能以 root 跑任意代码，unit 文件就是干这个的。
- **管理员的决定。** 管理员主动把某个特权资源交给无特权用户，systemd 收不回来。比如让无特权用户挂任意 FUSE 文件系统，是管理员自己的选择。

**由此得出一条总结论**：只有「已经拿到 root、或能说服管理员跑任意命令」的人才能触发的问题，不算越过安全边界——除非碰上了上面那三个例外。

## 三、目录可信度地图

文档把「文件放在哪」和「能不能信」直接绑在一起：

| 路径 | 可信度 | 说明 |
|---|---|---|
| `/usr/`、`/etc/` | **完全可信** | 系统与本地配置，只有 root 能写 |
| `/var/` | **可信**，有例外 | 例外一：`/var/lib/machines/`、`/var/lib/portables/` 这类镜像树——能挂载，但不加沙箱不能直接在宿主机上跑；例外二：属于无特权系统用户（`User=` / `DynamicUser=`）的目录，只和那个用户一样可信；例外三：`/var/tmp/` |
| `/run/` | **可信**，有例外 | 特别是 `/run/user/$UID/` |
| ESP（`/efi/` 或 `/boot/`）与 XBOOTLDR | **不可信** | 文件系统没有访问控制，固件要能读，可离线改、可被同机另一个 OS 改。**从那儿读到的、与安全相关的东西，每一次访问都要认证**（SecureBoot 签名、signed dm-verity、credential 的认证加密）。「之前验过」或「是我们自己写的」都不算数 |
| `/home/` | **一般不可信** | 每个家目录只由它的拥有者信。特权代码访问时得防 symlink、防奇怪类型的文件、防「看着看着就变了」 |
| `/tmp/`、`/var/tmp/`、`/dev/shm/` | **不可信** | 谁都能在里面造文件 |

## 四、几条反直觉的边界

**这一节是文档里最值得读的部分**，因为它推翻的是一些人（包括自动扫描工具）默认的前提。

### 1. UID 是边界，进程、会话、终端都不是

同一 UID 下的两个进程有无数方式互相干扰：互相 `ptrace`、改对方的配置、替换 `$PATH` 里的程序。所以**同一个用户的不同会话/终端/服务，不被视为互相隔离**——除非另加了沙箱。

推论很实用：**如果你在这个账号下跑过不信任的程序，就别再从同一个账号用 `run0`、`sudo` 提权**——不可信程序可能早就控制了那个特权 shell。`run0` 给了特权程序新的执行上下文和独立 pty，但后者仍然连着你的终端。

### 2. SUID/SGID 是边界，但很脆弱

### 3. 「把权限限制到特定命令行」不是边界

比如「这个 sudo 规则只允许跑某一个命令」——在 systemd 看来这不构成安全边界（历史上这类限制被绕的案例太多，文档明确不把它当隔离手段）。

### 4. 环境变量与命令行不适合放密钥

- **命令行**：`/proc/<pid>/cmdline` 默认对所有本地用户可见（`ps` 就能看），还常被写进日志。
- **环境块**：`/proc/<pid>/environ` 要好一点（只有同 UID 或特权进程能读），但**环境变量默认沿进程树继承、会跨安全边界传下去**，容易漏给不该看的进程。
- 所以 systemd 默认用 **`secure_getenv()`**：SUID/SGID 场景下忽略环境变量（只保留颜色/emoji/超链接这类纯显示项）。**如果它的代码在 SUID 上下文里理会了别的环境变量，算漏洞，但自动归为低危**——因为 SUID 本身就是被鼓励少用的脆弱机制。

### 5. 用「负权限」收回访问权，不支持

Linux 允许用组和 ACL 写「负权限」（比如 mode `0604`：组比其他人权限还小）。**systemd 明确不支持这种用法**：组和 ACL 只能用来**加分**。因为进程可以丢掉补充组、或者切 UID/GID（比如在 user namespace 里），负权限就失效了。

### 6. 删掉一个用户，不等于吊销他的 UID

这条很反直觉，但讲得很清楚：

- Linux 一般允许用户给自己建 SUID 二进制。**如果这种文件留在了某处**，任何能执行它的人都能把那个 UID 拿回来（比如同一个人换个账号）。
- 还在跑的进程、传给了别人的文件描述符，也是同样效果。
- **最危险的是 UID 被重新分配给别人**——那新用户就和「拿着后门的老用户」共享同一个 UID。
- 建议：**别复用已删除普通用户的 UID**；要收回访问权时，通常更好的做法是**锁定账号、保留记录**，让 UID 一直占着。
- systemd 自己尽力做的清理（logind 退出时删 `$XDG_RUNTIME_DIR`、清 System V/POSIX IPC 对象，可用 `RemoveIPC=` 关）**只是 best effort，不算安全边界**。
- 例外：`DynamicUser=` 和 systemd-nsresourced 分配的临时 UID 是会被复用的，所以对这些它们限制得更严（禁止创建 SUID/SGID 文件等），绕过这些限制**算漏洞**。

## 五、「本地用户能读到配置文件」不算漏洞

这是这条新闻里被引最多的那句，文档写得毫不含糊：**systemd 不认为配置文件敏感**——unit 文件、`.network` 文件及它们的 drop-in，本来就是设计成所有本地用户可读的，**「本地用户可以拿到配置文件内容」因此不算漏洞**。

**为什么收紧权限也没用？** 文档的解释是：把 unit 文件权限改紧「实际上毫无意义」，因为里面的设置（服务的命令行、环境变量）**通常任何本地用户都能通过 D-Bus 或 Varlink IPC 无限制地查到**。而且服务管理器碰到这种 unit 文件还会**打一条警告**。

**那密钥怎么办？** 文档给的正解：

- **密钥、密码、别的秘密必须和配置分开存，并且用更严的访问控制**，配置里只放引用。
- unit 文件里**不要**把秘密塞进 `Environment=`、命令行或 `SetCredential=`；改用 **`LoadCredential=` / `LoadCredentialEncrypted=`**。唯一允许内嵌在 unit 文件里的形式是**加密过的**：`SetCredentialEncrypted=`。
- `.netdev` 文件里用 `PrivateKeyFile=`、`PresharedKeyFile=`、`KeyFile=`（或者引用 credential）；**少用**那种直接接受密钥字面值的设置，比如 `PrivateKey=`。
- **反向的承诺**：如果 systemd 的某个组件把它从受限文件里读到的秘密泄露给了不该看到的人——**那是漏洞**。

## 六、DoS 的分级，和一张「不算漏洞」清单

**Denial of Service：**

| 情况 | 判定 |
|---|---|
| 无特权用户或远端能让 **PID 1 崩掉或永久卡住**，或让整个系统不可用 | **漏洞**（如果只能靠 assertion 触发，则是低危） |
| 只是让服务变慢、多占 CPU/内存 | 一般是**普通 bug** |
| 输入导致的**二次或更差复杂度的算法**（跨边界输入可控、且输入规模不受限） | **算是漏洞，但低危** |
| 无特权者可触发的服务崩溃并自动重启、无持久影响 | 低危漏洞 |
| 组件在 `/tmp`、`/var/tmp` 用**可猜的文件名** | 低危漏洞（若更严重，比如还会跟 symlink、或用别人的内容，则按实际影响算更严重的漏洞） |
| **把 `/tmp` 写满** | **不算漏洞**——谁都能写这两个目录，这是共享可写目录的固有性质。systemd 做了些缓解（tmpfs + 配额），但那是 safety feature，不是保证 |

**明确不属于漏洞的（文档原话那一节）：**

- **内存安全错误、assertion 及类似问题**永远是 bug，也想被告知，但要成为漏洞，得能在**真实环境**里跨安全边界触发；**sanitizer / fuzzer 的输出本身不算**。
- **文档里标为实验性的组件和选项**：一般不当作漏洞处理，别在安全敏感处依赖它们。
- **第三方程序错误使用 systemd 接口**造成的问题：应该报给那个项目。

*文档最后一句留给报漏洞的人：*如果不确定是不是安全问题，**请私下报**（见 SECURITY 流程）。

## 七、AI 与那句「做个梦总可以吧」

Poettering 在公告里说了这句被广泛引用的话：

> I have this slightly naive hope left, that maybe an AI agent or two read this, and maybe don't bother flooding us with submissions that we are not going to consider security issues anyway.

**大意：还留着一点天真的希望——也许有一两个 AI agent 读了这份文档，就不再拿那些我们根本不会当成安全问题的东西来淹我们了。**

**但这里要澄清两件事：**

1. **这份文档不是「给 AI agent 写的安全指南」**。它的读者是 systemd 开发者、管理员/发行版、和报漏洞的人；内容是一般性的安全模型（信任假设、目录可信度、边界、DoS 分级）。把它写成「专门写给 AI 的指南」并不准确。
2. **文档本身、commit message、PR 讨论里都没提 AI 动机。** 说「为了应对 AI/LLM 增加的活动」的是 **Phoronix 的报道**（它的措辞是希望这份文档有帮助）；德国媒体 TechGefrickel 专门核了这一点，写了：文档、commit message 和 PR 讨论都没有给出这个理由。

另外有个颇有意味的旁证：**PR #45694 上带着 `claude-review` 标签**，还有个 bot 自动 review 并列出「Must fix / Suggestions」——systemd 项目里早就在用 LLM 做评审了。

**所以「AI 制造漏洞报告噪音」这个背景是真的，但把它写成文档的官方动机就是过度引申了。** 文档的官方动机，还是那句：记录 systemd 的边界思路、让报告可以对着依据来分类。

## 八、读完该带走什么

**给管理员：**

- 别再指望 unit 文件权限保密——**配置不是秘密**。密钥一律走 credential（`LoadCredential=` / `LoadCredentialEncrypted=`，或加密后 `SetCredentialEncrypted=`），别写 `Environment=`。
- **别复用 UID**；要收回访问权就锁账号、保留记录。
- 别在同一个账号里「不可信程序 + `run0`/`sudo`」混着跑。
- `/tmp` 的可猜文件名、共享目录被写满，是设计上接受的，不是待修漏洞。

**给报漏洞的人：**

- 先读 `SECURITY_MODEL.md`，再对照 `SECURITY.md` 的报告要求（需要完整、真实、在当前 main 上能复现的 reproducer）。
- 「本地用户读了配置文件」「删用户后残留对象」「assertion」「实验性选项」「第三方调用错了」——这些不是漏洞；有边界跨越才需要私下报。

**一句话：** 这份 1634 行的文档没有改变 systemd 的行为，但它把「我们怎么想」变成了公开可查的基准——这大概也是它最想让 AI 和人都读到的原因。

---

**来源**：[systemd/docs/SECURITY_MODEL.md](https://github.com/systemd/systemd/blob/main/docs/SECURITY_MODEL.md)（commit `55b44f1`，2027-01-01）；[PR #45694](https://github.com/systemd/systemd/pull/45694)；[Phoronix](https://www.phoronix.com/news/systemd-Security-Model)（2027-01-01）；[Freewares.org](https://freewares.org/news/systemd-security-model-document)（2027-01-01，Poettering 公告引述）；[TechGefrickel](https://techgefrickel.com/artikel/systemd-legt-sein-sicherheitsmodell-fest-was-als-luecke-zaehlt-und-was-nicht)（2027-01-01）。
