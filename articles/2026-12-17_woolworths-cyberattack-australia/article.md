---
title: "Woolworths 两次遭攻击：1400 万客户数据泄露，网购停到 2027"
date: 2026-12-17
slug: woolworths-cyberattack-australia
category: 技术/解读
author: FreeLAMP.com
description: "综合 AP（Charlotte Graham-McLay，2026-12-15/17）、ABC News、The Guardian、Woolworths 官方 ASX 公告与 Wesfarmers 声明，解读 2026 年 12 月澳大利亚零售连锁 Woolworths 遭两次网络攻击事件。时间线：12-04 首次攻击暴露约 1400 万客户记录（姓名、地址、电话、邮箱、生日、Everyday Rewards 卡号；信用卡信息未泄露），12-07 黑客把数百万条记录挂暗网索价 10-20 万美元；12-08 发现『进一步网络安全事件』，Woolworths 主动隔离系统、关停澳新在线购物（含 BIG W、Milkrun、BWS、Dan Murphy's 共享系统）与 Everyday Rewards，至今未恢复；CEO Amanda Bardwell 12-16 宣布在线服务要到 2027 新年后分阶段恢复。运营冲击：物流配送被打乱、多地货架空置（Adelaide、东南昆士兰、墨尔本、悉尼最严重），配送中心跨州人工 rerouting，损失数千万美元；改用 DoorDash 过渡；门店全开但部分缺货。同期背景：一波针对 30+ 澳企、政府部门与 NSW 警方的攻击潮，NAB 遭 DDoS、Bunnings（Wesfarmers）约 7 万条客户/供应商记录被未授权访问（已封堵漏洞、无信用卡/生日/密码/交易历史），David Jones 也中招。判断：这是『数据泄露 + 业务连续性』双输样本——主动关系统是保护数据的正确选择，但现代零售深度互连的系统让『隔离』直接等于『供应链停摆』；Christmas 旺季放大代价。"
published: true
---

# Woolworths 两次遭攻击：1400 万客户数据泄露，网购停到 2027

> **综合一手与权威报道**：AP（Charlotte Graham-McLay，2026-12-15 及 12-17）、ABC News（12-08/11/16）、The Guardian（截至 12-16 汇总）、Woolworths Group 官方 ASX 公告与 CEO 致客户信（12-16）、Wesfarmers 关于 Bunnings 的声明。本文为综合解读。

澳大利亚最大的连锁超市 Woolworths，在 12 月初连续两次遭网络攻击。后果不是常见的"数据泄露 + 发通知"套路，而是**数据泄露、主动关停系统、物流配送中断、货架空置、在线购物停到 2027 年**——一场从信息安全事件演变成**业务连续性与供应链危机**的连锁反应。

## 本文看点

| # | 要点 |
|---|------|
| 1 | 12-04 首次攻击：约 1400 万客户数据泄露，12-07 挂暗网索价 10–20 万美元 |
| 2 | 12-08 第二次事件：Woolworths 主动隔离系统，关停澳新在线购物与积分体系 |
| 3 | 空货架：物流配送被打乱，损失数千万美元，网购买停到新年后 |
| 4 | 不是孤例：同期 30+ 澳企/政府/警方遭攻击，NAB、Bunnings、David Jones 均在列 |
| 5 | 判断：主动关系统是对的，但深度互连让"隔离"直接等于"停摆" |

## 一、时间线：两次攻击，一周之内

- **12 月 4 日**：Woolworths 首次披露客户数据库被黑客入侵，约 **1400 万澳大利亚客户**记录暴露。泄露字段：姓名、邮箱、电话、住址、出生日期、**Everyday Rewards 会员卡号**。公司强调**信用卡信息未被访问**。
- **12 月 7 日**：一个自称黑客的人在暗网上传了据称含数百万 Woolworths 客户邮箱与电话的记录，**索价 10 万–20 万美元**。
- **12 月 8 日**：Woolworths 又发现"进一步的网络安全事件"，检测到"跨额外系统的潜在未授权活动"。公司做出**主动隔离系统**的决定——关停澳大利亚与新西兰的在线购物、BIG W、Milkrun，以及 Everyday Rewards 的绝大部分功能。共享 Woolworths 技术系统的 BWS、Dan Murphy's 也受波及（线上取货/deliver now 中断）。
- **12 月 11 日**：Woolworths 网店仍离线。
- **12 月 16 日**：CEO **Amanda Bardwell** 通过 ASX 公告确认：**在线服务要到新年（2027）后才分阶段恢复**；过渡期部分商品可由 DoorDash 配送。

一个细节值得注意：第二次事件到底是"又被黑了一次"，还是"在调查中发现首次攻击漏掉/可持续访问的部分"，官方当时并未说清。

## 二、业务冲击：空货架与数千万美元损失

AP 的报道把后果描述得很具体：

- **在线购物全面停止**——澳新两地的 Woolworths 超市、BIG W、Milkrun 线上业务，以及积分、折扣、"Bank for Christmas"余额使用全部中断；
- **物流配送被打乱**——食品配送到店受阻，配送中心改用**人工与现有系统混合、跨州跨区 rerouting**；
- **货架空置**——Adelaide、东南昆士兰、墨尔本、悉尼受灾最重；Woolworths 承认门店虽全开、持续收货，但"很多店存在供应缺口"；
- **财务代价**——AP 称损失"数千万美元"；
- **退款**——12 月 8 日起无法配送的在线订单，大部分已退款。

