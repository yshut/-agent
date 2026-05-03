# 电气Agent记忆索引

本目录用于沉淀元器件规格书、电路拓扑和布线规范。所有条目应来自规格书、图纸、测试记录或用户确认的信息；不确定内容用 `待确认` 标注。

## 元器件规格书记忆

| 类别 | 文件 | 状态 | 关键字段 |
| --- | --- | --- | --- |
| 继电器/接触器 | [components/contactors.md](components/contactors.md) | 待录入 | 型号、触点形式、线圈电压、额定电压/电流、触点电阻 |
| 熔断器 | [components/fuses.md](components/fuses.md) | 待录入 | 型号、额定电压/电流、分断能力、安装形式 |
| BMS控制板 | [components/bms_controller.md](components/bms_controller.md) | **已录入** | BMU_4.6.0、0-800V采样、CAN1/2/3、J1/J2/J3引脚 |
| LECU从控 | [components/lecu.md](components/lecu.md) | **已录入** | JG_BMS_G2.0_CMU(36S)_V3、36串、菊花链 |
| 绝缘检测仪 | [components/insulation_detector.md](components/insulation_detector.md) | **已录入** | STID-HVS5/HVS9/HVH9、±800-1200V、CAN协议 |
| 电流传感器 | [components/current_sensor.md](components/current_sensor.md) | **已录入** | CHCS-CAB-500A、±500A、CAN2.0B |
| 预充电阻 | [components/precharge_resistor.md](components/precharge_resistor.md) | 待录入 | 阻值、功率、耐压、安装方式 |
| CAN网桥/通讯模块 | [components/can_bridge.md](components/can_bridge.md) | 待录入 | 型号、通道数、波特率、隔离方式、供电 |
| 连接器 | [components/connectors.md](components/connectors.md) | **已录入** | BMU J1/J2/J3、LECU J1/J2/J3、TE连接器 |
| 电池包 | [components/battery_pack.md](components/battery_pack.md) | 待录入 | 电压、容量、串并数、接口定义、保护参数 |

## 电路拓扑记忆

| 电路 | 文件 | 状态 |
| --- | --- | --- |
| BMS高压配电箱 | [circuits/bms_hv_box.md](circuits/bms_hv_box.md) | 初始模板 |
| 预充回路 | [circuits/precharge_circuit.md](circuits/precharge_circuit.md) | 初始模板 |
| 低压互连规范 | [circuits/lv_interconnections.md](circuits/lv_interconnections.md) | **已录入** |

## 用户偏好记忆

| 主题 | 文件 | 状态 |
| --- | --- | --- |
| 用户绘图/拓扑偏好 | [user/preferences.md](user/preferences.md) | **已录入** |
| 用户画像 | [user/user_profile.md](user/user_profile.md) | **已录入** |

## 标准规范记忆

| 规范 | 文件 | 状态 |
| --- | --- | --- |
| 布线规则 | [standards/wiring_rules.md](standards/wiring_rules.md) | 初始模板 |

## 录入流程

1. 将规格书 PDF、图片、Word、Excel 或文字资料放入 `documents/`。
2. 记录来源文件名、版本、页码或截图编号。
3. 提取关键参数到对应 `memory/components/*.md`。
4. 如果规格书与图纸冲突，以用户确认结果为准，并在“待确认问题”中保留记录。
5. 更新本索引的状态。
