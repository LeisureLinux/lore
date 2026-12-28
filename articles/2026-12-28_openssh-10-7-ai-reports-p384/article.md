---
title: "OpenSSH 10.7：默认密钥改 P-384，发布节奏被 AI 报告逼快"
date: 2026-12-28
slug: openssh-10-7-ai-reports-p384
category: 安全/开源
author: FreeLAMP.com
original_source: "一手核对：OpenSSH 10.7 官方发布说明（https://www.openssh.com/txt/release-10.7，2026-12-28；正文含 AI 报告专段、Future deprecation notice、Security / New features / Bugfixes 全文）；对照 10.6（2026-10-06）发布日期；统计来自说明原文：274 个不同 ANT-2026 追踪号、53 条 Security 条目、293 条项目符号。Phoronix（Michael Larabel，2026-12-28）为二次报道。"
description: "OpenSSH 10.7 于 2026-12-28 发布。发布说明开场就是一段 AI 报告专论：团队收到大量来自 AI 模型或 AI 协助的安全报告，多数在真实威胁模型下无影响，但欢迎——尤其带人类分诊、分析、测试用例与修复补丁的；并指出「有若干案例是 AI 找到的 bug 随后被另一研究者独立发现」，说明对手也可能发现它们，因此 OpenSSH 改为更频繁发布而不是攒批。规模：10.6（2026-10-06）到 10.7 的 2.5 个月内提交量超过 2025 全年，感谢 Anthropic 的 OSS scanner，全文含 274 个不同 ANT-2026 追踪号、53 条安全条目。三大重要安全修复：ssh -O proxy 复用模式的可远程利用客户端 UAF；Kerberos 认证用 KDC 返回的 principal 而非请求的 principal 做 krb5_kuserok 与凭据缓存初始化（需 MITM 在服务端与 KDC 之间）；LDNS/DNSSEC 信任可被恶意 DNS 或路径对手伪造，集成被降级为 experimental（需 --with-experimental-ldns）并加构建期警告。新特性：ssh-keygen 默认密钥类型从 ed25519 改为 ECDSA P-384；新增 PQ 复合签名 ML-DSA-87/ECDSA-P384（draft-ietf-sshm-composite-sigs-01）与 ES384 FIDO；默认公钥签名偏好 PQ 混合算法，非 PQ KEX 偏好 ecdh-nistp384/521 前置。未来弃用：压缩（未来默认在服务端关闭）、经典 KEX 更激进淘汰（下一版客户端默认禁 FFDH、服务端禁 <384 位 ECDH）、scp -R。不兼容：%C/%j 计算变更导致旧 ControlPath 复用 socket 不匹配；KnownHostsCommand 失败变为致命。"
published: true
---

# OpenSSH 10.7：默认密钥改 P-384，发布节奏被 AI 报告逼快

