---
title: "W3C 被 Nu HTML Checker 打穿：一个公开服务，抄走全站密码哈希"
date: 2026-12-23
slug: w3c-breached-via-nu-html-checker
category: 技术/安全
author: FreeLAMP.com
original_source: "一手核对：W3C 官方事件报告《Security incident of 19–20 December 2026》（Vivien Lacourba，Director, Systems，2026-12-21）；GitHub Security Advisory [GHSA-h42g-x9f9-rgvr](https://github.com/validator/validator/security/advisories/GHSA-h42g-x9f9-rgvr)（sideshowbarker 发布，2026-12-22）；修复 commit cf8fa885 / d604c23c / f180e4c4（validator/validator，2026-12-20）；npm vnu-jar 26.12.22 registry 记录；W3C 系统状态页 incident rldclvrkyfxb；The Hacker News 报道（Swati Khandelwal，2026-12-22）。"
description: "2026-12-19，攻击者通过 Nu HTML Checker（HTML 校验器背后的开源软件）的一个漏洞进入 W3C 内网，在内部系统里活动了 32 小时。漏洞机制：checker 服务的 schema 和 preset 请求参数接受任意 schema URL（含 data: URL），服务会抓取并编译；Schematron schema 被编译成 XSLT 后由捆绑的 Saxon 9.1 执行，而该版本启用了反射式 Java 扩展函数——schema 里的 XPath 表达式因此可以调用任意 Java 方法，包括 java.lang.Runtime.exec()。同时 unparsed-text() 可读取服务器本地文件（Saxon 解析它时不走 checker 安装的 URI resolver）。GHSA-h42g-x9f9-rgvr，CVSS v3.1 9.8（AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H），CWE-73 + CWE-94，无 CVE 编号。修复版 26.12.22：只接受启动时预加载的 schema、彻底移除 Schematron 支持、不再捆绑 Saxon。攻击者拿到 SSH 密钥和系统口令后横向移动，抄走了存账号凭证的目录；W3C 已重置全部账户密码。值得注意的细节：Maven artifact 用的是 Saxon-HE（拒绝 Java 调用），所以那条路径只能读文件不能执行命令——但命令行 checker 本身不受影响，受影响的是把不可信 schema URL 喂给 CLI 或 SimpleDocumentValidator 的服务。"
published: true
---

# W3C 被 Nu HTML Checker 打穿：一个公开服务，抄走全站密码哈希

