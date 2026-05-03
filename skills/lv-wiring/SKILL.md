# 低压互连布线技能

## 目标

根据BMS板载资源，自动规划低压元器件之间的控制、供电和CAN通讯关系。低压/CAN关系不画跨组件连线，只在元件旁绘制引脚互标注，并与高压主回路一同展示。

## 输入

LLM生成的 `circuit_data` JSON 中的 `components` 和 `connections`。

## 执行流程

### Step 1：识别低压元器件

从 components 中筛选出以下类型：
- `bms` — BMS主控板（BMU）
- `insulation_detector` — 绝缘检测仪（IMD）
- `current_sensor` — 电流传感器（CT）
- `can_bridge` — CAN网桥
- `connector` — 连接器（J1/J2/J3）
- `contactor` — 接触器（KM1-KM5，关注线圈端）

### Step 2：建立BMS引脚映射

根据 `memory/components/bms_controller.md` 的 J2/J3 引脚定义，为BMS组件生成引脚列表：

```
BMS引脚输出：
  左侧（控制输出）：
    - J2-Pin6(24V/5A) → 标注"KM1线圈+"
    - J2-Pin5(24V/3A) → 标注"KM2线圈+"
    - J2-Pin4(12V/3A) → 标注"KM3线圈+"
    - J2-Pin15(6A) → 标注"KM1线圈-"
    - J2-Pin13(6A) → 标注"KM2线圈-"
    - J2-Pin24(1A) → 标注"KM3线圈-"
  右侧（CAN通讯）：
    - J3-Pin7(CAN1_H) → 标注"CAN1_H"
    - J3-Pin8(CAN1_L) → 标注"CAN1_L"
    - J3-Pin10(CAN2_H) → 标注"CAN2_H"
    - J3-Pin11(CAN2_L) → 标注"CAN2_L"
  上方（供电输出）：
    - J2-Pin2(12V) → 标注"IMD供电"
    - J2-Pin23(5V) → 标注"CT供电"
    - J2-Pin8(12V) → 标注"CAN桥供电"
  下方（高压采样）：
    - J1-Pin1(HVB+) → 标注"BAT+采样"
    - J1-Pin8(HVB-) → 标注"BAT-采样"
```

### Step 3：生成低压引脚互标注

根据 `memory/circuits/lv_interconnections.md` 的接线方案，在 connections 中添加低压引脚互标注：

```python
# 继电器驱动连接（wire_type="pin_annotation"，只画引脚互标注，不画线）
{"from": "bms", "from_pin": "J2-Pin6", "to": "km1", "to_pin": "coil+", "wire_type": "pin_annotation", "label": "24V驱动"}
{"from": "bms", "from_pin": "J2-Pin15", "to": "km1", "to_pin": "coil-", "wire_type": "pin_annotation", "label": "驱动回流"}

# CAN通讯连接（wire_type="pin_annotation"，只画引脚互标注，不画线）
{"from": "bms", "from_pin": "J3-Pin10", "to": "imd", "to_pin": "CANH", "wire_type": "pin_annotation", "label": "CAN2_H"}
{"from": "bms", "from_pin": "J3-Pin7", "to": "can_bridge", "to_pin": "CANIN_H", "wire_type": "pin_annotation", "label": "CAN1_H"}

# 供电连接（wire_type="pin_annotation"，只画引脚互标注，不画线）
{"from": "bms", "from_pin": "J2-Pin2", "to": "imd", "to_pin": "VIN", "wire_type": "pin_annotation", "label": "12V供电"}
{"from": "bms", "from_pin": "J2-Pin23", "to": "ct1", "to_pin": "VCC", "wire_type": "pin_annotation", "label": "5V供电"}

# 高压采样连接（wire_type="signal"）
{"from": "bat_plus", "to": "imd", "to_pin": "BAT+", "wire_type": "signal", "label": "HV+采样"}
{"from": "bat_minus", "to": "imd", "to_pin": "BAT-", "wire_type": "signal", "label": "HV-采样"}
```

### Step 4：渲染规则

