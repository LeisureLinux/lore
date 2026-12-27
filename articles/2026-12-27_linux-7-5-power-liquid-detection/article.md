---
title: "Linux 7.5：电源子系统新增液体检测，读 bq25630 四笔补丁"
date: 2026-12-27
slug: linux-7-5-power-liquid-detection
category: 内核/驱动
author: FreeLAMP.com
original_source: "一手核对：Linus Torvalds merge `19ccdec18f`（Merge tag 'for-v7.5' of git://git.kernel.org/pub/scm/linux/kernel/git/sre/linux-power-supply，2026-12-23）含 Sebastian Reichel 的 pull 说明；补丁系列 [PATCH 0/4] power: supply: Add support for liquid detection（Waqar Hameed，Axis Communications，2026-10-28）及 1/4~4/4 全文；TI BQ25630 数据手册 8.3.11.5「Liquid Detection and Corrosion Mitigation (Patent Pending)」；Phoronix（Michael Larabel，2026-12-24）与 Radixical 的核查报道。"
description: "Linux 7.5 的 power supply 子系统新增 USB-C 液体检测支持，来自 Axis 的 Waqar Hameed 的四笔补丁（2026-10-28 提交，Linus 于 12-23 以 merge tag for-v7.5 合并，SHA 19ccdec18f）。补丁 1/4 新增 sysfs 属性 /sys/class/power_supply/<supply_name>/liquid_detection_control，四个取值 Unknown(0)/Off(1)/Auto(2)/Once(3)；补丁 2/4 在 health 枚举里加 Liquid detected（与 Over voltage、Over current、Cell imbalance 并列）；补丁 3/4 把 256 µs 中断脉冲时间提成 BQ25630_IRQ_CYCLE 宏；补丁 4/4 在 bq25630 驱动里映射三个控制位（FORCE_LQD_DET bit3、AUTO_LQD_DET bit6、EN_LQD_DET bit7，均在 REG_LIQUID_CONTROL_0）与一个状态位（LQD_STAT bit6，REG_USB_C_INFORMATION_0）。读路径：read_health 先读 LQD_STAT，置位即返回 LIQUID_DETECTED，优先于 fault 状态。写路径：Off→(auto=0,en=0)、Auto→(1,1)、Once→(0,1) 后写 FORCE=1，再用 read_poll_timeout 以 256 µs 间隔轮询最多 500 ms（对应数据手册默认 LQD_WAIT 周期），最后关掉 EN。芯片侧：TI BQ25630 的液体检测符合 USB Type-C 规范 2.3，检测到后 VBUS 断电、CC1/CC2 进入腐蚀缓解状态，AUTO_DRY_DET 可在干燥后自动恢复。边界：阈值不可配（cover letter 明确说等更多设备出现后再设计通用阈值 ABI），7.5 里唯一用户是 bq25630，不是所有 USB-C 口都有此能力。"
published: true
---

# Linux 7.5：电源子系统新增液体检测，读 bq25630 四笔补丁

> 一手核对：Linus 的 merge `19ccdec18f`（`for-v7.5` of `sre/linux-power-supply`，2026-12-23）、Waqar Hameed 的 [PATCH 0/4] 系列（2026-10-28）、TI BQ25630 数据手册 8.3.11.5。

**先把话说清楚，免得误会：Linux 不会检测水。**

检测是**芯片做的**——USB-C 充电器/控制器里有硬件电路，给连接器引脚灌一个小电流，看电压能不能在时间窗内升到位。**液体导电，电压上不去 → 判定进水。** Linux 7.5 做的是另一件事：**让内核第一次有标准接口，把「芯片已经知道的事」讲给用户态听。**

这四笔补丁由 **Axis Communications** 的 Waqar Hameed 提交（2026-10-28），经电源子系统维护者 Sebastian Reichel 的 `for-v7.5` 拉取，12 月 23 日被 Linus 合入。

## 补丁 1/4：一个新 sysfs 属性，四个取值

```
/sys/class/power_supply/<supply_name>/liquid_detection_control
```

| 取值 | 含义 |
|---|---|
| `Unknown` (0) | 未知 |
| `Off` (1) | 关闭液体检测 |
| `Auto` (2) | **周期性**检测 |
| `Once` (3) | **检测一次，然后自动转 Off** |

实现上是标准三件套：`include/linux/power_supply.h` 里加枚举、`power_supply_sysfs.c` 里加文本表并挂上 `POWER_SUPPLY_ENUM_ATTR(LIQUID_DETECTION_CONTROL)`、`Documentation/ABI/testing/sysfs-class-power` 里写 ABI 文档（Access: Read, Write）。