> 一手核对：[W3C 官方事件报告](https://www.w3.org/blog/2026/security-incident-of-19-20-december-2026/)（Vivien Lacourba，Director, Systems，2026-12-21）、[GHSA-h42g-x9f9-rgvr](https://github.com/validator/validator/security/advisories/GHSA-h42g-x9f9-rgvr)（sideshowbarker，2026-12-22）、[The Hacker News 报道](https://thehackernews.com/2026/12/hacker-breaches-w3c-via-critical-html.html)（Swati Khandelwal，2026-12-22）。

**制定 Web 标准的组织，被自己公开挂着的 HTML 校验器打穿了。**

时间线：

| 日期 | 事件 |
|---|---|
| 2026-12-19 | 攻击者通过 Nu HTML Checker 的漏洞在服务器上执行命令 |
| 之后 32 小时 | 用沿途捡到的 SSH 密钥和系统口令横向移动 |
| 2026-12-20 | 一个「W3C 没有创建过的 access token」触发告警，入侵被发现 |
| 2026-12-20 16:40 UTC | 攻击者访问被切断；此后无活动 |
| 2026-12-21 | W3C 发布事件报告，重置全部账户密码 |
| 2026-12-22 | 维护者发布修复版 26.12.22 + 安全公告 |

**注意这个顺序：入侵被发现的触发点，是一个 W3C 自己没有创建过的 access token。** 不是 IDS 报警，不是日志异常——是一个「不该存在的东西存在了」。

## 一、漏洞机制：schema 参数是一条代码执行通道

GHSA-h42g-x9f9-rgvr 的 Impact 一节把链条写得很清楚。拆开是四步：

**第一步：`schema` 和 `preset` 参数接受任意 URL。**

checker 作为 Web 服务运行时（`nu.validator.servlet.Main`、`vnu.war`、Docker 镜像），它的 `schema` 和 `preset` 请求参数**可以传任意 schema URL，包括 `data:` URL**。服务会去抓取并编译任何被这样指名的 schema。

**第二步：Schematron schema 会被编译成 XSLT。**

而 Saxon 负责执行它——**捆绑的 Saxon 9.1 启用了反射式 Java 扩展函数（reflexive Java extension functions）**。

**第三步：XPath 表达式因此能调用任意 Java 方法。**

包括 `java.lang.Runtime.exec()`。

**第四步：另一条独立的路径是读文件。**

schema 里调用 `unparsed-text()` 可以读取服务器本地文件——因为 **Saxon 解析这个函数时，不走 checker 自己安装的 URI resolver**。

### 完整的攻击面

| 部署方式 | 修复前的暴露 |
|---|---|
| `vnu.jar` / `vnu.war` / npm `vnu-jar` / Docker 镜像（捆绑 Saxon 9.1） | **命令执行 + 任意文件读取**，任何能发请求的人 |
| Maven artifact `nu.validator:validator`（声明的 Saxon-HE） | 文件读取仍可能；Java 调用被 Saxon 拒绝 |
| 命令行 checker（`vnu`、`java -jar vnu.jar`） | **本身不受影响** |

**第三行是关键，也是最容易被误读的地方。**

`--schema` 选项的 schema 来自运行它的人自己，所以 CLI 单独用没问题。**但一个把不可信 schema URL 喂给 CLI、或者喂给 `SimpleDocumentValidator` 的服务，受影响程度和 Web 服务一样。**

**换句话说：这个洞不在「CLI 工具」上，在「把外部输入接到工具上的那层包装」上。**

### CVSS 与弱点分类

```
CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H   →  9.8 CRITICAL
CWE-73: External Control of File Name or Path
CWE-94: Improper Control of Generation of Code
```

**PR:N（无需权限）+ UI:N（无交互）+ AV:N（网络）**——任何人只要能发请求就够了。

**注意 scope 是 Unchanged，不是 Changed。** 这跟前几天那个 MIT Kerberos 的 9.9 不一样：这个洞的影响范围就在 checker 服务本身（以及它运行的那个用户能碰到的东西）。W3C 的实际损失之所以这么大，是因为**网络拓扑**，不是漏洞本身的 scope。

**另外：这个洞没有 CVE 编号。** 只有 GHSA ID——搜 CVE 是搜不到的。

## 二、修复：三道锁，全部拆掉依赖

维护者在 2026-12-20 提交了三个 commit，26.12.22 发布：

| commit | 做了什么 |
|---|---|
| `cf8fa885` | **拒绝来自请求 URL 的 schema**——服务只用启动时预加载的（来自 presets 文件和内置 checker），其他一律被拒绝，并返回一条提示只支持内置 schema 的错误 |
| `d604c23c` | **从捆绑的 jing 里彻底移除 Schematron 支持**——所以 CLI 的 `--schema` 也不再接受 Schematron schema |
| `f180e4c4` | **不再捆绑 Saxon，也不再声明为依赖** |

npm registry 记录显示 `vnu-jar@26.12.22` 由 GitHub Actions 通过 OIDC trusted publishing 发布（2026-12-22）。

**这三道锁的设计思路值得学：不是「过滤恶意输入」，而是「把整条通道关掉」。**

- 第一道：只允许白名单 schema → 攻击者无法引入自己的 schema
- 第二道：连 Schematron 都不支持了 → 即使有 schema 也编译不出 XSLT
- 第三道：Saxon 不在依赖里 → 即使编译出 XSLT 也没有执行引擎

**任何一道单独都不够，三道叠起来才是真的关上了。**

## 三、W3C 到底丢了什么

W3C 官方报告的措辞很谨慎——**「我们把攻击者能读到的一切都当作已暴露」**：

| 类别 | 内容 |
|---|---|
| **账户密码（哈希形式）** | 攻击者抄走了存 W3C 账号凭证的目录。报告原话：密码不是明文存储，**但哈希可以离线攻击** |
| 内部数据库 | 含会员与参与者记录 |
| 邮件 | 若干员工和董事会邮箱被复制或读取 |
| 内部文档与工单 | 含部分仅限会员和董事会的文档 |
| 源码与配置 | 内部仓库，以及服务器之间安全通信所用的凭证 |

**没有证据的部分也要说清楚：**

- 攻击者在偷来的邮件里搜索付款、银行和加密货币相关的词——W3C 据此判断是**财务动机**。但部分消息本来就涉及发票和银行转账（正常业务邮件）
- **尚无证据表明这些信息已被滥用**
- **无证据表明攻击者从 W3C 系统发过邮件**
- **已核实 W3C 的规范和已发布文档未被篡改**

**W3C 没有说受影响的账户数、邮箱数或记录数，也没有说攻击者是谁。** 完整报告要等调查结束。

### 一个数字：32 小时

从 12-19 进入，到 12-20 16:40 UTC 被切断，**攻击者在 W3C 内网活动了 32 小时**。

W3C 自己在报告里给了归因：

> 攻击之所以扩散，是因为**一个被攻陷的公共服务能触及我们内部网络太多地方**，还因为**一些长期存在的凭证给了广泛访问权限**。

## 四、这个案例真正值得学的：三个架构教训

### 教训一：公开服务不该能碰到内网

W3C 的整改计划里第一条就是这个：**把处理互联网内容的服务与其余基础设施隔离**。

Nu HTML Checker 是一个**按设计就要抓取任意 URL**的服务——它天生要面对不可信输入。而它跑在一个能横向移动到配置管理系统和源码仓库的网络位置。

**checker 自己本来就不该能访问内部服务。** 维护者在公告里也点了这一句。

### 教训二：「长期存在的凭证」是横向移动的燃料

攻击者用的不是零日漏洞链，是**沿途捡到的 SSH 密钥和系统口令**——包括配置和备份系统依赖的凭证。

W3C 的整改：**从数据库密码到 TLS 证书，所有凭证全部替换**；把 secrets 迁进专用 secrets manager；加强管理员访问。

### 教训三：告警要「分钟级」，不是「小时级」

发现入侵的是一个 W3C 没有创建过的 access token——这说明检测机制是存在的，但**触发得太晚**。W3C 的整改目标写得很直白：**加告警，让异常活动在几分钟内被发现，而不是几小时。**

## 五、自建 checker 的人该做什么

**如果你跑 Nu HTML Checker 作为 Web 服务：**

1. **升级到 26.12.22 或更高**（npm `vnu-jar` / Maven Central 均已发布）
2. **把这台机器当作可能已被攻陷来对待**——维护者原话就是这个意思
3. **轮换 checker 运行用户能读到的每一个凭证**

**检查是否被攻击过：**

```bash
# 在访问日志里找不在 presets 文件里的 schema/preset 值
grep -E 'schema=|preset=' /var/log/nginx/access.log | grep -v '<你的白名单值>'

# ⚠️ 重要：POST body 不进大多数访问日志——日志干净不等于没被攻击
```

**这条警告是维护者特意写的，也是本次事件里最容易被忽略的一点：** checker 自己的表单把 `schema` 和 `preset` 两个参数作为 **multipart/form-data** 字段发送。**只查 query string 会漏掉真正的攻击流量。**

**暂时不能升级的临时方案：**

- 不要把服务暴露给不可信客户端，或者
- 在前面放一个反向代理，拒绝任何 `schema` 或 `preset` 参数非空、且不精确等于 presets 文件里某个值的请求——**过滤器必须同时覆盖 POST body 和 query string**

**如果你用命令行 checker：**

本身不受影响。**但要检查有没有包装层把不可信的 schema URL 传给了 CLI 或 `SimpleDocumentValidator`。**

## 六、W3C 用户该做什么

W3C **已经重置了全部账户密码**。你需要做的：

1. **通过[账户恢复页面](https://www.w3.org/account/recover/)设置新密码**，并在**任何复用了这个密码的服务上改掉它**
2. **警惕付款请求**——如果收到看似来自 W3C、要求改银行信息或紧急付款的消息，用你已知可信的渠道（语音等）确认
3. **注意钓鱼会引用真实对话内容**——W3C 永远不会通过邮件索要密码

**另外要知道：校验服务目前全部下线。** HTML 校验器要等修复到位并在更隔离的环境里跑起来才恢复；作为预防措施，CSS 校验器、国际化检查器、Feed 校验器、RDF 校验器、链接检查器**也一并暂停**。

## 参考

- [W3C 官方事件报告：Security incident of 19–20 December 2026](https://www.w3.org/blog/2026/security-incident-of-19-20-december-2026/)（Vivien Lacourba，Director, Systems，2026-12-21）
- [GHSA-h42g-x9f9-rgvr：Remote code execution in the checker service through request-supplied schemas](https://github.com/validator/validator/security/advisories/GHSA-h42g-x9f9-rgvr)（sideshowbarker，2026-12-22）
- [修复 commit cf8fa885：Refuse schemas from request-supplied URLs](https://github.com/validator/validator/commit/cf8fa885)（2026-12-20）
- [修复 commit d604c23c：Drop Schematron support from the bundled jing](https://github.com/validator/validator/commit/d604c23c)（2026-12-20）
- [修复 commit f180e4c4：Drop Saxon from the vnu build](https://github.com/validator/validator/commit/f180e4c4)（2026-12-20）
- [W3C 系统状态页：System intrusion](https://status.w3.org/incidents/rldclvrkyfxb)
- [The Hacker News：Hacker Breaches W3C via Critical HTML Validator Flaw, Steals Account Password Hashes](https://thehackernews.com/2026/12/hacker-breaches-w3c-via-critical-html.html)（Swati Khandelwal，2026-12-22）
- [W3C 账户恢复页面](https://www.w3.org/account/recover/)
