---
title: "Apache Syncope：公开 demo 成了打穿 ASF 内网的入口"
date: 2026-12-30
slug: apache-syncope-demo-asf-breach
category: 安全/供应链
author: FreeLAMP.com
original_source: "一手核对：Apache 基础设施博客 [Apache Software Foundation Security Notice](https://infra.apache.org/blog/security-notice-2026.html)（2026-12-21）；CVE-2026-149407 的 CVE 记录与 [Syncope 公告](https://lists.apache.org/thread.html/jy2o8tkp6qcq3wdsb5tjll7mprtpl8cj)（2026-12-21，Francesco Chicchiriccò）；[Apache Syncope 4.2.0 / 4.1.5: 24 CVEs fixed（合并公告，oss-security 2026-12-22）](https://openwall.com/lists/oss-security/2026/12/22/18) 含 24 个 CVE 全表；Syncope downloads 页（4.2.0 Virtuoso / 4.1.5 Capriccio，发布日 2026-12-18）；GHSA-8V9V-5RMP-FWXW；The Hacker News（Swati Khandelwal，2026-12-30）。"
description: "2026-12-21 Apache 软件基金会发布安全公告：12 月 8 日发现内部基础设施遭到未授权访问，溯源指向一个公开可访问的 Apache Syncope 演示实例——它为了让人试用直接发放管理员凭据；而 Syncope 默认自带的一个组件允许管理员在服务器上执行命令，这就是 CVE-2026-149407（CWE-653 隔离不当，ASF 定级 important，CISA-ADP CVSS 3.1 7.2，未进 KEV）。访问范围包括部分内部系统、备份以及存在其中的凭据；ASF 已替换可能泄露的凭据、下线该演示实例、封掉所用访问路径，并称「不相信任何 ASF 项目的源码或发布产物受到影响」。该 CVE 影响 Syncope 3.0.0-M0–3.0.16、4.0.0-M0–4.0.9、4.1.0-M0–4.1.4；4.1.5 / 4.2.0（2026-12-18 发布）不再打包 ConnId CMD 连接器 bundle；升级后仍须检查 bundles 目录里没有该 JAR、删除并重启全部 Core 实例。同批发布的 4.2.0 / 4.1.5 一共修 24 个 CVE（全部影响同样三个版本段），其中多项要求额外善后动作：清 propagation task（CVE-2026-141352）、轮换 schema 密钥（CVE-2026-138704）、清审计记录并改口令（CVE-2026-139813）、移除 CMD bundle（CVE-2026-149407）。ASF 未说明是否有数据被复制、凭据是否被他处使用、攻击者身份与访问持续时长。"
published: true
---

# Apache Syncope：公开 demo 成了打穿 ASF 内网的入口