**`Once` 这个取值是设计的精髓**——它对应芯片里的「强制单次检测」位，检测完就关掉，省电。

## 补丁 2/4：把「检测到液体」塞进已有的 health 枚举

没有另造一个布尔属性，而是**在既有的 `health` 枚举末尾加了 `Liquid detected`**，跟它并排的是：

> 过压、欠压、未指明故障、过冷、看门狗超时、安全定时器超时、过流、需要校准、偏暖、偏凉、过热、无电池、保险丝熔断、电芯不平衡、**检测到液体**

**这个选择很讲究**：用户态早就知道怎么读 `health`（`/sys/class/power_supply/*/health`），所以不需要新写一套读取逻辑，**桌面环境只要在现有 health 展示里加一个分支**。补丁只有 4 行新增。

## 补丁 3/4：先提一个宏

```c
#define BQ25630_IRQ_CYCLE 256 /* µs */
```

把原来硬编码在 reset 轮询里的 256 µs 提成宏。提交说明写得客气：「这是器件的固有属性，目前只用在轮询 reset 寄存器，但**之后轮询别的寄存器（比如液体检查）时也该用它**。」

**这是第 4 笔补丁的前置铺垫**——单看这 3 行改动毫无意义，但整个系列的工程纪律就体现在这种地方。

## 补丁 4/4：bq25630 驱动怎么映射（+157 行）

### 四个寄存器位

控制位全在 `BQ25630_REG_LIQUID_CONTROL_0`：

| 位 | 字段 | 作用 |
|---|---|---|
| bit 3 | `FORCE_LQD_DET` | 强制立刻做一次检测 |
| bit 6 | `AUTO_LQD_DET` | 自动（周期）检测 |
| bit 7 | `EN_LQD_DET` | 总开关 |

状态位在 `BQ25630_REG_USB_C_INFORMATION_0`：

| bit 6 | `LQD_STAT` | 是否检出液体 |
|---|---|---|

### 读：health 优先看 LQD_STAT

`bq25630_read_health()` 一进来**先读 `LQD_STAT`**：

```c
ret = regmap_field_read(data->regfields[BQ25630_REGF_LQD_STAT], &regval);
...
if (regval) {
        *val = POWER_SUPPLY_HEALTH_LIQUID_DETECTED;
        return 0;
}
```

**只有没检出液体，才继续往下读 `FAULT_STATUS` 判断过压/过温。** 优先级给得很明白：**进水是第一优先，其他故障都排在它后面。**

### 写：三个取值怎么落到两个位

```c
case OFF:  automatic = false; enable = false; break;
case AUTO: automatic = true;  enable = true;  break;
case ONCE: automatic = false; enable = true;  break;
```

`Once` 的路径最长，也是最值得看的一段：

1. 写 `FORCE_LQD_DET = 1` 触发单次检测
2. **轮询这个位直到它自动清零**——数据手册说检测完成寄存器会自己复位：
   ```c
   ret = regmap_field_read_poll_timeout(
           data->regfields[BQ25630_REGF_FORCE_LQD_DET], regval,
           regval == 0, BQ25630_IRQ_CYCLE, 500000);
   ```
   间隔用刚提的 **256 µs 宏**，超时 **500 ms**（注释说明这对应 `LQD_WAIT` 字段的默认检测周期）
3. 检测完了，**再把 `EN_LQD_DET` 写 0 关掉**

⚠️ **这里有个值得注意的工程事实：`Once` 路径是在 `set_property`（也就是写 sysfs）的上下文里同步轮询的**，最长阻塞 500 ms。**用户态往这个文件 echo 一次，进程可能被挂半秒。** 对 shell 命令来说无所谓，但如果谁在 GUI 主线程里同步调用，会卡。

### 读控制状态时有个「不可能分支」

`bq25630_read_liquid_detection()` 逻辑是：`EN` 为 0 → `Off`；`EN` 为 1 且 `AUTO` 为 1 → `Auto`；否则落到注释里那句：

```c
/* Can only happen after unsuccessful writes... */
*val = POWER_SUPPLY_LIQUID_DETECTION_CONTROL_UNKNOWN;
```

**`EN=1` 且 `AUTO=0` 只能来自「代码里写了一半失败」的状态**，所以报 `Unknown` 而不是猜。**这种给定性不下于猜测的写法，比补一个默认值更负责。**

## 芯片那边到底怎么测（TI 数据手册 8.3.11.5）

标题本身就说明这不是玩具：**液体检测与腐蚀缓解（专利申请中）**。

