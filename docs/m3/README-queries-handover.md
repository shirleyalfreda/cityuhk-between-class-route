# M3：查询、索引和性能材料

> 原始交接说明，目录路径为打包前布局。当前仓库的可运行命令见 [`README.md`](README.md)。

本目录依赖同级 `01-database-import` 中的 `cityu` schema、数据库连接脚本和导入数据。各示例是 PostgreSQL SQL；在本目录使用 `psql -X -v ON_ERROR_STOP=1 -f .\database\queries\文件名.sql` 运行，连接由标准 `PG*` 环境变量控制。先在任务 1 所建的数据库上执行本目录的 `database\2.sql` 一次；调整文件在仓库中的位置时，也应相应调整命令中的路径。

## 查询说明

| SQL                                    | 用途和口径                                                                 |
| -------------------------------------- | --------------------------------------------------------------------- |
| `01_consecutive_courses.sql`           | C007 假设课表在 2026-10-21 的按开始时间相邻课程、间隔秒数和重叠/零间隔状态。修改 `params` 可查其他课表和日期。 |
| `02_tight_cross_building.sql`          | 对同一日期的假设课表筛选跨楼且间隔不大于 15 分钟的相邻课，包含零间隔和重叠，最多显示 50 条。间隔不是步行时间。           |
| `03_meetings_by_location.sql`          | 按原始楼宇与规范房号查询课程；将参数改成 `ICP`、`UG-101` 可查到未映射的 M021。                     |
| `04_route_edges_and_evidence.sql`      | 查询指定节点的有向出边及所有已登记来源、出处和状态；`unknown` 不等于无台阶。                           |
| `05_data_coverage.sql`                 | 样本场地、课程、映射、路网来源状态和假设案例覆盖情况。来源已登记不等于连接已被官方确认。                          |
| `06_cross_building_case_snapshots.sql` | 对跨楼假设案例列出 M2 已保存的路径状态、估计区间、缓冲和模型下结论；这是旧快照而非实时计算。                      |

按星期和日期范围推算课程模式，不含假期或取消信息；排序中的“相邻”是所选课表中按开始时间相邻，不推断真实学生选课。路线计算和赶课可达性由 M4 实现；这里的查询不会把缺边解释为现实不可达，也不会把模型估计当实测。

## 索引与查询计划

`database\2.sql` 创建 `meetings(weekday, start_time, start_date, end_date)`、`meetings(raw_building_code, room_code_normalized, weekday, start_time, meeting_id)`、`schedule_items(meeting_id, schedule_id)` 的非空部分索引、`demo_schedules(origin, schedule_id)` 和 `route_edges(from_node_id, edge_id)`。前缀列对应星期、地点、选课引用、样本类别及有向出边；多列 B-tree 的后续列只有在前缀条件匹配时才有利。`sections(term_id, crn)` 和 `venues(building_code, room_code_normalized)` 已由唯一约束创建索引，不重复建索引。写入和存储开销、数据分布和统计信息都影响实际效果，是否使用索引以计划为准；真实小表顺序扫描是正常结果。

`docs\benchmark-results` 中按 `real` 和 `synthetic` 分开存放实际 PostgreSQL `EXPLAIN (ANALYZE, BUFFERS)` 及环境元数据；合成库另区分建索引前、后。`docs\性能记录.md` 解释规模、环境、方法与结果，不将不同机器或不同数据集的时间直接比较。
`docs\query-validation.txt` 保存真实样本及回滚的合成边界案例的实际验证输出。

## 重现：两个独立数据库

下面假设已按任务 1 的 README 安装 Python 依赖、设置连接环境，并已导入 `cityu_m3_real`。示例在**本目录**运行，虚拟环境和新采集结果位于交付文件夹之外；如任务 1 使用了其他虚拟环境，请调整 `$python`。已保存的历史计划不会被覆盖。

```powershell
$python = Join-Path $env:LOCALAPPDATA 'cityu-m3-venv\Scripts\python.exe'
$resultsRoot = Join-Path $env:LOCALAPPDATA 'cityu-m3-results'
$env:PGDATABASE = 'cityu_m3_real'
psql -X -v ON_ERROR_STOP=1 -f .\database\2.sql
if ($LASTEXITCODE -ne 0) { throw '真实样本索引迁移失败；若已执行过，请勿重复执行。' }
& $python -B .\tests\verify_queries.py
if ($LASTEXITCODE -ne 0) { throw '查询验证失败。' }
& $python -B .\scripts\run_explain.py --dataset real --phase indexed --output-dir "$resultsRoot\real"
if ($LASTEXITCODE -ne 0) { throw '真实样本计划采集失败。' }

$env:PGDATABASE = 'postgres'
createdb cityu_m3_synthetic
if ($LASTEXITCODE -ne 0) { throw '创建合成数据库失败；请检查权限和数据库是否已存在。' }
$env:PGDATABASE = 'cityu_m3_synthetic'
psql -X -v ON_ERROR_STOP=1 -f ..\01-database-import\database\1.sql
if ($LASTEXITCODE -ne 0) { throw '合成数据库建表失败。' }
psql -X -v ON_ERROR_STOP=1 -f .\database\generate_synthetic.sql
if ($LASTEXITCODE -ne 0) { throw '合成数据生成失败。' }
& $python -B .\scripts\run_explain.py --dataset synthetic --phase before-index --output-dir "$resultsRoot\synthetic-before"
if ($LASTEXITCODE -ne 0) { throw '合成样本索引前计划采集失败。' }
psql -X -v ON_ERROR_STOP=1 -f .\database\2.sql
if ($LASTEXITCODE -ne 0) { throw '合成样本索引迁移失败。' }
& $python -B .\scripts\run_explain.py --dataset synthetic --phase indexed --output-dir "$resultsRoot\synthetic-indexed"
if ($LASTEXITCODE -ne 0) { throw '合成样本索引后计划采集失败。' }
Remove-Item Env:\PGPASSWORD -ErrorAction SilentlyContinue
```

合成生成器只接受名称含 `synthetic` 或 `benchmark` 且业务表为空的数据库；不读取工作簿或 M2 场地/路网。固定生成 1,000 门虚构课程、100,000 个 section、100,000 条会议模式、2,000 个虚构场地、10,000 节点、100,000 有向边和 50,000 个假设课表。运行前预留足够磁盘空间；它不会清空已有数据，重复生成应使用另一个新数据库。

`run_explain.py` 检查数据批次类型和索引阶段，先更新统计信息、执行一次预热，再捕获四类核心查询的一次执行计划及最多三行样本；真实样本另捕获 `06` 的计划。不强制开启或关闭顺序扫描。计划文件包含 SQL、执行行数、缓冲区及实际规划/执行时间。采样单次且缓存已预热，不是稳定延迟分布；结果会随软硬件、配置和数据变化。
