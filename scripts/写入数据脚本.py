"""Import the supplied workbook and M2 handover as one atomic, repeatable batch."""

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import sys
from pathlib import Path

import openpyxl
import pg8000.dbapi

from 数据库连接脚本 import connect


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_WORKBOOK = Path(os.environ.get(
    "M3_WORKBOOK", str(ROOT / "课程节次.xlsx")
))
DEFAULT_M2_DIR = Path(os.environ.get(
    "M3_M2_DIR", str(ROOT / "data")
))
BATCH_ID = "M3-WORKBOOK-SRC004"
DAY_CODES = {"M": 1, "T": 2, "W": 3, "R": 4, "F": 5, "S": 6, "U": 7}
SOURCE_FILES = (
    "sources.yaml",
    "venues.csv",
    "venue_aliases.csv",
    "route_nodes.csv",
    "route_edges.csv",
    "coverage_gaps.csv",
    "time_model.json",
    "demo_cases.json",
)
HEADERS = {
    "课程节次": ["课程代码", "课程英文名称", "开课单位", "CRN", "Section", "专业代码"],
    "上课安排": [
        "ID", "课程代码", "CRN", "Section", "星期代码", "开始日期", "结束日期",
        "开始时间", "结束时间", "楼宇", "房号", "楼层",
    ],
    "赶课案例": [
        "ID", "时地点组ID", "情景类型", "专业代码", "星期代码", "前课课程", "前课CRN",
        "前课Section", "前课开始", "前课结束", "前课地点", "前课楼层", "后课课程",
        "后课CRN", "后课Section", "后课开始", "后课结束", "后课地点", "后课楼层",
        "前课ID", "后课ID",
    ],
}
CSV_HEADERS = {
    "venues.csv": ["venue_id", "building_code", "room_code_raw", "floor_label", "venue_name",
                   "venue_type", "source_id", "source_locator", "verified_on", "notes"],
    "venue_aliases.csv": ["building_code", "room_code_raw", "room_code_canonical", "venue_id",
                          "rule", "source_id", "notes"],
    "route_nodes.csv": ["node_id", "node_name", "node_type", "building_code", "floor_label",
                        "venue_id", "source_id", "source_locator", "evidence_status", "verified_on",
                        "notes"],
    "route_edges.csv": ["edge_id", "from_node_id", "to_node_id", "edge_type", "has_steps",
                        "evidence_status", "source_id", "source_locator", "time_min_seconds",
                        "time_max_seconds", "time_basis", "verified_on", "notes"],
    "coverage_gaps.csv": ["gap_id", "related_venue_id", "related_node_id", "related_edge_id",
                          "gap_type", "description", "impact", "source_id", "source_locator",
                          "next_action", "status", "updated_on"],
}
MANAGED_TABLES = (
    "sources", "academic_terms", "data_batches", "buildings", "floors", "venues",
    "venue_additional_sources", "venue_aliases", "time_models", "route_nodes",
    "node_additional_sources", "route_edges", "edge_additional_sources", "coverage_gaps",
    "gap_additional_sources", "courses", "sections", "programs", "section_programs",
    "meetings", "demo_schedules", "schedule_items", "test_scenarios",
)


def require_text(value, location):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("{}: expected non-empty text, got {!r}".format(location, value))
    return value


def room_key(value):
    return re.sub(r"^LT-", "LT", require_text(value, "room").strip())


