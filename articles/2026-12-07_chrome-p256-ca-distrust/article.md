---
title: "Chrome 停止信任 P-256 CA 证书：2027 年 3 月，数百站点要换证"
date: 2026-12-07
slug: chrome-p256-ca-distrust
category: 技术/解读
author: FreeLAMP.com
original_source: "Chrome Root Program 公告（CCADB 公开邮件列表，2026-12-03，含完整影响范围、CA 所有者六项要求与站点操作建议）、Google 官方博客《Keeping HTTPS Connections Safe in Chrome》（Chrome Security Team，2026-12-03）、Microsoft Edge Blog《Post-quantum certificate changes coming to Microsoft Edge》（2026-12-04）、Mozilla 官方博客《Accelerating Mozilla's post-quantum cryptography transition》（2026-12-03）、Microsoft Trusted Root Program 12-04 公告与 TechCommunity 浏览器 PQC 支持矩阵一手核对；媒体核对 Reuters、BleepingComputer、Ars Technica 及 CSA 研究笔记。"
description: "解读三大浏览器集体弃用 P-256 CA 密钥：Chrome Root Program 2026-12-03 公告，自 2027-03-15 00:00 UTC 起（Chrome 164+）阻断任何链中含 ECDSA P-256（secp256r1）CA 证书的 TLS 服务器认证证书，受影响站点显示全页拦截页。范围：覆盖根与下级 CA（含交叉证书）；无论签发时间与到期时间一律适用——2027-03-15 前签发的当天失效；叶子证书暂不受影响，只要链中无 P-256 CA。规模：截至 2026-12-02，Chrome 信任的约 330 个下级 CA 证书与 3 个根使用 P-256，由 8 家 CA 运营，占 Chrome 信任未过期 TLS 证书约 25%，其中 99% 以上将在 2027-03-15 前到期。Edge 跟进（同样 3-15 停信、WebView2 同样适用、TRP 计划 2027-02-23 起在 Windows 侧停止信任 P-256 根），Firefox 表示有类似计划但未定截止日。三家均引用 12-02 NSA 公告，但 Mozilla/Google 均强调未获知发现细节、只理解为『至少一个广泛部署公钥系统的经典密码分析重大进展』；Nadim Kobeissi 指出这不代表它们认为今天 P-256 有实用破解。CA 六项要求：立即停用 P-256 CA 签发（12-15 后 90 天证书到 3-15 仍有效但会提前失效）、合规链设为默认、替换来不及过期的证书、尽早公开告知订阅者、提前反馈问题、每周报进度。站点运维：自查链中是否有 P-256 CA 密钥、与 CA/托管商换证并于 2027-03-15 前部署、迁离自身 P-256 密钥、启用混合 ML-KEM 密钥交换 X25519MLKEM768。Chrome 明确这是过渡步骤、最终方案是 Merkle Tree Certificates（2026-02 已宣布、预计 2027 年初可用，Test MTC Root Store 供测试）。"
published: true
---

12 月 3 日深夜，Chrome Root Program 在 CCADB 公开列表上发了一封公告，标题平淡：**Chrome 即将阻断包含 P-256 CA 密钥的证书链**。

内容却很有分量：**从 2027 年 3 月 15 日起，Chrome 将停止信任所有含 ECDSA P-256（secp256r1）CA 密钥的证书链。**

紧接着，Microsoft Edge 宣布跟进，Firefox 也表示有类似计划。

这是浏览器厂商第一次**成建制地在 Web PKI 里剔除一种算法**——而且影响的不是叶子证书，是**签发链上的 CA**。

## 一、先说清楚：被弃用的不是你的网站证书

这是最容易搞混的地方。公告的原文规则是：

> Chrome plans to block TLS server authentication certificates that chain to a root in the Chrome Root Store **if any CA certificate in the chain has an ECDSA P-256 (secp256r1) key**.

也就是说，检查的是**证书链上的 CA 证书**（包括根和下级 CA，含交叉证书），而不是你的网站服务器密钥本身。

