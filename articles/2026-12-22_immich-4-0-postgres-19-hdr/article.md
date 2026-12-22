---
title: "Immich 4.0：Postgres 19 与 HDR 预览，库扫描提速 14 倍"
date: 2026-12-22
slug: immich-4-0-postgres-19-hdr
category: 技术/解读
author: FreeLAMP.com
description: "Immich v4.0.0（2026-12-17 发布）：默认数据库从 PostgreSQL 14 跳到 PostgreSQL 19（pg14 已 EOL），配 migrator 镜像一键升级；外部库扫描用自研 Rust 文件遍历器 @immich/walkrs，无变更重扫最高 14 倍提速、内存显著下降；HDR 预览（直连 libvips，支持 Ultra HDR JPEG / RAW，目标格式 JPEG 或 JPEG XL）；passkey 登录（Web + 移动端）；Apprise 通知（200+ 服务）；系统配置可用 IMMICH_CONFIG_* 环境变量（优先级 env > config 文件 > Web UI）；FUTO Backups 公测（2027 年 1 月中下旬转付费，$3/月含 500GB）。另有大量 breaking changes：默认启用 helmet、ML v2 模型、严格生日校验、共享链接默认禁止上传等。"
published: true
---

# Immich 4.0：Postgres 19 与 HDR 预览，库扫描提速 14 倍

