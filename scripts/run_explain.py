"""Capture real EXPLAIN ANALYZE plans for one isolated dataset and index phase."""

import argparse
import datetime
import json
import os
import platform
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for scripts in (ROOT / "scripts", ROOT.parent / "01-database-import" / "scripts"):
    if (scripts / "数据库连接脚本.py").is_file():
        sys.path.insert(0, str(scripts))
        break
else:
    raise RuntimeError("Cannot locate scripts/数据库连接脚本.py from task 1.")

from 数据库连接脚本 import connect

QUERIES = (
    "01_consecutive_courses.sql", "02_tight_cross_building.sql",
    "03_meetings_by_location.sql", "04_route_edges_and_evidence.sql",
)
SYNTHETIC_REPLACEMENTS = {
    "01_consecutive_courses.sql": [("'CASE-C007'", "'SYN-SCHED-00000001'")],
    "02_tight_cross_building.sql": [("'curated_case'", "'synthetic_benchmark'")],
    "03_meetings_by_location.sql": [("'LI'", "'SYNB01'"), ("'1503'", "'SYN-R0000001'")],
    "04_route_edges_and_evidence.sql": [("'NODE-0001'", "'SYN-N0000001'")],
}
INDEXES = {
    "idx_meetings_weekday_start", "idx_meetings_location", "idx_schedule_items_meeting",
    "idx_demo_schedules_origin", "idx_route_edges_from",
}
TABLES = (
    "sources", "buildings", "floors", "venues", "route_nodes", "route_edges", "courses",
    "sections", "meetings", "demo_schedules", "schedule_items", "test_scenarios",
)


def prepare_query(name, dataset):
    query = (ROOT / "database" / "queries" / name).read_text(encoding="utf-8")
    if dataset == "synthetic":
        for old, new in SYNTHETIC_REPLACEMENTS[name]:
            if query.count(old) != 1:
                raise ValueError("{}: expected exactly one occurrence of {}".format(name, old))
            query = query.replace(old, new)
    return query


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=("real", "synthetic"), required=True)
    parser.add_argument("--phase", choices=("before-index", "indexed"), required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    if args.dataset == "real" and args.phase != "indexed":
        parser.error("The provided real sample is recorded only with the indexes applied.")
    queries = QUERIES + (("06_cross_building_case_snapshots.sql",) if args.dataset == "real" else ())
    names = [name.replace(".sql", ".txt") for name in queries] + ["metadata.json"]
    existing = [str(args.output_dir / name) for name in names if (args.output_dir / name).exists()]
    if existing and not args.overwrite:
        raise FileExistsError("Output already exists; choose a different directory or pass --overwrite: {}".format(existing))

    conn = connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT kind FROM cityu.data_batches")
        actual = {row[0] for row in cur.fetchall()}
        expected = {"provided_workbook" if args.dataset == "real" else "synthetic_benchmark"}
        if actual != expected:
            raise ValueError("Database batch types {} do not match {}.".format(sorted(actual), sorted(expected)))
        cur.execute("SELECT indexname FROM pg_indexes WHERE schemaname='cityu'")
        present = {row[0] for row in cur.fetchall()} & INDEXES
        if args.phase == "before-index" and present:
            raise ValueError("Some measured indexes are already present: {}".format(sorted(present)))
        if args.phase == "indexed" and present != INDEXES:
            raise ValueError("Measured indexes are missing: {}".format(sorted(INDEXES - present)))

        for table in TABLES:
            cur.execute("ANALYZE cityu." + table)
        conn.commit()
        cur.execute("SELECT version(), current_database(), pg_database_size(current_database())")
        version, database, database_bytes = cur.fetchone()
        settings = {}
        for setting in (
            "shared_buffers", "effective_cache_size", "work_mem", "maintenance_work_mem",
            "max_parallel_workers_per_gather", "random_page_cost", "seq_page_cost", "jit",
            "track_io_timing",
        ):
            cur.execute("SHOW " + setting)
            settings[setting] = cur.fetchone()[0]
        counts = {}
        for table in TABLES:
            cur.execute("SELECT count(*) FROM cityu." + table)
            counts[table] = cur.fetchone()[0]
        metadata = {
            "captured_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "dataset": args.dataset, "phase": args.phase, "postgresql_version": version,
            "database": database, "database_size_bytes": database_bytes, "table_rows": counts,
            "settings": settings, "operating_system": platform.platform(),
            "processor": platform.processor(), "logical_cpus": os.cpu_count(),
            "method": "ANALYZE tables; execute each SELECT once as warm-up; capture one "
                      "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT); no forced planner settings.",
            "limitations": "Single warm-cache observation, not a statistical latency benchmark. "
                           "Synthetic data is not a real timetable or campus route.",
        }
        files = {}
        for name in queries:
            sql = prepare_query(name, args.dataset)
            cur.execute(sql)
            columns = [description[0] for description in cur.description]
            rows = cur.fetchall()
            sample = [dict(zip(columns, row)) for row in rows[:3]]
            cur.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)\n" + sql)
            plan = "\n".join(row[0] for row in cur.fetchall())
            times = dict(re.findall(r"(Planning|Execution) Time: ([0-9.]+) ms", plan))
            if set(times) != {"Planning", "Execution"}:
                raise ValueError("EXPLAIN did not return real timing lines for {}".format(name))
            text = (
                "Dataset: {}\nIndex phase: {}\nReturned rows during warm-up: {}\n"
                "First up to 3 rows (JSON):\n{}\n\nSQL actually executed:\n{}\n"
                "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT):\n{}\n"
            ).format(args.dataset, args.phase, len(rows), json.dumps(
                sample, ensure_ascii=False, indent=2, default=str
            ), sql, plan)
            files[name.replace(".sql", ".txt")] = text
        args.output_dir.mkdir(parents=True, exist_ok=True)
        for name, text in files.items():
            (args.output_dir / name).write_text(text, encoding="utf-8")
        (args.output_dir / "metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print("Captured {} PostgreSQL plans for {} in {}".format(len(queries), args.dataset, args.output_dir))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
