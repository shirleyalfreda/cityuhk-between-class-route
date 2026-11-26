"""Verify constraints, transactional rollback, and repeat-import consistency."""

import copy
import sys
from pathlib import Path

import pg8000.dbapi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import 写入数据脚本 as import_data
from 数据库连接脚本 import connect


def snapshot():
    conn = connect()
    try:
        cur = conn.cursor()
        result = {}
        for table in import_data.MANAGED_TABLES:
            cur.execute(
                "SELECT count(*), md5(coalesce(string_agg(to_jsonb(t)::text, E'\\n' "
                "ORDER BY to_jsonb(t)::text), '')) FROM cityu.{} AS t".format(table)
            )
            result[table] = tuple(cur.fetchone())
        return result
    finally:
        conn.close()


def check_expected_sqlstate(cursor, label, query, sqlstate):
    cursor.execute("SAVEPOINT invalid_input")
    try:
        cursor.execute(query)
    except pg8000.dbapi.DatabaseError as exc:
        cursor.execute("ROLLBACK TO SAVEPOINT invalid_input")
        error = exc.args[0] if exc.args and isinstance(exc.args[0], dict) else {}
        if error.get("C") != sqlstate:
            raise AssertionError("{}: expected SQLSTATE {}, got {!r}".format(label, sqlstate, exc)) from exc
    else:
        cursor.execute("ROLLBACK TO SAVEPOINT invalid_input")
        raise AssertionError("{}: invalid input was accepted".format(label))
    finally:
        cursor.execute("RELEASE SAVEPOINT invalid_input")
    print("PASS:", label, sqlstate)


def constraints():
    conn = connect()
    try:
        cur = conn.cursor()
        tests = [
            ("invalid class time",
             """INSERT INTO cityu.meetings
                (meeting_id,section_id,weekday,start_date,end_date,start_time,end_time,
                 raw_building_code,raw_room_code,raw_floor_label,venue_id,source_locator)
                SELECT 'TEST-INVALID-TIME',section_id,weekday,start_date,end_date,TIME '10:00',TIME '09:00',
                       raw_building_code,raw_room_code,raw_floor_label,venue_id,'test'
                FROM cityu.meetings WHERE meeting_id='M001'""", "23514"),
            ("invalid weekday",
             """INSERT INTO cityu.meetings
                (meeting_id,section_id,weekday,start_date,end_date,start_time,end_time,
                 raw_building_code,raw_room_code,raw_floor_label,venue_id,source_locator)
                SELECT 'TEST-INVALID-DAY',section_id,8,start_date,end_date,start_time,end_time,
                       raw_building_code,raw_room_code,raw_floor_label,venue_id,'test'
                FROM cityu.meetings WHERE meeting_id='M001'""", "23514"),
            ("invalid CRN",
             """INSERT INTO cityu.sections
                (section_id,batch_id,course_code,term_id,crn,section_code,source_locator)
                SELECT 'TEST-INVALID-CRN',batch_id,course_code,NULL,'not-a-crn','T01','test'
                FROM cityu.sections WHERE crn='15441'""", "23514"),
            ("mismatched venue",
             "UPDATE cityu.meetings SET venue_id='VEN-0014' WHERE meeting_id='M001'", "23503"),
            ("missing edge source",
             "UPDATE cityu.route_edges SET primary_source_id='NONEXISTENT' WHERE edge_id='EDGE-0001'", "23503"),
            ("inverted edge estimate",
             "UPDATE cityu.route_edges SET time_max_seconds=time_min_seconds-1 WHERE edge_id='EDGE-0001'", "23514"),
            ("meeting plus manual item",
             """INSERT INTO cityu.schedule_items(schedule_id,item_no,meeting_id,manual_weekday)
                VALUES ('CASE-C007',99,'M028',3)""", "23514"),
            ("duplicate CRN within batch",
             """INSERT INTO cityu.sections
                (section_id,batch_id,course_code,term_id,crn,section_code,source_locator)
                SELECT 'TEST-DUPLICATE-CRN',batch_id,course_code,NULL,crn,section_code,'test'
                FROM cityu.sections WHERE crn='15441'""", "23505"),
        ]
        for label, query, state in tests:
            check_expected_sqlstate(cur, label, query, state)
        cur.execute(
            "SELECT cityu.normalize_room(' LT-2 '), cityu.normalize_room('UG-101'), "
            "cityu.normalize_floor('Floor 15'), cityu.normalize_floor('4/F')"
        )
        if tuple(cur.fetchone()) != ("LT2", "UG-101", "15", "4"):
            raise AssertionError("Room or floor normalization is inconsistent.")
        cur.execute("SELECT has_steps FROM cityu.route_edges WHERE edge_id='EDGE-0001'")
        if cur.fetchone()[0] is not None:
            raise AssertionError("Unknown step status was not preserved as NULL.")
        cur.execute("SELECT raw_building_code, raw_room_code, venue_id FROM cityu.meetings WHERE meeting_id='M021'")
        if tuple(cur.fetchone()) != ("ICP", "UG-101", None):
            raise AssertionError("The out-of-scope ICP meeting was not preserved as unmapped.")
        print("PASS: normalization, unknown steps and the unmapped ICP meeting")
    finally:
        conn.rollback()
        conn.close()


def main():
    data = import_data.load_input(import_data.DEFAULT_WORKBOOK, import_data.DEFAULT_M2_DIR)
    constraints()
    first = snapshot()
    import_data.import_batch(data)
    second = snapshot()
    if first != second:
        raise AssertionError("Repeat import changed tables: {}".format(
            [table for table in first if first[table] != second[table]]
        ))
    print("PASS: all managed table counts and row digests match after repeat import")

    invalid = copy.deepcopy(data)
    invalid["meetings"]["M001"]["end_time"] = invalid["meetings"]["M001"]["start_time"]
    try:
        import_data.import_batch(invalid)
    except pg8000.dbapi.DatabaseError as exc:
        error = exc.args[0] if exc.args and isinstance(exc.args[0], dict) else {}
        if error.get("C") != "23514":
            raise
    else:
        raise AssertionError("Invalid import unexpectedly succeeded.")
    if snapshot() != second:
        raise AssertionError("An invalid import changed persistent database contents.")
    print("PASS: invalid import rolled back all preceding writes")


if __name__ == "__main__":
    main()