def floor_key(value):
    label = require_text(value, "floor").strip().upper()
    words = {
        "GROUND FLOOR": "G", "G": "G", "UG": "UG",
        "FIRST FLOOR": "1", "SECOND FLOOR": "2", "THIRD FLOOR": "3",
        "FOURTH FLOOR": "4", "FIFTH FLOOR": "5", "SIXTH FLOOR": "6",
        "SEVENTH FLOOR": "7", "EIGHTH FLOOR": "8", "NINTH FLOOR": "9",
    }
    if label in words:
        return words[label]
    match = re.fullmatch(r"(?:FLOOR )?([1-9][0-9]?)(?:/F|F)?", label)
    if not match:
        raise ValueError("Unrecognized floor label: {!r}".format(value))
    return match.group(1)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        expected = CSV_HEADERS[path.name]
        if reader.fieldnames != expected:
            raise ValueError("{}: unexpected CSV header: {}".format(path.name, reader.fieldnames))
        rows = list(reader)
    for row in rows:
        if None in row:
            raise ValueError("{}: extra CSV field".format(path.name))
    return rows


def sheet_rows(workbook, name):
    if name not in workbook.sheetnames:
        raise ValueError("Workbook is missing worksheet {!r}".format(name))
    sheet = workbook[name]
    rows = sheet.iter_rows()
    header = next(rows, None)
    if header is None or [cell.value for cell in header] != HEADERS[name]:
        raise ValueError("Unexpected header in worksheet {!r}".format(name))
    for line, row in enumerate(rows, start=2):
        if all(cell.value is None for cell in row):
            continue
        if any(cell.data_type == "f" for cell in row):
            raise ValueError("{} row {} contains a formula; provide literal reviewed data".format(
                name, line
            ))
        yield line, [cell.value for cell in row]


def as_date(value, location):
    if isinstance(value, dt.datetime):
        if value.time() != dt.time(0, 0):
            raise ValueError("{}: date contains an unexpected time".format(location))
        return value.date()
    if isinstance(value, dt.date):
        return value
    raise ValueError("{}: expected an Excel date, got {!r}".format(location, value))


def as_time(value, location):
    if isinstance(value, dt.time) and value.tzinfo is None:
        return value
    raise ValueError("{}: expected an Excel time, got {!r}".format(location, value))


def digest_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def input_digest(workbook_path, m2_dir):
    digest = hashlib.sha256()
    for label, path in [("course-workbook.xlsx", workbook_path)] + [
        (name, m2_dir / name) for name in SOURCE_FILES
    ]:
        digest.update(label.encode("utf-8") + b"\0")
        digest.update(digest_file(path).encode("ascii") + b"\n")
    return digest.hexdigest()


def source_ids(value):
    if not value:
        return []
    result = [part.strip() for part in value.split(";")]
    if any(not item for item in result) or len(result) != len(set(result)):
        raise ValueError("Invalid source list: {!r}".format(value))
    return result


def nullable(value):
    return None if value == "" else value


def unique_insert(mapping, key, value, location):
    if key in mapping:
        raise ValueError("{}: duplicate key {!r}".format(location, key))
    mapping[key] = value


def validate_case_snapshot(case, before, after, edge_pairs, model):
    case_id = case["case_id"]
    if case["from_meeting_id"] != before["meeting_id"] or case["to_meeting_id"] != after["meeting_id"]:
        raise ValueError("{}: workbook and M2 meeting references disagree".format(case_id))
    if before["venue_id"] != nullable(case["from_venue_id"]) or after["venue_id"] != nullable(case["to_venue_id"]):
        raise ValueError("{}: workbook and M2 venue references disagree".format(case_id))
    start = dt.datetime.combine(dt.date.min, after["start_time"])
    end = dt.datetime.combine(dt.date.min, before["end_time"])
    if (start - end).total_seconds() != case["gap_minutes"] * 60:
        raise ValueError("{}: gap disagrees with workbook".format(case_id))
    status = case["route_status"]
    path = case["candidate_node_path"].split(";") if case["candidate_node_path"] else []
    if status == "candidate_path":
        if len(path) < 2 or path[0] != case["from_node_id"] or path[-1] != case["to_node_id"]:
            raise ValueError("{}: invalid candidate path endpoints".format(case_id))
        low = high = 0
        previous_lift = False
        for pair in zip(path, path[1:]):
            edge = edge_pairs.get(pair)
            if edge is None:
                raise ValueError("{}: candidate path refers to a missing directed edge {}".format(case_id, pair))
            lift = edge["edge_type"] == "lift"
            low += int(edge["time_min_seconds"])
            high += int(edge["time_max_seconds"])
            if lift and not previous_lift:
                low += model["lift_wait_min_seconds"]
                high += model["lift_wait_max_seconds"]
            previous_lift = lift
        if (low, high) != (case["model_time_min_seconds"], case["model_time_max_seconds"]):
            raise ValueError("{}: snapshot times disagree with M2 edge budgets".format(case_id))
    elif status == "insufficient_data":
        if path or case["model_time_min_seconds"] is not None or case["model_time_max_seconds"] is not None:
            raise ValueError("{}: insufficient data must have no path or known time".format(case_id))
    elif status == "same_room":
        if before["venue_id"] is None or before["venue_id"] != after["venue_id"]:
            raise ValueError("{}: same-room case requires matching known venue IDs".format(case_id))
        if case["model_time_min_seconds"] != 0 or case["model_time_max_seconds"] != 0:
            raise ValueError("{}: same-room movement must be zero".format(case_id))
    else:
        raise ValueError("{}: unknown route status {!r}".format(case_id, status))


