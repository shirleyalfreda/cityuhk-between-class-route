# Backend（M4：API / 数据库读取 / 路线算法）

FastAPI + NetworkX。读取 `data/*.csv` 与 `data/time_model.json`，提供场地检索与三种模式的课间路线估算。

## 目录
```
backend/
  requirements.txt
  app/
    config.py            环境变量配置（ROUTE_DATA_DIR / ROUTE_DATA_SOURCE / ROUTE_POSTGRES_DSN / CORS_ALLOW_ORIGINS）
    domain.py            Venue / VenueAlias / RouteNode / RouteEdge / TimeModel / Dataset（含索引与外键校验）
    parsing.py           CSV/JSON 行 -> 领域对象（CSV 与 PostgreSQL 仓储共用）
    repository/
      base (Protocol)    load() -> Dataset
      csv_repository.py  默认实现，读取 data/*.csv
      postgres_repository.py  ROUTE_DATA_SOURCE=postgres 时启用；读取 M3 的 cityu schema 并转换为与 CSV 相同的数据结构
    graph.py             NetworkX MultiDiGraph（节点/边属性与 CSV 一致）
    routing.py           状态空间 Dijkstra、lift 等候规则、三种模式、三态区间评估
    service.py           场地解析、路线编排、健康检查与预算审计
    schemas.py           pydantic 响应模型（OpenAPI 的来源）
    main.py              FastAPI 应用与端点
```

## 算法（M7 报告可直接引用）

**问题**：有向图 G=(V,E)，每条边 e 有预算区间 `[t_min(e), t_max(e)]`（来源：`route_edges.csv`，由 `time_model.json` 规则物化）。连续乘梯序列只计一次等候 `[w_min, w_max]`。目标：在满足模式约束的边集合上，找从 s 到 t 的路径，使**上限**最小；上限相同时下限更小者优先；再相同时边数更少者优先（`time_model.json` selection_policy）。

**状态空间 Dijkstra**：边的代价取决于“上一条边是否为 lift”，因此在状态 `(node, arrived_by_lift)` 上运行 Dijkstra。
- 状态数 2|V|；每条边松弛一次或两次。
- 松弛：对边 e=(u→v)，`wait = is_lift(e) and not arrived_by_lift`；
  `c_min = t_min(e) + (w_min if wait else 0)`，`c_max = t_max(e) + (w_max if wait else 0)`；
  新状态 `(v, is_lift(e))`，键为三元组 `(max, min, hops)` 字典序。
- 复杂度 O(E log V)；当前全图 205 条边，单次查询远低于 1 ms。
- `other`（复合段）边已含一次假设等候，不再叠加。
- 正确性说明：由于所有代价非负，首次弹出目标节点任一状态即为最优；回溯 `previous` 得到边序列后，用 `path_from_edges` 以同一 `cost_edges` 函数重算区间，保证返回值与分段显示自洽（测试中断言 `Σ legs == model_time`）。

**模式过滤**（`edge_allowed`）：
- `ordinary`：不过滤。
- `step_free_confirmed`：`has_steps == "false" and evidence_status == "official"`。
- `step_free_candidate`：`has_steps != "true" and edge_type ∉ {stairs, escalator}`（保留 unknown，但结果标记为 unconfirmed）。

**三态评估**（`assess_interval`）：见 `docs/api.md` 第 3 节表格。无 `gap_minutes` 时为 `null`。

## 数据读取与切换
默认 CSV：`CsvRouteRepository(data_dir)`。按 `docs/m3/README.md` 导入 M3 数据后，可切换为 PostgreSQL：
```
export ROUTE_DATA_SOURCE=postgres
export ROUTE_POSTGRES_DSN=postgresql://user@127.0.0.1:5432/cityuhk_demo
export ROUTE_POSTGRES_SCHEMA=cityu
pip install "psycopg[binary]>=3.1"
```
`ROUTE_POSTGRES_SCHEMA` 默认即为 `cityu`。`PostgresRouteRepository` 只替换四张表的来源；`time_model.json` 与 `sources.yaml` 仍从 `ROUTE_DATA_DIR` 读取（时间参数以该文件为唯一权威）。已用临时 PostgreSQL 库核对 30 个案例与 CSV 模式的状态、时间区间和路径一致。

新版 `data/sources.yaml` 含 `indexed_only` 状态，导入前须按顺序执行 `database/1.sql`、`database/2.sql`、`database/3.sql`。导入与启动命令见仓库根 `README.md`。启动后查看 `/api/health` 的 `loaded_from` 和数据数量；当前 PostgreSQL 仓储在启动时载入场地及路网，单次页面请求不会重新执行这些 SQL。

## 启动与测试
见根目录 README「Running the application」。`pytest` 在仓库根执行（`pytest.ini` 已把 `backend/` 加入 `pythonpath`）。

## 测试清单（M4 交付）
| 文件 | 内容 |
| --- | --- |
| `tests/test_routing.py` | lift 等候一次/分段两次、复合段不加等候、上限优先与并列回退、三模式过滤、有向性、区间评估三态 |
| `tests/test_api.py` | 健康检查、检索与排序、场地解析（ID/文本/404）、C024 数值、同一教室、资料不足（null 而非 0）、确认无台阶模式替代提示、参数校验、批量、OpenAPI |
| `tests/test_snapshot.py` | 30 个 demo 案例逐条回归；允许相同代价的不同路径 |
| `tests/test_postgres_integration.py` | 配置 `CITYU_TEST_DATABASE_DSN` 后核对 CSV 与 PostgreSQL 的 30 个案例 |

从仓库根目录运行 `pytest -q`。数据库专项验证见 `docs/m3/README.md`。
