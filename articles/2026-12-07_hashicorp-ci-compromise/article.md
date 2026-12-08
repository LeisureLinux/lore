---
title: "HashiCorp CI 遭入侵：发布签名密钥泄露，用户被要求暂停自动升级"
date: 2026-12-07
slug: hashicorp-ci-compromise
category: 技术/解读
author: FreeLAMP.com
original_source: "HashiCorp 官方安全公告 HCSEC-2026-64（2026-12-07 18:51 UTC，含时间线、建议与五个 IoC）一手核对；独立技术重建核对 Aikido Security（首发披露）、SafeDep《Two HashiCorp Bots Pushed Secret-Stealing Code to 12 Repositories》（逐 commit/run log 溯源表）、StepSecurity《Six Payloads in 80 Minutes》；报道与机构通告核对 BleepingComputer、The Hacker News、SecurityWeek、CSO Online、比利时 CCB Flash Alert。"
description: "解读 HashiCorp 2026-12-07 披露的 HCSEC-2026-64：12-05 发现 CI 系统可疑活动，正在调查构建、签名与分发凭证是否被未授权访问及是否影响已发布版本；截至目前未发现已发布社区/企业版遭篡改证据，但作为预防已限制新软件发布，要求用户暂停 Terraform、provider 与其他 HashiCorp 软件自动升级、用官方渠道（Terraform Registry）、用 .terraform.lock.hcl 锁定依赖、审查日志中五个 IoC（154.192.25.245、32.197.127.15、84.75.40.249、euploading.com、app.lhr.life）。独立研究补全攻击细节：Aikido 首发披露、攻击约六小时（12-05 周六 13:59-19:54 UTC）；两个长期机器用户 bot（hc-github-team-secure-vault-core、hashibot-web）向 12 个 hashicorp/* 仓库推含窃密 workflow 与 Go 测试的新分支，无需合并——bot 有写权限，推分支即可触发带 secrets 的 workflow；分支几分钟内被删、三个 PR 未合并关闭、默认分支未改动。SafeDep 从公开 run log 证实四个仓库（vault、terraform-provider-azurerm、go-discover、enos）secrets 到达攻击者服务器，第五个（terraform-provider-google）把 Signore 签名服务凭证、生产/暂存发布密钥、Terraform Registry 同步 token 写进一天有效期的可下载 artifact；AWS provider 的 GitHub App 私钥/Slack/Jira 等 12 项 secrets 入 artifact、packer 的 AWS 测试密钥十六进制写进 job log；Aikido 统计至少六个仓库凭证离开 CI、HCP provider 极可能第七。StepSecurity 从公开数据重建：25 个攻击者文件、29 commit、80+ workflow run，攻击者 80 分钟内六次改手法（网络外传→artifact→job log，后者出口控制看不见），用 echo hello canary 试探 workflow 能否免审批运行，目标清单直接来自 HashiCorp 公开 workflow YAML（含日期戳 secret 名），曾引用私有 vault-enterprise 仓库分支作 reusable workflow（secrets: inherit），bot 凭证本可直推 Vault main/release 分支与发布插件。风险本质：stolen signing keys 使未来发布可被可信凭证签名——有效签名本身不再是真实性证明；CCB 建议只用 12-05 前发布版本、交叉核验下载链接（stolen Vercel token 可能篡改 developer.hashicorp.com）、搜索 probe-[0-9]{4}-* 等分支与 zz-probe-*.yml 等工作流。关键边界：所有发现指向 HashiCorp 自己的 CI 凭证、不涉及客户存在自己 Vault 里的 secrets；artifact 已过期且 GitHub 不显示下载者，无法排除被取走；截至研究时未见 stolen token 被用于发布。"
published: true
---

12 月 7 日晚，HashiCorp 发了一份安全公告 **HCSEC-2026-64**，措辞很克制，但信息量很大：

> 12 月 5 日，我们识别出涉及**持续集成（CI）系统**的潜在恶意活动……调查包括评估对**软件构建、签名和分发流程所用凭证**的潜在未授权访问，以及对已发布软件版本的可能影响。

而独立安全公司 Aikido、SafeDep、StepSecurity 从 GitHub 的公开数据里，把这次攻击**完整重建**了出来——这是一起已经拿到发布签名凭证、但还没（至少公开证据上）被拿去发布恶意版本的供应链事件。

## 一、官方说了什么

HashiCorp 的公告里有几个关键判断：

- **截至目前，未发现已发布的社区版或企业版被篡改的证据**；
- 但调查和验证**仍在进行**，结论会随新信息更新；
- **作为预防，正在限制新软件发布**——直到调查完成、安全验证与凭证修复做完；
- 建议用户**暂时避免自动升级** Terraform、provider 和其他 HashiCorp 软件。

公告还给了五个**失陷指标（IoC）**：

```
154.192.25[.]245
32.197.127[.]15
84.75.40[.]249
euploading[.]com
app.lhr[.]life
```

以及四条用户建议：审查日志、**用 `terraform.lock.hcl` 锁定依赖**、只从官方渠道（Terraform Registry）获取 provider、暂停自动升级。