def upsert(cursor, table, columns, keys, rows, json_columns=()):
    if not rows:
        return
    if table not in MANAGED_TABLES:
        raise ValueError("Unexpected managed table: {}".format(table))
    fields = ", ".join(columns)
    placeholders = ", ".join("%s::jsonb" if col in json_columns else "%s" for col in columns)
    updates = [col for col in columns if col not in keys]
    action = (
        "DO UPDATE SET " + ", ".join("{0} = EXCLUDED.{0}".format(col) for col in updates)
        if updates else "DO NOTHING"
    )
    query = "INSERT INTO cityu.{} ({}) VALUES ({}) ON CONFLICT ({}) {}".format(
        table, fields, placeholders, ", ".join(keys), action
    )
    cursor.executemany(query, rows)


def load_input(workbook_path, m2_dir):
    sources_doc = json.loads((m2_dir / "sources.yaml").read_text(encoding="utf-8-sig"))
    model = json.loads((m2_dir / "time_model.json").read_text(encoding="utf-8-sig"))
    demo = json.loads((m2_dir / "demo_cases.json").read_text(encoding="utf-8-sig"))
    csvs = {name: read_csv(m2_dir / name) for name in CSV_HEADERS}
    sources = {}
    for source in sources_doc["sources"]:
        unique_insert(sources, source["source_id"], source, "sources.yaml")
    workbook_sha = digest_file(workbook_path)
    if sources.get("SRC-004", {}).get("sha256") != workbook_sha:
        raise ValueError("Workbook SHA-256 does not match SRC-004 in sources.yaml.")
    if demo["model_id"] != model["model_id"]:
        raise ValueError("demo_cases.json and time_model.json refer to different models.")

    venues = {}
    venue_keys = {}
    for row in csvs["venues.csv"]:
        unique_insert(venues, row["venue_id"], row, "venues.csv")
        unique_insert(venue_keys, (row["building_code"], room_key(row["room_code_raw"])),
                      row["venue_id"], "venues.csv")
    for row in csvs["venue_aliases.csv"]:
        key = (row["building_code"], room_key(row["room_code_raw"]))
        if row["room_code_canonical"] != key[1] or venue_keys.get(key) != row["venue_id"]:
            raise ValueError("venue_aliases.csv: alias does not match the venue catalogue: {}".format(row))

    sections = {}
    courses = {}
    meetings = {}
    workbook_cases = {}
    book = openpyxl.load_workbook(workbook_path, read_only=True, data_only=False)
    try:
        for line, row in sheet_rows(book, "课程节次"):
            loc = "课程节次 row {}".format(line)
            code, name, unit, crn, section_code, programs = [
                require_text(value, loc).strip() for value in row
            ]
            course = (code, name, unit)
            if code in courses and courses[code] != course:
                raise ValueError("{}: inconsistent course name or unit for {}".format(loc, code))
            courses[code] = course
            program_list = [part.strip() for part in programs.split(",")]
            if any(not p for p in program_list) or len(set(program_list)) != len(program_list):
                raise ValueError("{}: invalid program list".format(loc))
            record = {
                "section_id": "SEC-SRC004-" + crn, "course_code": code, "crn": crn,
                "section_code": section_code, "programs": program_list,
                "source_locator": "课程节次!A{}:F{}".format(line, line),
            }
            unique_insert(sections, crn, record, loc)

        for line, row in sheet_rows(book, "上课安排"):
            loc = "上课安排 row {}".format(line)
            mid, code, crn, section_code, day, start_date, end_date, start, end, building, room, floor = row
            mid, code, crn, section_code, day, building = [
                require_text(value, loc).strip() for value in (mid, code, crn, section_code, day, building)
            ]
            room = require_text(room, loc)
            floor = require_text(floor, loc)
            section = sections.get(crn)
            if not section or (section["course_code"], section["section_code"]) != (code, section_code):
                raise ValueError("{}: no matching course, CRN and section".format(loc))
            if day not in DAY_CODES:
                raise ValueError("{}: unknown weekday {!r}".format(loc, day))
            venue_id = venue_keys.get((building, room_key(room)))
            if venue_id and floor_key(floor) != floor_key(venues[venue_id]["floor_label"]):
                raise ValueError("{}: workbook and venue floor disagree".format(loc))
            record = {
                "meeting_id": mid, "section_id": section["section_id"], "course_code": code,
                "crn": crn, "section_code": section_code, "weekday": DAY_CODES[day], "day": day,
                "start_date": as_date(start_date, loc), "end_date": as_date(end_date, loc),
                "start_time": as_time(start, loc), "end_time": as_time(end, loc),
                "building": building, "room": room, "floor": floor, "venue_id": venue_id,
                "source_locator": "上课安排!A{}:L{}".format(line, line),
            }
            unique_insert(meetings, mid, record, loc)

        for line, row in sheet_rows(book, "赶课案例"):
            loc = "赶课案例 row {}".format(line)
            cid = require_text(row[0], loc).strip()
            before, after = meetings.get(row[19]), meetings.get(row[20])
            if not before or not after:
                raise ValueError("{}: missing meeting referenced by case".format(loc))
            for record, pos in ((before, 5), (after, 12)):
                expected = (
                    record["course_code"], record["crn"], record["section_code"],
                    record["start_time"], record["end_time"],
                )
                if tuple(row[pos:pos + 5]) != expected:
                    raise ValueError("{}: case and meeting course/time fields disagree".format(loc))
                displayed_location = require_text(row[pos + 5], loc).strip()
                if displayed_location != "{} {}".format(record["building"], record["room"].strip()):
                    raise ValueError("{}: case and meeting location disagree".format(loc))
                if floor_key(row[pos + 6]) != floor_key(record["floor"]):
                    raise ValueError("{}: case and meeting floor disagree".format(loc))
            if row[4] != before["day"] or row[4] != after["day"]:
                raise ValueError("{}: case weekday differs from meetings".format(loc))
            overlap_start = max(before["start_date"], after["start_date"])
            overlap_end = min(before["end_date"], after["end_date"])
            first_day = overlap_start + dt.timedelta(days=(before["weekday"] - overlap_start.isoweekday()) % 7)
            if first_day > overlap_end:
                raise ValueError("{}: meetings do not share an active weekday".format(loc))
            unique_insert(workbook_cases, cid, {
                "scenario_id": cid, "scenario_type": require_text(row[2], loc),
                "from_meeting_id": before["meeting_id"], "to_meeting_id": after["meeting_id"],
                "source_locator": "赶课案例!A{}:U{}; demo_cases.json:{}".format(line, line, cid),
            }, loc)
    finally:
        book.close()

    edge_pairs = {}
    for edge in csvs["route_edges.csv"]:
        unique_insert(edge_pairs, (edge["from_node_id"], edge["to_node_id"]), edge, "route_edges.csv")
    snapshots = {}
    for case in demo["cases"]:
        cid = case["case_id"]
        unique_insert(snapshots, cid, case, "demo_cases.json")
        original = workbook_cases.get(cid)
        if original is None:
            raise ValueError("{}: M2 snapshot has no workbook case".format(cid))
        validate_case_snapshot(case, meetings[original["from_meeting_id"]],
                               meetings[original["to_meeting_id"]], edge_pairs, model)
    if set(snapshots) != set(workbook_cases):
        raise ValueError("The workbook and M2 snapshot contain different case IDs.")
    return {
        "sources": sources, "csvs": csvs, "model": model, "courses": courses,
        "sections": sections, "meetings": meetings, "cases": workbook_cases,
        "snapshots": snapshots, "workbook_sha": workbook_sha,
        "input_sha": input_digest(workbook_path, m2_dir),
    }


