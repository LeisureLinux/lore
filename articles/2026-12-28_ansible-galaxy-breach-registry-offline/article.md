---
title: "Ansible Galaxy 被 0-day 打穿，仓库下线：12 月 7 日后下载全要查"
date: 2026-12-29
slug: ansible-galaxy-breach-registry-offline
category: 安全/供应链
author: FreeLAMP.com
original_source: "一手核对：Lava Security 报告 [Lava Uncovers Breach of Ansible's Official Registry](https://lava.security/blog/ansible-galaxy-compromise)（Shaul Rachmani / Michael Katchinskiy，2026-12-28）；Ansible Community 论坛帖 [Galaxy.ansible.com currently down](https://forum.ansible.com/t/47041)（gundalow，2026-12-26 16:25 创建，2026-12-28 14:20 UTC 更新）；StepSecurity 分析 [Ansible Galaxy Compromise: What We Verified Across 1,026 Collection Versions](https://www.stepsecurity.io/blog/ansible-galaxy-compromise-what-we-verified-how-to-check-exposure)（Venkata Gopi Yamparala，2026-12-28）；The Next Web 报道；Ansible 官方文档「Installing collections」的 git 安装语法；社区应急帖（dev.to「Ansible Galaxy Down (503)? How to Install Collections Without It」）。"
description: "2026-12-26 Lava Security 发现并当天报告 Red Hat：攻击者利用一个 0-day 打进了 Ansible Galaxy 的生产基础设施，攻击活动始于 12 月 7 日。galaxy.ansible.com 自 12-26 16:25 UTC 下线（最初只说是维护），12-28 14:20 UTC Ansible Community 正式确认为安全事件：已采取下线、凭据轮换、作废全部 Galaxy 会话等遏制措施，取证与验证仍在进行，无恢复时间表。Lava 未公布技术细节（与 Red Hat 协调披露中，无 CVE），并称攻击者动作速度之快「让人怀疑用了 AI 工具」。StepSecurity 的独立分析给出根因：Galaxy 的 import worker 会对上传的 collection 跑 ansible-doc 建文档，而 ansible-doc 会 import collection 的 Python 文件（doc fragment、filter/test 插件），顶层代码就在 import worker 里执行——该 worker 持有 Galaxy 的 PostgreSQL 密码、存储凭据和 Kubernetes service-account token；攻击者在 12-07 09:11–09:22 UTC 用一个命名空间做了 14 次上传（exfilpoc / exfilprobe 系列），把结果写进 import 错误日志、由 Galaxy 自己的界面回传给上传者（因此没有 C2 域名可拦）。Red Hat 于 12-27 提交 galaxy_ng 配置 run_ansible_doc = False。StepSecurity 核查了窗口期发布的 1026 个 collection 版本、约 700 处依赖与元数据变更、150 个热门 collection 的双镜像比对（487 个版本逐字节一致），未发现恶意改动，但明确说「不是全部通过」。处置建议：查 7 日后的下载与缓存、保全证据、撤销 GitHub 的 Ansible Galaxy OAuth 应用授权并轮换发布用 API token、别急着重下；应急可用 type: git + 固定 tag + --no-deps、alai 的静态镜像索引、pip install ansible==15.1.0、社区 EE 镜像或付费 Automation Hub。"
published: true
---

# Ansible Galaxy 被 0-day 打穿，仓库下线：12 月 7 日后下载全要查