具体的规则边界：

| 情况 | 结果 |
|------|------|
| 叶子证书用 P-256，但链上的 CA 都不是 P-256 | ✅ **照常工作**（订阅者密钥暂不受影响） |
| 链上任何一级 CA（含根、交叉证书）用 P-256 | ❌ 被阻断 |
| 证书在 2027-03-15 **之前**签发 | ❌ **照样失效**——规则「适用于所有证书，无论何时签发、何时到期」 |
| 其他密钥类型和长度 | 暂不受影响 |

第二行那个「之前签发也照样失效」值得单独强调：**这不是给续期留缓冲期的设计**。一张 2026 年 12 月刚签发、有效期 90 天的证书，到 2027-03-15 照样作废。

而第三行对 CA 意味着什么，微软的公告说得更直白：**从 2026 年 12 月 15 日起由 P-256 CA 签发的 90 天证书，到 3 月 15 日仍算有效，但会在到期前就停止工作**——等于把 CA 的正常续期节奏一下子截断了。

## 二、规模：约 25% 的有效证书受影响

Chrome Root Program 给了精确数字（截至 2026 年 12 月 2 日）：

- Chrome 信任的**约 330 个下级 CA 证书**使用 P-256 密钥，另有 **3 个根**；
- 由 **8 家 CA 运营**；
- 这些 CA 签发的证书**占 Chrome 信任的未过期 TLS 证书约 25%**；
- 但其中**超过 99% 会在 2027-03-15 之前到期**。

最后这条数字是整件事的缓冲：**25% 听起来吓人，但 99% 会自然到期**——也就是说，真正需要主动换证的，只是那些「有效期跨过 3 月 15 日」的长周期证书。

Computerworld 的标题说「数百万网站可能受影响」，转述自路透社。这个量级判断需要理解口径：受影响的是**签发链上带 P-256 CA 的证书**，而这些证书大多会自然轮换掉——**唯一需要主动动手的，是那些证书长期不换、或者由同一个 P-256 CA 集中签发大型托管客户的企业**。

Let’s Encrypt 的用户可以松口气：他们的根和中间证书**本来就是 P-384**，不在受影响范围。

## 三、三家浏览器同步行动

**Chrome**（2026-12-03 博客《Keeping HTTPS Connections Safe in Chrome》）：自 2027 年 3 月 15 日起停止信任 P-256 CA 密钥，网站证书链到 P-256 CA 的站点会看到**全页拦截页**。

**Microsoft Edge**（2026-12-04 Edge Blog）：同样在 2027 年 3 月 15 日停信 P-256 CA，并强调**这些变更同样适用于使用 WebView2 的应用**。另外，Windows 侧更早一步：Microsoft Trusted Root Program 计划**从 2027 年 2 月 23 日起在 Windows 上停止信任 P-256 根证书**。Edge 也在推进 Merkle Tree Certificates，目标 2027 年初可用。

**Mozilla Firefox**（2026-12-03 博客）：表示有类似计划，但**尚未公布截止日期**——它明确说正在「评估从 Web PKI 中摆脱 P-256 这类较弱密码学的过渡性缓解措施」，多数中间证书和根证书已用 P-384 或 RSA-4096，但对少数还在用弱算法的，**会先与相关 CA 协调再公布方案**。

这与本号之前写过的 polyproto 声明形成了有趣的对照：**polyproto 说「没证据就不急着改」，Mozilla 说「没证据但我们在评估过渡措施，且会先和 CA 商量」**——两者都拒绝盲目行动，但 Mozilla 明确要走。

## 四、这是不是因为那个「未公开的发现」？

背景是 12 月 2 日的 NSA 公告。三家的公告**都提到了它**，但措辞很讲究。

Mozilla 的表述最完整：**「发现的性质尚未向 Mozilla 披露，但我们理解，在至少一个广泛部署的公钥密码系统上，经典密码分析出现了重大进展。」** 并且它强调，联合声明中「这些进展不构成迫在眉睫且广泛的威胁」。

