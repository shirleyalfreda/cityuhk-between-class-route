"""Render two readable ER diagrams as PNG and SVG; Pillow is needed only for PNG."""

import html
import math
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUT = Path(__file__).resolve().parents[1] / "docs" / "m3"
WIDTH, HEIGHT = 3480, 2050
COLORS = {
    "source": ("#fff2dc", "#a35413"),
    "course": ("#eaf3ff", "#245c9e"),
    "venue": ("#e8f7ed", "#267744"),
    "schedule": ("#f0ebff", "#6845a3"),
    "route": ("#e8f8f8", "#19747c"),
    "link": ("#fff9e9", "#8d6a11"),
}
BG = "#f8fafc"
INK = "#172439"
EDGE = "#53677f"


def font(size, bold=False):
    windir = os.environ.get("WINDIR", "C:\\Windows")
    names = (
        [Path(windir) / "Fonts" / "msyhbd.ttc", Path(windir) / "Fonts" / "arialbd.ttf"]
        if bold else
        [Path(windir) / "Fonts" / "msyh.ttc", Path(windir) / "Fonts" / "arial.ttf"]
    )
    names += [Path(os.sep, "usr", "share", "fonts", "truetype", "dejavu", "DejaVuSans.ttf"),
              Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf")]
    for path in names:
        if path.is_file():
            return ImageFont.truetype(str(path), size)
    raise RuntimeError("No suitable TrueType font found; install Microsoft YaHei or DejaVu Sans.")


TITLE_FONT = font(50, True)
SUBTITLE_FONT = font(25)
CARD_TITLE_FONT = font(27, True)
BODY_FONT = font(23)


def box(name, x, y, w, h, group, title, *lines):
    return {"name": name, "x": x, "y": y, "w": w, "h": h,
            "group": group, "title": title, "lines": lines}


COURSE_BOXES = [
    box("sources", 60, 220, 520, 200, "source", "sources",
        "PK source_id", "title, URL, accessed_on", "status, reliability_notes"),
    box("courses", 60, 655, 520, 190, "course", "courses",
        "PK course_code", "course_name, offering_unit"),
    box("programs", 60, 1080, 520, 150, "course", "programs",
        "PK program_code"),
    box("schedules", 60, 1510, 520, 205, "schedule", "demo_schedules",
        "PK schedule_id", "origin, schedule_label", "FK? source_id → sources"),
    box("batches", 820, 220, 550, 210, "source", "data_batches",
        "PK batch_id", "FK source_id → sources", "kind, input_sha256, notes"),
    box("sections", 820, 615, 550, 290, "course", "sections",
        "PK section_id", "FK batch_id → data_batches",
        "FK course_code → courses", "FK? term_id → academic_terms",
        "crn, section_code, source_locator"),
    box("section_programs", 820, 1070, 550, 195, "link", "section_programs",
        "PK, FK section_id → sections", "PK, FK program_code → programs"),
    box("items", 820, 1460, 550, 280, "schedule", "schedule_items",
        "PK schedule_id + item_no", "FK schedule_id → demo_schedules",
        "FK? meeting_id → meetings", "manual_* (when meeting_id is NULL)",
        "FK? manual_venue_id → venues"),
    box("terms", 1630, 220, 580, 200, "source", "academic_terms",
        "PK term_id", "term_label, start_date, end_date",
        "FK? source_id → sources"),
    box("meetings", 1630, 605, 600, 300, "course", "meetings",
        "PK meeting_id", "FK section_id → sections",
        "FK? venue_id → venues", "weekday, date range, time range",
        "raw building / room / floor", "source_locator"),
    box("venues", 1630, 1080, 600, 165, "venue", "venues",
        "PK venue_id", "building + room + floor (see route ER)"),
    box("scenarios", 1630, 1460, 600, 280, "schedule", "test_scenarios",
        "PK scenario_id", "FK UNIQUE schedule_id → demo_schedules",
        "FK? from / to_meeting_id → meetings", "FK? source_id → sources",
        "FK? model_id → time_models", "expected_result (snapshot)"),
    box("models", 2520, 1510, 570, 160, "route", "time_models",
        "PK model_id", "configuration (JSON)"),
]

COURSE_LINES = [
    ([(820, 290), (580, 290)], False),
    ([(1630, 275), (1510, 275), (1510, 500), (320, 500), (320, 420)], True),
    ([(820, 735), (580, 735)], False),
    ([(1095, 615), (1095, 430)], False),
    ([(1370, 700), (1510, 700), (1510, 335), (1630, 335)], True),
    ([(820, 1140), (580, 1140)], False),
    ([(1095, 1070), (1095, 905)], False),
    ([(1630, 740), (1370, 740)], False),
    ([(1930, 905), (1930, 1080)], True),
    ([(820, 1570), (580, 1570)], False),
    ([(1370, 1530), (1480, 1530), (1480, 860), (1630, 860)], True),
    ([(1370, 1650), (1510, 1650), (1510, 1200), (1630, 1200)], True),
    ([(1630, 1595), (1510, 1595), (1510, 1820), (320, 1820), (320, 1715)], False),
    ([(1800, 1460), (1800, 905)], True),
    ([(2230, 1585), (2520, 1585)], True),
]

ROUTE_BOXES = [
    box("sources", 75, 235, 600, 220, "source", "sources",
        "PK source_id", "title, URL, accessed_on",
        "verification_status, reliability_notes"),
    box("buildings", 75, 705, 600, 150, "venue", "buildings", "PK building_code"),
    box("floors", 840, 690, 600, 185, "venue", "floors",
        "PK, FK building_code → buildings", "PK floor_code"),
    box("venues", 1640, 630, 640, 280, "venue", "venues",
        "PK venue_id", "FK building_code + floor_code → floors",
        "room_code_raw / normalized", "FK primary_source_id → sources",
        "source_locator, verified_on"),
    box("aliases", 2550, 680, 700, 200, "venue", "venue_aliases",
        "PK building_code + room_code_raw",
        "FK venue_id / building / room → venues", "FK source_id → sources"),
    box("nodes", 840, 1160, 600, 285, "route", "route_nodes",
        "PK node_id", "FK building_code + floor_code → floors",
        "FK? venue_id + building + floor → venues",
        "FK primary_source_id → sources", "evidence_status, source_locator"),
    box("edges", 1640, 1160, 640, 295, "route", "route_edges",
        "PK edge_id", "FK from_node_id / to_node_id → route_nodes",
        "FK primary_source_id → sources", "FK? time_model_id → time_models",
        "has_steps: true / false / NULL",
        "evidence_status, time_min / max"),
    box("models", 2550, 1190, 700, 180, "route", "time_models",
        "PK model_id", "configuration (JSON)"),
    box("gaps", 2550, 1560, 700, 235, "route", "coverage_gaps",
        "PK gap_id", "FK? related_venue_id / node_id / edge_id",
        "FK? primary_source_id → sources", "description, impact, status"),
    box("venue_links", 75, 1780, 650, 155, "link", "venue_additional_sources",
        "PK/FK venue_id → venues", "PK/FK source_id → sources"),
    box("node_links", 880, 1780, 650, 155, "link", "node_additional_sources",
        "PK/FK node_id → route_nodes", "PK/FK source_id → sources"),
    box("edge_links", 1685, 1780, 650, 155, "link", "edge_additional_sources",
        "PK/FK edge_id → route_edges", "PK/FK source_id → sources"),
    box("gap_links", 2490, 1820, 760, 150, "link", "gap_additional_sources",
        "PK/FK gap_id → coverage_gaps", "PK/FK source_id → sources"),
]

ROUTE_LINES = [
    ([(840, 780), (675, 780)], False),
    ([(1640, 755), (1440, 755)], False),
    ([(2550, 780), (2280, 780)], False),
    ([(1140, 1160), (1140, 875)], False),
    ([(1440, 1300), (1535, 1300), (1535, 840), (1640, 840)], True),
    ([(1640, 1260), (1440, 1260)], False),
    ([(2280, 1255), (2550, 1255)], True),
    ([(2550, 1610), (2410, 1610), (2410, 1410), (2280, 1410)], True),
    ([(2010, 1780), (2010, 1455)], False),
    ([(1200, 1780), (1200, 1445)], False),
    ([(2870, 1820), (2870, 1795)], False),
    ([(400, 1780), (400, 1700), (1535, 1700), (1535, 850), (1640, 850)], False),
]


def render(filename, title, subtitle, boxes, lines):
    if not OUT.is_dir():
        raise FileNotFoundError("ER diagram output directory does not exist: {}".format(OUT))
    image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="{}" height="{}" '
        'viewBox="0 0 {} {}">'.format(WIDTH, HEIGHT, WIDTH, HEIGHT),
        '<rect width="100%" height="100%" fill="{}"/>'.format(BG),
    ]

    def text(x, y, value, size, color, bold=False):
        used_font = TITLE_FONT if size == 50 else (
            CARD_TITLE_FONT if bold else SUBTITLE_FONT if size == 25 else BODY_FONT
        )
        draw.text((x, y), value, fill=color, font=used_font)
        svg.append(
            '<text x="{}" y="{}" font-family="Microsoft YaHei, DejaVu Sans, sans-serif" '
            'font-size="{}" font-weight="{}" fill="{}">{}</text>'.format(
                x, y + size, size, "bold" if bold else "normal", color, html.escape(value)
            )
        )

    text(70, 38, title, 50, INK, True)
    text(72, 112, subtitle, 25, "#42556a")
    text(72, 153, "箭头指向被引用表；实线=必填外键，虚线=可空外键。PK=主键，FK=外键。", 25, "#42556a")
    for points, optional in lines:
        if optional:
            for a, b in zip(points, points[1:]):
                dx, dy = b[0] - a[0], b[1] - a[1]
                length = math.hypot(dx, dy)
                if not length:
                    continue
                for start in range(0, int(length), 22):
                    end = min(start + 12, length)
                    draw.line((a[0] + dx * start / length, a[1] + dy * start / length,
                               a[0] + dx * end / length, a[1] + dy * end / length), fill=EDGE, width=4)
        else:
            draw.line(points, fill=EDGE, width=4, joint="curve")
        x1, y1 = points[-2]
        x2, y2 = points[-1]
        angle = math.atan2(y2 - y1, x2 - x1)
        arrow = [(x2, y2),
                 (x2 - 16 * math.cos(angle - 0.48), y2 - 16 * math.sin(angle - 0.48)),
                 (x2 - 16 * math.cos(angle + 0.48), y2 - 16 * math.sin(angle + 0.48))]
        draw.polygon(arrow, fill=EDGE)
        point_text = " ".join("{},{}".format(x, y) for x, y in points)
        arrow_text = " ".join("{:.1f},{:.1f}".format(x, y) for x, y in arrow)
        dash = ' stroke-dasharray="12 10"' if optional else ""
        svg.append('<polyline points="{}" fill="none" stroke="{}" stroke-width="4"{} />'.format(
            point_text, EDGE, dash
        ))
        svg.append('<polygon points="{}" fill="{}"/>'.format(arrow_text, EDGE))

    for card in boxes:
        x, y, w, h = card["x"], card["y"], card["w"], card["h"]
        fill, border = COLORS[card["group"]]
        draw.rounded_rectangle((x, y, x + w, y + h), radius=13, fill=fill, outline=border, width=3)
        draw.rectangle((x + 2, y + 2, x + w - 2, y + 48), fill=border)
        svg.append('<rect x="{}" y="{}" width="{}" height="{}" rx="13" fill="{}" '
                   'stroke="{}" stroke-width="3"/>'.format(x, y, w, h, fill, border))
        svg.append('<rect x="{}" y="{}" width="{}" height="46" fill="{}"/>'.format(
            x + 2, y + 2, w - 4, border
        ))
        text(x + 16, y + 5, card["title"], 27, "#ffffff", True)
        for i, line in enumerate(card["lines"]):
            text(x + 18, y + 57 + i * 36, line, 23, INK)
    svg.append("</svg>")
    image.save(str(OUT / (filename + ".png")), optimize=True)
    (OUT / (filename + ".svg")).write_text("\n".join(svg) + "\n", encoding="utf-8")


if __name__ == "__main__":
    render("ER_课程与课表", "ER 图 1：课程、来源与演示课表",
           "学期未知时 term_id 为 NULL；赶课案例是假设组合，不是真实个人课表。",
           COURSE_BOXES, COURSE_LINES)
    render("ER_场地路网与证据", "ER 图 2：场地、路网与证据",
           "主来源直接关联 sources；多来源通过附加来源表保存。完整约束以迁移脚本为准。",
           ROUTE_BOXES, ROUTE_LINES)
