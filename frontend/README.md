# M5 前端：CityUHK Between-Class Route Planner

React + TypeScript + Vite 的单页课程项目原型。页面参考城大官网常见的白色导航、酒红色标题与橙色渐变视觉语言，但不使用官方标识，也明确标注非官方服务。

## 本地运行

从仓库根目录启动后端（Python 3.9+）：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
.venv/bin/python -m uvicorn backend.app.main:app --reload --port 8000
```

另开一个终端运行前端：

```bash
cd frontend
npm ci
npm run dev
```

打开 `http://127.0.0.1:5173`。Vite 将 `/api` 代理到 `127.0.0.1:8000`；不需要在前端保存凭据。发布到其他域名时，需要将同源 `/api` 指向后端或配好反向代理。

## 功能与数据

- 页面初次打开默认显示英语；页眉可切换简体中文或繁体中文。选择保存在浏览器本地，刷新后继续使用；切换语言不会清除已选场地、时间或现有路线结果。页面标题、表单、场地目录、路线结果、证据说明与错误提示会随语言更新；官方场地名称、来源标题及编号保留原文。
- `GET /api/venues`：搜索目录并选择明确的 `venue_id`，避免房号歧义。
- 场地选择器默认显示已接入候选路网的场地，可切换“全部场地”。输入搜索词时默认检索全部场地；未接入节点的场地仍可选择并查看资料不足结果。接入节点不保证两点间有连续路径。
- `GET /api/route`：评估普通、排除已知台阶、仅看已确认无台阶三个模式。
- 四个快捷案例使用 `data/demo_cases.json` 中 C024、C028、C019、C022 的场地编号；页面会调用实时 API 获取结果，而非展示硬编码快照。
- 分段证据及场地来源 ID 对照 `data/sources.yaml`。如来源登记更新，从仓库根运行 `node frontend/scripts/sync-sources.mjs`，提交生成的 `src/data/sources.generated.json`。
- 不接入尚未实现的课程表 API。时间由用户输入；只支持同一天且后一堂课开始不早于前一堂课结束（允许 0 分钟课间）。
- 现有 46/133 个场地有候选路网节点，其中 12 个是本轮依据官方地图或活动指引补充的场地；精确门口、台阶和实时通行仍未知。详见 `docs/m5-coverage-review.md`。
- 没有可导航的地理坐标，路线以文本分段展示。候选路径、时间区间和“资料不足”均不能视为现实可达性或准时保证。

## 检查

```bash
cd frontend
npm run build
```

结果含 `candidate_path`、`insufficient_data`、`same_room` 三态；资料不足时不展示估算时间。同一教室的移动时间为零，但页面不会将其称作已核验无障碍路线。