Woolworths 在 12 月 16 日的声明里说得很直白：**现代超市依赖深度互连的系统，从犯罪攻击中恢复"需要谨慎、需要时间"**——数百名工程师和全球网络安全专家轮班倒，在政府官员支持下恢复系统。

时点加剧了代价：这是**圣诞旺季**，" Christmas dollars"（积分余额）不能用、圣诞聚餐的货凑不齐——对零售商的口碑和客户体验是雪上加霜。

## 三、同期还在发生什么：一场针对澳洲的攻击潮

Woolworths 不是孤立事件。The Guardian 截至 12 月 16 日的汇总显示：**一波针对 30 多家澳大利亚企业、数个政府部门以及 NSW 警方的网络攻击**，暴露了数千万澳大利亚人的个人数据。同期的其他受害者：

- **NAB（澳大利亚国民银行）**：12 月 9 日遭 DDoS，网上银行服务中断；
- **Bunnings**（Wesfarmers 旗下建材零售）：约 **7 万条**客户与供应商记录被第三方未授权访问，含姓名、邮箱、部分电话；Bunnings 称已"识别并封堵漏洞"，正在逐一通知受影响者；**信用卡信息、出生日期、交易历史、密码未被访问**；
- **David Jones**：客户数据也在攻击中被泄露。

把这几起放在一起看，共性是**零售/金融/公共服务这类"高连接度、高数据量" targets**——攻击面广、数据价值高、业务中断影响大。

## 四、对客户与企业的实际建议

对个人：

- 若你是 Woolworths / Everyday Rewards 用户，**对冒充 Woolworths 或 Everyday Rewards 的短信、来电、邮件保持警惕**——Woolworths 明确表示"绝不会打电话或发消息索要密码或银行信息"；
- 泄露数据里**没有信用卡号**，但含生日、地址、电话、会员卡号——这些是社工与钓鱼的好素材，注意其他账户不要复用同样信息；
- Bunnings 受影响者关注官方通知，无需恐慌（无密码/信用卡泄露）。

对企业（尤其是零售/物流）：

- **把"系统隔离"纳入业务连续性演练**——Woolworths 的案例说明，主动关系统保护了数据，却让供应链和线上收入同时归零；
- **识别共享系统的连锁 blast radius**——BWS、Dan Murphy's 并非直接被攻击，只因共用 Woolworths 技术栈就受牵连；
- **恢复要有分阶段计划**——Woolworths "新年后分阶段恢复、确认安全才上线"的表态，是负责任但痛苦的选择；
- **旺季前的攻击面收紧**——年末是零售攻击高发期，DDoS、数据库暴露、第三方访问路径应在旺季前完成收敛。

## 五、怎么定性

这不是一次"偷数据走人"的普通泄露，而是**数据泄露叠加主动处置引发的运营危机**：

- **正确的安全决策，昂贵的业务后果**：隔离系统在安全上是对的（保护数据、防止进一步访问），但现代零售的系统深度互连，使"隔离"直接等价于"物流停摆、线上停摆"——安全与业务连续性在这里正面冲突。
- **同城多目标的攻击潮**说明这不是针对性单点，而是**面状扫描 + 高价值目标**的组合；NAB 的 DDoS 与 Woolworths 的数据库入侵，可能来自不同团伙，但共同点是"打连接度高、影响面大的节点"。
- **暗网索价 10–20 万美元**这个数字，与 1400 万客户的规模形成讽刺对比——数据的黑市定价与它可能造成的实际损害（数千万美元损失 + 数千万人暴露）完全不成比例。

一句话：**当超市的网站、仓库、货架和积分系统跑在同一张网上，一次入侵的代价就不再只是"数据泄露通知"那封邮件。**

## 参考链接

- AP 原文（空货架与停业）：https://apnews.com/article/woolworths-cyberattack-bunnings-australia-customer-data-hackers-40cfabe0729ebd9aa6aef460ac64d43b
- AP 后续（网购买停到 2027）：https://apnews.com/article/woolworths-cyberattack-breach-australia-online-shopping-supermarket-dc18f0e74ef1e32b70edc18e8bb9b299
- ABC News 事件汇总：https://www.abc.net.au/news/2026-12-11/cyberhacks-data-breach-briefing-bunnings-woolworths/107488198
- The Guardian 实时汇总：https://www.theguardian.com/technology/2026/dec/11/australia-cyber-attacks-everything-we-know-so-far-on-data-hacking-crisis
- Woolworths 官方 ASX 更新（12-16）：https://www.woolworthsgroup.com.au/au/en/our-newsroom/media-releases/latest-news/2026/ASX-annoucement-Woolworths-Group-provides-further-update-on-criminal-cyber-incidents.html
- 我们此前的澳大利亚邮政数据泄露解读：https://freelamp.com/articles/2026-12-08_australia-post-data-breach/