def import_batch(data):
    conn = connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT pg_advisory_xact_lock(hashtext('cityu:m3:import'))")
        cur.execute("SELECT input_sha256 FROM cityu.data_batches WHERE batch_id = %s FOR UPDATE", (BATCH_ID,))
        existing = cur.fetchone()
        if existing and existing[0] != data["input_sha"]:
            raise ValueError("Input files changed for this batch; use a fresh database or a reviewed migration.")
        if not existing:
            for table in MANAGED_TABLES:
                cur.execute("SELECT EXISTS (SELECT 1 FROM cityu.{} LIMIT 1)".format(table))
                if cur.fetchone()[0]:
                    raise ValueError("First import requires an empty cityu schema; {} has rows.".format(table))

        source_rows = []
        for s in data["sources"].values():
            source_rows.append((
                s["source_id"], s["title"], s.get("url"), s["source_type"], s.get("version"),
                s.get("accessed_on"), s.get("extracted_by"), s["verification_status"],
                s["reliability_notes"], json.dumps(s, ensure_ascii=False),
            ))
        upsert(cur, "sources", (
            "source_id", "title", "url", "source_type", "version", "accessed_on", "extracted_by",
            "verification_status", "reliability_notes", "metadata",
        ), ("source_id",), source_rows, ("metadata",))
        upsert(cur, "data_batches", ("batch_id", "kind", "source_id", "input_sha256", "workbook_sha256", "notes"),
               ("batch_id",), [(
                   BATCH_ID, "provided_workbook", "SRC-004", data["input_sha"], data["workbook_sha"],
                   "Supplied workbook; the academic term and original per-record timetable query dates are not recorded.",
               )])

        csvs = data["csvs"]
        places = csvs["venues.csv"] + csvs["route_nodes.csv"]
        buildings = sorted({row["building_code"] for row in places})
        floors = sorted({(row["building_code"], floor_key(row["floor_label"])) for row in places})
        upsert(cur, "buildings", ("building_code",), ("building_code",), [(b,) for b in buildings])
        upsert(cur, "floors", ("building_code", "floor_code"), ("building_code", "floor_code"), floors)
        upsert(cur, "time_models", ("model_id", "configuration"), ("model_id",), [(
            data["model"]["model_id"], json.dumps(data["model"], ensure_ascii=False),
        )], ("configuration",))

        def split_source_rows(rows, id_column, required=True):
            primary = []
            additional = []
            for row in rows:
                ids = source_ids(row["source_id"])
                if required and not ids:
                    raise ValueError("{}: no source".format(row[id_column]))
                primary.append(ids[0] if ids else None)
                additional.extend((row[id_column], source_id) for source_id in ids[1:])
            return primary, additional

        venue_rows = csvs["venues.csv"]
        primaries, extras = split_source_rows(venue_rows, "venue_id")
        upsert(cur, "venues", (
            "venue_id", "building_code", "room_code_raw", "floor_label_raw", "venue_name",
            "venue_type", "primary_source_id", "source_locator", "verified_on", "notes",
        ), ("venue_id",), [
            (r["venue_id"], r["building_code"], r["room_code_raw"], r["floor_label"],
             nullable(r["venue_name"]), r["venue_type"], source, r["source_locator"],
             r["verified_on"], nullable(r["notes"]))
            for r, source in zip(venue_rows, primaries)
        ])
        upsert(cur, "venue_additional_sources", ("venue_id", "source_id"), ("venue_id", "source_id"), extras)
        upsert(cur, "venue_aliases", (
            "building_code", "room_code_raw", "room_code_canonical", "venue_id", "rule", "source_id", "notes",
        ), ("building_code", "room_code_raw"), [
            (r["building_code"], r["room_code_raw"], r["room_code_canonical"], r["venue_id"],
             r["rule"], r["source_id"], nullable(r["notes"])) for r in csvs["venue_aliases.csv"]
        ])

        nodes = csvs["route_nodes.csv"]
        primaries, extras = split_source_rows(nodes, "node_id")
        upsert(cur, "route_nodes", (
            "node_id", "node_name", "node_type", "building_code", "floor_label_raw", "venue_id",
            "primary_source_id", "source_locator", "evidence_status", "verified_on", "notes",
        ), ("node_id",), [
            (r["node_id"], r["node_name"], r["node_type"], r["building_code"], r["floor_label"],
             nullable(r["venue_id"]), source, r["source_locator"], r["evidence_status"],
             r["verified_on"], nullable(r["notes"])) for r, source in zip(nodes, primaries)
        ])
        upsert(cur, "node_additional_sources", ("node_id", "source_id"), ("node_id", "source_id"), extras)

        edges = csvs["route_edges.csv"]
        primaries, extras = split_source_rows(edges, "edge_id")
        step_values = {"true": True, "false": False, "unknown": None}
        for r in edges:
            if r["has_steps"] not in step_values:
                raise ValueError("{}: invalid has_steps value".format(r["edge_id"]))
        upsert(cur, "route_edges", (
            "edge_id", "from_node_id", "to_node_id", "edge_type", "has_steps", "evidence_status",
            "primary_source_id", "source_locator", "time_model_id", "time_min_seconds",
            "time_max_seconds", "time_basis", "verified_on", "notes",
        ), ("edge_id",), [
            (r["edge_id"], r["from_node_id"], r["to_node_id"], r["edge_type"],
             step_values[r["has_steps"]], r["evidence_status"], source, r["source_locator"],
             data["model"]["model_id"] if r["time_min_seconds"] or r["time_max_seconds"] else None,
             int(r["time_min_seconds"]) if r["time_min_seconds"] else None,
             int(r["time_max_seconds"]) if r["time_max_seconds"] else None,
             nullable(r["time_basis"]), r["verified_on"], nullable(r["notes"]))
            for r, source in zip(edges, primaries)
        ])
        upsert(cur, "edge_additional_sources", ("edge_id", "source_id"), ("edge_id", "source_id"), extras)

        gaps = csvs["coverage_gaps.csv"]
        primaries, extras = split_source_rows(gaps, "gap_id", required=False)
        upsert(cur, "coverage_gaps", (
            "gap_id", "related_venue_id", "related_node_id", "related_edge_id", "gap_type",
            "description", "impact", "primary_source_id", "source_locator", "next_action", "status", "updated_on",
        ), ("gap_id",), [
            (r["gap_id"], nullable(r["related_venue_id"]), nullable(r["related_node_id"]),
             nullable(r["related_edge_id"]), r["gap_type"], r["description"], r["impact"],
             source, r["source_locator"], r["next_action"], r["status"], r["updated_on"])
            for r, source in zip(gaps, primaries)
        ])
        upsert(cur, "gap_additional_sources", ("gap_id", "source_id"), ("gap_id", "source_id"), extras)

        upsert(cur, "courses", ("course_code", "course_name", "offering_unit"),
               ("course_code",), list(data["courses"].values()))
        sections = list(data["sections"].values())
        upsert(cur, "sections", (
            "section_id", "batch_id", "course_code", "term_id", "crn", "section_code", "source_locator",
        ), ("section_id",), [
            (s["section_id"], BATCH_ID, s["course_code"], None, s["crn"], s["section_code"], s["source_locator"])
            for s in sections
        ])
        programs = sorted({program for s in sections for program in s["programs"]})
        upsert(cur, "programs", ("program_code",), ("program_code",), [(p,) for p in programs])
        upsert(cur, "section_programs", ("section_id", "program_code"), ("section_id", "program_code"), [
            (s["section_id"], p) for s in sections for p in s["programs"]
        ])
        meetings = list(data["meetings"].values())
        upsert(cur, "meetings", (
            "meeting_id", "section_id", "weekday", "start_date", "end_date", "start_time",
            "end_time", "raw_building_code", "raw_room_code", "raw_floor_label", "venue_id", "source_locator",
        ), ("meeting_id",), [
            (m["meeting_id"], m["section_id"], m["weekday"], m["start_date"], m["end_date"],
             m["start_time"], m["end_time"], m["building"], m["room"], m["floor"], m["venue_id"],
             m["source_locator"]) for m in meetings
        ])

        cases = list(data["cases"].values())
        upsert(cur, "demo_schedules", ("schedule_id", "schedule_label", "origin", "source_id", "source_locator"),
               ("schedule_id",), [
                   ("CASE-" + c["scenario_id"], "Hypothetical case " + c["scenario_id"],
                    "curated_case", "SRC-004", c["source_locator"]) for c in cases
               ])
        upsert(cur, "schedule_items", ("schedule_id", "item_no", "meeting_id"), ("schedule_id", "item_no"), [
            ("CASE-" + c["scenario_id"], item_no, mid)
            for c in cases for item_no, mid in ((1, c["from_meeting_id"]), (2, c["to_meeting_id"]))
        ])
        upsert(cur, "test_scenarios", (
            "scenario_id", "schedule_id", "origin", "scenario_type", "from_meeting_id", "to_meeting_id",
            "source_id", "source_locator", "model_id", "expected_result",
        ), ("scenario_id",), [
            (c["scenario_id"], "CASE-" + c["scenario_id"], "curated_case", c["scenario_type"],
             c["from_meeting_id"], c["to_meeting_id"], "SRC-004", c["source_locator"],
             data["model"]["model_id"], json.dumps(data["snapshots"][c["scenario_id"]], ensure_ascii=False))
            for c in cases
        ], ("expected_result",))
        conn.commit()
        print("Imported {} sources, {} venues, {} nodes, {} edges, {} courses, {} sections, "
              "{} meetings and {} hypothetical cases.".format(
                  len(data["sources"]), len(venue_rows), len(nodes), len(edges), len(data["courses"]),
                  len(sections), len(meetings), len(cases)))
        for meeting in meetings:
            if meeting["venue_id"] is None:
                print("Unmapped meeting retained: {} {} {} (venue_id is NULL)".format(
                    meeting["meeting_id"], meeting["building"], meeting["room"]), file=sys.stderr)
        print("The workbook does not record an academic term or original per-record query dates.")
    except (ValueError, KeyError, OSError, pg8000.dbapi.Error):
        conn.rollback()
        raise
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbook", type=Path, default=DEFAULT_WORKBOOK)
    parser.add_argument("--m2-dir", type=Path, default=DEFAULT_M2_DIR)
    args = parser.parse_args()
    try:
        import_batch(load_input(args.workbook, args.m2_dir))
    except (ValueError, KeyError, OSError, pg8000.dbapi.Error) as exc:
        print("Import failed; any started transaction was rolled back: {}".format(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
