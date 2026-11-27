# DSC5003 Track 1 视频演示操作手册

供负责录制 5–8 分钟项目视频的同学使用。本文按当前 `m5-frontend` 本地版本、`cityuhk_demo` PostgreSQL 数据库和英语界面编写。录制前先完整彩排一次；示例是项目样本，不代表任何学生的真实课表。

## 1. 录制前启动环境

所有命令都从**仓库根目录**运行。需要本机 PostgreSQL、Python 虚拟环境 `.venv` 和前端依赖 `frontend/node_modules`。首次建库及导入见[仓库 README 的 PostgreSQL-backed demonstration](../README.md#postgresql-backed-demonstration)：依次执行 `database/1.sql`、`2.sql`、`3.sql`，再运行导入器。**已有 `cityuhk_demo` 且数据已导入时，不要重复执行建库和迁移命令。**

1. 在终端 A 检查数据库可用：

   ```bash
   pg_isready -h 127.0.0.1 -p 5432
   psql -X -d cityuhk_demo -c "SELECT count(*) AS venues FROM cityu.venues;"
   ```

2. 在终端 B 启动 FastAPI，保持该窗口运行：

   ```bash
   ROUTE_DATA_SOURCE=postgres \
   ROUTE_POSTGRES_DSN=postgresql:///cityuhk_demo \
   .venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
   ```

   这里的 DSN 使用本机 Unix socket 和当前系统用户；其他机器若使用 TCP 或不同角色，按[仓库 README](../README.md)填写自己的连接信息，不在录屏中展示密码。

3. 在终端 C 启动前端，保持该窗口运行：

   ```bash
   cd frontend
   npm run dev -- --port 5173
   ```

   如果尚未安装依赖，先在 `frontend/` 运行 `npm ci`。

4. 用浏览器打开 `http://127.0.0.1:8000/api/health`，确认 `loaded_from` 为 **`postgres:cityu`**。当前数据应为 `venues=133`、`nodes=106`、`edges=205`、`sources=32`。随后打开 `http://127.0.0.1:5173/#planner`。前端不会直接连接数据库；其 `/api` 请求经 Vite 代理到 FastAPI。

5. 页眉语言选择器应为 **English**。若浏览器保留了上次选择的中文，手动切换为 English。录屏时建议先关闭弹出的场地下拉框，并预留左右空间展示表单和结果。

### 页面结构速览

| 屏幕区域 | 英文界面名称 | 应介绍的内容 |
| --- | --- | --- |
| 顶部 | `Route planner`、`Data and method`、`About the project`、语言选择器 | 非官方课程原型；可切换英语、简体中文、繁体中文。 |
| 主视觉 | `Your next class. Can you make the trip?` | 比较课间时间与有来源的候选路线估算。 |
| 左侧输入区 | `From one classroom to the next` | 选择上一堂与下一堂教室、结束/开始时间及路线模式。必须点选目录中的具体场地。 |
| 场地下拉框 | `Candidate nodes` / `All venues` | 目录共 133 个场地，46 个有候选路网节点；有节点不保证两点之间存在连续路径。 |
| 左侧底部 | `Try an example` | 四个快捷案例；点击后会加载场地、设为 11:50→12:00 与普通模式，并调用 API。 |
| 右侧结果区 | `ROUTE RESULT`、`Candidate path details`、`How to read this result` | 状态、时间区间、准备余量、逐段证据、来源和限制说明。长路径可点 `Show all ... segments`。 |
| 页面下方 | `Data and method`、`About the project` | 资料来源、模型假设、未确认的无台阶状态及项目边界。 |

## 2. 推荐录制路径（约 7 分钟）

下表给出**屏幕操作**和**建议讲述重点**。按实际语速调整，但要保留数据库、前端查询、证据边界三部分。

| 时间 | 屏幕操作 | 讲述重点 |
| --- | --- | --- |
| 0:00–0:40 | 展示首页标题、顶部导航和 `Route planner`。 | 这是 CityUHK 教学场地的课间路线与时间评估原型，学生输入相邻两堂课的教室和时间。 |
| 0:40–1:15 | 切到 `/api/health`，指出 `loaded_from: postgres:cityu` 和 133/106/205；回到页面。 | 数据库存储场地与路网，FastAPI 启动时读取这些表；React 只调用 API。 |
| 1:15–2:15 | 手工选择 `LI 1503` 与 `LI 1507`，保持 11:50→12:00、`Ordinary candidate route`，点击 `Assess route`。 | 展示真实的输入→请求→结果流程，而非静态截图。两间教室必须从下拉目录选中。 |
| 2:15–3:05 | 展示结果卡片、两个分段、证据标签和 `Source materials`。 | C024：候选路径，30–180 秒（页面显示 0.5–3 min）；课间 10 分钟、准备余量 2 分钟，模型判断时间充足，但不保证准时。 |
| 3:05–4:00 | 选择 `Exclude known steps` 并重新点 `Assess route`；再选择 `Confirmed step-free only` 并重新评估。 | 前者仍含未知台阶路段，显示未确认；后者因缺少整条路线的官方无台阶证据而返回资料不足，同时给出普通候选路线作对照。 |
| 4:00–4:45 | 点击 `Try an example` 下的 `Insufficient data`，再点 `Same classroom`。 | C019 起点无候选节点，因此不显示移动时间；资料不足不等于无法到达。C028 同一教室移动时间为 0，但仍有 2 分钟准备余量。 |
| 4:45–5:35 | 点击 `Long route across buildings`，可展开分段。 | C022：LI 1503 → YEUNG LT14，估算 485–2570 秒（约 8.1–42.8 min），加上 120 秒准备余量后，连下界都超过 10 分钟课间，故模型判断时间不足。 |
| 5:35–6:35 | 切到终端执行下节的 SQL 查询与 `EXPLAIN`；可短暂展示 FastAPI 终端的请求日志。 | 展示数据库表、场地到路网节点的关联、实际 SQL 查询及执行计划。明确页面请求由已载入的内存数据与 NetworkX 计算，而非每次点击都重新执行路线 SQL。 |
| 6:35–7:10 | 回到页面 `Data and method`、`About the project`。 | 候选连接、时间区间均有证据与假设边界；没有实时升降机状态，也不宣称已验证无障碍路线或全校真实课表。 |

### 2.1 手工选择教室：精确点击顺序

1. 点击 `Previous classroom` 输入框，输入 `LI-1503`。从 `Venue directory` 下拉结果中点选 **`LI 1503 · Yue Hwa Lecture Theatre` / `VEN-0071`**。仅输入文字而不选择结果不能提交。
2. 点击 `Next classroom`，输入 `LI-1507`，点选 **`LI 1507` / `VEN-0072`**。
3. 核对 `Previous class ends = 11:50`、`Next class starts = 12:00`，`Time available = 10 min`。
4. 保持 `Ordinary candidate route`，点击 `Assess route`。结果右侧应出现 `Candidate route · access not fully confirmed`、`0.5–3 min` 和 `Model estimate: time available`。
5. 展示 `Candidate path details` 中的 2 段，指出 `Steps unknown` 与 `Inferred from sources`；再往下展示 `How to read this result`、来源 ID 和原始资料链接。录屏时无需打开每个外部链接。

若想在视频中直接证明界面发出 API 请求：评估前打开浏览器开发者工具的 **Network → Fetch/XHR**，点击 `Assess route`，在列表中点 `/api/route?...`，展示 `from`、`to`、`mode`、`gap_minutes` 参数与响应的 `route_status`。随后关闭开发者工具，让观众看到完整的结果卡片。此请求调用 FastAPI；它并不表示浏览器直接连接 PostgreSQL。

> 搜索框默认优先列出 `Candidate nodes`；想展示整个目录，可点 `All venues 133`。C019 的起点 `LI 1406 / VEN-0067` 只有场地资料，没有候选路网节点，因此可用来说明为什么不能凭房号或同楼层猜一条可计算路线。

### 2.2 三种模式必须说清楚

- `Ordinary candidate route`：只在现有候选图中找连续路径，不宣称无障碍。
- `Exclude known steps`：排除已知台阶，**仍允许台阶状态未知的路段**。C024 仍返回候选路径，但标为 `unconfirmed`。
- `Confirmed step-free only`：每段必须同时有官方证据和无台阶记录。C024 返回 `Insufficient data for this mode`；下方 `FOR COMPARISON · ORDINARY MODE` 显示普通候选的 0.5–3 min，以及 2 段台阶状态未知。不要把该对照结果说成可用的已确认无障碍路线。

更换路线模式或教室后，原结果会清空；**要再次点击 `Assess route`**。四个快捷按钮会恢复普通模式和 10 分钟课间。

### 2.3 快捷案例预期结果

| 按钮 | 场地 ID | 页面状态 | 要点 |
| --- | --- | --- | --- |
| `Short route on one floor`（C024） | `VEN-0071 → VEN-0072` | `Candidate route`，0.5–3 min | 两段候选连接；模型判断时间充足。 |
| `Insufficient data`（C019） | `VEN-0067 → VEN-0105` | `Insufficient data` | 起点无候选节点，时间为未知；不要称作“无法到达”。 |
| `Same classroom`（C028） | `VEN-0071 → VEN-0071` | `Same classroom` | 移动时间为 0，准备余量仍适用；不是无障碍核验。 |
| `Long route across buildings`（C022） | `VEN-0071 → VEN-0026` | `Candidate route`，约 8.1–42.8 min | 模型判断 10 分钟课间不足；长路线有 16 个分段。 |

## 3. 如何展示数据库查询

录屏时在**仓库根目录**的另一个终端依次执行。第一条展示场地与路网节点的关系，结果中 `VEN-0067` 的 `node_id` 为空；后两条展示项目数据规模与数据库执行计划。查询是只读的。

```bash
psql -X -d cityuhk_demo -c "SELECT v.venue_id, v.building_code, v.room_code_raw, n.node_id FROM cityu.venues AS v LEFT JOIN cityu.route_nodes AS n ON n.venue_id = v.venue_id WHERE v.venue_id IN ('VEN-0071','VEN-0072','VEN-0067') ORDER BY v.venue_id;"

psql -X -d cityuhk_demo -f database/queries/05_data_coverage.sql

psql -X -d cityuhk_demo -c "EXPLAIN (ANALYZE, BUFFERS) SELECT venue_id, building_code, room_code_raw FROM cityu.venues WHERE venue_id = 'VEN-0071';"
```

当前样本已核对：`cityu.venues` 为 133 行，`cityu.route_nodes` 为 106 行，`cityu.route_edges` 为 205 行，46 个场地有节点，`cityu.test_scenarios` 为 30 行。`EXPLAIN` 的具体耗时依机器而变，以录制时输出为准。

**数据流的准确说法**：PostgreSQL 的 `venues`、`venue_aliases`、`route_nodes`、`route_edges` 在 FastAPI 启动时读入；每次点击页面按钮，经 `/api/venues` 或 `/api/route` 到 FastAPI，再由内存中的数据集和 NetworkX 计算返回。`time_model.json`、`sources.yaml` 仍来自文件。上面的 `psql` 命令是独立展示的数据库查询；不要说它是点击页面时自动执行的 SQL。

## 4. 录制时可直接使用的简短讲述稿

> We built a student prototype to assess whether a ten-minute break may be enough to move between two CityUHK teaching venues. The browser sends venue and route requests to FastAPI. FastAPI loads the current venue and route tables from PostgreSQL at startup and computes candidate paths with NetworkX. For LI 1503 to LI 1507, the model estimates 0.5 to 3 minutes, plus a separate two-minute preparation buffer. The result is a model-based assessment, not a promise of arrival time or a confirmed accessible route. When evidence is missing, the interface says “insufficient data” instead of inventing a path.

可以按需用中文讲述；关键是保留“候选、模型估算、证据不足”的含义。

## 5. 常见问题与收尾检查

- `/api/health` 显示 `csv:...`：FastAPI 是以默认 CSV 模式启动的。停止该进程后，用第 1 节的 `ROUTE_DATA_SOURCE=postgres` 命令重新启动。
- 数据库连接失败或没有 `cityu` schema：先检查 `pg_isready`，再按[仓库 README](../README.md#postgresql-backed-demonstration)在**新数据库**执行迁移与导入；不要把旧版 89 节点、171 边的导入记录当作当前数据。
- 页面提示 `Assessment unavailable` 或目录读取失败：检查 FastAPI 的 8000 端口和 Vite 的 5173 端口；先打开 `/api/health` 排查。
- 搜索到教室却不能评估：需要点击下拉结果中的具体场地；仅在输入框打字不算选定。若时间发生更改，确认下一堂课开始时间不早于上一堂课结束。
- 录完后确认视频为 **5–8 分钟**，包含页面操作、API/后端数据流、真实 SQL 查询及限制说明；最终报告要放可访问的视频链接。课程要求见项目描述文件。

更多字段和返回状态见 [`docs/api.md`](api.md)，场地覆盖及证据边界见 [`docs/m5-coverage-review.md`](m5-coverage-review.md)。