#### 4.1 符号简化

- 电池不再画电池图标，改用矩形端子标注 `BAT+` / `BAT-`
- 输出不再合并P+/P-在一起，各自独立为端子符号，标注 `P+` + 代号（如"电机控制器P+"、"充电机P+"）
- 通用元器件（无特定产品型号）用方框+中文名称

#### 4.2 BMS符号渲染

BMS矩形（120×100）四周标注引脚：
- 左侧：控制输出引脚（J2-Pin4/5/6/13/15/24），标注信号名和规格
- 右侧：CAN通讯引脚（J3-Pin7/8/10/11/13/14），标注CAN1/2/3
- 上方：供电输出引脚（J2-Pin1/2/8/23），标注电压
- 下方：高压采样引脚（J1-Pin1/8/10/15），标注HVB+/HVB-/HVP+/HVP-

#### 4.3 绝缘检测仪符号渲染

IMD矩形（160×70）四周标注引脚：
- 左侧：VIN(供电正)、GND(供电地)、CANH、CANL
- 上方：BAT+(高压采样正)、BAT-(高压采样负)、CH1-CH8
- 右侧：KE(绝缘检测线)、MSD_IN+/-(互锁)

#### 4.4 电流传感器符号渲染

CT用圆环穿心母排符号，带低压/CAN引脚互标注：
- 中心：粗母排线穿过圆环，表示主回路电流穿心采样
- 低压供电：VCC、GND 用 `pin_annotation` 标注
- CAN通讯：CAN_H、CAN_L 用 `pin_annotation` 标注
- 不用圆圈加 `A` 字母代替电流传感器符号

#### 4.5 连线绘制

- `pin_annotation`：浅蓝标注框，不画线；在from组件旁显示 `from_pin → 目标器件 to_pin (label)`，在to组件旁显示 `to_pin ← 源器件 from_pin (label)`
- `signal`：灰色虚线（#666666），线宽1.5，dasharray="5 3"
- `positive`：红色实线（#c41e3a），线宽2.5
- `negative`：蓝色实线（#1e5aa8），线宽2.5

#### 4.6 布局分层

```
Y轴分层：
  80-110  标题栏
  130-180 高压正极铜排 + BAT+端子
  180-280 高压正回路（Fuse → KM1 → P+汇流点 → P+）
  280-400 预充回路 + 并联接触器（KM3/R1输出到P+汇流点）
  400-500 BMS主控板（中心位置）
  500-600 低压供电层（CAN网桥、连接器）
  600-700 绝缘检测仪 + 电流传感器低压端
  700-760 高压负回路 + BAT-端子
  700-760 高压负回路（BAT- → KM2 → CT → P-）
  760-800 高压负极铜排
```

## 输出校验

- [ ] 每个接触器都有 BMS Power_Output → 线圈+ 的 pin_annotation 标注
- [ ] 每个接触器都有 BMS Power_L/PWMOut → 线圈- 的 pin_annotation 标注
- [ ] 绝缘检测仪有 VIN 供电连接和 CAN 通讯连接
- [ ] 电流传感器有 VCC 供电连接和 CAN 通讯连接
- [ ] CT1位于主回路和预充回路共用的公共电流路径。默认 `BAT- -> KM2 -> CT1 -> P-`；若放正极则必须是 `KM1/R1汇流点 -> CT1 -> P+`
- [ ] CAN网桥有 BMS CAN1 连接和供电连接
- [ ] 高压采样线从 BAT+/BAT- 连接到 IMD 和 BMS J1
- [ ] 所有低压/CAN关系都有 wire_type="pin_annotation"、from_pin、to_pin 和 label
- [ ] wire_type 只使用 positive/negative/signal/pin_annotation

## 错误处理

- 如果 memory 中没有 BMS 引脚定义：跳过低压引脚标注，只画高压主回路，在 warnings 中标注"BMS引脚定义缺失，低压引脚标注未绘制"
- 如果元器件型号未知：使用 generic 类型方框，标注中文名称，低压关系仍按标准方案生成 pin_annotation
