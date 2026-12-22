---
title: "SSHush：会问人的 SSH agent，边界只有一半是硬的"
date: 2026-12-22
slug: sshush-policy-aware-ssh-agent
category: 技术/解读
author: FreeLAMP.com
description: "SSHush 是一个 policy-aware SSH agent：macOS 26 + Apple silicon，MIT，作者 Theo Ephraim（Varlock 作者）。2026-12-08 建仓。核心：每次会话问一次，显示调用者、完整进程链（含代码签名者）、目标服务器（对照宿主机密钥钉死）和仓库；两级密钥包装（device key 在 Secure Enclave + 不落盘的 session key）解决提示疲劳；后量子优先（ML-KEM-768 + P-256 混合，age 文件格式）。关键区分：session-bind@openssh.com 的宿主机密钥钉死是硬密码学边界；进程链/仓库溯源只是强人机回路护栏，对同 UID 恶意进程很软（可直连 ssh、伪造 argv/cwd、搭 ControlMaster 复用）。设计文档 76KB，威胁模型表 + 编号 open questions + spike 清单，质量高于大多数商业安全产品。"
published: true
---

# SSHush：会问人的 SSH agent，边界只有一半是硬的

> 原文：[SSHush – a policy-aware SSH agent](https://sshu.sh/)（sshu.sh，2026-12-19）。一手核对 [GitHub 仓库](https://github.com/theoephraim/sshush)、[设计文档 ssh-agent-design.md](https://github.com/theoephraim/sshush/blob/main/ssh-agent-design.md)（76KB）、[HN 讨论](https://news.ycombinator.com/item?id=50970919)。

**SSHush** 是一个「会问人」的 SSH agent。macOS 26 + Apple silicon，MIT 开源，作者 Theo Ephraim（node-google-spreadsheet / knex / node-sqlite3 作者，现在在做 Varlock）。2026-12-08 建仓，86 星。

核心思路：不是每次签名都问你（会累），也不是只问一次（没上下文），而是**每次会话问一次，并且告诉你「谁在问、要连哪台服务器、哪个仓库、能记住多久」**。

## 它填的是哪个空

| | plain ssh-agent | Secretive | 1Password agent | **SSHush** |
|---|---|---|---|---|
| 用前询问 | 从不 | 每次签名 | 每 app 一次直到锁屏 | **每会话一次 + 完整上下文** |
| 调用者身份 | 无 | app + 进程链 | 只有 app 名 | **app + 进程链 + 代码签名者** |
| 目标服务器钉死 | 无 | 无 | 部分 | **有**（宿主机密钥） |
| 仓库上下文 | 无 | 无 | 无 | **有**（argv/cwd，标记为 hint） |
| 密钥静态存储 | 明文文件 | Secure Enclave | 1Password 库 | **age 文件 + SE 混合后量子** |
| 后量子 | 无 | 无 | 无 | **混合 ML-KEM-768** |
| 硬件绑定 | 无 | 是（P-256） | 无 | 是（P-256）+ YubiKey |
| 平台 | 全平台 | macOS | 全平台 | **macOS 26 arm64 only** |

## 主线：硬边界和软边界

HN 上最有价值的一条评论把这件事切开了，我认为这是理解 SSHush 的关键：

**硬边界（密码学可验证）。** OpenSSH 8.9+ 的 `session-bind@openssh.com` 扩展——ssh 客户端把会话标识和宿主机密钥签名一起发过来，证明这次认证请求绑定到了哪台服务器（以及转发链）。agent 可以据此**密码学地**执行宿主机钉死：一把限定给 github.com 的密钥不会给任意主机签名，转发/远程跳转会被显式标记——**即使远程机器上没有 helper**。

**软边界（只能推断）。** agent 协议里**根本没有** `git push origin main` 或 `acme/api` 这种信息。agent 只能检查 Unix socket 的 peer（macOS 上是审计令牌），然后走父进程树、argv、cwd。

**这个区分决定了它到底防什么：**

- 对「过热的编码 agent」和「手滑 push」——**很强的护栏**，因为正常工具不会去隐藏自己的祖先。
- 对「真正恶意的同 UID 进程」——**很软**：可以直接调 `ssh`、伪造 argv/cwd/remote URL，或者**搭上一个已经打开的 `ControlMaster` 多路复用连接，根本不碰 agent**。

所以最干净的思维模型是：

> **宿主机密钥作用域 = 硬密码学边界（假设本地 ssh 客户端没被攻陷）；进程链/仓库溯源 = 强人机回路护栏，不是对本地恶意软件的隔离边界。**

要真正的仓库级隔离，得在**服务端**做（deploy key、证书）。

## 信任分级：hint 只能收紧，不能授权

macOS 上能拿到的信号分两档：

| 档 | 信号 | 来源 |
|---|---|---|
| 高信任 | 审计令牌 | `getsockopt(SOL_LOCAL, LOCAL_PEERTOKEN)`，避免 PID 复用竞态 |
| 高信任 | 代码签名 | `SecCodeCopyGuestWithAttributes` → team ID / bundle ID / designated requirement |
| 高信任 | 宿主机密钥、转发标记 | `session-bind@openssh.com` |
| 高信任 | 操作类型 | 认证签名 vs SSHSIG、SSHSIG 命名空间 |
| 中等 | responsible app | `responsibility_get_pid_responsible_for_pid`（私有 API，TCC 在用） |
| Hint | 进程链 | `proc_pidinfo` 走 ppid |
| Hint | argv / cwd | `KERN_PROCARGS2`、`PROC_PIDVNODEPATHINFO` |

然后有一条铁律：

> **安全决策只能用高信任信号。Hint 信号只能让事情更严，或者让提示文案更好——绝不能单独授权一个敏感密钥。**

因为任何同用户进程都能伪造 argv、cwd、环境变量，甚至（花点力气）进程链。

还有一个细节：**每次请求都重新校验调用者**。客户端可以先连接、再 `exec` 成另一个程序继续用同一条连接。审计令牌带 `pidversion`，exec 时会变，所以每个签名请求都校验一次——不一致就按「未知调用者」处理。设计文档点名说 `ssh-agent-guard` 的 Linux 设计有这个洞。

## 两级密钥包装：device key + session key

这是对「提示疲劳 vs 安全」这个矛盾的实际回答。

- **Device key**：`SecureEnclave.MLKEM768` + `SecureEnclave.P256.KeyAgreement`，**两半都在 Secure Enclave**，解包需要两者同时成功
- **Session key**：首次解锁后创建第二个 SE 混合密钥对（**无 Touch ID ACL**，只在 Mac 解锁期间可用，**只存在于内存，从不落盘**）
- 首次用 device key 解开 age 文件（一次 Touch ID）→ 用 session key 重新加密 SSH key → 后续签名不再弹窗
- **不保留任何解密后的密钥**：每次签名解密、签名、`zeroize` drop，明文只存在毫秒级
- 锁屏 → 丢掉 session key → 所有包装副本永久不可读

效果：**两次签名之间的内存读取只能看到密文和 SE 密钥句柄，看不到 SSH key。** 代价是锁屏后要重新 Touch ID。

密钥存储用 `age` 文件格式（不是自定义格式）：payload 是标准 OpenSSH 私钥，所以解出来的备份能直接给 ssh 用；恢复用 age 原生的 `mlkem768x25519` recipient，**标准 age 工具就能解**。

## 后量子：比大多数产品都认真

规则：**凡是「今天能录下来、以后能解密」的东西，现在就上混合后量子。**

| 面 | 今天的选择 | 后量子状态 |
|---|---|---|
| 存储的密钥 | ML-KEM-768 + P-256 都在 SE，ChaCha20-Poly1305 | ✅ |
| 恢复/备份 | age 原生 `mlkem768x25519` | ✅ 标准 age 工具能解 |
| SSH 传输密钥交换 | 强制 `mlkem768x25519-sha256,sntrup761x25519-sha512` | ✅ |
| **SSH 认证/签名密钥** | **Ed25519（因为 GitHub/GitLab 只接受这个）** | ⚠️ **做不到，诚实标注** |

那个 ⚠️ 写得很实在：签名不需要「抗未来解密」，只需要「在验证的那一刻不可伪造」，所以不算 harvest-now-decrypt-later 风险。而且设计了 agility——密钥类型是 core 里的一个字段，agent 可以同时持有多把密钥，等 Git 托管方支持后量子签名就能换。

文档里还留了一条真实发现：**Cloudflare 内部 GitLab（gitlab.cfdata.org）不支持后量子密钥交换**（gitlab-sshd 要 ≥ 18.2.4），实测协商到 `ecdh-sha2-nistp256`，所以必须有 per-host 经典例外，且 UI 显示警告。

## 审批通道隔离

> 审批只能来自**进程内**的 Touch ID / LocalAuthentication、安全密钥触摸、或 agent 自己验证过的 passkey 断言。**agent 暴露的其他任何东西（socket、git 签名 helper、未来的 relay）只能提交请求，永远不能应答。**

待审批请求**只存在内存**，不写状态目录。对比：`ssh-agent-guard` 把 PIN 管道和预期响应放在 state 目录里，同用户进程能读——这是个真实的洞。

配套的防滥用：

- 一次只弹一个窗，队列上限 8，超了直接拒绝并记录
- 单调用者 1 分钟内 3 次拒绝/超时就冷却
- 锁屏/没人在电脑前时，`prompt-local` 变 `prompt-remote` 或 `deny`，**绝不静默变成 allow**

## 威胁模型的诚实度

| 对手 | 在范围内？ |
|---|---|
| 读 `~` 的恶意软件（stealer、被投毒的 npm 包） | **是，首要** |
| 同用户进程请求签名 | 是（无法完全阻止，靠 policy + 提示 + 审计降低风险） |
| 丢失/被盗的锁屏笔记本 | 是 |
| 失控的 AI 编码 agent | 是 |
| 推送疲劳/社工 | 是 |
| **root / 内核沦陷、解锁态 agent 的实时内存抓取** | **否，明确不承诺** |
| 被攻陷的远程主机用转发的 agent | 部分（靠 `session-bind` 检测转发） |

还有个 2026-12-09 的实测发现：**同用户一个未签名二进制，拿着复制来的 `SecureEnclave.P256.Signing` `dataRepresentation` 直接签名，不弹窗。** 所以「无 ACL 的 SE 密钥 blob 必须当成 capability 对待」——这就是为什么硬件绑定密钥要把 blob 封在 age 文件里。

## 批评与局限

- **macOS 26 + Apple silicon only**。无 Linux、无 x86。设计文档说 Linux 是 Phase 2+。
- **没有预编译包**，要从源码 build（Xcode + Rust），ad-hoc 签名（没 Developer ID），每次重编 macOS 当新 app 处理。
- **没有安全审计**。README 自己说先留着旧密钥当退路。early preview。
- **软边界就是软边界**（见上）。同 UID 恶意进程、ControlMaster 复用、agent forwarding 都绕得过去。
- **Agent forwarding 是 AI agent 场景的大洞**——很多人把 coding agent 跑在 VM/远程 devbox 里，那里没有溯源元数据。HN 上有人说除非远程也有类似的 agent，否则拿不到 provenance。
- **bus factor = 1**，一个人，创建 10 天。
- 设计文档明确是给 **Cloudflare 内部**写的（Phase 1 受众是 Cloudflare 员工，内部 GitLab `gitlab.cfdata.org`）。公开版是内部工具的 Phase 0。
- HN 上还有一派直接质疑「AI 生成的 app 拿来管 SSH key？」——**这个疑虑对拿着你私钥的工具是合理的**，但看设计文档，严谨度不像是随便生成的。

## 评价

**真正的新东西：**

1. **两级包装（device key + session key）** 是「提示疲劳 vs 安全」这个矛盾目前最好的答案。Secretive 每次签名弹窗、1Password 每 app 一次，都没把「会话」这个概念做对——SSHush 把 session 做成了 Secure Enclave 里的一个不落盘密钥。
2. **信任分级铁律**（hint 只能收紧不能授权）是架构上做对了。
3. **审批通道隔离**（只接受进程内生物识别，永不接受文件/socket）是个真实的安全洞察。
4. **后量子优先**，而且把做不到的地方（Ed25519 签名）诚实列出来。
5. **设计文档本身**：76KB，威胁模型表 + 编号 open questions（还标了解决日期）+ spike 清单 + prior art 梳理，可以当教科书看。

**一句话：** 它不是一个「更安全的 SSH agent」，它是**把「谁在用我的钥匙」这个问题变成可回答的**——而且诚实地承认哪些能密码学验证、哪些只是推断。**这个项目最值得抄的是它的设计文档。**

## 参考

- [SSHush 主页](https://sshu.sh/)
- [theoephraim/sshush](https://github.com/theoephraim/sshush)（MIT）
- [设计文档 ssh-agent-design.md](https://github.com/theoephraim/sshush/blob/main/ssh-agent-design.md)
- [HN 讨论：SSHush – a policy-aware SSH agent](https://news.ycombinator.com/item?id=50970919)
- [OpenSSH session-bind 扩展](https://www.openssh.com/)
- [age 加密格式](https://age-encryption.org/v1)
