"""Exercise the sample queries, including synthetic edge cases, without persisting them."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
for scripts in (ROOT / "scripts", ROOT.parent / "01-database-import" / "scripts"):
    if (scripts / "数据库连接脚本.py").is_file():
        sys.path.insert(0, str(scripts))
        break
else:
    raise RuntimeError("Cannot locate scripts/数据库连接脚本.py from task 1.")

from 数据库连接脚本 import connect


def query(name):
    return (ROOT / "database" / "queries" / name).read_text(encoding="utf-8")


def main():
    conn = connect()
    try:
        cur = conn.cursor()
        cur.execute(query("01_consecutive_courses.sql"))
        row = cur.fetchone()
        if not row or row[1] != "M028" or row[6] != "M012" or row[-2:] != [600, "positive_gap"]:
            raise AssertionError("C007 should return M028 -> M012 with a 10-minute gap: {!r}".format(row))

        cur.execute(query("03_meetings_by_location.sql").replace("'LI'", "'ICP'").replace("'1503'", "'UG-101'"))
        rows = cur.fetchall()
        if len(rows) != 1 or rows[0][0] != "M021" or rows[0][13] is not None:
            raise AssertionError("ICP UG-101 must be searchable and unmapped: {!r}".format(rows))

        cur.execute(query("04_route_edges_and_evidence.sql"))
        rows = cur.fetchall()
        if not rows or "unknown" not in {row[4] for row in rows}:
            raise AssertionError("The evidence query must retain unknown step status.")

        cur.execute(query("06_cross_building_case_snapshots.sql"))
        snapshots = {row[0]: row for row in cur.fetchall()}
        case = snapshots.get("C007")
        if not case or case[7] != 600 or case[9:14] != [
            "candidate_path", 515, 2750, 120, "insufficient_under_assumptions"
        ]:
            raise AssertionError("C007 must retain the documented, uncalibrated M2 snapshot.")
        if snapshots["C009"][9:12] != ["insufficient_data", None, None]:
            raise AssertionError("A missing route must retain NULL travel-time estimates.")

        for label, second_start, expected in (("ZERO", "10:00", 0), ("OVERLAP", "09:45", -900)):
            schedule = "TEST-" + label
            cur.execute(
                "INSERT INTO cityu.demo_schedules(schedule_id,schedule_label,origin) "
                "VALUES (%s,%s,'synthetic_test')", (schedule, "Synthetic " + label)
            )
            for item_no, start, end, building, room in (
                (1, "09:00", "10:00", "LI", "1503"),
                (2, second_start, "11:00", "YEUNG", "LT-2"),
            ):
                cur.execute(
                    """INSERT INTO cityu.schedule_items
                       (schedule_id,item_no,manual_weekday,manual_start_date,manual_end_date,
                        manual_start_time,manual_end_time,manual_building_code,manual_room_code)
                       VALUES (%s,%s,3,DATE '2026-10-21',DATE '2026-10-21',%s,%s,%s,%s)""",
                    (schedule, item_no, start, end, building, room),
                )
            cur.execute(query("01_consecutive_courses.sql").replace("'CASE-C007'", "'" + schedule + "'"))
            result = cur.fetchone()
            if not result or result[-2] != expected:
                raise AssertionError("{} gap was not calculated correctly: {!r}".format(label, result))
        cur.execute(query("02_tight_cross_building.sql").replace("'curated_case'", "'synthetic_test'"))
        rows = cur.fetchall()
        if {row[0] for row in rows} != {"TEST-ZERO", "TEST-OVERLAP"}:
            raise AssertionError("Cross-building query missed synthetic zero/overlap cases.")

        cur.execute(query("01_consecutive_courses.sql").replace(
            "DATE '2026-10-21'", "DATE '2026-10-22'"
        ))
        if cur.fetchall():
            raise AssertionError("Meetings outside their weekday must not be returned.")
        print("PASS: C007 and insufficient-data snapshots, ICP, edge evidence, zero/overlap and dates")
        print("Synthetic test schedules are rolled back.")
    finally:
        conn.rollback()
        conn.close()


if __name__ == "__main__":
    main()