> 一手核对：[Lava Security 报告](https://lava.security/blog/ansible-galaxy-compromise)（2026-12-28）、[Ansible Community 论坛确认帖](https://forum.ansible.com/t/47041)（2026-12-28 14:20 UTC 更新）、[StepSecurity 独立分析](https://www.stepsecurity.io/blog/ansible-galaxy-compromise-what-we-verified-how-to-check-exposure)（2026-12-28）。

**这是 2026 年最接近「供应链攻击」四个字的一次：被攻破的不是某个包，是大家下载包的那个官方仓库。**

## 一、时间线：从「维护」到「安全事件」的两天

| 时间（UTC） | 事件 |
|---|---|
| **12-07 09:11–09:22** | 攻击者在 Galaxy 上传 14 个恶意 collection 版本（详见下文），攻击活动起点 |
| 12-07 → 12-26 | **Galaxy 照常提供下载**，窗口期内发布了 **1,026 个 collection 版本** |
| **12-26 16:25** | Lava Security 发现侵入并报告 Red Hat Product Security 同一天；**Galaxy 下线**，最初只说是维护 |
| 12-27 11:00 | Ansible 社区：**没有恢复时间表** |
| **12-27** | Red Hat 在 galaxy_ng 公开仓库提交 `run_ansible_doc = False`（见下文） |
| **12-28 14:20** | Ansible Community 正式确认：**这是一起安全事件**，已下线、轮换凭据、作废全部 Galaxy 会话 |
| 12-28 | `ansible` 15.2.0 与 `community.general` 14.2.0 发版**挂起**，等 Galaxy 回来 |

**注意中间那条最关键：从袭击到下线隔了 19 天，而这 19 天里 Galaxy 一直在正常发新版本。**

## 二、官方说了什么、没说什么

**Ansible Community 论坛帖（已确认）** 原文要点：

- 已知悉 **Ansible Community Galaxy 相关安全事件**；
- 遏制措施：**下线站点、轮换凭据、作废全部 Galaxy 会话**；
- **取证分析、修复、验证仍在进行**，站点在调查期间保持离线；
- **没有恢复时间**。

**Lava Security 报告（首发）** 原文要点：

- 12-26 发现攻击者**利用一个 0-day 漏洞**侵入 **Ansible Galaxy 的生产基础设施**；
- 「这提高了**通过可信 collection 的恶意更新**分发出去的风险」；
- 12-26 当天报告 Red Hat，**Red Hat 已确认收到**；
- **在等 Red Hat 披露前不公布技术细节**（目前**没有 CVE**）；
- 「攻击者活动的**速度**让人怀疑用了 AI 工具」——但没给更多证据。

**没说的**：**到底有没有任何一个 collection 被改过？** Lava 和 Ansible 团队都没说，也没有受影响包清单。

⚠️ **有一条细节要谨慎对待**：多家转载称攻击者拿到了「**AWS 访问密钥和管理员凭据**」。TNW 和 Corgea 都指出，他们核对 Lava 原文时**没在那篇帖子里看到这句**——所以目前**待确认**。

## 三、根因（StepSecurity 的分析，Red Hat 未确认）

Red Hat **没有公布根因**。StepSecurity 用公开证据拼出了它：**要看 galaxy_ng 源码、Red Hat 在停机期间改的配置、以及攻击者自己上传的文件。**

### 一句话版本

> **Galaxy 的 import worker 会对上传的 collection 跑 `ansible-doc` 来建文档页面。`ansible-doc` 不是只读工具——它要 import collection 的 Python 文件（doc fragment、filter/test 插件）。顶层代码就在 import worker 里执行。而这个 worker 手里握着 Galaxy 自己的凭据：PostgreSQL 数据库密码、存储访问凭据、Kubernetes service-account token。**

**所以：任何有一个 Galaxy 发布账号的人，都能通过在 Galaxy 上「上传一个 collection」来在 Galaxy 的服务器上跑代码。**

### 佐证：Red Hat 停机时改的那一行

**12-27，Red Hat 在 galaxy_ng 公开仓库提交 `8dc9a6b`**：

```
run_ansible_doc = False
```

**改动的文件是 `openshift/clowder/clowd-app.yaml`——那是 Red Hat 托管的 Automation Hub（console.redhat.com）的部署配置。** 它跑的是同一个 importer。**这说明 Red Hat 认为自家付费托管服务也有同样的弱点**（但没说它是否被利用过）。

### 攻击者自己的 14 次上传

一个公共镜像留住了攻击者 12-07 那 11 分钟里的上传，来自**同一个 Galaxy namespace**：

| 上传 | 在 import worker 里干了什么 |
|---|---|
| `exfilpoc` 1.0.1–1.0.8、`exfilprobe` | 读**进程环境变量**（包括**其他进程的**）找 key/token/密码；读 `~/.aws`、Galaxy 的设置文件、Kubernetes service-account token；**问云元数据服务要临时云凭据** |
| `exfilprobe2`、`exfilprobe3` | 用 worker 的 k8s token 去 **list Galaxy 集群里的 namespace、pod、configmap、secret** |
| `exfilprobe4`、`exfilprobe5` | 翻 Galaxy 的配置与 secret 目录找密钥口令 |
| `exfilpoc` 1.0.9 | **用 worker 自己的凭据登录 Galaxy 数据库**，select **用户的 GitHub OAuth token**、管理员账号的**密码哈希**、以及已关联 GitHub 账号计数 |

**这套东西的技术含量在于外带方式：**

> 每个 payload 把结果写进 stderr，然后故意失败。**Galaxy 会把 import 错误日志显示给上传者——攻击者直接读回来就行。**

**所以没有外部服务器、没有 C2 域名。** StepSecurity 的结论很实用：**「因此防守方没有网络指标可以封锁。」**

（该 namespace 自 6 月起就有一个普通 collection，所以无法判断是本人干的还是账号被接管——StepSecurity 因此没有点名它。）

## 四、StepSecurity 的核查：核查了什么，没核查出什么

这是目前**唯一的、有成体系的「我下载到的东西有没有被改」的证据**：

| 检查 | 结果 |
|---|---|
| 窗口期（12-07~12-26）Galaxy 发布了多少版本 | **1,026 个**，**逐个都查了** |
| 与 git release tag 逐文件比对 | **374 个完全一致** |
| 其余 652 个 | 与上一个版本比对，**每一处改动都看过** |
| 依赖与元数据变更（`MANIFEST.json` 依赖、`requirements.txt`、`bindep.txt`、`meta/runtime.yml` 重定向） | **约 700 处，没有新增未知命名空间或新命名空间的依赖** |
| 150 个热门 collection 的双镜像比对 | **487 个版本逐字节一致**（含更老的版本——**那才是「静默原地替换」的目标**）；**3 处不一致已复核，非恶意** |
| 窗口期内「版本号相同但归档被替换」的情况 | 能找回的都追到了**发布者自己的重新上传** |
| 官方 Ansible 容器镜像里带的 collection 在 Harden-Runner 下跑 | **无异常网络调用、无持久化** |

**结论：「未发现任何用户会安装到的 collection 被恶意修改。」**

**但紧接着一句更重要：**

> **「这不是一份全部通过的结论。」** 它只覆盖**公开镜像保住了的部分**，有些问题**只有 Red Hat 能回答**。

镜像 26 日最后一次更新（12:49 UTC）之后到下线之间那几个小时，以及「有没有针对特定客户端投放不同内容」——都查不了。

**还有一句给所有人的真实提醒：**

**签名在这里帮不上忙。** Galaxy 上的社区内容是**未签名**的（StepSecurity 检查的每份 `GALAXY.yml` 里签名列表都是空的），而 `ansible-galaxy collection verify --offline` 只是拿已安装文件跟归档**自己带的 `FILES.json`** 比——**被篡改过的归档也会带自己的 `FILES.json`。**

## 五、你到底要不要查：看三条

**按 StepSecurity 的判定：**

| 情形 | 风险 |
|---|---|
| **12-07 ~ 12-26 之间**从 galaxy.ansible.com 下载过 collection/role（**直接、或经镜像/缓存**） | ⚠️ **在范围内** |
| **12-07 之前装的、之后没再下** | ✅ 风险低 |
| 现在**重新下一份**来比对 | ❌ **没用**——它只反映「事件之后 Galaxy 发什么」，不反映「你当时收到了什么」 |

**「在范围内」具体包括：**

- **CI 任务、临时 runner**（每一个跑过的）
- **执行环境（EE）构建**
- **Artifactory / Nexus 的远端缓存、私有 Automation Hub / Pulp 等内部镜像**（**凡是从 galaxy.ansible.com 同步过的**）
- **AWX / Automation Controller 的 project sync**
- **用过 GitHub 登录过 Galaxy 的账号**（Galaxy 存了那枚 OAuth token）
- **持有 Galaxy 发布用 API token 的**

**另外，自建 galaxy_ng / Private Automation Hub：**

> 如果你的实例**允许用户上传 collection**，它跑的是**同一个 importer**，默认 `run_ansible_doc` 是开的。StepSecurity 建议：**在 importer 配置（`/etc/galaxy-importer/galaxy-importer.cfg`）里设 `run_ansible_doc = False`**，复核 12-07 以来带 doc fragment 或 filter 插件的导入，并轮换 import worker 手里的凭据。

## 六、现在立刻做（官方 + 独立分析师都同意）

1. **别急着重下。** 保留你手上的副本，等 Red Hat 公布「哪些版本、是否有问题」。
2. **查 12-07 之后的下载与缓存**，包括**重下过老版本**这种（版本 pin 不能保护你——**如果仓库在同一个版本号下发了不同的文件**）。
3. **保全证据。** **先别清 CI 缓存、别往 Artifactory/Nexus/私有 Automation Hub 重新同步**，日志、归档、缓存都留着。
4. **撤销 GitHub 上的「Ansible Galaxy」OAuth 应用授权**（GitHub → Settings → Applications → Authorized OAuth Apps），**并轮换用于发布的 Galaxy API token**。
5. **想验证也有办法**：用**当初保存的那份归档**算 SHA-256 跟**当时记录的值**比；或跟**可信来源**（维护者 GitHub 仓库 / 官方 `ansible` 包）比。**不一致不等于一定被改**（重新打包也会变哈希），但**在你解释得清之前按可疑处理**。

## 七、这周怎么继续跑（不能等）

**官方支持的方式是从 git 装。** `ansible-galaxy` 支持 `type: git`：

```yaml
# requirements.yml
collections:
  - name: https://github.com/ansible-collections/community.general.git
    type: git
    version: 14.1.0        # 用 release tag，别用 main
  - name: https://github.com/ansible-collections/ansible.posix.git
    type: git
    version: 2.2.2
```

```bash
ansible-galaxy collection install -r requirements.yml --no-deps
```

⚠️ **`--no-deps` 是关键**——不加的话 `ansible-galaxy` 会照着每个 collection 的依赖去问 Galaxy，然后照样失败。**代价是依赖要自己列全、不能用 `main`（那是未发布代码）。**

**其他几条路：**

| 方案 | 说明 |
|---|---|
| **`alai`**（Jeff Geerling 推荐） | 不调 Galaxy API，读 `index.alai.sh`（Galaxy 的静态镜像）；写 `alai.lock` 带 SHA-256，`--offline` 可离线装。**0.x 预览、只装 collection 不装 role** |
| **`pip install ansible==15.1.0`** | 社区 `ansible` 包自带精选 collection（**最新两版 15.1.0 / 14.7.0 上传于 12-01，早于攻击**）；发行版包也可（Debian forky/sid、Fedora 45 已是 15.1.0） |
| **社区 EE 镜像** | `ghcr.io/ansible-community/community-ee-base` 托管在 GHCR，不受本次下线影响 |
| **付费 Automation Hub** | AAP 客户可指向 console.redhat.com 的 Automation Hub（**独立的服务**；但见上文：Red Hat 自己改的配置提示它跑的是同一个 importer） |

**长期方案**（这次不做下周还会痛）：

```bash
# 备份/离线安装，ansible-core ≥ 2.14 有 --offline
ansible-galaxy collection download -r requirements.yml -p ./offline-collections
cd offline-collections && ansible-galaxy collection install -r requirements.yml --offline
```

加上：**pin 死版本** + **CI 里缓存 `~/.ansible/collections`** + **内部 Pulp/galaxy_ng 或 Artifactory 镜像**（**镜像只在停机前填好才有用**）。

## 八、我的判断

**这一起事件的三条教训，每条都比「谁被打」更值得记。**

**1. 「官方」是单点，而且是自动化工具链上的单点。** Ansible 的 collection 装在哪？**infrastructure automation 手里权限最高的那台机器上**——Lava 原文说得直白：一条 playbook 能同时改几千台服务器、网络设备、存储。**从这里流出去的恶意更新，继承的是你自动化账号的全部权限。**

**2. 「pin 版本」不等于安全。** 这条被反复说，但这次有了具体形状：**只要有存储层写权限，就可以在下发同一版本号时换掉归档、并把记录的校验和一起改掉。** 所以 StepSecurity 才要**跨一个独立镜像逐字节比**，而不是信任 Galaxy 自己。**能被单点改写的「校验和」不是校验。**

**3. 最狠的一刀是「没有 C2」。** 恶意 payload 把结果写进 import 错误日志、故意失败、让 Galaxy 自己的界面回传给上传者。**没有域名、没有 IP、没有出站流量特征**——**防守方的所有网络指标一刀切空**。这说明**「带外通道」根本不需要你连出去**，**你可以借被攻破系统的正常界面把东西读回来**。

**还有一条给做平台的人**：**「上传内容 → 后台任务去解析它」这条流水线，本身就是 RCE 面。** `ansible-doc` 会 import collection 的 Python——这个事实不新。**新的只是有人真去利用了它，而且是在生产基础设施上。**

**最后一句给运维**：**这一周先别急着重下。** Red Hat 还没说有没有 collection 被改、哪些版本有事。**你现在最好的动作是把旧副本保住、把 GitHub OAuth 撤掉、用 git 装（pin tag + `--no-deps`）把 CI 顶过去。**

## 参考

- [Lava Security：Lava Uncovers Breach of Ansible's Official Registry](https://lava.security/blog/ansible-galaxy-compromise)（Shaul Rachmani / Michael Katchinskiy，2026-12-28）
- [Ansible Community 论坛：Galaxy.ansible.com currently down](https://forum.ansible.com/t/47041)（2026-12-26 创建，2026-12-28 14:20 UTC 确认安全事件）
- [StepSecurity：Ansible Galaxy Compromise — What We Verified Across 1,026 Collection Versions, and How to Check Your Exposure](https://www.stepsecurity.io/blog/ansible-galaxy-compromise-what-we-verified-how-to-check-exposure)（Venkata Gopi Yamparala，2026-12-28）
- [The Next Web：Ansible Galaxy was breached weeks ago, security firm Lava says](https://thenextweb.com/news/ansible-galaxy-breach-lava-security-red-hat-offline)
- [Corgea：Ansible Galaxy registry breach through a zero-day](https://corgea.com/research/ansible-galaxy-registry-breach-zero-day-december-2026)
- [Ansible 官方文档：Installing collections（`type: git` 语法）](https://docs.ansible.com/projects/ansible/latest/collections_guide/collections_installing.html)
- galaxy_ng commit `8dc9a6b`（2026-12-27，`run_ansible_doc = False`）
