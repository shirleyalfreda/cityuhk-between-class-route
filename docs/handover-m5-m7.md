# M4 交接与后续分工（M5 / M6 / M7，以及 M4 剩余项）

日期基准：11.25。接口契约以 `docs/api.md` 与 `http://127.0.0.1:8000/docs` 为准；接口冻结后只增字段不改字段。

11.27 更新：M3 文件已展开到仓库目录，M4 的场地引用搜索已修复。旧版快照偏差已核对，当前状态与时间区间一致；参见 `docs/api.md` 第 6 节。下文保留原分工与时间目标。

## 0. 现在就能用的东西
- `uvicorn backend.app.main:app --reload --port 8000` 启动后：`/api/health`、`/api/venues`、`/api/venues/{ref}`、`/api/route`、`/api/routes/batch`。
- `data/demo_cases.json` 30 个案例可直接作为前端演示与测试的输入（`from_venue_id`、`to_venue_id`、`gap_minutes`）。
- 当前 30 个案例可用于前端状态与时间区间演示；C016 允许等代价替代路径。

## 1. M5（前端）—— 11.27 首个可用页面，11.30 功能冻结
**目标**：让用户输入/选择两门课的教室与课间分钟数，看到三种返回状态与时间区间。

任务（按优先级）：
1. 场地选择组件：调用 `GET /api/venues?q=` 做搜索（支持输入 `LI-1503` 这类文本），展示 `display_name`（含楼+房号）与 `building_code`；避免只凭房号匹配造成跨楼歧义。
2. 路线卡片：读取 `route_status`，严格按三态显示：
   - `candidate_path`：标题“候选路线（连接及通行状态未完全确认）”；时间显示为区间 `min–max 秒`（建议同时给出“约 X–Y 分钟”）；`gap_minutes` 有值时显示 `simulation_assessment` 徽标（充足 / 不确定 / 不足），并注明“已含安全余量 B 秒”。
   - `insufficient_data`：显示 `message` + `reason` 的中文映射；**禁止**出现“无法到达”、“0 分钟”。
   - `same_room`：显示“同一教室”，注明不等于已核验无障碍。
3. 模式切换：`ordinary` / `step_free_candidate` / `step_free_confirmed`；`step_free_status=unconfirmed_candidate` 时必须显示“未确认”标签；`confirmed` 模式在当前数据下会返回 `insufficient_data` + `ordinary_alternative`，此时提示“排除已知楼梯后无候选，但存在普通候选 X–Y 秒（含 N 段已知台阶）”。
4. 分段列表：按 `legs` 渲染 `from_node_name → to_node_name`，每段显示 `edge_type`、`has_steps`、`evidence_status` 图标；`lift_wait_applied=true` 的段显示“含候梯”。
5. 来源与免责声明：渲染 `disclaimers`，并显示 `legs[].source_id`（可链接到 `data/sources.yaml`）。
6. 批量预览（可选）：`POST /api/routes/batch` 一次评估多对教室（如当天全部相邻课次）。
7. 异常态：网络错误、`422`（参数）、`404`（场地）、`503`（启动中）各有文案；中文文案映射表建议放在一个常量文件，便于 M7 引用。

验收：能复现 C024（30–180 秒、gap 10 → 充足）、C028（同一教室）、任一 `insufficient_data` 案例与 `step_free_confirmed` 的替代提示；`npm run build` 无错误；页面不含任何“保证准时/确认无障碍”的表述。

## 2. M6（测试）—— 11.27 前跑通现有测试，11.30 完成正确性与性能测试
1. 在仓库根执行 `pytest -q`。路线与快照测试已在 11.27 运行通过；后续若出现新的失败，把日志贴回 issue 给 M4。PostgreSQL 联调可设置 `CITYU_TEST_DATABASE_DSN`，参见 `docs/m3/README.md`。
2. 边界用例（合成数据，放在 `tests/test_routing.py` 旁边或 `scripts/` 生成）：
   - `gap_minutes=0`、`gap` 恰等于上限+余量（边界取等）、区间跨过阈值 → 三态各一；
   - 起终点互换（有向图结果应不同）、场地无节点、未知场地、`ambiguous_room_code`；
   - `step_free_confirmed` 永远 `insufficient_data`（除非 M2 补充 official 边），`step_free_candidate` 中 unknown 边被保留且标记 unconfirmed。
3. 契约测试：用 `/openapi.json` 校验 `RouteOut` 字段集合与 `docs/api.md` 一致，防止后续改动悄悄破坏 M5。
4. 快照：当前 30 个案例的状态和时间区间已匹配；后续修改数据或算法时继续运行 `tests/test_snapshot.py`，保留等代价路径的合理弹性。
5. 性能：单次 `/api/route` p50/p95（预期 <10 ms）、批量 200 对耗时、冷启动（CSV 装载）时间；记录到 `docs/` 供 M7 写入报告。
6. 端到端（11.27 后）：M5 页面可用后，用 Playwright 或手工脚本走完“搜索→选课→切模式→看结果”。
7. 12.3 前按课程要求录制测试演示视频。

## 3. M7（报告）—— 11.28 初稿，12.2 完成初稿
可直接引用的材料：
- 算法与公式：`backend/README.md`「算法」一节 + `data/time_model.json`。
- 接口表与三态规则：`docs/api.md`。
- 数据来源与核验日期：`data/sources.yaml`、`data/field_dictionary.md`、`data/validation_report.json`。
- 限制与诚实表述：时间区间为未校准模拟、候选路线连接未确认、无实时电梯状态、快照偏差 5 例的处理方式。
需要向 M4 索取：M6 的测试结果与性能数据（12.1 前）、`/docs` 截图、一张“CSV → Dataset → 状态 Dijkstra → 三态评估”的流程图（M4 可在 12.1 前提供 mermaid 版本）。

## 4. M4 剩余项（本分支之后）
1. **课程 API**（`/api/courses`、`/api/schedule`）：依赖 M3 的课程表 schema 与导入；契约见 M3 11.24 定稿。
2. **PostgreSQL 仓储联调**：`backend/app/repository/postgres_repository.py` 按 `field_dictionary.md` 表名编写，M3 导入跑通后切换 `ROUTE_DATA_SOURCE=postgres` 并跑测试。
3. **快照偏差**：与 M2 确认后要么更新 `demo_cases.json`，要么修正边表，并更新测试中的偏差集合。
4. **预算审计**：`/api/health.budget_audit.mismatches` 非空时通知 M2 同步边预算。
5. 12.1 前给 M7 流程图与性能数据。
