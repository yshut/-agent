# BMS控制板(BMU主控板)规格记忆

## 适用范围

BMS高压配电箱主控板，型号BMU_4.6.0，负责高压采样、继电器驱动、CAN通讯、HVIL互锁检测等。

## 参数表

| 项目 | 内容 | 来源 |
| --- | --- | --- |
| 型号 | BMU_4.6.0 | `bom/BMU主控板接口定义.xlsx` |
| 高压采样范围 | 0-800V | `bom/BMU主控板接口定义.xlsx` |
| 供电电压 | 24V（主供电）/ 12V（备用） | `bom/BMU主控板接口定义.xlsx` |
| CAN通讯 | CAN1、CAN2、CAN3（250Kbps） | `bom/BMU主控板接口定义.xlsx` |
| 继电器驱动 | Power_L1/L2（6A），PWMOut_L1 | `bom/BMU主控板接口定义.xlsx` |
| 电源输出 | Power_Output1-6（12V/3A×4, 24V/3A, 24V/5A） | `bom/BMU主控板接口定义.xlsx` |
| HVIL通道 | HVIL_In1/Out1, HVIL_In2/Out2 | `bom/BMU主控板接口定义.xlsx` |
| 5V输出 | 5V/0.5A（传感器供电） | `bom/BMU主控板接口定义.xlsx` |
| AD采集 | AD1, AD2（0-4.096V） | `bom/BMU主控板接口定义.xlsx` |

## J1接口 - 高压采样

| 端子 | 信号名 | 类型 | 说明 | 来源 |
| --- | --- | --- | --- | --- |
| 1 | HVB+ | 高压采样 | 电池总正高压采样，0-800V | `bom/BMU主控板接口定义.xlsx` |
| 8 | HVB- | 高压采样 | 电池总负高压采样 | `bom/BMU主控板接口定义.xlsx` |
| 10 | HVP+ | 高压采样 | 正极母线电压HVP+，0-800V | `bom/BMU主控板接口定义.xlsx` |
| 15 | HVP- | 高压采样 | 正极母线电压HVP- | `bom/BMU主控板接口定义.xlsx` |
| 其余 | NC | 未连接 | 空脚 | `bom/BMU主控板接口定义.xlsx` |

## J2接口 - 系统连线（32pin）