Google 的博客则说：「我们正在以进一步加速的速度推动生态向后量子迁移，以反映**紧迫性的提升**（increased urgency）」。

而安全顾问 Nadim Kobeissi 对路透社的评论点出了关键区别：

> **「这其中没有任何迹象表明他们认为今天 P-256 存在实用的破解。」**

也就是说：**这不是「P-256 已被攻破」的应急撤退，而是「趁着这次警示，顺手把 128 位强度的曲线从根证书里清出去」的长期工程。**

Chrome Root Program 的公告里有一句话把动机说得最清楚：**「由于向后量子密码迁移、以及在此期间转向更强经典算法的紧迫性不断上升」**——这是**两件事叠加**：一是 PQC 的长期方向，二是「在过渡期间用更强的经典算法」。

而它给出的推荐正是这个思路：**「与 CNSA 1.0 对齐，我们推荐 P-384，或模数至少 3072 位的 RSA。」**

## 五、CA 该做什么：六条硬要求

Chrome Root Program 给 8 家受影响的 CA 发了明确要求（12 月 3 日通知）：

1. **立即停止用 P-256 CA 签发**；新证书要用链中不含 P-256 CA 的 CA 签发，推荐 P-384 或 RSA ≥3072 位。没有这样的 CA 就新建一个，并按既有政策在 CCADB 披露；
2. **把合规链设为默认**，包括 ACME 和其他自动化签发路径——这样例行续期就能自动把订户迁走，订户无需动作；
3. **替换来不及到期的证书**：找出受影响 CA 下、有效期限跨过 2027-03-15 的证书，通知订户，优先处理能一次性替换大量证书的大型托管服务和平台客户；
4. **尽早公开告知订户**会变什么、哪个 CA 替代、如何获取替换证书；
5. **有问题尽早反馈**——如果预期无法在 3 月 15 日前完成，现在就联系 Chrome Root Program；
6. **每周同步进展**，直到迁移完成。

Chrome 还专门提醒 CA：**要准备好快速多次更换证书**，「我们鼓励你们主动提高 CA 的敏捷性」——毕竟这是**过渡步骤，后面还有 MTC**。

## 六、站点运维该做什么

三件事，按优先级：

1. **自查**：检查证书链里（含根）是否有 P-256 CA 密钥。有的话联系 CA 或托管商换证，**在 2027-03-15 前**部署新证书；
2. **迁自己的密钥**：Chrome 强烈建议网站运维把服务器自身的密钥也迁出 P-256；
3. **现在就开混合后量子密钥交换**：启用 `X25519MLKEM768`，以防「现在记录、未来解密」。

微软那边还多一句：**把服务器密钥迁出 P-256、开启混合 ML-KEM 密钥交换。**

关于第 3 点，补充一个容易混淆的技术点（微软 TechCommunity 的浏览器 PQC 矩阵博客讲得很清楚）：**混合密钥交换保护的是机密性（key establishment），服务器认证是另一回事**。而且是双向的——**只有服务器也支持 TLS 1.3 的 PQC 群组，混合密钥交换才谈得上**，服务端也得升级配置。