> 一手核对：[ASF 安全公告](https://infra.apache.org/blog/security-notice-2026.html)（2026-12-21）、[CVE-2026-149407](https://www.cve.org/CVERecord?id=CVE-2026-149407)、[Syncope 24 CVE 合并公告](https://openwall.com/lists/oss-security/2026/12/22/18)（2026-12-22）。

**一个给人试用的公开演示实例，发了管理员口令；而那个产品默认自带一个能跑系统命令的连接器。两件事叠起来，就是 ASF 自己内网的一道门。**

## 一、ASF 自己怎么说

Apache 基础设施博客 12 月 21 日的公告，短得逐句都能读完：

| 原文要点 | 内容 |
|---|---|
| 发现时间 | **2026 年 12 月 8 日**，认定属于内部基础设施的**部分系统**遭到未授权访问 |
| 溯源 | 指向**一个公开可访问的 Apache Syncope 演示实例**——**它发放管理员凭据供测试** |
| 跳板 | **Syncope 默认包含的一个组件，允许管理员在服务器上执行命令** |
| 对应编号 | **CVE-2026-149407**；**Syncope 4.1.5 和 4.2.0 已修复** |
| 到了哪 | **访问包括部分内部系统、备份，以及存在里面的凭据** |
| 处置 | 替换可能已泄露的凭据、**演示实例已下线**、所用访问路径已关闭 |
| 影响面判断 | **「我们不认为任何 ASF 项目的源码或发布产物受到影响。」** |
| 后续 | 已联系需要采取行动的项目与各方 |

**注意第三条与公告的因果关系是「串联」而不是「并联」**：**不是**「演示实例里的备份被偷了」，**而是**「从演示实例进去 → 然后到了内部系统 → 备份和凭据在那里」。

## 二、CVE-2026-149407：那个「默认自带的组件」

**Syncope 是 ASF 的身份管理/身份治理（IAM/IGA）产品**（Java，用于跨系统做账号供应、权限、认证）。它通过 **ConnId** 框架接各种后端。

**漏洞描述（CVE 记录原文的意思）：**

> **Apache Syncope 默认包含 ConnId CMD connector bundle。该 bundle 会把连接器配置里的操作系统命令执行掉。** 一个**有「创建或更新连接器」权限的管理员**，可以**把这样一份配置拿去「测试」而不保存**，于是**能以 Syncope Core 进程的权限执行任意命令**。

**三点值得逐条看：**

1. **责任默认在「有权限的管理员」身上**——所以它按**高权限要求**评分（**CISA-ADP 给 CVSS 3.1 = 7.2**，ASF 定级 **important**）。**这不是未授权 RCE。**
2. **但它在演示实例里毫无意义**：**演示实例本来就是"给你管理员凭据"的。** 于是「需要管理员权限」这个前提被环境**主动送掉了**。
3. **「测试而不保存」这个细节很关键**：**管理员连"真的建一个连接器"都不用**——把配置填进去点测试，命令就跑了。

**分类是 CWE-653「隔离/分隔不当」**——它不是一个缓冲区溢出，是**一个功能被放进了不该能碰到它的默认包里**。

## 三、修法与「修完还没完」

| 项 | 内容 |
|---|---|
| 受影响 | **3.0.0-M0 – 3.0.16**、**4.0.0-M0 – 4.0.9**、**4.1.0-M0 – 4.1.4** |
| 修复版本 | **4.1.5 / 4.2.0**（2026-12-18 发布），**不再包含该 bundle** |
| **升级后必做** | **在"所有版本"上（包括升级完）检查 `bundles` 目录里没有 ConnId CMD connector 的 JAR，有就删掉** |
| 然后 | **重启所有 Core 实例** |

⚠️ **「升级了但 bundle 还在」是这道补丁最常见的漏法**：**新的发行包不再带它，但老部署的 `bundles` 目录是持久化的**——**所以官方把「检查并删除」写进了升级后的必做项**。

## 四、同一天修的不止这一个：24 个 CVE

**4.2.0（代号 Virtuoso）和 4.1.5（代号 Capriccio）都在 12 月 18 日发布，一共修 24 个 CVE，全部影响同样的三个版本段。** 项目方在 12 月 22 日的 oss-security 合并公告里把 24 个列全了（Francesco Chicchiriccò 署名）：

| 严重度 | CVE | 标题 |
|---|---|---|
| important | CVE-2026-126689 | 未转义 LIKE 造成的盲重置/激活 token 预言机 |
| moderate | CVE-2026-127107 | Flowable delegate expression 导致 RCE |
| moderate | CVE-2026-135064 | Flowable BPMN 里未受限的 UEL 表达式 RCE |
| moderate | CVE-2026-135104 | Neo4j 持久化转义不当 → Cypher 注入 |
| important | CVE-2026-135903 | 通过 self-update 未授权迁移 Realm |
| important | CVE-2026-136896 | JWT 认证里持久的角色吊销绕过 |
| moderate | CVE-2026-137654 | SCIM：PATCH value-path 过滤器的 JEXL 求值 → DoS |
| important | CVE-2026-137900 | 通过创建线程的 Groovy 沙箱逃逸 |
| important | CVE-2026-138704 | 未授权泄露 schema 密钥与 realm 属性 |
| moderate | CVE-2026-139813 | 审计记录里的敏感信息暴露 |
| important | CVE-2026-141352 | 用户资源口令通过 propagation task 数据泄露 |
| moderate | CVE-2026-143863 | 委派管理员可跨 realm 接管客户端应用与连接器 |
| important | CVE-2026-143950 | 委派管理员可跨 realm 提升用户权限 |
| important | CVE-2026-146426 | 用已存在的 key 创建角色绕过授权 |
| moderate | CVE-2026-146684 | SRA 路由列表与读取端点缺授权 |
| **important** | **CVE-2026-149407** | **ConnId CMD bundle 隔离不当 → RCE（本次事件那个）** |
| important | CVE-2026-152139 | Microsoft Entra JWT 的 audience/validity 未校验 → 认证绕过 |
| moderate | CVE-2026-152153 | Flowable User Request 表单的授权错误与提前提交 |
| moderate | CVE-2026-152231 | 实现管理里的 Groovy 沙箱逃逸 RCE |
| important | CVE-2026-152296 | 委派管理缺 realm 授权检查 → 提权 |
| moderate | CVE-2026-152657 | OIDCC4UI 共享客户端允许跨请求改 callback URL |
| moderate | CVE-2026-152665 | OIDCC4UI 缺 state 校验 → 登录 CSRF |
| moderate | CVE-2026-154895 | 委派管理员借连接器变更跨 realm 重分配资源 |
| important | CVE-2026-154960 | 通过 AuthProfile 自助修改绕过 WA 的 MFA |

**而且不止「升级就好」——公告专门点了四项额外善后：**

| CVE | 升级后还要做什么 |
|---|---|
| CVE-2026-141352 | **清掉 propagation task**（里面有用户口令） |
| CVE-2026-138704 | **轮换已暴露的 schema 密钥** |
| CVE-2026-139813 | **清审计记录 + 改口令** |
| **CVE-2026-149407** | **删除 ConnId CMD bundle 的 JAR** |

**这个量级本身也是信号**：一个身份治理平台一次出 24 个 CVE，其中**6 个直接指向 RCE 或沙箱逃逸**（Flowable 表达式两次、Groovy 沙箱两次、还有这次的 CMD bundle）。**身份管理系统本身是「权限的集散地」，它自己的攻击面就该被当成最高优先级看。**

## 五、还不能确认的部分

ASF 的公告没说的，得老实列出来：

- **有没有数据被复制？** 没说。
- **泄露的凭据有没有被用到别的地方？** 没说。
- **是谁做的、访问持续了多久？** 没说。
- **哪几个内部系统、哪些备份被碰到？** 没说。
- **从演示实例到内部系统之间怎么跳的？** 没说。

**所以目前能确认的是「访问」，不是「窃取」。** 这两件事在事后评估里必须分开写。

**另外，CVE-2026-149407 不在 CISA 的 KEV 目录里**——CISA-ADP 的 SSVC 评估（12 月 21 日）把利用状态记为 none。**注意这跟 ASF 自己说的事不矛盾**：**ASF 说的是「这次入侵用到了它」，KEV 说的是「公开已知的在野利用」。**

## 六、我的判断

**这件事最刺眼的不是「ASF 被打」，是「三重设计缺陷叠起来刚好凑成一个敞开的门」。**

**1. 演示环境把安全边界直接送人了。** 「给访客管理员凭据」在演示场景里很正常；**问题在于这个演示实例不是孤立的**——**能跑命令，还连着内部系统**。**这是所有「开放演示/试用实例」的共同问题：它的威胁模型和它有权限触达的东西不匹配。** 你给出去的是「试用权限」，实际给出的是「这台机器的执行权」。

**2. 「默认打包」是个反复出现的内鬼。** ConnId CMD connector **不是漏洞代码**，是**一个合法功能**——它本来就能执行配置里的系统命令，**只是完全不该默认装进每一个部署里**。**CWE-653「隔离/分隔不当」这个分类定得很准**：这不是「写错了」，是「放错了位置」。**默认包含 = 默认在你没意识到的时候有 RCE。**

**3. 备份和「备份里的凭据」是这个案子里最该被记住的部分。** ASF 说访问涵盖 **backups and credentials stored there** → **然后第一件事是替换可能泄露的凭据**。**备份的威胁模型是「机密性 + 时效性」**：**一份去年的备份里的密钥可能还在用**。**拿到备份 ≠ 拿到今天的数据，但往往 ≠ 只拿到去年不重要的东西。** 出了这种事，**唯一正确的动作是把自己都不确定是否有效的凭据全部轮换**——ASF 就是这么做的。

**给运维的清单（如果你们跑 Syncope）：**

1. **升级到 4.1.5 / 4.2.0**（12-18 发布）。
2. **升级后仍要去 `bundles` 目录确认 ConnId CMD connector 的 JAR 不在了**，有就删，**再重启所有 Core 实例**。
3. **同批 24 个 CVE 的善后动作一个都别跳**：清 propagation task、轮换 schema 密钥、清审计记录并改口令。
4. **把「演示实例」「试用账号」当成正式资产来管**：它连着谁？它能到什么？**如果你手上还有指向内网的 demo/试用环境，这个案子就是给你看的。**
5. **别再用「给管理员凭据」当试用的默认方式**——**至少给它一个只读、隔离、无出网权限的沙箱。**

## 参考

- [Apache Software Foundation Security Notice](https://infra.apache.org/blog/security-notice-2026.html)（Apache Infrastructure，2026-12-21）
- [CVE-2026-149407](https://www.cve.org/CVERecord?id=CVE-2026-149407)（CWE-653，ASF 定级 important）+ [Syncope 公告原文](https://lists.apache.org/thread.html/jy2o8tkp6qcq3wdsb5tjll7mprtpl8cj)（Francesco Chicchiriccò，2026-12-21）+ [GHSA-8V9V-5RMP-FWXW](https://github.com/advisories/GHSA-8V9V-5RMP-FWXW)
- [Apache Syncope 4.2.0 / 4.1.5: 24 CVEs fixed（合并公告）](https://openwall.com/lists/oss-security/2026/12/22/18)（2026-12-22，24 个 CVE 全表与额外善后动作）
- [Apache Syncope Downloads](https://syncope.apache.org/downloads.html)（4.2.0 Virtuoso / 4.1.5 Capriccio，2026-12-18）
- [Syncope 安全公告列表](https://syncope.apache.org/security.html)
- [The Hacker News：Apache Software Foundation Breached via Public Syncope Demo](https://thehackernews.com/2026/12/apache-software-foundation-breached-via.html)（Swati Khandelwal，2026-12-30）
