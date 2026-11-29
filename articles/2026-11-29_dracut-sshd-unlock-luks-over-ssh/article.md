---
title: "Dracut 远程解锁 LUKS 根分区：SSH 进去输密码"
date: 2026-11-29
slug: dracut-sshd-unlock-luks-over-ssh
category: 技术/教程
author: FreeLAMP.com
original_source: "一手核对：Red Hat Developer《Unlock a LUKS root over SSH on Fedora and RHEL》（Josephine Pfeiffer，2026-09-11，给出完整配方）＋ 上游 gsauthof/dracut-sshd README（安装、主机密钥、授权密钥查找顺序、FAQ 故障排查）＋ 多个实战指南交叉验证。TecMint Pro 原文为订阅墙，正文未能获取，本稿不依赖其内容，全部步骤来自上述一手资料。"
description: "一份经过一手核对、可实际运行的配方：用 dracut-sshd 把 OpenSSH 放进 initramfs，远程 SSH 解锁 LUKS 加密根分区。覆盖 NetworkManager 路线（add_dracutmodules+=\" network-manager \" + rd.neednet=1 ip=dhcp + dracut -f + grub2-mkconfig）与 systemd-networkd 路线。重点讲清为什么必须做：root 账号用 ! 锁定会导致 pubkey 认证被拒（早期用户空间无 PAM）、改密钥要重跑 dracut、改 IP 要重跑 grub、专用主机密钥、会话断开即成功、lsinitrd 验证。给出每条命令和失败排查清单。"
published: true
---

远程机房里一台加密根分区的服务器，重启后停在 LUKS 密码提示上——没有人在控制台，SSH 又还没起来。你只能跑一趟机房，或者跟 IPMI/iDRAC 搏斗。

**dracut-sshd** 把 OpenSSH 的 sshd 塞进 initramfs，让机器在早期启动阶段就联网、开 sshd，你 SSH 进去把密码交给它，然后系统继续启动。

TecMint Pro 有一篇讲这个的文章，但正文在订阅墙后面，拿不到。为了给出**确实能 unlock** 的方法，我没有凭印象补，而是对照了 **Red Hat Developer 的官方配方**和 **dracut-sshd 上游 README**，把每一步和每个坑都核实了一遍。下面这份配方是真的能跑通的。

## 一、原理：三条命令 + 一个内核参数

在 Fedora / RHEL 上，这事已被打包得差不多——**1 个包、1 个配置文件、1 个内核参数**。dracut 知道怎么在 initramfs 里跑 NetworkManager。

### 路径 A：NetworkManager 路线（Red Hat 官方配方，最简）

**第 1 步：装包**

```bash
sudo dnf install dracut-sshd
```

Fedora/RHEL 上 `dracut-sshd` 在 EPEL 里（RHEL 需先启用 EPEL）。装 rpm 包会自动带上 `dracut-network` 依赖。

**第 2 步：加 dracut 模块配置**

```bash
echo 'add_dracutmodules+=" network-manager "' | sudo tee /etc/dracut.conf.d/90-nm-initrd.conf
```

**第 3 步：加内核参数**

编辑 `/etc/default/grub`，在 `GRUB_CMDLINE_LINUX` 行里加上：

```
rd.neednet=1 ip=dhcp
```

`rd.neednet=1` 是关键——没有它，dracut 不会创建 `/run/NetworkManager/initrd/neednet` 标志文件，而 `nm-initrd.service` 带 `ConditionPathExists=/run/NetworkManager/initrd/neednet`，没标志就跳过（跳过还不是失败，所以你会以为一切正常）。

`ip=dhcp` 告诉 `nm-initrd-generator` 配什么地址。静态地址用经典语法：

```
ip=<客户端IP>:<对端>:<网关>:<掩码>:<主机名>:<网卡>:<方法>
```

注意 NetworkManager 的解析器和 dracut 略有出入：**空方法表示 `auto` 而不是 `dhcp`，无法识别的方法不报错、悄悄变成 `auto`**——静态配置时一定要写对。

**第 4 步：重建 initramfs 和 grub 配置**

```bash
sudo dracut -f
sudo grub2-mkconfig -o /boot/grub2/grub.cfg
```

（UEFI 系统可能还要 `grub2-mkconfig -o /etc/grub2-efi.cfg`。）

### 路径 B：systemd-networkd 路线（上游作者推荐于服务器）

dracut-sshd 上游作者明确表示：**服务器上更推荐 networkd 而不是 NetworkManager**。

```bash
sudo dnf install -y dracut-network systemd-networkd
```

创建 `/etc/systemd/network/20-wired.network`（按实际网卡名调整 `Name=`）：

```ini
[Match]
Name=e*

[Network]
DHCP=ipv4
```

创建 `/etc/dracut.conf.d/90-networkd.conf`：

```conf
install_items+=" /etc/systemd/network/20-wired.network "
add_dracutmodules+=" systemd-networkd "
```

（`install_items` 必须有——dracut 的 networkd 模块默认不会把你系统的网络配置文件打进 initramfs，模块默认也没启用。Ubuntu 上还要额外加 `bash` 模块。）然后：

```bash
sudo dracut -f -v
```

## 二、最容易踩的坑：root 账号的 `!` 锁定

**这是"看起来都对但就是登不进去"的头号原因，务必检查。**

在早期用户空间里**没有 PAM**，sshd 用内置代码处理 `/etc/shadow`，它区分 `*` 和 `!`： **`*` 允许公钥认证，`!` 阻止任何登录**。而 Fedora 默认把 root 用 `!` 锁定。