顺带一个实用信息：可以用 **pqc.ninja/api/browsertest/** 这类站点实测你的浏览器协商到了什么曲线。

## 七、终局方案：Merkle Tree Certificates

Chrome 公告里有一句很关键：

> **以上变更只是过渡步骤。** P-384 和更大的 RSA 密钥并不抵抗量子计算机。

**这次弃用只是过渡步骤。** P-384 和更大的 RSA 密钥**并不抵抗量子计算机**——真正的终局方案是 **Merkle Tree Certificates（MTC）**：

- Chrome 早在 **2026 年 2 月**就已宣布 MTC 计划；
- 预计**加速**推进，并计划 2027 年初可用，**互操作测试已经在进行中**；
- Chrome 的 **Test MTC Root Store** 支持端到端测试，测试说明在 CQRP 文档里；预计很快会有更多 CA 开始对外签发测试用 MTC（**仅供测试，永远不会被 Chrome 默认信任**）；
- 需要立刻支持 ML-DSA 等后量子算法的组织，**现在就可以用私有 PKI**。

Edge 也确认在与 Microsoft Trusted Root Program 和 CA 合作，目标 2027 年初在 Edge 支持 MTC。

为什么必须做 MTC？因为**浏览器里缺一个东西**：混合密钥交换解决了「会话保密」，但**服务器身份认证还没有后量子版本**——没有任何公开信任的后量子 CA 存在。而 MTC 通过把公开日志内建进证书本身，解决了大尺寸后量子签名带来的日志开销问题。

Chrome 还特别解释了 **CT（证书透明）日志不受影响**：虽然 CT 日志现在也用 P-256 签名，但**伪造 CT 日志签名不能产生 Chrome 会信任的证书，而伪造 CA 签名可以**——所以重点应该放在迁移到后量子认证上。

## 八、一点判断

这件事的分量，比「又一个弃用算法」要大。

**第一，这是 Web PKI 历史上第一次由浏览器厂商单方面剔除一种算法类型，而且连根证书都不放过。** 过去 CA/Browser Forum 的流程是「讨论多年 → 共识 → 交叉签名过渡 → 分阶段弃用」，这次 Chrome 直接定了日期（3 月 15 日），并给 CA 六项硬要求——**节奏明显是 NSA 公告之后加速的**。

**第二，25% 这个数字要冷静看。** 数字吓人，但 99% 会自然到期——**真正的工作量集中在那些长周期证书和集中签发的大型托管客户**。对小站点运维来说，只要证书正常自动续期，这件事可能悄无声息地过去。

**第三，最该警惕的是那些「自动续期也救不了」的情况。** 如果你的证书来自一个 P-256 CA，且**自动续期用的还是同一条链**，那到期日只是问题——**2027-03-15 当天，无论证书什么时候签发都会失效**。这正是 Chrome 要求 CA 把「合规链设为默认」的原因：**自动化签发路径不改，订户就永远换不掉**。

**第四，IE 时代的教训正在重演，只是这次方向反了。** 当年是「旧浏览器打不开新网站」，今天是「新浏览器打不开旧证书」。**证书生态的每一次轮换，成本都落在最不懂维护的那一方身上**——这次好在有 15 个月的窗口期和 99% 的自然到期缓冲。

最后一句提醒：**注意区分这是「预防性迁移」还是「应急修复」。** 目前**没有任何机构公开确认 P-256 存在实用破解**，Mozilla 明确说它只知道「有一个广泛部署的公钥系统出现了经典密码分析的实质进展」，而 polyproto 那篇声明的逻辑同样适用——**没有公开证据，但暴露面大的一方选择先动**。这次浏览器厂商选择了先动，而它们能这么做，正因为它们握着「默认信任」这个开关。

## 参考链接

- Chrome Root Program 公告（CCADB）：https://groups.google.com/a/ccadb.org/g/public/c/E4M_IG6VT_o
- Google 官方博客：https://blog.google/security/keeping-https-connections-safe-in-chrome/
- Microsoft Edge Blog：https://blogs.windows.com/msedgedev/2026/12/04/post-quantum-certificate-changes-coming-to-microsoft-edge/
- Mozilla 官方博客：https://blog.mozilla.org/en/mozilla/post-quantum-transition/
- 微软 TechCommunity 浏览器 PQC 支持矩阵：https://techcommunity.microsoft.com/blog/post-quantum-crypto-tech-blog/browsers-and-post-quantum-cryptography/4579454
- BleepingComputer 报道：https://www.bleepingcomputer.com/news/security/google-chrome-to-block-ecdsa-p-256-ca-certs-amid-cryptography-warnings/