| 端子 | 信号名 | 类型 | 输出规格 | 连接说明 | 来源 |
| --- | --- | --- | --- | --- | --- |
| 1 | Power_Output1 | 高边驱动/电源 | 12V/3A | LECU供电+ | `bom/BMU主控板接口定义.xlsx` |
| 2 | Power_Output2 | 高边驱动/电源 | 12V/3A | 绝缘检测仪供电+/ 或12V设备+ | `bom/BMU主控板接口定义.xlsx` |
| 3 | Power_Output3 | 高边驱动/电源 | 12V/3A | 绝缘检测仪供电+ / 或12V设备+ | `bom/BMU主控板接口定义.xlsx` |
| 4 | Power_Output4 | 高边驱动/电源 | 12V/3A | 预充继电器供电+/ 或12V设备+ | `bom/BMU主控板接口定义.xlsx` |
| 5 | Power_Output5 | 高边驱动/电源 | 24V/3A | 负极继电器供电+ / 或24V设备+ | `bom/BMU主控板接口定义.xlsx` |
| 6 | Power_Output6 | 高边驱动/电源 | 24V/5A | 正极继电器供电+ / 或24V设备+ | `bom/BMU主控板接口定义.xlsx` |
| 8 | 12V | 辅助电源12V | 12V/1A | 常电12V供电+ | `bom/BMU主控板接口定义.xlsx` |
| 10 | OutputH1 | 高边驱动 | 12V/0.5A | 高压继电器供电///IVT / CAB 使用+ | `bom/BMU主控板接口定义.xlsx` |
| 11 | GND | 信号地 | 电源 | 高压信号地 | `bom/BMU主控板接口定义.xlsx` |
| 12 | OutputL1 | 低边驱动信号地 | 0.5A | 常电12V供电- | `bom/BMU主控板接口定义.xlsx` |
| 13 | Power_L2 | 低边驱动/铅笔地 | 6A | 电池大1继电器驱动（24V）- | `bom/BMU主控板接口定义.xlsx` |
| 15 | Power_L1 | 低边驱动/铅笔地 | 6A | 电池大2继电器驱动（24V）- | `bom/BMU主控板接口定义.xlsx` |
| 17 | Power+ | 铅笔电源输入 | 24V/1.25A | 铅笔提供供电 | `bom/BMU主控板接口定义.xlsx` |
| 19 | PowerFC+ | 辅助电源输入 | 24V/1.25A | 仓（车厢）设备供电 | `bom/BMU主控板接口定义.xlsx` |
| 21 | PowerC+ | 辅助电源输入 | 24V/1.25A | 仓（车厢）设备供电 | `bom/BMU主控板接口定义.xlsx` |
| 23 | 5V | 辅助电源5V | 5V/0.5A | 5V传感器供电 | `bom/BMU主控板接口定义.xlsx` |
| 24 | PWMOut_L1 | 低边驱动信号地 | 24V/1A | 预充继电器驱动- / PWM输出预留控制 | `bom/BMU主控板接口定义.xlsx` |
| 25 | GND | 信号地 | 电源 | 高压信号地 | `bom/BMU主控板接口定义.xlsx` |
| 27 | 铅笔负极 | 电源地 | 电源 | 铅笔提供供电负载 | `bom/BMU主控板接口定义.xlsx` |
| 29 | HVIL_Out1 | 高压互锁输出1 | 模拟信号 | 充电回路高压互锁输出 | `bom/BMU主控板接口定义.xlsx` |
| 30 | HVIL_In1 | 高压互锁输入1 | 模拟信号 | 充电回路高压互锁输入 | `bom/BMU主控板接口定义.xlsx` |
| 31 | HVIL_Out2 | 高压互锁输出2 | 模拟信号 | 放电回路高压互锁输出 | `bom/BMU主控板接口定义.xlsx` |
| 32 | HVIL_In2 | 高压互锁输入2 | 模拟信号 | 放电回路高压互锁输入 | `bom/BMU主控板接口定义.xlsx` |

## J3接口 - 系统连线（32pin）