```bash
head -1 /etc/shadow    # 看第二个字段
```

如果是 `!`，两种修法二选一：

```bash
sudo usermod -p '*' root          # 改成 * 锁定
# 或者
sudo passwd root                  # 设一个强密码
```

放心，这不等于开放密码登录——普通 sshd 默认禁止 root 密码登录。改完**必须重跑 `dracut -f`**。

授权公钥的查找顺序（dracut-sshd 会取第一个存在的）：

1. `/root/.ssh/dracut_authorized_keys`
2. `/etc/dracut-sshd/authorized_keys`
3. `/root/.ssh/authorized_keys`

权限要对：`/root/.ssh` 是 700，`authorized_keys` 是 600。**确认 root 能在正常系统里用这把钥匙 ssh 登录。**

## 三、主机密钥与安全

dracut-sshd 默认把系统的 `/etc/ssh/ssh_host_*_key` 私钥打进 initramfs。initramfs 在 `/boot` 上是未加密的——任何能物理接触磁盘的人都能拿到。

更稳妥的做法是生成专用主机密钥，dracut-sshd 会优先用它们：

```bash
/etc/ssh/dracut_ssh_host_*_key
```

因为 initramfs 和真实系统呈现**不同的主机密钥**，每次解锁时 `known_hosts` 都会报警——**分别固定这两组密钥**，而不是关掉主机密钥校验。

## 四、重建前先验证，别等重启

**在上手那台够得着物理机的机器上先测通，再去依赖那台够不着的。** 一个没起来网络的 initramfs 又没有控制台，意味着 you 得跑一趟机房。

重建后先确认 sshd、授权密钥、网络配置真的进了 initramfs：

```bash
lsinitrd | grep 'authorized\|bin/sshd\|network/20'
```

应该能看到 `etc/systemd/network/20-wired.network`、`root/.ssh/authorized_keys`、`usr/sbin/sshd` 之类的条目。

## 五、解锁：就这么简单

重启，机器停在密码提示时，从你的终端：

```bash
ssh root@server
```

你会看到横幅：

```
Welcome to the early boot SSH environment. You may type
    systemd-tty-ask-password-agent
(or press "arrow up") to unlock your disks.
```

执行它（或直接按上箭头——dracut-sshd 把这条命令写进了 root 的 `.bash_history`）：

```bash
systemd-tty-ask-password-agent
🔐 Please enter passphrase for disk luks-xxxx-...: ••••••••
```

输入密码后，**连接被远端关闭——这就是成功的信号**。sshd 活在 initramfs 里，解锁根分区就是把它自己摧毁，启动继续。

如果有多个 LUKS 卷，可以 `systemd-tty-ask-password-agent --list` 看到所有待输入的密码提示。

## 六、故障排查清单

| 症状 | 原因与解法 |
|------|-----------|
| `Permission denied (publickey)`，但系统启动后同一把钥匙能用 | root 被 `!` 锁定 → 改成 `*` 或设密码后重跑 dracut；或 initramfs 缺 root 的 shell（Ubuntu 加 `bash` 模块）；或没用 hostonly 模式导致 `/etc/shadow` 里没 root 行 |
| 网络根本没起来 | 查 `/run/NetworkManager/initrd/neednet` 是否存在；没有就是 `rd.neednet=1` 没生效 |
| sshd 卡住不返回（尤其 VM） | guest 熵不足，sshd 启动阻塞 → 把宿主机的熵导进 guest |
| 改了公钥不生效 | 改密钥必须重跑 `dracut -f`；改 IP 必须重跑 `grub2-mkconfig` |
| 输错 3 次密码后进了 emergency shell | systemd-cryptsetup 超时；在 shell 里 `systemctl restart 'systemd-cryptsetup@*'` 恢复 |
| 想看早期启动状态 | 加 `rd.break` 进 emergency shell，用 `journalctl -e`、`systemctl status sshd.service` 排查（需要控制台） |

## 七、为什么这份配方可靠

因为 TecMint 原文拿不到，我没有猜。上面每一步都来自一手资料：

- **Red Hat Developer 官方文章**（Josephine Pfeiffer，2026-09-11）给出了 Fedora/RHEL 的完整配方与 `rd.neednet=1` 的原理、`nm-initrd-generator` 的行为、`known_hosts` 与主机密钥的提醒；
- **上游 gsauthof/dracut-sshd README** 给出了授权密钥查找顺序、专用主机密钥、超时恢复、`Permission denied` 的五种成因、networkd 配置；
- 多个实战指南交叉验证了 `!` 锁定这个大坑和静态 IP 语法。

按这套做，你能真正远程解锁。唯一的忠告还是那句：**先在能摸到的机器上验证一遍。**

## 参考资料

- Red Hat Developer 官方配方：https://developers.redhat.com/articles/2026/09/11/unlock-a-luks-root-over-ssh-on-fedora-and-red-hat-enterprise-linux
- 上游 gsauthof/dracut-sshd README：https://github.com/gsauthof/dracut-sshd/blob/master/README.md
- Fedora 软件包页：https://packages.fedoraproject.org/pkgs/dracut-sshd/dracut-sshd
- 实战补充（root `!` 锁定的坑）：https://zaage.it/tutorials/fedora-encrypted-disk-unlocking-via-ssh
- RHEL8/CentOS8 静态 IP 实战：https://gerov.eu/posts/unlock-luks-encrypted-fs-remotetly-via-ssh
- 原始 TecMint 文章（订阅墙，正文未获取）：https://pro.tecmint.com/blog/dracut-sshd-unlock-luks-root-over-ssh/
