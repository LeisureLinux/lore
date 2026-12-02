---
title: "Windows PPL 被绕过：管理员权限下，EDR 可被关、LSASS 可被 dump"
date: 2026-12-01
slug: windows-ppl-pplhost-bypass
category: 技术/解读
author: FreeLAMP.com
original_source: "Palo Alto Networks Unit 42 研究《Pushing the Boundaries of PPL: EDR Tampering via PPLhost》（Eli Birkan、Oriel Cochavi，2026-12-01）＋ PoC 仓库与 CVE-2024-26230 资料一手核对。"
description: "解读 Unit 42 的 PPLhost PoC：Windows Protected Process Light（PPL）本意是在管理员账号被攻陷时仍保护 LSASS 与 EDR，但研究者给出两种绕过：BYOVSDLL（把服务降级到有漏洞的旧 DLL：改注册表 LaunchProtected=2/ServiceDll/ObjectName=SYSTEM/RequiredPrivileges+SeDebugPrivilege，用 tapisrv.dll 的 CVE-2024-26230 UAF 在 PPL 里跑 shellcode，装旧签名 catalog 绕过签名检查，dump LSASS、终止 Defender）与 Custom Service Routine（自定义 ServiceMain，用旧 svchost 绕过 PPL 禁用自定义 ServiceMain 的缓解，利用 werui.dll 的 WerUIReportSilentProcessExit 做进程内存 dump）。微软称因需要管理员权限不跨安全服务边界。防御：Credential Guard（VBS 把 LSAISO 放到 VTL1）、检测 ServiceDll 修改/可疑路径 svchost/敏感进程句柄。"
published: true
---

12 月 1 日，Palo Alto Networks 的 Unit 42 发了一篇硬核研究：**Windows 的 Protected Process Light（PPL）机制，在管理员账号被攻陷的前提下是可以被绕过的**。他们做了一个能跑的 PoC，叫 **PPLhost**。

## 一、PPL 是干什么的

PPL 的设计目标很明确：**就算攻击者拿到了管理员账号，也不能随便碰关键系统进程和安全软件的内存**。

正常情况下，管理员进程可以请求对其他进程的完全访问：读虚拟内存、注入线程、调试。PPL 覆盖了这个行为——它检查并阻止创建带有危险 access mask 的进程/线程句柄，**哪怕调用者有最高管理员权限或 SeDebugPrivilege**。

两个典型保护对象：

- **LSASS**：管理登录、NTLM 哈希、Kerberos 票据的核心服务。启用 LSA Protection 后，LSASS 升为 PPL，管理员进程读不到它的秘密——挡的是 Mimikatz 那套；
- **EDR**：安全厂商让自家 agent 跑在 Anti-Malware PPL 层级，攻击者无法终止、篡改或注入——挡的是 `TerminateProcess` 那套。

PPL 的强度由两个正交维度决定：**Type**（PP 还是 PPL）和 **Signer Category**（按二进制数字签名分级，如 WinSystem/WinTcb/Antimalware/Lsa，高级别能访问低级别，组间刻意隔离）。

## 二、绕过的两个新姿势

Unit 42 强调：用户态的逻辑漏洞（如 PPLFault）微软都补了，攻击者现在转向内核（BYOVD，自带漏洞驱动）。但他们找到的两条路**不用内核驱动**。

### 技术一：BYOVSDLL——把服务降级到有漏洞的旧版本

核心观察：**`svchost.exe` 可以作为 PPL 启动**，而 SCM 用注册表里的 `LaunchProtected` 值决定服务是否以 PPL 启动。于是：

1. 把 `LaunchProtected` 设为 2（PPL），把目标服务配成 PPL；
2. 把 `ServiceDll` 指向一个**微软签名的、有已知漏洞的旧服务 DLL**；
3. 具体用了 Windows Telephony Server 的 `tapisrv.dll` 和公开的 **CVE-2024-26230 Use-After-Free** exploit——改成跑 shellcode（未签名 DLL 加载不进 PPL）；
4. 旧 DLL 没内嵌签名？把旧系统里**有效的签名 catalog 文件**一起拷过来装上；
5. 改 `ObjectName` 让服务以 **SYSTEM** 而不是 NetworkService 启动，并在 `RequiredPrivileges` 加上 **SeDebugPrivilege**。

重启服务、跑 exploit，**成功以 PPL 身份执行 shellcode、dump LSASS 内存、终止受保护的 EDR（演示里是 Windows Defender）**。补丁？把 DLL 换成旧版就绕过了。

### 技术二：Custom Service Routine——自定义服务入口

更隐蔽，不降级服务：

- 服务 DLL 的入口通常是导出的 `ServiceMain`，但**也可以注册自定义 ServiceMain**，参数通过 `StartServiceW` 传入；
- 于是任何 PCA 签名 DLL 里、签名类似 `int argc, char *argv[]` 的导出函数，都是潜在目标；
- 微软在 `svchost.exe` 里加了个缓解：**PPL 进程不允许用自定义 ServiceMain**；
- 绕过办法：**自带一个旧的 svchost**（缓解加入前的版本）——它还带内嵌签名，连 catalog 都不用装；
- 目标函数找到了 `werui.dll` 里的 `WerUIReportSilentProcessExit`——它对进程做完整内存 dump，签名正好符合要求。

## 三、微软怎么说

Unit 42 把发现分享给了微软。微软的回应是：**这些技术需要管理员权限，不跨越安全服务边界（security servicing boundary）**——也就是说不按安全漏洞来处理。

这个回应其实点出了 PPL 的定位：**它是纵深防御的一层，不是管理员被攻陷后的绝对防线**。PPL 防的是"普通恶意软件/非管理员进程"，而不是"已经拿到管理员的攻击者"。

## 四、防御建议

**Credential Guard**（凭据保护）：

- 用基于虚拟化的安全（VBS），把独立的 LSA Isolated（LSAISO）组件放在 **VTL 1** 运行；
- VTL 0 的用户态和内核态代码**完全访问不到**它；
- NTLM 哈希和 Kerberos TGT 存在 LSAISO 里，不在 LSASS 里——**dump LSASS 拿不到凭据，因为凭据根本不在那儿**。

**检测**：

- 监控 **ServiceDll 和其他关键服务设置的修改**；
- 监控**从可疑路径启动 svchost.exe**；
- 监控**对敏感进程创建句柄**。

Unit 42 的 PoC 代码已开源在 GitHub，供防御方做检测验证。

## 五、怎么定性

这篇研究最值得记住的不是"PPL 被破了"这种标题，而是它对**安全边界的清醒态度**：Unit 42 说得很直白——有些边界虽然没被官方列为关键，但对攻防双方都意义重大；随着攻击者越来越多用 AI 绕过限制，**防守方就应该主动对 PPL 这类边界做压力测试**。

微软"需要管理员权限就不算越界"的判断在逻辑上成立，但对企业的现实含义是：**别把 PPL 当成管理员失陷后的救命稻草**。真正的兜底是 Credential Guard 这种"把秘密放到另一个信任级别"的架构，加上对服务篡改的持续监控。

**PPL 是减速带，不是防火墙。**

## 参考资料

- Unit 42 原文：https://unit42.paloaltonetworks.com/bypassing-windows-ppl-pplhost/
- PPLhost PoC 仓库：https://github.com/PaloAltoNetworks/Unit42-Threat-Intelligence-Article-Information/tree/main/PPLhost
- CVE-2024-26230 exploit：https://github.com/Wa1nut4/CVE-2024-26230
- 微软 Credential Guard 文档：https://learn.microsoft.com/en-us/windows/security/identity-protection/credential-guard/how-it-works