> 一手核对：[OpenSSH 10.7 官方发布说明](https://www.openssh.com/txt/release-10.7)（2026-12-28）。

**这一版最值得读的不是修补清单，是发布说明开头那几段。**

## 一、OpenSSH 说：报告太多了，所以我们多发版

原文的大意（每段都有官方措辞）：

- 最近收到**大量安全 bug 报告，很多是 AI 模型的发现，或者在 AI 协助下做出来的**。
- **很多报告在「现实的威胁模型」下并无安全影响**——但团队非常欢迎这些报告，尤其是在**带人类分诊、分析、测试用例**，特别是**附带修复补丁**的情况下。
- 关键的一句：**「已经有若干案例，AI 工具找到的安全 bug 随后被另一位研究者独立发现。」**
- 推论：**那些不向开源项目报 bug 的对手，很可能也能发现这些 bug。**
- 决定：**OpenSSH 团队眼下会「更频繁地发版」，让修复更快到用户手里，而不是攒到下一个计划发布。**

**这是把「AI 挖洞」从「噪音」直接升级成「发布节奏变量」的一份声明。** 之前我们在别处看到的是零散抱怨，这次是维护者在正式发布说明里写下的政策变更。

**量级有多夸张？** 说明原文给的对照：

> 从 openssh-10.6 到 10.7 的 **2.5 个月**里（10-06 → 12-28），提交的改动**比整个 2025 年的总和还多**。

而且它点名致谢了 **Anthropic 的 OSS scanner**。我数了一下这份说明：

| 计数 | 数值 |
|---|---|
| 不同的 `ANT-2026-…` 追踪号 | **274** |
| Security 小节条目 | **53 条** |
| 全文技术条目（含 Bugfixes / New features / Portability） | **293 条** |

**274 个 ANT-2026 编号——一份发布说明里带着几百个来自同一家扫描器的工单号，这在 OpenSSH 的历史上应该是头一次。**

## 二、安全修复：前三条才是要紧的

公告自己划了线：**除了 Security 小节列的前三条，其余安全 bug「影响有限、实践中难以触达，或只在极罕见配置组合下成立」。**

### 1. `ssh -O proxy` 复用模式下的**可远程利用客户端 UAF**

- 位置：`ssh(1)`
- 条件：**非默认的 `-O proxy` 模式** + 开启会话复用 + 连到一个「可信但敌对」的服务器
- 性质：**远程可利用的 use-after-free**

**这是三条里唯一「远程可利用」的。** 报告人列了一串（Christopher Liebchen、HUMAIN 的 Mohammed Alquraini、Wakefield 的 Özgün Kültekin、Ashutosh Karanam、SounLabs，以及 Anthropic）。

### 2. Kerberos：用 KDC 返回的 principal，而不是你请求的 principal

`sshd(8)` 修的是：**`krb5_kuserok` 账户授权检查与转发凭据缓存的初始化，改用 KDC 返回的 principal**（MIT Kerberos 与 Heimdal 两条路径都改）。

不修的话会出现「**票据替换攻击**」：攻击者拿别人的票据顶替。

**但要凑齐这些条件**：攻击者必须已经能当上**服务端与 KDC 之间的路径上中间人**，**而且自己还得有这台服务器上的合法登录凭据**，并且 KDC 会规范化 principal、服务端接受那种规范化。**条件很苛刻，所以它排在第二条。**

配套还有一条同源修复：`KerberosAuthentication` **现在要求 KDC 对主机 keytab 做校验**（`krb5_verify_init_creds_opt_set_ap_req_nofail`），防止 host keytab 缺失或没有该服务的 principal 时被诱导登录。

### 3. LDNS / DNSSEC：信任能被伪造，所以**直接降级成实验性**

- `ssh(1)`（portable）：开启编译期可选的 LDNS 库时，**OpenSSH 与 LDNS 的组合很容易被配成允许「恶意 DNS 解析器或路径对手」伪造 `VerifyHostKeyDNS` 信任，进而冒充主机**。
- 处理方式很硬：**LDNS 集成降级为 experimental**，`--with-ldns` **不再启用**，改用 `--with-experimental-ldns`，并且**开启时给构建期警告**。

**「不是打补丁，是把整条功能降级」——因为这类「和第三方库的集成方式本身就容易被配成不安全」的问题，补不干净。**

### 其余值得扫一眼的

| 修了什么 | 性质 |
|---|---|
| 服务端在 `KerberosAuthentication` / GSSAPI 上的 monitor 加固一批 | 特权 monitor 里先验 KEX exchange hash 再签名、MIC 在 monitor 里算等 |
| **老 banner 触发 `SSH_BUG_SIGTYPE` 绕过 `PubkeyAcceptedAlgorithms`** | 能用 RSA/SHA-1 认证（要求该 RSA 密钥已被授权） |
| `smult_curve25519_ref.c` **加编译器屏障**、编译时去掉 `-ftrapv` | 这两条都在修**非恒定时间**行为 |
| **终端与日志的控制字符 / CRLF 注入** | 用 `VIS_NL` 编码换行、转义 UTF-8 双向控制字符、转义证书/KRL/banner 字符串 |
| bcrypt 盐生成识别 | 堵住非 PAM 系统上「只有 bcrypt 的密码库」的用户名时间侧信道 |
| `PerSourcePenalties` | 堵弱用户名有效性预言机；`LoginGraceTime` 到期时取最大已观测惩罚 |
| authorized_keys / authorized_principals 行**上限 256 KiB**；用户名与证书 principal 上限 64 KiB | 直接设上限 |
| `ssh-agent` 身份数**上限 2048**；转发代理**默认禁止**添加 FIDO 密钥、移除 PKCS#11 provider | 收紧代理滥用面 |
| `sftp-server` 在 Linux 上**默认拒绝 procfs** | 可用 `-O allow-procfs` 放开 |
| `scp -O` 旧模式请求 `*` 时**不再带出点文件**；递归深度上限 64 | 收紧 |
| `ssh -Q addressfamily`、`ssh-keyscan -O json` | 新查询/给 CBOM 用的结构输出 |

## 三、新特性：默认密钥从 ed25519 换成 ECDSA P-384

**这一条是给运维的雷，得单独说。**

> `ssh-keygen(1)`：**生成新密钥的默认类型从 ed25519 改为 ECDSA（384 位素数域，NIST P-384）。**

**十年来第一次动这个默认值。** 你会看到的变化：新机器上 `ssh-keygen` 出来的不再是 `ssh-ed25519 ...`，而是 `ecdsa-sha2-nistp384 ...`。

**想保持原样就显式写 `-t ed25519`。** 反过来——如果你的资产库/老跳板/HSM 认 `ecdsa-sha2-nistp384` 有问题，**升级前先确认脚本和自动化里是显式指定了 `-t` 还是吃默认值**。

同一条技术路线上还有三件：

| 新特性 | 说明 |
|---|---|
| **后量子复合签名** ML-DSA-87 + ECDSA P-384 | `ssh-mldsa87-p384` / `ssh-mldsa87-p384-cert`，按 `draft-ietf-sshm-composite-sigs-01`，作为**安全余量更高**的后量子选项；RuSSH 与 AsyncSSH 做过互操作测试 |
| **ES384 FIDO/U2F 密钥与证书** | `sk-ecdsa-sha2-nistp384@openssh.com`，另外支持 WebAuthn 验签——定位是**从 P-256 和 Ed25519 FIDO 凭据迁移的过渡选项**，等到后量子 FIDO token 可用为止 |
| **默认算法偏好重排** | 公钥签名**优先后量子混合算法**（`ssh-mldsa44-ed25519`、`ssh-mldsa87-p384`）；非 PQ 密钥交换里 **`ecdh-sha2-nistp384` / `nistp521` 排到 `curve25519-sha256` 与 `nistp256` 之前** |

**把「P-384 上位」和「默认密钥改 P-384」放一起看，逻辑就通了**：既然经典算法要在过渡期内优先选安全余量更大的，那 25519 的 128 位余量就不够看了——**这是为后量子迁移铺路，不是嫌 ed25519 不好。**

## 四、公告写明的「未来弃用」

| 项 | 计划 |
|---|---|
| **压缩** | 未来版本开始移除，**先从服务端默认关闭**。理由：压缩与 SSH 协议集成方式已发现若干密码学漏洞，「看起来修不干净」。建议用 SSH 当传输的应用**自己实现压缩** |
| **经典密钥交换** | 下一版**客户端默认禁 `diffie-hellman-*`**，**服务端默认禁 384 位以下的椭圆曲线 ECDH**（`diffie-hellman-*` 在 sshd 侧已默认禁） |
| `scp -R` | 已开始弃用（10.6 起打警告），未来忽略该选项。理由：它靠远程端执行 scp，**shell 转义规则不一致就是安全风险** |
| 老平台 | 未来移除**不支持 fd 传递、且 PTY 分配需要 root** 的平台（点名 SCO OpenServer 5、QNX 6） |

**注意「下一版就禁 FFDH」——这个时间表比很多人以为的快。**

## 五、不兼容变化：升级前要过一遍

| 变化 | 影响 |
|---|---|
| **`%C` 与 `%j` 的计算改了** | 依赖 ControlPath 复用的老 socket **不再匹配**（`%C` 字段用 NUL 分隔，`%j` 现在含完整 ProxyJump 规范） |
| LDNS 需 `--with-experimental-ldns` | 直接用 `--with-ldns` 的构建会失去该功能 |
| **KnownHostsCommand 解析或执行失败现在是致命错误** | 以前可能被忽略 |
| 命令行主机名/用户名**不允许 glob 元字符**（`* ? [ ]`） | 配置文件里仍允许 |
| ProxyJump 多段中不允许 shell 元字符 | — |
| 解析失败时不再静默回落 | 算法白名单排除掉全部默认算法（如 `-*`）现在**报错**而不是悄悄用回默认 |
| 主机密钥校验重构 | `KnownHostsCommand` 现在也会被 `@revoked` 检查触发（`CheckHostIP` 时多两次）；`HostKeyAlias` 开启时跳过 `VerifyHostKeyDNS` |
| `UseDNS=yes` 时 `Match Address` 不再用 IP 通配符去匹配 PTR 主机名 | — |

## 六、现在该做什么

```bash
openssl version   # 无关，只是提醒你先看自己装的版本
ssh -V            # 看当前版本
```

1. **升级到 10.7**（发行版会以 backport 形式带上，编号不一定叫 10.7）。
2. **检查你的自动化有没有依赖 `ssh-keygen` 默认值**——默认已经从 ed25519 变成 `ecdsa-sha2-nistp384`。要老的就在命令里显式 `-t ed25519`。
3. **检查 `ControlPath`**：`%C`/`%j` 变了，升级后老复用 socket 会连不上，需要重开连接（或清掉老的 socket 文件）。
4. **检查压缩配置**：`Compression yes` 在服务端将来默认关闭，靠它省流量的链路要提前想替代方案。
5. **检查是否依赖 LDNS/DNSSEC 主机密钥校验**（`VerifyHostKeyDNS yes`）——这条功能会被降级为 experimental，且官方明说它**容易被配成可被伪造**。**如果你的安全策略里写着它，现在是重新评估的时候。**

## 我的判断

**这一版真正的分水岭不在任何一个 CVE，而在发布说明的写法。**

**第一，维护者第一次把「AI 挖洞」写成了发版策略的输入。** 逻辑链值得完整抄下来：AI 报的 bug 多 → 但「AI 找到的 bug 随后被别人独立发现」→ **说明不报 bug 的对手也能找到** → 所以不能攒着等下一个计划发布。**这是把「AI 报洞」从噪音改判成威胁情报。**

**第二，Anthropic 的 OSS scanner 一口气刷出 274 个追踪号、53 条安全条目。** 尺度确实惊人，但要注意公告自己的限定：**53 条里真正要紧的是前三条**，其余按 OpenSSH 的判断「难以触达」。**一个自动扫描器能覆盖的主要是「边界检查 / 整数溢出 / 未初始化 / 注入转义」这类，而不是设计层面的问题**——这也解释了为什么这批改动里大量的上限、校验、转义、去竞争都长得像「补齐不变量」。

**第三，两个工程决策比补丁更值钱：**

- **LDNS 不修补，直接降级成 experimental。** 有些问题不是打补丁能解决的，是「集成方式本身容易配错」。**承认某条功能不安全到不该默认启用，比硬撑更负责。**
- **默认密钥从 ed25519 换成 ECDSA P-384**，配合「默认算法偏好优先后量子混合」。**这说明 OpenSSH 判断 P-256 / Curve25519 的经典余量在过渡期不够用了**，与其等 PQ 成熟，不如先把经典侧抬高。

**最后一句给运维：** 这一版最可能踩的不是漏洞，是**默认密钥类型变了**和**`%C`/`%j` 变了**。升级前把这两条在测试环境验一遍。

## 参考

- [OpenSSH 10.7 官方发布说明](https://www.openssh.com/txt/release-10.7)（2026-12-28，含 AI 报告专段、Security / New features / Bugfixes / Portability 全文）
- [OpenSSH 10.6 发布说明](https://www.openssh.com/txt/release-10.6)（2026-10-06，用于计算 2.5 个月窗口）
- [Phoronix：OpenSSH 10.7 Released, More Frequent Releases Expected Due To AI Security Reports](https://www.phoronix.com/news/OpenSSH-10.7-Released)（Michael Larabel，2026-12-28）
