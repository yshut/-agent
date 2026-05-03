"""
draw.io 电气图生成器 - 将解析后的电路配置转换为 draw.io XML 格式
支持直接在 draw.io 中打开和编辑
"""

import os
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


class DrawioGenerator:
    """draw.io 电气图 XML 生成器"""

    def __init__(self, output_dir: str = None):
        if output_dir is None:
            output_dir = str(Path(__file__).parent.parent / "output")
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        self._next_id = [2]  # 0=root, 1=default layer

    def _uid(self) -> str:
        """生成唯一ID"""
        uid = self._next_id[0]
        self._next_id[0] += 1
        return str(uid)

    def _reset_id(self):
        """重置ID计数器"""
        self._next_id[0] = 2

    def generate(self, config: Dict, output_format: str = "drawio") -> str:
        """生成 draw.io 格式电气图"""
        self._reset_id()
        xml = self._generate_xml(config)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"electrical_{timestamp}.{output_format}"
        path = os.path.join(self.output_dir, filename)

        with open(path, 'w', encoding='utf-8') as f:
            f.write(xml)
        return path

    def generate_from_nlp(self, nlp_result: Dict, output_format: str = "drawio") -> str:
        """从NLP解析结果生成draw.io电气图"""
        config = nlp_result.get('full_config', {})
        config['circuit_type'] = nlp_result.get('circuit_type', '通用电路')
        config['components'] = nlp_result.get('components', [])
        return self.generate(config, output_format)

    def _generate_xml(self, config: Dict) -> str:
        """生成 draw.io XML"""
        circuit_type = config.get('circuit_type', '通用电路')

        # 完整BMS高压配电箱使用专用布局
        if '完整BMS' in circuit_type or 'BMS高压配电箱' in circuit_type:
            return self._generate_complete_bms_xml(config)
        voltage = config.get('voltage', 320)
        current = config.get('current', 200)
        resistance = config.get('resistance', 100)

        has_msd = config.get('has_msd', False)
        has_precharge = config.get('has_precharge', False)
        has_fuse = config.get('has_fuse', True)
        has_sensor = config.get('has_sensor', False)
        has_contactor_pos = config.get('has_contactor_pos', True)
        has_contactor_neg = config.get('has_contactor_neg', True)
        has_contactor_precharge = config.get('has_contactor_precharge', has_precharge)
        has_mcu = config.get('has_mcu', False)
        has_charger = config.get('has_charger', False)

        # 颜色方案 (draw.io hex)
        C_BG = "#ffffff"
        C_POS = "#c41e3a"      # 红色-主正
        C_NEG = "#1e5aa8"     # 蓝色-主负
        C_PRE = "#ff6600"     # 橙色-预充
        C_TEXT = "#333333"
        C_WIRE = "#555555"
        C_BUSBAR = "#daa520"  # 金色-汇流排
        C_MSD = "#6c8ebf"     # 蓝色边框-MSD
        C_SENSOR = "#666666"   # 灰色-传感器

        # 布局常量
        WIRE_COLOR = C_WIRE
        FONT_SIZE = 11
        LABEL_SIZE = 10

        # 构建 XML
        root = ET.Element("mxGraphModel")
        root.set("dx", "900")
        root.set("dy", "600")
        root.set("grid", "1")
        root.set("gridSize", "10")
        root.set("guides", "1")
        root.set("tooltips", "1")
        root.set("connect", "1")
        root.set("arrows", "1")
        root.set("fold", "1")
        root.set("page", "1")
        root.set("pageScale", "1")
        root.set("pageWidth", "1400")
        root.set("pageHeight", "900")
        root.set("math", "0")
        root.set("shadow", "0")

        root_el = ET.SubElement(root, "root")
        ET.SubElement(root_el, "mxCell", id="0")
        ET.SubElement(root_el, "mxCell", id="1", parent="0")

        cell_id = 2

        # ===== 标题 =====
        title_y = 20
        title_cell = ET.SubElement(root_el, "mxCell")
        title_cell.set("id", str(cell_id))
        title_cell.set("value", f"<b><font size=\"16\">{circuit_type}</font></b><br><font size=\"{LABEL_SIZE}\" color=\"#666666\">电压: {voltage}V  |  电流: {current}A</font>")
        title_cell.set("style", "text;html=1;strokeColor=none;fillColor=none;align=center;verticalAlign=middle;whiteSpace=wrap;")
        title_cell.set("vertex", "1")
        title_cell.set("parent", "1")
        g = ET.SubElement(title_cell, "mxGeometry")
        g.set("x", "350")
        g.set("y", str(title_y))
        g.set("width", "700")
        g.set("height", "60")
        g.set("as", "geometry")
        cell_id += 1

        # ===== 位置计算 =====
        # 画布: 1400 x 900, 顶部标题占 y=0-80, 左侧留 60
        # 主回路: y1=160(主正), y2=500(主负)
        # 预充回路: y=310
        # 主正铜排 x=60, 元件区 x=80-1100, 主负铜排 x=60

        y_pos = 160   # 主正回路Y
        y_pre = 310   # 预充回路Y
        y_neg = 500   # 主负回路Y
        y_batt = 680  # 电池包Y
        y_mcu = 680   # MCU Y

        x_start = 80
        x_end = 1200
        x_gap = 120  # 元件间距

        # ===== 主正铜排 (水平线) =====
        pos_bus_cell = ET.SubElement(root_el, "mxCell")
        pos_bus_cell.set("id", str(cell_id))
        pos_bus_cell.set("value", "")
        pos_bus_cell.set("style", f"endArrow=none;html=1;strokeWidth=3;strokeColor={C_POS};")
        pos_bus_cell.set("edge", "1")
        pos_bus_cell.set("parent", "1")
        g = ET.SubElement(pos_bus_cell, "mxGeometry")
        g.set("relative", "1")
        g.set("as", "geometry")
        p = ET.SubElement(g, "mxPoint")
        p.set("x", str(x_start))
        p.set("y", str(y_pos))
        p.set("as", "sourcePoint")
        p = ET.SubElement(g, "mxPoint")
        p.set("x", str(x_end))
        p.set("y", str(y_pos))
        p.set("as", "targetPoint")
        cell_id += 1

        # 主正标签
        label = ET.SubElement(root_el, "mxCell")
        label.set("id", str(cell_id))
        label.set("value", f"<b><font color=\"{C_POS}\">+{voltage}V 主正 P+</font></b>")
        label.set("style", "text;html=1;strokeColor=none;fillColor=none;align=left;verticalAlign=middle;fontSize=12;")
        label.set("vertex", "1")
        label.set("parent", "1")
        g = ET.SubElement(label, "mxGeometry")
        g.set("x", str(x_start))
        g.set("y", str(y_pos - 25))
        g.set("width", "200")
        g.set("height", "20")
        g.set("as", "geometry")
        cell_id += 1

        # ===== 主负铜排 (水平线) =====
        neg_bus_cell = ET.SubElement(root_el, "mxCell")
        neg_bus_cell.set("id", str(cell_id))
        neg_bus_cell.set("value", "")
        neg_bus_cell.set("style", f"endArrow=none;html=1;strokeWidth=3;strokeColor={C_NEG};")
        neg_bus_cell.set("edge", "1")
        neg_bus_cell.set("parent", "1")
        g = ET.SubElement(neg_bus_cell, "mxGeometry")
        g.set("relative", "1")
        g.set("as", "geometry")
        p = ET.SubElement(g, "mxPoint")
        p.set("x", str(x_start))
        p.set("y", str(y_neg))
        p.set("as", "sourcePoint")
        p = ET.SubElement(g, "mxPoint")
        p.set("x", str(x_end))
        p.set("y", str(y_neg))
        p.set("as", "targetPoint")
        cell_id += 1

        # 主负标签
        label = ET.SubElement(root_el, "mxCell")
        label.set("id", str(cell_id))
        label.set("value", f"<b><font color=\"{C_NEG}\">- 主负 N-</font></b>")
        label.set("style", "text;html=1;strokeColor=none;fillColor=none;align=left;verticalAlign=middle;fontSize=12;")
        label.set("vertex", "1")
        label.set("parent", "1")
        g = ET.SubElement(label, "mxGeometry")
        g.set("x", str(x_start))
        g.set("y", str(y_neg + 5))
        g.set("width", "200")
        g.set("height", "20")
        g.set("as", "geometry")
        cell_id += 1

        def add_vertical_wire(parent, x1, y1, x2, y2, color, width=2):
            """添加垂直连接线"""
            w = ET.SubElement(parent, "mxCell")
            w.set("id", str(cell_id))
            w.set("value", "")
            w.set("style", f"endArrow=none;html=1;strokeWidth={width};strokeColor={color};")
            w.set("edge", "1")
            w.set("parent", "1")
            g = ET.SubElement(w, "mxGeometry")
            g.set("relative", "1")
            g.set("as", "geometry")
            p = ET.SubElement(g, "mxPoint")
            p.set("x", str(x1))
            p.set("y", str(y1))
            p.set("as", "sourcePoint")
            p = ET.SubElement(g, "mxPoint")
            p.set("x", str(x2))
            p.set("y", str(y2))
            p.set("as", "targetPoint")
            return cell_id + 1

        def add_component(parent, cid, label_text, style, x, y, w, h, color=None, label_color=None):
            """添加元件"""
            c = ET.SubElement(parent, "mxCell")
            c.set("id", str(cid))
            c.set("value", label_text)
            c.set("style", style)
            c.set("vertex", "1")
            c.set("parent", "1")
            g = ET.SubElement(c, "mxGeometry")
            g.set("x", str(x))
            g.set("y", str(y))
            g.set("width", str(w))
            g.set("height", str(h))
            g.set("as", "geometry")
            return cid + 1

        def add_edge(parent, cid, src, tgt, style, value=""):
            """添加连线"""
            e = ET.SubElement(parent, "mxCell")
            e.set("id", str(cid))
            e.set("value", value)
            e.set("style", style)
            e.set("edge", "1")
            e.set("source", str(src))
            e.set("target", str(tgt))
            e.set("parent", "1")
            g = ET.SubElement(e, "mxGeometry")
            g.set("relative", "1")
            g.set("as", "geometry")
            return cid + 1

        # ===== 电池端子标注 (BAT1+, BAT1-, BAT2+, BAT2- ...) =====
        num_branches = config.get('num_branches', 1)
        branch_series = config.get('branch_series', 1)

        # 电池端子从左侧开始，均匀分布
        batt_x_start = x_start + 60
        batt_x_step = 80  # 每个电池端子的水平间距
        batt_y_offset = 20  # 端子标注相对铜排的偏移
        batt_w = 60  # 端子框宽度
        batt_h = 30  # 端子框高度

        pos_term_ids = []
        neg_term_ids = []

        for i in range(num_branches):
            bx = batt_x_start + i * batt_x_step
            series_label = f"{branch_series}S" if branch_series > 1 else ""
            branch_label = f"BAT{i+1}{series_label}"

            # 正极端子
            pos_term = ET.SubElement(root_el, "mxCell")
            pos_id = str(cell_id)
            pos_term_ids.append(pos_id)
            pos_term.set("id", pos_id)
            pos_term.set("value", f"<b><font color=\"{C_POS}\">{branch_label}+</font></b>")
            pos_term.set("style", f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#fff5f5;strokeColor={C_POS};strokeWidth=2;align=center;fontColor={C_POS};")
            pos_term.set("vertex", "1")
            pos_term.set("parent", "1")
            g = ET.SubElement(pos_term, "mxGeometry")
            g.set("x", str(bx))
            g.set("y", str(y_pos + batt_y_offset))
            g.set("width", str(batt_w))
            g.set("height", str(batt_h))
            g.set("as", "geometry")
            cell_id += 1

            # 负极端子
            neg_term = ET.SubElement(root_el, "mxCell")
            neg_id = str(cell_id)
            neg_term_ids.append(neg_id)
            neg_term.set("id", neg_id)
            neg_term.set("value", f"<b><font color=\"{C_NEG}\">{branch_label}-</font></b>")
            neg_term.set("style", f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#f0f5ff;strokeColor={C_NEG};strokeWidth=2;align=center;fontColor={C_NEG};")
            neg_term.set("vertex", "1")
            neg_term.set("parent", "1")
            g = ET.SubElement(neg_term, "mxGeometry")
            g.set("x", str(bx))
            g.set("y", str(y_neg - batt_y_offset - batt_h))
            g.set("width", str(batt_w))
            g.set("height", str(batt_h))
            g.set("as", "geometry")
            cell_id += 1

            # 正极端子到主正铜排的连接线
            wire_id = cell_id
            wire = ET.SubElement(root_el, "mxCell")
            wire.set("id", str(wire_id))
            wire.set("value", "")
            wire.set("style", f"endArrow=none;html=1;strokeWidth=2;strokeColor={C_POS};")
            wire.set("edge", "1")
            wire.set("parent", "1")
            g = ET.SubElement(wire, "mxGeometry")
            g.set("relative", "1")
            g.set("as", "geometry")
            p = ET.SubElement(g, "mxPoint")
            p.set("x", str(bx + batt_w // 2))
            p.set("y", str(y_pos))
            p.set("as", "sourcePoint")
            p = ET.SubElement(g, "mxPoint")
            p.set("x", str(bx + batt_w // 2))
            p.set("y", str(y_pos + batt_y_offset))
            p.set("as", "targetPoint")
            cell_id += 1

            # 负极端子到主负铜排的连接线
            wire_id2 = cell_id
            wire2 = ET.SubElement(root_el, "mxCell")
            wire2.set("id", str(wire_id2))
            wire2.set("value", "")
            wire2.set("style", f"endArrow=none;html=1;strokeWidth=2;strokeColor={C_NEG};")
            wire2.set("edge", "1")
            wire2.set("parent", "1")
            g = ET.SubElement(wire2, "mxGeometry")
            g.set("relative", "1")
            g.set("as", "geometry")
            p = ET.SubElement(g, "mxPoint")
            p.set("x", str(bx + batt_w // 2))
            p.set("y", str(y_neg - batt_y_offset - batt_h))
            p.set("as", "sourcePoint")
            p = ET.SubElement(g, "mxPoint")
            p.set("x", str(bx + batt_w // 2))
            p.set("y", str(y_neg))
            p.set("as", "targetPoint")
            cell_id += 1

        # 电池端子区总宽度，用于确定后续元件起始位置
        batt_total_end = batt_x_start + (num_branches - 1) * batt_x_step + batt_w

        # ===== 电池端子并联连接线（主正/主负铜排上多支路并联）=====
        if num_branches > 1:
            for i in range(1, num_branches):
                bx_i = batt_x_start + i * batt_x_step
                bx_prev = batt_x_start + (i - 1) * batt_x_step
                # 正极并联
                for color, y_coord in [(C_POS, y_pos), (C_NEG, y_neg)]:
                    para = ET.SubElement(root_el, "mxCell")
                    para.set("id", str(cell_id))
                    para.set("value", "")
                    para.set("style", f"endArrow=none;html=1;strokeWidth=2;strokeColor={color};")
                    para.set("edge", "1")
                    para.set("parent", "1")
                    g = ET.SubElement(para, "mxGeometry")
                    g.set("relative", "1")
                    g.set("as", "geometry")
                    p = ET.SubElement(g, "mxPoint")
                    p.set("x", str(bx_prev + batt_w))
                    p.set("y", str(y_coord))
                    p.set("as", "sourcePoint")
                    p = ET.SubElement(g, "mxPoint")
                    p.set("x", str(bx_i))
                    p.set("y", str(y_coord))
                    p.set("as", "targetPoint")
                    cell_id += 1

        # ===== 主正回路元件排列 =====
        x = batt_total_end + 40
        comp_x = []
        last_x = x

        # 主正熔断器
        fu1_id = cell_id
        if has_fuse:
            c = ET.SubElement(root_el, "mxCell")
            c.set("id", str(cell_id))
            c.set("value", f"<b>FU1</b><br>熔断器")
            c.set("style", f"shape=rectangle;rounded=0;whiteSpace=wrap;html=1;fillColor=#fff0f0;strokeColor={C_POS};strokeWidth=2;align=center;")
            c.set("vertex", "1")
            c.set("parent", "1")
            g = ET.SubElement(c, "mxGeometry")
            g.set("x", str(x))
            g.set("y", str(y_pos - 20))
            g.set("width", "70")
            g.set("height", "40")
            g.set("as", "geometry")
            comp_x.append(x + 35)
            cell_id += 1

        # 主正接触器 KM1
        km1_id = cell_id
        if has_contactor_pos:
            c = ET.SubElement(root_el, "mxCell")
            c.set("id", str(cell_id))
            c.set("value", f"<b>KM1</b><br>主正接触器")
            c.set("style", f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#fff8f0;strokeColor={C_POS};strokeWidth=2;align=center;")
            c.set("vertex", "1")
            c.set("parent", "1")
            g = ET.SubElement(c, "mxGeometry")
            g.set("x", str(comp_x[-1] + 20))
            g.set("y", str(y_pos - 20))
            g.set("width", "80")
            g.set("height", "40")
            g.set("as", "geometry")
            comp_x[-1] = comp_x[-1] + 20 + 40
            cell_id += 1

        # ===== 预充回路 =====
        if has_precharge:
            pre_x = comp_x[-1] + 60
            pre_edge_id = cell_id

            # 预充回路上导线 (从主正铜排引入)
            cell_id = add_vertical_wire(root_el, comp_x[-1] + 20, y_pos, comp_x[-1] + 20, y_pre + 20, C_PRE)

            # 预充电阻 R1
            r1_id = cell_id
            c = ET.SubElement(root_el, "mxCell")
            c.set("id", str(cell_id))
            c.set("value", f"<b>R1</b><br>{resistance}Ω")
            c.set("style", f"shape=rectangle;rounded=0;whiteSpace=wrap;html=1;fillColor=#fff8e8;strokeColor={C_PRE};strokeWidth=2;align=center;")
            c.set("vertex", "1")
            c.set("parent", "1")
            g = ET.SubElement(c, "mxGeometry")
            g.set("x", str(pre_x))
            g.set("y", str(y_pre + 10))
            g.set("width", "70")
            g.set("height", "40")
            g.set("as", "geometry")
            cell_id += 1

            # 预充接触器 KM3
            km3_id = cell_id
            if has_contactor_precharge:
                c = ET.SubElement(root_el, "mxCell")
                c.set("id", str(cell_id))
                c.set("value", f"<b>KM3</b><br>预充接触器")
                c.set("style", f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#fff8e8;strokeColor={C_PRE};strokeWidth=2;align=center;")
                c.set("vertex", "1")
                c.set("parent", "1")
                g = ET.SubElement(c, "mxGeometry")
                g.set("x", str(pre_x + 90))
                g.set("y", str(y_pre + 10))
                g.set("width", "80")
                g.set("height", "40")
                g.set("as", "geometry")
                cell_id += 1

            # 预充回路下导线 (回到主负铜排)
            cell_id = add_vertical_wire(root_el, pre_x + 170, y_pre + 30, pre_x + 170, y_neg, C_PRE)

        # ===== 主负回路元件 =====
        x_neg = x_start + 160
        if has_fuse:
            # 主负熔断器
            fu2_id = cell_id
            c = ET.SubElement(root_el, "mxCell")
            c.set("id", str(cell_id))
            c.set("value", f"<b>FU2</b><br>熔断器")
            c.set("style", f"shape=rectangle;rounded=0;whiteSpace=wrap;html=1;fillColor=#f0f0ff;strokeColor={C_NEG};strokeWidth=2;align=center;")
            c.set("vertex", "1")
            c.set("parent", "1")
            g = ET.SubElement(c, "mxGeometry")
            g.set("x", str(x_neg))
            g.set("y", str(y_neg - 20))
            g.set("width", "70")
            g.set("height", "40")
            g.set("as", "geometry")
            cell_id += 1

        # 主负接触器 KM2
        km2_id = cell_id
        if has_contactor_neg:
            c = ET.SubElement(root_el, "mxCell")
            c.set("id", str(cell_id))
            c.set("value", f"<b>KM2</b><br>主负接触器")
            c.set("style", f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#f0f0ff;strokeColor={C_NEG};strokeWidth=2;align=center;")
            c.set("vertex", "1")
            c.set("parent", "1")
            g = ET.SubElement(c, "mxGeometry")
            g.set("x", str(x_neg + 90))
            g.set("y", str(y_neg - 20))
            g.set("width", "80")
            g.set("height", "40")
            g.set("as", "geometry")
            cell_id += 1

        # ===== MSD =====
        if has_msd:
            msd_x = x_end - 100
            c = ET.SubElement(root_el, "mxCell")
            c.set("id", str(cell_id))
            c.set("value", f"<b>MSD</b><br>服务断开")
            c.set("style", f"shape=rectangle;rounded=0;whiteSpace=wrap;html=1;fillColor=#f0f8ff;strokeColor={C_MSD};strokeWidth=2;align=center;dashed=1;")
            c.set("vertex", "1")
            c.set("parent", "1")
            g = ET.SubElement(c, "mxGeometry")
            g.set("x", str(msd_x))
            g.set("y", str(y_pos - 20))
            g.set("width", "80")
            g.set("height", "40")
            g.set("as", "geometry")
            cell_id += 1

        # ===== MCU / 电机控制器 =====
        if has_mcu:
            mcu_x = x_end - 150
            mcu_y = y_pos + 50  # 放在主正下方
            c = ET.SubElement(root_el, "mxCell")
            c.set("id", str(cell_id))
            c.set("value", f"<b>MCU</b><br>电机控制器")
            c.set("style", f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#666666;strokeWidth=2;align=center;")
            c.set("vertex", "1")
            c.set("parent", "1")
            g = ET.SubElement(c, "mxGeometry")
            g.set("x", str(mcu_x))
            g.set("y", str(mcu_y))
            g.set("width", "100")
            g.set("height", "60")
            g.set("as", "geometry")
            cell_id += 1

            # MCU连接到主正
            cell_id = add_vertical_wire(root_el, mcu_x + 50, mcu_y, mcu_x + 50, y_pos, C_POS)
            # MCU连接到主负
            cell_id = add_vertical_wire(root_el, mcu_x + 50, mcu_y + 60, mcu_x + 50, y_neg, C_NEG)

        # ===== 充电回路 =====
        if has_charger:
            chg_x = x_end - 250
            c = ET.SubElement(root_el, "mxCell")
            c.set("id", str(cell_id))
            c.set("value", f"<b>充电</b><br>接口")
            c.set("style", f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#f0fff0;strokeColor=#228b22;strokeWidth=2;align=center;")
            c.set("vertex", "1")
            c.set("parent", "1")
            g = ET.SubElement(c, "mxGeometry")
            g.set("x", str(chg_x))
            g.set("y", str(y_pos - 20))
            g.set("width", "80")
            g.set("height", "40")
            g.set("as", "geometry")
            cell_id += 1

        # ===== 元件连线 =====
        # 主正铜排 -> FU1
        if has_fuse:
            e = ET.SubElement(root_el, "mxCell")
            e.set("id", str(cell_id))
            e.set("value", "")
            e.set("style", f"endArrow=none;html=1;strokeWidth=2;strokeColor={C_POS};")
            e.set("edge", "1")
            e.set("source", str(pos_term_ids[0] if pos_term_ids else ""))
            e.set("target", str(fu1_id))
            e.set("parent", "1")
            g = ET.SubElement(e, "mxGeometry")
            g.set("relative", "1")
            g.set("as", "geometry")
            cell_id += 1

        # FU1 -> KM1
        if has_fuse and has_contactor_pos:
            e = ET.SubElement(root_el, "mxCell")
            e.set("id", str(cell_id))
            e.set("value", "")
            e.set("style", f"endArrow=none;html=1;strokeWidth=2;strokeColor={C_POS};")
            e.set("edge", "1")
            e.set("source", str(fu1_id))
            e.set("target", str(km1_id))
            e.set("parent", "1")
            g = ET.SubElement(e, "mxGeometry")
            g.set("relative", "1")
            g.set("as", "geometry")
            cell_id += 1

        # KM1 -> 主正铜排右侧
        if has_contactor_pos:
            e = ET.SubElement(root_el, "mxCell")
            e.set("id", str(cell_id))
            e.set("value", "")
            e.set("style", f"endArrow=none;html=1;strokeWidth=2;strokeColor={C_POS};")
            e.set("edge", "1")
            e.set("source", str(km1_id))
            e.set("target", str(x_end))
            e.set("parent", "1")
            g = ET.SubElement(e, "mxGeometry")
            g.set("relative", "1")
            g.set("as", "geometry")
            p = ET.SubElement(g, "mxPoint")
            p.set("x", str(x_end))
            p.set("y", str(y_pos))
            p.set("as", "targetPoint")
            cell_id += 1

        # 主负铜排 -> FU2
        if has_fuse:
            e = ET.SubElement(root_el, "mxCell")
            e.set("id", str(cell_id))
            e.set("value", "")
            e.set("style", f"endArrow=none;html=1;strokeWidth=2;strokeColor={C_NEG};")
            e.set("edge", "1")
            e.set("source", str(neg_term_ids[0] if neg_term_ids else ""))
            e.set("target", str(fu2_id))
            e.set("parent", "1")
            g = ET.SubElement(e, "mxGeometry")
            g.set("relative", "1")
            g.set("as", "geometry")
            cell_id += 1

        # FU2 -> KM2
        if has_fuse and has_contactor_neg:
            e = ET.SubElement(root_el, "mxCell")
            e.set("id", str(cell_id))
            e.set("value", "")
            e.set("style", f"endArrow=none;html=1;strokeWidth=2;strokeColor={C_NEG};")
            e.set("edge", "1")
            e.set("source", str(fu2_id))
            e.set("target", str(km2_id))
            e.set("parent", "1")
            g = ET.SubElement(e, "mxGeometry")
            g.set("relative", "1")
            g.set("as", "geometry")
            cell_id += 1

        # KM2 -> 主负铜排右侧
        if has_contactor_neg:
            e = ET.SubElement(root_el, "mxCell")
            e.set("id", str(cell_id))
            e.set("value", "")
            e.set("style", f"endArrow=none;html=1;strokeWidth=2;strokeColor={C_NEG};")
            e.set("edge", "1")
            e.set("source", str(km2_id))
            e.set("target", str(x_end))
            e.set("parent", "1")
            g = ET.SubElement(e, "mxGeometry")
            g.set("relative", "1")
            g.set("as", "geometry")
            p = ET.SubElement(g, "mxPoint")
            p.set("x", str(x_end))
            p.set("y", str(y_neg))
            p.set("as", "targetPoint")
            cell_id += 1

        # ===== 图例 =====
        legend_x = 60
        legend_y = 780
        c = ET.SubElement(root_el, "mxCell")
        c.set("id", str(cell_id))
        c.set("value", "<b><font size=\"12\">图例</font></b>")
        c.set("style", "text;html=1;strokeColor=none;fillColor=none;align=left;fontColor=#333333;")
        c.set("vertex", "1")
        c.set("parent", "1")
        g = ET.SubElement(c, "mxGeometry")
        g.set("x", str(legend_x))
        g.set("y", str(legend_y))
        g.set("width", "60")
        g.set("height", "20")
        g.set("as", "geometry")
        cell_id += 1

        legends = [
            (f"strokeColor={C_POS};", "主正回路 (+)", C_POS),
            (f"strokeColor={C_NEG};", "主负回路 (-)", C_NEG),
            (f"strokeColor={C_PRE};", "预充回路", C_PRE),
            ("strokeColor=#666666;", "主负回路 (不带熔断)", "#666666"),
        ]
        for i, (style, text, color) in enumerate(legends):
            # 线段图例
            e = ET.SubElement(root_el, "mxCell")
            e.set("id", str(cell_id))
            e.set("value", "")
            e.set("style", f"endArrow=none;html=1;strokeWidth=2;{style}")
            e.set("edge", "1")
            e.set("parent", "1")
            g = ET.SubElement(e, "mxGeometry")
            g.set("relative", "1")
            g.set("as", "geometry")
            p = ET.SubElement(g, "mxPoint")
            p.set("x", str(legend_x + 100 + i * 200))
            p.set("y", str(legend_y + 8))
            p.set("as", "sourcePoint")
            p = ET.SubElement(g, "mxPoint")
            p.set("x", str(legend_x + 150 + i * 200))
            p.set("y", str(legend_y + 8))
            p.set("as", "targetPoint")
            cell_id += 1

            # 图例文字
            lbl = ET.SubElement(root_el, "mxCell")
            lbl.set("id", str(cell_id))
            lbl.set("value", text)
            lbl.set("style", "text;html=1;strokeColor=none;fillColor=none;align=left;fontColor=#333333;fontSize=10;")
            lbl.set("vertex", "1")
            lbl.set("parent", "1")
            g = ET.SubElement(lbl, "mxGeometry")
            g.set("x", str(legend_x + 155 + i * 200))
            g.set("y", str(legend_y))
            g.set("width", "100")
            g.set("height", "20")
            g.set("as", "geometry")
            cell_id += 1

        # ===== BMS 控制信号 (右侧) =====
        bms_x = 1300
        bms_y = 300
        c = ET.SubElement(root_el, "mxCell")
        c.set("id", str(cell_id))
        c.set("value", f"<b>BMS</b><br>电池管理<br>系统")
        c.set("style", "shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#f8f8f8;strokeColor=#999999;strokeWidth=2;align=center;fontColor=#333333;")
        c.set("vertex", "1")
        c.set("parent", "1")
        g = ET.SubElement(c, "mxGeometry")
        g.set("x", str(bms_x))
        g.set("y", str(bms_y))
        g.set("width", "80")
        g.set("height", "80")
        g.set("as", "geometry")
        cell_id += 1

        # BMS -> KM1 虚线 (控制信号)
        if has_contactor_pos:
            e = ET.SubElement(root_el, "mxCell")
            e.set("id", str(cell_id))
            e.set("value", "控制")
            e.set("style", "edgeStyle=orthogonalEdgeStyle;dashed=1;html=1;strokeWidth=1;strokeColor=#999999;")
            e.set("edge", "1")
            e.set("source", str(cell_id - 1))  # BMS id
            e.set("target", str(km1_id) if has_contactor_pos else "1")
            e.set("parent", "1")
            g = ET.SubElement(e, "mxGeometry")
            g.set("relative", "1")
            g.set("as", "geometry")
            cell_id += 1

        # 生成 XML 字符串
        xml_str = '<?xml version="1.0" encoding="UTF-8"?>\n'
        xml_str += ET.tostring(root, encoding='unicode')
        return xml_str

    def _generate_complete_bms_xml(self, config: Dict) -> str:
        """生成完整BMS高压配电箱的 draw.io XML"""
        voltage = config.get('voltage', 320)
        current = config.get('current', 200)
        resistance = config.get('resistance', 100)
        num_branches = config.get('num_branches', 2)

        C_POS = "#c41e3a"
        C_NEG = "#1e5aa8"
        C_PRE = "#ff6600"
        C_WIRE = "#555555"
        C_BUSBAR = "#daa520"
        C_CAN = "#663399"
        C_LV = "#228b22"
        C_INSUL = "#cc6600"

        root = ET.Element("mxGraphModel")
        root.set("dx", "1200")
        root.set("dy", "900")
        root.set("grid", "1")
        root.set("gridSize", "10")
        root.set("guides", "1")
        root.set("tooltips", "1")
        root.set("connect", "1")
        root.set("arrows", "1")
        root.set("fold", "1")
        root.set("page", "1")
        root.set("pageScale", "1")
        root.set("pageWidth", "1600")
        root.set("pageHeight", "1000")
        root.set("math", "0")
        root.set("shadow", "0")

        root_el = ET.SubElement(root, "root")
        ET.SubElement(root_el, "mxCell", id="0")
        ET.SubElement(root_el, "mxCell", id="1", parent="0")
        self._next_id[0] = 2

        def cell(parent, value, style, x, y, w, h):
            cid = self._next_id[0]; self._next_id[0] += 1
            c = ET.SubElement(parent, "mxCell")
            c.set("id", str(cid))
            c.set("value", value)
            c.set("style", style)
            c.set("vertex", "1")
            c.set("parent", "1")
            g = ET.SubElement(c, "mxGeometry")
            g.set("x", str(x)); g.set("y", str(y))
            g.set("width", str(w)); g.set("height", str(h))
            g.set("as", "geometry")
            return cid

        def edge(parent, src_x, src_y, tgt_x, tgt_y, color, width=2):
            eid = self._next_id[0]; self._next_id[0] += 1
            e = ET.SubElement(parent, "mxCell")
            e.set("id", str(eid))
            e.set("value", "")
            e.set("style", f"endArrow=none;html=1;strokeWidth={width};strokeColor={color};")
            e.set("edge", "1")
            e.set("parent", "1")
            g = ET.SubElement(e, "mxGeometry")
            g.set("relative", "1")
            g.set("as", "geometry")
            p1 = ET.SubElement(g, "mxPoint")
            p1.set("x", str(src_x)); p1.set("y", str(src_y)); p1.set("as", "sourcePoint")
            p2 = ET.SubElement(g, "mxPoint")
            p2.set("x", str(tgt_x)); p2.set("y", str(tgt_y)); p2.set("as", "targetPoint")
            return eid

        # ===== 布局 =====
        y_pos = 160; y_neg = 760
        x_start = 80

        # 标题
        cell(root_el, f"<b><font size='16'>绝缘检测+直流电压电流测量</font></b><br><font size='11' color='#666'>电压: {voltage}V | 电流: {current}A | TH-IM-DC-M</font>",
             "text;html=1;strokeColor=none;fillColor=none;align=center;verticalAlign=middle;whiteSpace=wrap;",
             300, 20, 1000, 60)

        # 主正铜排
        edge(root_el, x_start, y_pos, 1300, y_pos, C_BUSBAR, 4)
        cell(root_el, f"<b><font color='{C_BUSBAR}'>主正铜排 L+</font></b>",
             "text;html=1;strokeColor=none;fillColor=none;align=left;fontSize=12;", x_start, y_pos - 25, 120, 20)

        # 主负铜排
        edge(root_el, x_start, y_neg, 1300, y_neg, C_BUSBAR, 4)
        cell(root_el, f"<b><font color='{C_BUSBAR}'>主负铜排 L-</font></b>",
             "text;html=1;strokeColor=none;fillColor=none;align=left;fontSize=12;", x_start, y_neg + 8, 120, 20)

        # BAT1+ 端子
        bat1_x = 200
        cell(root_el, f"<b><font color='{C_POS}'>BAT1+</font></b>",
             f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#fff5f5;strokeColor={C_POS};strokeWidth=2;align=center;fontSize=10;",
             bat1_x - 25, y_pos + 20, 50, 24)
        edge(root_el, bat1_x, y_pos + 20, bat1_x, y_pos, C_POS)

        # BAT2+ 端子
        bat2_x = 350
        cell(root_el, f"<b><font color='{C_POS}'>BAT2+</font></b>",
             f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#fff5f5;strokeColor={C_POS};strokeWidth=2;align=center;fontSize=10;",
             bat2_x - 25, y_pos + 20, 50, 24)
        edge(root_el, bat2_x, y_pos + 20, bat2_x, y_pos, C_POS)

        # Fuse 熔断器
        fuse_x = 540; fuse_y = 230
        cell(root_el, "<b>Fuse</b><br>熔断器",
             f"shape=rectangle;rounded=0;whiteSpace=wrap;html=1;fillColor=#fff0f0;strokeColor={C_POS};strokeWidth=2;align=center;",
             fuse_x - 30, fuse_y - 15, 60, 30)
        edge(root_el, fuse_x, fuse_y, fuse_x, y_pos, C_POS)

        # KM1 主正继电器
        km1_x = 700; km1_y = 230
        cell(root_el, "<b>KM1</b><br>主正继电器<br>24V+",
             f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#fff8f0;strokeColor={C_POS};strokeWidth=2;align=center;",
             km1_x - 40, km1_y - 25, 80, 50)
        edge(root_el, fuse_x + 30, fuse_y, km1_x - 40, km1_y, C_POS)

        # 电流传感器
        ct_x = 880; ct_y = 230
        cell(root_el, "<b>CT</b><br>电流传感器",
             f"shape=ellipse;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor={C_WIRE};strokeWidth=2;align=center;fontSize=10;",
             ct_x - 25, ct_y - 25, 50, 50)
        edge(root_el, km1_x + 40, km1_y, ct_x - 25, ct_y, C_POS)

        # P+ 输出
        p_x = 1050
        cell(root_el, f"<b><font color='{C_POS}'>P+</font></b>",
             f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#fff5f5;strokeColor={C_POS};strokeWidth=2;align=center;fontSize=12;",
             p_x - 20, ct_y - 12, 40, 24)
        edge(root_el, ct_x + 25, ct_y, p_x, ct_y, C_POS)

        # 预充回路
        pre_x = 700; pre_y = 380
        cell(root_el, "<b>KM3</b><br>预充继电器<br>24V+",
             f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#fff8e8;strokeColor={C_PRE};strokeWidth=2;align=center;",
             pre_x - 120, pre_y - 20, 80, 40)
        cell(root_el, f"<b>R</b><br>{resistance}Ω",
             f"shape=rectangle;rounded=0;whiteSpace=wrap;html=1;fillColor=#fff8e8;strokeColor={C_PRE};strokeWidth=2;align=center;",
             pre_x + 20, pre_y - 18, 60, 36)
        edge(root_el, fuse_x, y_pos, fuse_x, pre_y, C_PRE)
        edge(root_el, fuse_x, pre_y, pre_x - 140, pre_y, C_PRE)
        edge(root_el, pre_x - 40, pre_y, pre_x + 20, pre_y, C_PRE)
        edge(root_el, pre_x + 80, pre_y, pre_x + 200, pre_y, C_PRE)
        edge(root_el, pre_x + 200, pre_y, pre_x + 200, y_neg, C_PRE)

        # KM2 主负继电器
        km2_x = 700; km2_y = y_neg - 60
        cell(root_el, "<b>KM2</b><br>主负继电器<br>24V+",
             f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#f0f0ff;strokeColor={C_NEG};strokeWidth=2;align=center;",
             km2_x - 40, km2_y - 25, 80, 50)
        edge(root_el, km2_x, km2_y + 25, km2_x, y_neg, C_NEG)

        # BAT- 端子
        cell(root_el, f"<b><font color='{C_NEG}'>BAT-</font></b>",
             f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#f0f5ff;strokeColor={C_NEG};strokeWidth=2;align=center;fontSize=10;",
             bat1_x - 25, y_neg - 44, 50, 24)
        edge(root_el, bat1_x, y_neg - 20, bat1_x, y_neg, C_NEG)

        # P- 输出
        cell(root_el, f"<b><font color='{C_NEG}'>P-</font></b>",
             f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#f0f5ff;strokeColor={C_NEG};strokeWidth=2;align=center;fontSize=12;",
             p_x - 20, y_neg - 12, 40, 24)
        edge(root_el, ct_x + 25, y_neg, p_x, y_neg, C_NEG)

        # 并联接触器 KM4/KM5
        if num_branches >= 2:
            km4_x = 350; km4_y = 310
            cell(root_el, "<b>KM4</b><br>并联正1继电器<br>24V+",
                 f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#fff8f0;strokeColor={C_POS};strokeWidth=2;align=center;",
                 km4_x - 40, km4_y - 20, 80, 40)
            edge(root_el, bat2_x, y_pos, bat2_x, km4_y, C_POS)
            edge(root_el, bat2_x, km4_y, km4_x - 40, km4_y, C_POS)
            edge(root_el, km4_x + 40, km4_y, km4_x + 100, km4_y, C_POS)
            edge(root_el, km4_x + 100, km4_y, km4_x + 100, y_pos, C_POS)

            # KM5 并联正2继电器
            km5_y = km4_y + 70
            cell(root_el, "<b>KM5</b><br>并联正2继电器<br>24V+",
                 f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#fff8f0;strokeColor={C_POS};strokeWidth=2;align=center;",
                 km4_x - 40, km5_y - 20, 80, 40)
            edge(root_el, km4_x + 100, km5_y, km4_x + 100, y_pos, C_POS)

        # 并联电池包低压接口
        if num_branches >= 2:
            cell(root_el, f"<b><font color='#666'>电池包低压接口</font></b><br><font size='9' color='#666'>外部串接</font>",
                 "text;html=1;strokeColor=none;fillColor=none;align=center;fontSize=10;",
                 200, 420, 140, 30)

        # 110V 低压供电接口
        lv_x = 350; lv_y = 500
        cell(root_el, "<b>110V供电接口</b><br>(低压箱供电)<br><font color='#c41e3a'>110V+</font> <font color='#1e5aa8'>110V-</font><br><font color='#c41e3a'>24V+</font> <font color='#1e5aa8'>24V-</font>",
             f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#f0fff0;strokeColor={C_LV};strokeWidth=2;align=center;fontSize=10;",
             lv_x - 50, lv_y - 30, 100, 60)

        # CAN 网桥
        can_x = 700; can_y = 540
        cell(root_el, "<b>CAN网桥</b><br>CAN1H / CAN1L<br>CAN2_H / CAN2_L<br>CANIN_H / CANIN_L<br>CANOUT_H / CANOUT_L",
             f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#f8f0ff;strokeColor={C_CAN};strokeWidth=2;align=center;fontSize=9;",
             can_x - 60, can_y - 35, 120, 70)

        # 绝缘检测模块
        ins_x = 350; ins_y = 640
        cell(root_el, "<b>TH-IM-DC-M</b><br>绝缘检测模块<br>绝缘检测+直流电压电流测量<br><font size='9'>绝缘检测+采样</font>",
             f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#fff8f0;strokeColor={C_INSUL};strokeWidth=2;align=center;fontSize=10;",
             ins_x - 80, ins_y - 35, 160, 70)

        # 外总压检测
        cell(root_el, f"<b><font color='{C_POS}'>外总压检测+</font></b>",
             f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#fff5f5;strokeColor={C_POS};strokeWidth=1;align=center;fontSize=9;",
             ins_x + 120, ins_y - 12, 80, 20)
        cell(root_el, f"<b><font color='{C_NEG}'>外总压检测-</font></b>",
             f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#f0f5ff;strokeColor={C_NEG};strokeWidth=1;align=center;fontSize=9;",
             ins_x + 120, ins_y + 10, 80, 20)

        # J1 连接器
        j1_pins = ['J1-1','J1-2','J1-3','J1-4','J1-5','J1-6','J1-7','J1-8']
        j1_h = len(j1_pins) * 16 + 20
        j1_x = 480; j1_y = 430
        cell(root_el, "<b>J1</b><br>" + "<br>".join(j1_pins),
             f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#555;strokeWidth=1.5;align=center;fontSize=8;",
             j1_x - 30, j1_y - j1_h//2, 60, j1_h)

        # J2 连接器
        j2_pins = ['J2-1','J2-2','J2-3','J2-4','J2-5','J2-6','J2-17/18','J2-25/26']
        j2_h = len(j2_pins) * 16 + 20
        j2_x = 850; j2_y = 430
        cell(root_el, "<b>J2</b><br>" + "<br>".join(j2_pins),
             f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#555;strokeWidth=1.5;align=center;fontSize=8;",
             j2_x - 30, j2_y - j2_h//2, 60, j2_h)

        # J3 连接器
        j3_pins = ['J3-1','J3-2','J3-7','J3-8','J3-10','J3-11','J3-25','J3-26']
        j3_h = len(j3_pins) * 16 + 20
        j3_x = 1050; j3_y = 430
        cell(root_el, "<b>J3</b><br>" + "<br>".join(j3_pins),
             f"shape=rectangle;rounded=1;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#555;strokeWidth=1.5;align=center;fontSize=8;",
             j3_x - 30, j3_y - j3_h//2, 60, j3_h)

        # 24V控制电源标注
        cell(root_el, "<font color='#666'>24V+ / 24V- 控制电源</font>",
             "text;html=1;strokeColor=none;fillColor=none;align=left;fontSize=10;",
             x_start, y_neg + 25, 150, 20)

        # 整车通讯标注
        cell(root_el, "<font color='#666'>整车通讯</font>",
             "text;html=1;strokeColor=none;fillColor=none;align=left;fontSize=10;",
             1000, 480, 100, 20)

        # 图例
        legend_y = 870
        cell(root_el, "<b><font size='12'>图例</font></b>",
             "text;html=1;strokeColor=none;fillColor=none;align=left;fontColor=#333;",
             80, legend_y, 60, 20)
        legends = [
            (C_POS, "主正回路 (+)"),
            (C_NEG, "主负回路 (-)"),
            (C_PRE, "预充回路"),
            (C_CAN, "CAN通讯"),
            (C_LV, "低压供电"),
            (C_INSUL, "绝缘检测"),
        ]
        for i, (color, text) in enumerate(legends):
            lx = 100 + i * 200
            edge(root_el, lx, legend_y + 8, lx + 40, legend_y + 8, color)
            cell(root_el, text,
                 "text;html=1;strokeColor=none;fillColor=none;align=left;fontSize=10;",
                 lx + 45, legend_y, 100, 20)

        xml_str = '<?xml version="1.0" encoding="UTF-8"?>\n'
        xml_str += ET.tostring(root, encoding='unicode')
        return xml_str


# 全局实例
drawio_generator = DrawioGenerator()