| 端子 | 信号名 | 类型 | 说明 | 来源 |
| --- | --- | --- | --- | --- |
| 1 | WK1 | 唤醒KEY1 | VMS Key | `bom/BMU主控板接口定义.xlsx` |
| 2 | WK2 | 唤醒KEY2 | 充电 Key | `bom/BMU主控板接口定义.xlsx` |
| 3 | WK3 | 唤醒KEY3 | ACC Key / 预留Key | `bom/BMU主控板接口定义.xlsx` |
| 4 | WK4 | 唤醒KEY4 | 仓（车厢） Key | `bom/BMU主控板接口定义.xlsx` |
| 5 | GND | 信号地 | 高压信号地 | `bom/BMU主控板接口定义.xlsx` |
| 6 | CAN_SHLD1 | CAN1屏蔽地 | 给CAN1提供屏蔽 | `bom/BMU主控板接口定义.xlsx` |
| 7 | CANH_1 | CAN1通讯H | BMS主干通讯CAN1_H | `bom/BMU主控板接口定义.xlsx` |
| 8 | CANL_1 | CAN1通讯L | BMS主干通讯CAN1_L | `bom/BMU主控板接口定义.xlsx` |
| 9 | CAN1_GND | CAN1隔离地 | 隔离地 | `bom/BMU主控板接口定义.xlsx` |
| 10 | CANH_2 | CAN2通讯H | BMS主干通讯CAN_H | `bom/BMU主控板接口定义.xlsx` |
| 11 | CANL_2 | CAN2通讯L | BMS主干通讯CAN_L | `bom/BMU主控板接口定义.xlsx` |
| 12 | CAN2_GND | CAN2隔离地 | 隔离地 | `bom/BMU主控板接口定义.xlsx` |
| 13 | CANH_3 | CAN3通讯H | BMS仓（车厢）通讯CAN_H | `bom/BMU主控板接口定义.xlsx` |
| 14 | CANL_3 | CAN3通讯L | BMS仓（车厢）通讯CAN_L | `bom/BMU主控板接口定义.xlsx` |
| 15 | CAN3_GND | CAN3隔离地 | 隔离地 | `bom/BMU主控板接口定义.xlsx` |
| 16 | CAN_SHLD3 | CAN3屏蔽地 | 给CAN3提供屏蔽 | `bom/BMU主控板接口定义.xlsx` |
| 17 | AD1 | 模拟采集信号1 | 0-4.096V，预留AD通道1输入 | `bom/BMU主控板接口定义.xlsx` |
| 18 | AD2 | 模拟采集信号2 | 0-4.096V，预留AD通道2输入 | `bom/BMU主控板接口定义.xlsx` |
| 19 | GND | 信号地 | 高压信号地 | `bom/BMU主控板接口定义.xlsx` |
| 20 | GB_CPKey | 充电桩CP控制 | 模拟信号 | `bom/BMU主控板接口定义.xlsx` |
| 21 | GB_CP | 充电桩接口CP | 充电CP（预留）信号 | `bom/BMU主控板接口定义.xlsx` |
| 22 | GB_CC | 充电桩接口CC | 充电CC（充电枪）信号 | `bom/BMU主控板接口定义.xlsx` |
| 23 | GB_CC2 | 充电桩接口CC2 | 接口CC2（充电枪）信号 | `bom/BMU主控板接口定义.xlsx` |
| 24 | GB_CC1 | 充电桩接口CC1 | 1K上拉到铅笔 | `bom/BMU主控板接口定义.xlsx` |
| 25 | GND | 信号地 | 高压信号地 | `bom/BMU主控板接口定义.xlsx` |
| 26 | CANH_2 | CAN2通讯H | BMS主干通讯CAN_H（重复） | `bom/BMU主控板接口定义.xlsx` |
| 27 | CANL_2 | CAN2通讯L | BMS主干通讯CAN_L（重复） | `bom/BMU主控板接口定义.xlsx` |
| 28 | CAN_SHLD2 | CAN2屏蔽地 | 给CAN2提供屏蔽 | `bom/BMU主控板接口定义.xlsx` |
| 29 | CANH_2 | CAN2通讯H | BMS主干通讯CAN_H（重复） | `bom/BMU主控板接口定义.xlsx` |
| 30 | CANL_2 | CAN2通讯L | BMS主干通讯CAN_L（重复） | `bom/BMU主控板接口定义.xlsx` |
| 31 | FQ1 | PWM输出信号1 | PWM输入（预留控制） | `bom/BMU主控板接口定义.xlsx` |
| 32 | FQ2 | PWM输出信号2 | PWM输入（需要+12V） | `bom/BMU主控板接口定义.xlsx` |

## 绘图记忆

- BMU主控板在电气图中放置在控制/通讯层。
- J1高压采样线应连接到电池总正/总负高压母线。
- J2的Power_Output连接到各继电器线圈正极（KM1-KM5）。
- J2的Power_L1/L2为继电器驱动低边，通过24V供电回路驱动继电器。
- J3的CAN1/CAN2/CAN3应连接到CAN网桥/通讯模块。
- J3的GB_CP/CC/CC1/CC2连接到充电接口。
- HVIL互锁回路应串联在高压回路中。
- 5V输出供电给电流传感器。

## 选型注意事项

- BMU_4.6.0为新版主控板，支持最多3组CAN通讯。
- Power_Output1-6均为高边驱动，注意电流限制（12V/3A或24V/5A）。
- Power_L1/L2为低边驱动，最大6A，用于驱动继电器线圈。
- HVIL通道用于高压安全互锁，充放电回路各一组。

## 待确认问题

- Power_Output各端口的实际连接对象需根据实际BOM确认。
- AD1/AD2的采集对象（温度/电压/其他）需确认。
- FQ1/FQ2 PWM的具体用途需确认。
