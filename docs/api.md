# 路线 API 契约（M4 产出，v0.1）

基础路径：`http://127.0.0.1:8000/api`。交互式文档：`/docs`；OpenAPI JSON：`/openapi.json`。
所有响应字段名与 `data/demo_cases.json` 保持一致（`route_status`、`simulation_assessment`、`time_status`），方便与 M2 快照逐字段比对。

字段命名已由 M2 冻结（11.24），新增字段只增不改。

## 1. 三种返回状态（对应 data/README.md「运行结果应怎样显示」）

| `route_status` | 触发条件 | 时间字段 | 前端应如何显示 |
| --- | --- | --- | --- |
| `candidate_path` | 在所选模式下存在连续候选路径 | `model_time_min_seconds` / `model_time_max_seconds` 为整数区间 | “候选路线，连接及通行状态未完全确认”；时间标“按假设估算” |
| `insufficient_data` | 起终点无法解析 / 场地无路网节点 / 该模式下无连续路径 | 两项均为 `null` | “资料不足”；**不得**显示“无法到达”，不得填 0 分钟 |
| `same_room` | 起终点 `venue_id` 相同 | 均为 `0`，`buffer_seconds` 另计 | “同一教室”；不代表完成了无障碍核验 |

`reason`（仅 `insufficient_data`）：`unknown_from_venue` · `unknown_to_venue` · `no_route_node_for_from_venue` · `no_route_node_for_to_venue` · `no_path_under_mode` · `no_path_in_graph`。

## 2. 三种模式（`mode`）

| 模式 | 允许的边 | `step_free_status` |
| --- | --- | --- |
| `ordinary`（默认） | 全部 171 条有向边 | `not_assessed` |
| `step_free_confirmed` | 每条边须 **同时** `evidence_status=official` 且 `has_steps=false` | `confirmed`（当前数据集中**没有**满足条件的完整路线，实际会返回 `insufficient_data`） |
| `step_free_candidate` | 排除 `has_steps=true` 及 `stairs`/`escalator`，**保留 unknown** | `unconfirmed_candidate`（须显著标注“未知”，不能给出确认无障碍结论） |

`unknown` 永远不会被当成 `false`。

## 3. 端点

### `GET /api/health`
数据集计数、模型标识、`budget_audit`（CSV 边预算与 `time_model.json` 规则的一致性检查，`mismatches` 非空时提醒 M2 同步预算）。

### `GET /api/venues?q=&building=&limit=50&offset=0`
- `q`：对 `venue_id`、楼代码、房号、显示名做不区分大小写的子串匹配；若 `q` 能被精确解析（如 `LI-1503`），该场地排在首位。
- `building`：精确匹配楼代码（`LI` / `YEUNG` / `LAU` / `CMC` / `BOC`）。
- 返回 `{count, total, limit, offset, venues: VenueOut[]}`。

### `GET /api/venues/{reference}`
`reference` 可以是 `VEN-0071`，也可以是楼+房号文本：`LI-1503`、`LI 1503`、`lau 15-231`（见第 5 节解析规则）。找不到返回 `404`，`detail.reason` 说明原因。

### `GET /api/route`
| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `from` / `to` | 是 | 场地引用（同上） |
| `mode` | 否 | 见第 2 节，默认 `ordinary`；非法值返回 `422` |
| `gap_minutes` | 否 | 课间分钟数（≥0）。提供时计算 `simulation_assessment`；不提供则为 `null` |

示例：`GET /api/route?from=VEN-0071&to=VEN-0072&mode=ordinary&gap_minutes=10`

```json
{
  "route_status": "candidate_path",
  "mode": "ordinary",
  "step_free_status": "not_assessed",
  "reason": null,
  "message": "Candidate route found; ...",
  "from_endpoint": { "reference": "VEN-0071", "resolved": true, "resolution": "venue_id",
                     "venue": { "venue_id": "VEN-0071", "building_code": "LI", "room_code_raw": "1503",
                                "display_name": "...", "node_id": "NODE-0074", "...": "..." } },
  "to_endpoint":   { "...": "..." },
  "candidate_node_ids": ["NODE-0074", "NODE-0035", "NODE-0083"],
  "candidate_node_path": "NODE-0074;NODE-0035;NODE-0083",
  "legs": [
    { "edge_id": "EDGE-0142", "from_node_id": "NODE-0074", "from_node_name": "...",
      "to_node_id": "NODE-0035", "to_node_name": "...",
      "edge_type": "corridor", "has_steps": "unknown", "evidence_status": "inferred",
      "time_min_seconds": 15, "time_max_seconds": 90,
      "lift_wait_applied": false, "source_id": "SRC-002" },
    { "...": "..." }
  ],
  "model_time_min_seconds": 30,
  "model_time_max_seconds": 180,
  "buffer_seconds": 120,
  "gap_minutes": 10,
  "gap_seconds": 600,
  "simulation_assessment": "sufficient_under_assumptions",
  "time_status": "simulation_only_uncalibrated",
  "model_id": "MODEL-001",
  "lift_wait_count": 0,
  "ordinary_alternative": null,
  "disclaimers": ["Travel times are uncalibrated model estimates ...", "..."]
}
```