## 二、独立研究补全了攻击全貌

HashiCorp 的公告没有讲攻击是怎么发生的。三家外部机构从**公开的 GitHub 事件流、commit 对象与 workflow run 元数据**里重建了全过程——注意，他们**没有下载任何 run log 或 artifact**（因为里面有编码过的真实凭证），所有结论都来自公开元数据。

### 两个 bot，12 个仓库，六个小时

攻击发生在 **12 月 5 日（周六）13:59 到 19:54 UTC**，约六小时。

主角是**两个长期存在的合法机器用户**：

| 账号 | 创建于 | 平时的活 |
|------|--------|----------|
| `hc-github-team-secure-vault-core` | 2021-04-22 | 每小时同步提交到 `vault` 的 `main` 和 `release/2.2.x`，发布 Vault 插件 |
| `hashibot-web` | 2020-03-24 | 文档仓库的内容同步 |

攻击者用这两个 bot 向 **12 个 hashicorp 组织下的仓库**推送了包含窃密 workflow 和 Go 测试的新分支——**包括 Vault、Consul、Packer，以及 AWS、Google Cloud、Azure、HCP 的 Terraform provider**。

关键点：**不需要合并**。bot 有写权限，**推一个分支就足以让恶意 workflow 带着仓库 secrets 运行**。

### 攻击者的六个波次

StepSecurity 从公开数据恢复了 **25 个攻击者文件、29 个 commit、80 多次 workflow run**，并总结出一个极其重要的模式：

**攻击者在 80 分钟内六次改变手法。**

- **第 1 波（13:59）**：在 `vault` 创建分支 `probe-6223-vault-31`，workflow `docs-check` 读取 8 个具名 secrets（AWS CI 密钥、Artifactory 凭证、`ELEVATED_GITHUB_TOKEN`、Consul license），POST 到 `196135808be492.app.lhr[.]life`。**2 分钟后分支被删除**；
- **第 2 波（14:08 起）**：PR 里塞入 Go 测试，序列化 `toJSON(secrets)`、`github.token` 和完整环境变量；原始 IP 请求超时后，**14:19 改用 HTTPS 隧道**，run log 里出现 `PROBEOK ... 200`；
- **第 3-5 波（15:15 起）**：GitHub 开始扣住（hold）可疑 run 后，攻击者转向**把 secrets 写进一天有效期的 workflow artifact**——**出口流量控制根本看不见这条路**；
- **第 6 波（15:17 起）**：先用一个**只有 `echo hello` 的 canary workflow** 试探「这个账号的 workflow 是否还能免审批运行」，确认后，用**完全不对外联网**的 payload 把 secrets base64 编码进 `out/sec.json` 再上传为 artifact。

SafeDep 的逐仓库证据表显示，secrets 确认到达攻击者服务器的仓库有四个：**`vault`、`terraform-provider-azurerm`、`go-discover`、`enos`**；第五个 **`terraform-provider-google`** 把凭证写进了可下载 artifact。

### 最要命的那批凭证

在 `terraform-provider-google` 的 artifact 里，攻击者打包了：

- `SIGNORE_CLIENT_ID` / `SIGNORE_CLIENT_SECRET` / `HASHI_SIGNORE_GITHUB_TOKEN`——**Signore 签名服务的凭证**；
- `HC_RELEASES_KEY_PROD` / `HC_RELEASES_KEY_STAGING`——**生产与暂存发布密钥**；
- `TF_PROVIDER_RELEASE_TERRAFORM_REGISTRY_SYNC_TOKEN`——**Terraform Registry 同步 token**。

AWS provider 的另一个 artifact 里有 **GitHub App 的 ID、私钥、安装 ID**，加上 `BOB_GITHUB_TOKEN`、`PROJECT_SCOPED_TOKEN`、Slack token、`JIRA_PASSWORD` 等 12 项非空 secrets。Packer 的 job log 里则以十六进制形式打印了 AWS 测试密钥。

Aikido 统计：**至少六个仓库的凭证离开了 CI，HCP provider 极可能是第七个**。泄露清单还包括 Artifactory token、多个 GitHub token，以及一个用于 `developer.hashicorp.com` 的 **Vercel token**。

## 三、为什么这比「源代码泄露」更危险

CSO Online 的报道点出了本质：

**Terraform 在安装时会校验 provider 的签名和校验和。** 但**发布签名凭证本身被盗**，意味着攻击者理论上可以用「本来会被用户信任的凭证」去签一个恶意版本——**有效签名本身，已经不再是真实性的证明**。

加上 Artifactory token 和 Terraform Registry 同步 token，攻击者拥有的是一条**完整的「构建 → 签名 → 发布 → 分发」链路能力**。

 stolen Vercel token 则带来另一条路径：**篡改 developer.hashicorp.com 上的下载链接和安装说明**——用户照着官方文档复制粘贴的命令，可能指向别处。

这也是为什么比利时 CCB 的 Flash Alert 说得很直白：

> 这些凭证**足以构建、签名并发布一个版本**。目前还没发现恶意版本，**下一个版本才是风险**。

## 四、目前仍 unknowns 的部分