> 原文：[Release v4.0.0 - Immich Blog](https://immich.app/blog/v4.0.0-release)（Immich Team，2026-12-17）。一手核对 [迁移指南](https://immich.app/docs/install/migrating) 和 [walkrs 仓库](https://github.com/immich-app/walkrs)。

Immich 在 2026 年底发布了 **v4.0.0**——今年最后一个大版本。这次不是小打小闹：数据库默认从 PostgreSQL 14 跳到 19（因为 pg14 已经 EOL），外部库扫描换成了自研 Rust 实现、最高 14 倍提速，HDR 预览落地，passkey 登录补齐，FUTO Backups 进入公测。

## Postgres 19：pg14 已 EOL，这次必须升

**背景：** Immich 从一开始推荐的就是 pg14，所以绝大多数实例都跑在一个已经停止支持的版本上。

**v4.0.0 把默认改成 PostgreSQL 19**，并提供了 migrator 镜像。默认 docker-compose 安装只需换一行 image：

```
- ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0
+ ghcr.io/immich-app/postgres:19-vectorchord1.5.0-upgrade
```

同时建议把 `/cache` 挂进 immich-server 容器：

```
- ./cache:/cache
```

**注意这是 breaking change**，必须读迁移指南。

## 库扫描提速 14 倍：自研 Rust 文件遍历器

这是这版技术含量最高的改动。

**问题：** 外部库扫描（external library scanning）在文件没变化时也要重新走一遍目录树，对比数据库里的记录。规模大了就慢。

**做法：** 写了一个专门为 Immich 场景优化的 Rust 文件遍历实现，发布在 NPM 上叫 **`@immich/walkrs`**，源码在 [github.com/immich-app/walkrs](https://github.com/immich-app/walkrs)。特性：

- 更好的内存管理，带**背压**（back pressure）
- 多线程
- 改进的错误处理
- 流式处理（streaming）

**效果：** 无变更重扫，**最高 14 倍性能提升**，同时内存需求显著降低。

对比 Rust 遍历 vs 之前的实现，官方放了一张性能对比图。对跑大库（几十万张照片）的人来说，这是这版最实际的收益。

## HDR 预览

长期被请求的功能，这次落地了。

**机制：** 当目标格式是 **JPEG 或 JPEG XL**，且原图是兼容的 HDR 图像时，服务器可以生成 HDR 预览。为此重构了图像处理管线，和 **libvips** 合作实现（之前是走别的路径）。

**支持的原图：**
- 原生 HDR（带 CICP 元数据）
- **Ultra HDR JPEG**
- **RAW 格式**（需要新的自动曝光和色彩处理算法，所以 RAW 预览会和之前看起来不一样——官方说「hopefully better」）

**怎么开：** Image Settings → 把目标格式设成 JPEG 或 JPEG XL。

**JPEG XL 的优势：** JXL 原生支持 HDR，不需要 gain map，所以输出比 JPEG 小。官方推荐：如果所有浏览器客户端都够新、能用 JXL，就用 JXL 当目标格式。

**已知限制（官方列出）：**
- 移动 App 还不能渲染 HDR（Web 可以）
- 带 gain map 的 JXL 和 HEIF（比如 iPhone 的 HEIF）**不会被识别为 HDR**，输出仍是 SDR
- 目标格式为 WebP 时永远输出 SDR

## Passkey 登录

- User Settings → Passkeys 里创建，用它登录
- 和密码登录、OAuth 一样，管理员可以开或关
- Web 和移动端都支持
- 移动端的 passkey 走服务器网页流程

## Apprise 通知（200+ 服务）

除了邮件，现在可以通过 **Apprise** 发通知——支持 **200 多个服务**：Signal、ntfy、Discord、Telegram 等等。

- 管理员先配好到 Apprise API 服务器的连接
- 用户配置自己想收通知的服务的 URL（可以用 Apprise 的 URL builder）
- 支持从下拉里选 Apprise 服务器上已有的 tag
- 和 Email 一样，每个事件（比如「被邀请加入相册」）可以单独开关

## 系统配置支持环境变量

**每个**系统配置项现在都能用对应的环境变量设置。命名规则：`IMMICH_CONFIG_` + 配置路径的 UPPER_SNAKE_CASE。比如 Apprise 服务器密码：

```
IMMICH_CONFIG_NOTIFICATIONS_APPRISE_PASSWORD
```

这对传密钥（secrets）特别有用——不用再往 JSON 配置文件里写明文。

**行为变化：** 用 JSON 配置文件不再完全禁用 Web 界面的管理设置。只有**实际在配置文件或环境变量里设了的字段**会变成只读。优先级：**env > 配置文件 > Web UI**。

## FUTO Backups 进入公测

- 现在到 2027 年 1 月中下旬**完全免费**（Immich、Standalone、Mac、Windows 全平台）
- 之后转付费：**$3/月起**，含 500GB，超出部分 **$6.50/TB**
- 最早 1 月 15 日转付费，可能延到 1 月底
- 计费方式：从「开始计费日」起每天收集用量，周期末结算（未到 $9 最低阈值则累积到下个周期）
- 目前只支持备份到 FUTO Cloud；转付费前会支持任意 S3 provider，之后计划加 buddy backups

## 其他亮点

- **批量改标签（Web）**：时间线里多选资产，批量加/删标签
- **可恢复上传（resumable uploads）**
- **360p 缩略图**分辨率
- **keyset cursor 分页**（性能）
- **内存更省的向量索引**
- **新实例默认模型改为 ViT-B-16-SigLIP2__webli**
- **移动端 AVIF 解码器**
- **按 GPS 坐标过滤**（地理定位工具）
- **相册可置顶**

## Breaking changes 清单（挑重要的）

这版 breaking change 不少，除了上面说的 Postgres 19：

| 改动 | 说明 |
|---|---|
| **默认启用 helmet** | 安全头，之前是可选 |
| **默认用 ML v2 模型** | 机器学习模型升级 |
| 严格生日校验 | 生日格式校验变严 |
| 共享链接默认不允许上传 | 之前默认允许 |
| 空字符串字段可空 | `feat!: nullable empty string fields` |
| 分层配置源 | layered config sources |
| SDK 更新配置默认用 PATCH | 之前是别的动词 |
| 移除 `me` 相册用户快捷方式 | |
| 移除废弃的 `deviceId` / `deviceAssetId` | |
| 拒绝空密码 | |
| 移除 backups feature flag | FUTO Backups 不再是实验特性 |
| 搜索响应里移除 albums 和 facets | |
| 校验错误返回文档化结构 | |
| 提高 vchord 最低版本 | 跟 pg19 配套 |

**安全修复（两条）：**
- 拒绝使用 session cookie 的跨源请求
- 请求日志里**脱敏凭据**

## 一句话总结

Immich 4.0 是「年底清账 + 三个大升级」的版本：**pg14 EOL 逼着升 Postgres 19**（breaking，必须看迁移指南），**自研 Rust 扫描器让大库重扫快 14 倍**（这版最实用的改进），**HDR 预览**补齐了长期缺口（但移动端和 HEIF gain map 还不行）。passkey、Apprise、环境变量配置都是顺手的加分项。FUTO Backups 免费到 1 月中下旬，之后 $3/月起。

## 参考

- [Release v4.0.0 - Immich Blog](https://immich.app/blog/v4.0.0-release)
- [Immich 迁移指南](https://immich.app/docs/install/migrating)
- [@immich/walkrs 源码](https://github.com/immich-app/walkrs)
- [Immich GitHub](https://github.com/immich-app/immich)
- [Apprise](https://github.com/caronc/apprise)