`legs[i].time_*` 已把 lift 等候折算进该段（`lift_wait_applied=true` 的那一段），因此 `Σ legs.time == model_time_*`，前端可直接按段累加显示。

`simulation_assessment` 规则（`gap = gap_minutes×60`，`B = buffer_seconds`）：

| 条件 | 结果 |
| --- | --- |
| `time_max + B ≤ gap` | `sufficient_under_assumptions` |
| `time_min + B > gap` | `insufficient_under_assumptions` |
| 其他 | `uncertain_under_assumptions` |
| `route_status != candidate_path` | `insufficient_route_evidence`（同一教室：`assess_interval(0,0)`） |

当 `step_free_*` 模式无解但普通模式有解时，`ordinary_alternative` 给出普通候选的时间区间与 `known_step_legs` / `unknown_step_legs` 计数，供前端提示“排除已知楼梯后无候选，但存在未确认候选”。

### `POST /api/routes/batch`
```json
{ "mode": "ordinary", "pairs": [ { "from": "VEN-0071", "to": "VEN-0072", "gap_minutes": 10 } ] }
```
→ `{ "count": 1, "results": [RouteOut, ...] }`。最多 200 对（超出 `413`）；`pairs` 为空 `422`。

## 4. 错误码
| 码 | 场景 |
| --- | --- |
| `422` | 缺少 `from`/`to`、`mode` 非法、`gap_minutes < 0`、批量 `pairs` 为空 |
| `404` | `GET /api/venues/{ref}` 无法解析 |
| `413` | 批量超过 200 对 |
| `503` | 数据尚未装载（启动中） |

注意：**解析不到场地不是 HTTP 错误**，而是 `200 + insufficient_data`，因为它是合法的业务结果。

## 5. 场地引用解析规则（`RouteService.resolve`）
1. 整串等于 `venue_id`（不区分大小写）→ `venue_id`
2. 以楼代码开头（`LI`、`YEUNG`、`LAU`、`CMC`、`BOC`，后接空格/连字符或直接结束），剩余部分为房号；房号做 `LT-` → `LT` 规范化后：
   - 命中 `venue_aliases.csv` → `alias`
   - 命中 `venues.(building_code, room_code_raw)` → `building_room`
3. 无楼代码时按房号全局匹配：唯一 → `room_only`；多个 → `ambiguous_room_code`；无 → `unknown_venue`
4. 场地存在但没有路网节点 → `resolved=false, reason=no_route_node`（路线接口据此返回 `no_route_node_for_*`）

## 6. 已知快照偏差（需 M6/M7 跟进）
按 `time_model.json` 规则对**当前** `route_edges.csv` 求最优路径时，以下案例与 `demo_cases.json` 的数值/路径不一致：

| 案例 | 快照 | 当前数据最优（上限） | 原因 |
| --- | --- | --- | --- |
| C004 | 90–510 | 80–440 | 快照路径按 3 corridor + 3 lift 计，但所列路径在当前 CSV 中是 2 corridor + 4 lift |
| C013 | 505–2710 | 510–2670 | 当前 CSV 中 `0048→0047→0044→0041` 三段连续 lift（60s 上限）比快照的 `0048→0045→0042→0041`（2 lift + corridor，130s）更便宜 |
| C022 | 485–2570 | 475–2500 | 同 C004 类型的拓扑差异 |
| C023 | 395–2030 | 385–1960 | 同上 |
| C027 | 385–1990 | 375–1920 | 同上 |

其余 12 个候选案例、11 个资料不足案例、2 个同一教室案例完全复现。`tests/test_snapshot.py` 把这 5 个案例列入 `KNOWN_SNAPSHOT_DEVIATIONS`，只断言不变量（状态一致、自洽、不劣于快照路径）；M2/M6 确认后重新生成 `demo_cases.json` 或修正 `route_edges.csv`，再把它们从集合中删除即可恢复严格比对。