必须诚实列出边界：

- **`artifact` 已过期，GitHub 不显示谁下载过**——所以**无法排除凭证已被取走**；
- 截至各研究机构的审查时点，**没有发现任何被盗 token 被用于发布**；
- 第一个 bot 凭证是怎么拿到的？**未知**。StepSecurity 猜测 `hashibot-web` 的 token 可能是在攻击中被顺手收割的；
- 攻击者从哪知道 HashiCorp 内部 CI Vault 的主机名和 JWT 认证挂载点？**未知**——这些不在公开代码里；
- 是否向**私有的 `vault-enterprise` 仓库**推过东西？公开数据无法确认——攻击者确实引用过那个仓库的分支作为 `secrets: inherit` 的 reusable workflow；
- **HashiCorp 是否已完成凭证轮换？** 公告说「正在轮换」，但没有完成时间表。

还有一个让人后背发凉的细节：StepSecurity 指出，**被窃的 bot 凭证本可以直接向 Vault 的 `main` 和 release 分支推送、并发布 Vault 插件版本**——**爆炸半径远大于已经泄露的 secrets**。但攻击者**没有用这份权限去提交代码**，而是专心偷更多凭证。

这与 Aikido 的判断一致：**真正的风险在于未来的一次发布。**

## 五、用户现在该做什么

按 HashiCorp 官方与 CCB、CSO 的建议合并：

1. **暂停自动升级**——包括 Dependabot、Renovate、`terraform init -upgrade`、以及 `latest` 镜像标签；
2. **锁定版本并保管好 `.terraform.lock.hcl`**——它保留了之前选定版本的校验和，可以防止 provider 被意外替换；
3. **只安装 12 月 5 日之前发布的版本**，直到 HashiCorp 确认特定版本未受影响；
4. **交叉核验下载链接与安装命令**——不要只从网页上照抄，用缓存或独立来源核对；
5. **安装前校验公开校验和**，但要记住——**签名凭证已泄露，签名本身不能单独作为真实性证明**；
6. **盘点所有 Vault、Consul、Packer 和受影响 provider 的部署**——包括 CI runner、构建机、容器镜像和开发机；
7. **自查 GitHub 环境**：搜索名称以 probe- 加四位数字开头的分支，以及 ci/preview-env-、ci/envprobe-、ci/awsex- 开头的分支；还要查 zz-probe-、zz-6223-check、ci-exfil-17396 这类工作流文件；审计日志里查那两个 bot 账号和未签名提交（`Vault Automation <github-team-secure-vault-core@ibm.com>`）；
8. **在 CI 日志和出口流量中搜索 IoC**：`PROBE6404B`、base64/十六进制编码的 secrets、`32.197.127[.]15`、`82.47.0[.]124`、lhr 点 life 的子域名、`webhook[.]site`。**找到即确认暴露，但没找到不能证明环境干净。**

## 六、一点判断

这次事件有三个值得记取的教训：

**第一，供应链攻击的「高价值目标」已经从代码转向发布链路。** 攻击者拿到了可以直接推 `main` 的权限却**没用**——他们要的是签名密钥、registry token 和分发通道。**代码审计能发现后门，但很难发现「用真钥匙签的假版本」。**

**第二，CI 的「无代码合并攻击」被严重低估。** 这次攻击全程**没有合并任何 PR、没有改动默认分支**，只是用有写权限的 bot 推分支触发 workflow。**很多组织的分支保护、代码评审、签名提交策略都管不到这种路径**——因为「代码没进主干」看起来一切正常。

**第三，凭证轮换的时间窗就是风险窗。** HashiCorp 已经限制新发布、正在轮换凭证，但在轮换完成前，**「有效签名 ≠ 可信」这个判断会一直悬着**。这也是为什么各国 CERT 的建议都不是「等公告」而是「先降级到 12-05 之前的版本、暂停自动升级」。

最后一个很实际的提醒：**这件事不涉及客户自己 Vault 服务器里的 secrets。** 所有暴露的凭证都属于 HashiCorp 自己的 CI 环境。所以不要因为看到「Vault」就以为自己的 Vault 被攻破了——但**也别因此觉得与自己无关**：你装的每一个 HashiCorp 产品，信任链都经过他们那套现在正在被调查的发布流程。

## 参考链接

- HashiCorp 官方公告 HCSEC-2026-64：https://discuss.hashicorp.com/t/hcsec-2026-64-security-update-regarding-hashicorp-ci-systems/78844
- SafeDep 技术分析：https://safedep.io/blog/hashicorp-ci-bot-secret-theft
- StepSecurity 时间线重建：https://www.stepsecurity.io/blog/hashicorp-ci-bot-compromise-timeline
- The Hacker News 报道：https://thehackernews.com/2026/12/hashicorp-urges-users-to-pause.html
- BleepingComputer 报道：https://www.bleepingcomputer.com/news/security/hashicorp-github-breach-exposes-keys-used-to-publish-software/
- 比利时 CCB Flash Alert：https://ccb.belgium.be/advisories/flash-alert-hashicorp-build-environment-compromise-pause-automatic-upgrades
