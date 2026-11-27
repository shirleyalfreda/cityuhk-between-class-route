# M3 数据库交付物（已展开）

原始 `M3.zip` 已按项目目录展开。课程工作簿继续使用仓库根目录的 `课程节次.xlsx`；M2 场地、路网和来源继续使用 `data/`，不复制相同文件。原始压缩包仍可从合并提交 `3016367` 的历史中取得。

| 内容 | 当前路径 |
| --- | --- |
| 建表与索引、来源状态迁移 | `database/1.sql`、`database/2.sql`、`database/3.sql` |
| 课程与路网导入 | `scripts/写入数据脚本.py`、`scripts/数据库连接脚本.py` |
| 查询及性能脚本 | `database/queries/`、`database/generate_synthetic.sql`、`scripts/run_explain.py` |
| 解析、约束和查询验证 | `tests/test_import_parser.py`、`tests/verify_database.py`、`tests/verify_queries.py` |
| ER 图、历史验证记录与性能材料 | `docs/m3/` |

`README-database-handover.md` 和 `README-queries-handover.md` 保留 M3 原交接文字，其中的旧目录与 PowerShell 路径属于打包前布局；运行本仓库时以本页路径为准。

## 从空 PostgreSQL 数据库运行

以下示例在仓库根目录执行。需要 PostgreSQL 14+、Python 3.9+，以及可创建本地测试库的角色。将 `cityuhk_demo` 和 `PGUSER` 换成自己的值；密码通过当前终端环境或安全凭据管理提供，不写入仓库。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt -r database/requirements.txt
createdb cityuhk_demo
psql -X -v ON_ERROR_STOP=1 -d cityuhk_demo -f database/1.sql
psql -X -v ON_ERROR_STOP=1 -d cityuhk_demo -f database/2.sql
psql -X -v ON_ERROR_STOP=1 -d cityuhk_demo -f database/3.sql
PGDATABASE=cityuhk_demo PGUSER="$USER" .venv/bin/python scripts/写入数据脚本.py
PGDATABASE=cityuhk_demo PGUSER="$USER" .venv/bin/python tests/verify_database.py
PGDATABASE=cityuhk_demo PGUSER="$USER" .venv/bin/python tests/verify_queries.py
```

导入器默认读取根目录工作簿与 `data/`；可通过 `M3_WORKBOOK`、`M3_M2_DIR` 覆盖。`1.sql`、`2.sql`、`3.sql` 应各在新数据库执行一次。`3.sql` 将 `indexed_only` 加入来源核对状态约束，以便保留新版来源登记的原始状态。`verify_database.py` 在测试事务中检查失败回滚，并验证重复导入不改变数据；请使用独立的测试库。

路线后端默认直接读 CSV。需要切换到已导入的 PostgreSQL 时设置 `ROUTE_DATA_SOURCE=postgres`、`ROUTE_POSTGRES_DSN`，默认 schema 为 `cityu`。可设置 `CITYU_TEST_DATABASE_DSN` 后运行 `pytest -q`，核对 30 个演示案例的 CSV 与 PostgreSQL 结果一致。数据库中的课程节次尚未通过 `/api/courses` 暴露给前端。

课程工作簿包含 25 门课、40 个 section、47 条周期上课安排及 30 个假设赶课案例。它未记录学期及逐条原始查询日期或 URL，不能描述为已逐条独立核实的官方课表。未映射的 `ICP UG-101` 原样保留，不生成路网连接。
