# 低压元器件互连关系规范

## 核心原则

所有低压元器件的控制引脚和通信引脚必须根据BMS主控板(BMU)的板载资源进行连接。低压关系用引脚互标注展示，不绘制跨组件低压/CAN长线。

## BMS板载资源分配表

基于BMU_4.6.0的J2/J3接口定义，以下为标准接线方案：

### 继电器驱动（J2接口）

| BMS引脚 | 信号名 | 输出规格 | 连接目标 | 接线说明 |
| --- | --- | --- | --- | --- |
| J2-Pin6 | Power_Output6 | 24V/5A | KM1线圈+ | 主正接触器驱动电源 |
| J2-Pin5 | Power_Output5 | 24V/3A | KM2线圈+ | 主负接触器驱动电源 |
| J2-Pin4 | Power_Output4 | 12V/3A | KM3线圈+ | 预充接触器驱动电源 |
| J2-Pin6 | Power_Output6 | 24V/5A | KM4线圈+ | 并联正1接触器驱动（与KM1复用或独立） |
| J2-Pin5 | Power_Output5 | 24V/3A | KM5线圈+ | 并联正2接触器驱动（与KM2复用或独立） |
| J2-Pin15 | Power_L1 | 6A低边 | KM1线圈- | 主正接触器驱动回流 |
| J2-Pin13 | Power_L2 | 6A低边 | KM2线圈- | 主负接触器驱动回流 |
| J2-Pin24 | PWMOut_L1 | 24V/1A | KM3线圈- | 预充接触器驱动回流/PWM控制 |

### 模块供电（J2接口）

| BMS引脚 | 信号名 | 输出规格 | 连接目标 | 接线说明 |
| --- | --- | --- | --- | --- |
| J2-Pin2 | Power_Output2 | 12V/3A | 绝缘检测仪 VIN | IMD低压供电（7-36V输入） |
| J2-Pin1 | Power_Output1 | 12V/3A | LECU供电 | LECU从控板供电 |
| J2-Pin23 | 5V | 5V/0.5A | 电流传感器 VCC | CT供电（8-16V，也可用12V） |
| J2-Pin8 | 12V | 12V/1A | CAN网桥 VCC | CAN网桥/通讯模块供电 |

### CAN通讯分配（J3接口）

| BMS引脚 | 信号名 | 连接目标 | 接线说明 |
| --- | --- | --- | --- |
| J3-Pin7 | CANH_1 | CAN网桥 CANIN_H | CAN1主干通讯-到网桥 |
| J3-Pin8 | CANL_1 | CAN网桥 CANIN_L | CAN1主干通讯-到网桥 |
| J3-Pin10 | CANH_2 | 绝缘检测仪 CANH | CAN2-连接绝缘检测仪 |
| J3-Pin11 | CANL_2 | 绝缘检测仪 CANL | CAN2-连接绝缘检测仪 |
| J3-Pin13 | CANH_3 | 整车CAN / 充电桩 | CAN3-外部通讯 |
| J3-Pin14 | CANL_3 | 整车CAN / 充电桩 | CAN3-外部通讯 |

### 电流传感器CAN接线

| 传感器引脚 | 信号 | 连接目标 | 说明 |
| --- | --- | --- | --- |
| A | CAN_L | BMS J3-CAN2_L 或 CAN网桥输出 | 电流数据上报 |
| B | CAN_H | BMS J3-CAN2_H 或 CAN网桥输出 | 电流数据上报 |
| C | GND | BMS J2-Pin11 GND | 信号地 |
| D | VCC | BMS J2-Pin23(5V) 或 J2-Pin8(12V) | 传感器供电 |

### 高压采样（J1接口）

| BMS引脚 | 信号名 | 连接目标 | 接线说明 |
| --- | --- | --- | --- |
| J1-Pin1 | HVB+ | BAT+ 母线 | 电池总正高压采样 |
| J1-Pin8 | HVB- | BAT- 母线 | 电池总负高压采样 |
| J1-Pin10 | HVP+ | P+ 输出侧 | 正极母线电压采样 |
| J1-Pin15 | HVP- | P- 输出侧 | 负极母线电压采样 |

### 绝缘检测仪高压采样

| IMD引脚 | 信号 | 连接目标 | 说明 |
| --- | --- | --- | --- |
| BAT+ | 电池总正 | 高压母线BAT+ | 绝缘检测正极采样 |
| BAT- | 电池总负 | 高压母线BAT- | 绝缘检测负极采样 |
| CH1-CH8 | 通道1-8 | 各接触器后端 | 检测各节点电压/判断粘连 |
| KE | 绝缘检测线 | 车身/机壳PE | 对壳绝缘检测 |
| MSD_IN+/- | 互锁通道 | HVIL回路 | 高压互锁信号 |

### LECU菊花链

| LECU引脚 | 信号 | 连接目标 | 说明 |
| --- | --- | --- | --- |
| J1-CAN_H | CAN高 | 上级LECU CAN_OUT 或 BMS CAN | 菊花链输入 |
| J1-CAN_L | CAN低 | 上级LECU CAN_OUT 或 BMS CAN | 菊花链输入 |
| J1-PWR+ | 供电+ | BMS J2-Pin1 12V | LECU供电 |
| J1-L-GND | 供电地 | BMS GND | LECU供电地 |

## 绘图要求

### 连线类型

| 连接类型 | wire_type | SVG样式 | 颜色 | 用途 |
| --- | --- | --- | --- | --- |
| 高压正极 | positive | 实线 | 红色 #c41e3a | BAT+/P+母线 |
| 高压负极 | negative | 实线 | 蓝色 #1e5aa8 | BAT-/P-母线 |
| 低压电源 | pin_annotation | 引脚互标注 | 浅蓝标注框 | 24V/12V供电关系，不画线 |
| CAN通讯 | pin_annotation | 引脚互标注 | 浅蓝标注框 | CAN_H/CAN_L关系，不画线 |
| 信号线 | signal | 虚线 | 灰色 #666666 | HVIL/AD/PWM |

### 必须展示的低压引脚互标注

1. BMS Power_Output → KM1/KM2/KM3 线圈+（pin_annotation，标注"24V驱动"）
2. BMS Power_L1/L2/PWMOut_L1 → KM1/KM2/KM3 线圈-（pin_annotation，标注"驱动回流"）
3. BMS 12V/24V输出 → 绝缘检测仪 VIN（pin_annotation，标注"12V供电"）
4. BMS CAN2_H/L → 绝缘检测仪 CANH/CANL（pin_annotation，标注"CAN2"）
5. BMS CAN1_H/L → CAN网桥 CANIN（pin_annotation，标注"CAN1"）
6. BMS 5V/12V → 电流传感器 VCC（pin_annotation，标注"5V供电"）
7. 电流传感器 CANH/CANL → BMS CAN或CAN网桥（pin_annotation，标注"CT-CAN"）
8. LECU CAN → BMS CAN（pin_annotation，标注"LECU菊花链"）
9. 绝缘检测 BAT+/BAT- → 高压母线采样点（signal，标注"HV采样"）

## 待确认问题

- CAN网桥的具体型号和通道数待确认
- LECU菊花链的CAN通道分配（CAN1还是CAN2）待确认
- 电流传感器CAN是直连BMS还是经过CAN网桥待确认
- KM4/KM5的驱动是否与KM1/KM2复用Power_Output待确认