- 检测**符合 USB Type-C 规范 2.3**
- `VLQD` 设定阈值；`EN_LQD_DET=1` 时写 `FORCE_LQD_DET=1` 可强制单次检测
- 开 `AUTO_LQD_EN` 后**周期性检测，直到检出液体**
- **一旦确认进水：`VBUS` 断电，`CC1/CC2` 进入 Corrosion Mitigation（腐蚀缓解）状态** —— 即防止通电加速腐蚀
- 检出变化会发 INT 脉冲
- `AUTO_DRY_DET=1` 时芯片**自己周期性复测，干燥后自动恢复**；想省电可关掉它，让主机用 `FORCE_LQD_DET` 拉长间隔来确认「干了没」

**这一条很关键：**内核这一版**没有用中断**，也没有实现「干燥后自动恢复」的自动通知——它只提供了**读状态 + 写控制**两个手段。**要不要定时复测、什么时候提示用户，全部留给用户态。**

## 明确的边界：四个「还没有」

**1. 阈值不可配。** cover letter 直说：「目前支持这个的设备还不多，**设定/读取检测阈值的 ABI 故意留空了**（之前讨论里定的）。等以后支持更多设备，再设计一个通用的阈值表达方式。」——所以驱动里那句 `use the default reset detection thresholds since the framework currently has no way to specify this` 是**认账，不是偷懒**。

**2. 7.5 里唯一用户是 bq25630。** 换 chip 要另一个驱动按同一套 ABI 实现。

**3. 不是「给所有 USB-C 口加湿度检测」。** 装个 7.5 不会让你的旧笔记本长出这功能。**硬件得本来就会。**

**4. 桌面环境还没接。** 内核给了标准接口，`/sys/class/power_supply/*/health` 里会显示 `Liquid detected`——**但要不要弹通知、怎么弹，是桌面环境/工具链下一步的事。**

## 顺手说一句这次拉取的另一件事

Sebastian 的 7.5 pull 里 100 个 commit，除了液体检测，还有一堆新驱动（华硕 Transformer 的 EC、SM5714/CW2217 电量计、LT8491 充电器、GL.iNet GL-E750 路由器电源）与修复，以及这一句：

大意是：**很多驱动里由 LLM 找出来的一堆修复**，包括驱动解绑时的竞态和 use-after-free。

**Linus 的 merge 说明里直接写了「一批 bug 是 LLM 找出来的」——这是 2026 年最该留意的内核变化方向。**

## 怎么用（等 7.5 出来后）

```bash
# 看有没有这个能力（没这能力就没有这个文件）
ls /sys/class/power_supply/*/liquid_detection_control

# 看当前状态：Liquid detected 就是进水了
cat /sys/class/power_supply/*/health

# 立刻测一次（会同步阻塞最多约 500 毫秒）
echo Once > /sys/class/power_supply/*/liquid_detection_control

# 打开周期检测
echo Auto > /sys/class/power_supply/*/liquid_detection_control
```

## 我的判断

**这是一次非常「内核式」的功能落地：核心能力一个字没发明，全部工作是把芯片私有寄存器翻译成一条稳定 ABI。**

三个值得记住的点：

1. **把「Liquid detected」塞进既有 `health` 枚举，而不是新造属性** —— 这是 ABI 设计里的正确判断：**复用已有读取路径，成本最低，用户态改动最小。**
2. **故意留空阈值 ABI** —— 在只有一个用户的情况下不设计通用接口，是**欠设计优于过度设计**的教科书案例。
3. **内核只做「读状态 + 写控制」，把策略留给用户态** —— 内核里没有定时器、没有中断处理、没有通知逻辑，**这正是 Linux 该干的分工**。

**至于「这功能有什么用」**：真正有价值的不是「进水了弹个窗」，而是**一旦检出，芯片会把 VBUS 断掉、CC 引脚进入腐蚀缓解**——**防锈比提示值钱得多。**

## 参考

- Linus merge `19ccdec18f`：`Merge tag 'for-v7.5' of git://git.kernel.org/pub/scm/linux/kernel/git/sre/linux-power-supply`（2026-12-23）
- [PATCH 0/4] power: supply: Add support for liquid detection（Waqar Hameed，2026-10-28，含设计取舍说明）
- 四笔补丁：sysfs 控制项 / health 枚举 / `BQ25630_IRQ_CYCLE` 宏 / bq25630 支持
- TI BQ25630 数据手册 §8.3.11.5「Liquid Detection and Corrosion Mitigation」
- [Phoronix：Linux 7.5 Power Supply Code Introduces Liquid Detection](https://www.phoronix.com/news/Linux-Power-Liquid-Detection)（Michael Larabel，2026-12-24）
- [Radixical：Linux 7.5 learns to report liquid in a USB-C port](https://radixical.com/linux-usbc-liquid-detection)（2026-12-24，含 TI 应用说明核对）
