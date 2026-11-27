# M5 场地覆盖补充记录（2026-11-27，本地分支）

## 覆盖口径

官方目录有 133 个场地。原始交接数据有 31 个场地绑定路网节点；本地上一轮增加 YEUNG B4302、G4302、Y4302 后为 34 个；本轮再增加 12 个，现为 **46/133**。其中 42 个位于同一个有向双向候选路网连通分量，另有 4 个在较小分量，不能保证任意两场地都有候选路径。前端选择器默认显示已接入节点的场地，亦可切换“全部场地”；搜索时可检索全部 133 个。

YEUNG 4/F 在现行 CSC 目录中的 28 个教学场地现均有候选节点；YEUNG 1/F 的 2 个场地也有候选节点。YEUNG 5/F 的 22 个教室缺少足以定位到具体连廊的公开房号图，因此仍显示资料不足。

“有证据的普通候选路线”意指官方资料支持场地的大致位置或推荐梯组，再由项目推定相邻路段。新增节点/边均标为 `inferred`，走廊 `has_steps=unknown`，不会显示为已确认无台阶。时间来自未校准的 MODEL-001，不能视为实测。

## 新增 12 个场地

| 场地 | 候选接入依据 | 接入节点 | 来源 | 限制 |
| --- | --- | --- | --- | --- |
| YEUNG B4702 | 2026 YEUNG 4/F 活动图标出 B4702 与 LT8 | LT7/LT8 连廊段 | SRC-001/002/026 | 门口与台阶未知 |
| YEUNG G4702 | 同图标出 G4702 与 LT12 | LT11/LT12 连廊段 | SRC-001/002/026 | 同上 |
| YEUNG P4302 | 同图标出 P4302 与 LT15 | LT15/LT16 连廊段 | SRC-001/002/026 | 同上 |
| YEUNG P4701 | 同图标出 P4701 与 LT16 | LT15/LT16 连廊段 | SRC-001/002/026 | 同上 |
| YEUNG Y4702 | 同图标出 Y4702 与 LT4 | LT3/LT4 连廊段 | SRC-001/002/026 | 同上 |
| YEUNG P4703、P4704 | 2019 官方房号图标出两室与 P4701/LT16 的相对位置；现行 CSC 目录仍列两室 | LT15/LT16 连廊段 | SRC-001/002/028 | 2019 走廊布局可能已变化 |
| YEUNG P1402、P1615 | 2024 EE 图标出两室与紫区 L1；现行教学目录列于 1/F | YEUNG 1/F L1 候选梯口，推定接至 4/F L1 | SRC-001/002/029/032 | EE 图称 G/F；现行目录称 1/F；电梯停层、门口和通行未核实 |
| LI 2510 | 官方活动页称其为 Wei Hing Lecture Theatre，推荐 Lift 3/4；校园图同层标出剧场和梯组 | LI 2/F L3/L4 | SRC-001/002/030 | 活动指引为 2023 年 |
| LI 3610 | CSC 的 LI 3/F 图标出房间；校园图标出同翼 L5/L6 | LI 3/F L5/L6 | SRC-001/002/006 | 连廊连续性由项目推定 |
| LI 6603 | 2026 官方迎新页明确写明经 Lift 5/6 | LI 6/F L5/L6 | SRC-001/002/031 | 只支持推荐梯组，不证明精确门口 |

所有 12 个场地均有一条可返回 `candidate_path` 的普通模式案例，并有一条 `step_free_confirmed → insufficient_data` 的对应测试。新增双向边共 28 条：场地到邻近连廊/梯组 24 条，YEUNG 4/F L1 至连廊 2 条，YEUNG 1/F↔4/F L1 候选乘梯 2 条。乘梯段 `has_steps=false` 仅描述该段电梯乘坐，整条路线仍不满足已确认无台阶的证据门槛。新增候选路径的时间上限会随分段数增加。

## 资料链接与核对范围

- [城大 CSC 教学场地目录](https://www.cityu.edu.hk/csc/lt/)（SRC-001；确认现行房号及楼层）
- [城大 Campus Directory](https://www.cityu.edu.hk/cdo/download/CampusDirectory.pdf)（SRC-002；第 2–4 页的大厅、梯组和楼层示意）
- [城大 CSC LI 3/F 平面图](https://www.cityu.edu.hk/csc/deptweb/about/img/AC2-3F.png)（SRC-006；LI3610 房间）
- [城大 2026 JUPAS 日程及 YEUNG 4/F 地图](https://www.cityu.edu.hk/admo/image/activityschedule_conday2026.pdf)（SRC-026；已直接下载并目视核对，替代此前仅依索引的状态）
- [城大历史自动门列表](https://www.cityu.edu.hk/sds/sen/sen_ref/sen_facilities_automatic_door.pdf)（SRC-027；只用作原有 B4302/G4302/Y4302 相邻关系，不推断门现在可用）
- [城大 2019 JUPAS YEUNG 4/F 房号图](https://www.cityu.edu.hk/admo/image/conday/2019_JUPAS_Yeung_Map_final.pdf)（SRC-028；历史布局）
- [城大 EE Laboratory Location Maps 2024](https://www.ee.cityu.edu.hk/home/doc/students/EE_Labs_Location_Map_2024.pdf)（SRC-029；第 2 页，P1402/P1615 与 L1）
- [城大 CAH Departmental Orientation 2023](https://www.cah.cityu.edu.hk/en/events/2023/orientation_2023)（SRC-030；LI2510 推荐 L3/L4）
- [城大 Student Orientation 2026：College of Business](https://www.cityu.edu.hk/orientation/event/college-school-academy-departmental-orientation/full-time-college-business)（SRC-031；LI6603 推荐 L5/L6）
- [城大 2025 新教学场地公告](https://www.cityu.edu.hk/its/news-events/news/2025/09/08/introducing-new-teaching-venues-upcoming-semester)（SRC-032；P1402/P1615 的教学用途）

`data/sources.yaml` 为每份资料登记了核对状态；已下载 PDF 的 SHA-256 也存于登记中，原件未加入仓库。`data/coverage_gaps.csv` 对新增场地仍保留 `open`：精确门口、门槛、台阶、现时通行均未知。没有仅凭同楼层编号批量接入其余教室，也没有进行实地验证。
