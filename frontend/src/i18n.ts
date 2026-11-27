import type { RouteResult } from "./types";

export type Language = "en" | "zh-Hans" | "zh-Hant";
export const defaultLanguage: Language = "en";
export const languageOptions: { value: Language; label: string }[] = [
  { value: "en", label: "English" },
  { value: "zh-Hans", label: "简体中文" },
  { value: "zh-Hant", label: "繁體中文" },
];

const en = {
  meta: {
    title: "Between-Class Route Planner | CityUHK student project",
    description:
      "Explore documented candidate routes between CityUHK classes, with model-based travel times and clear evidence limits.",
  },
  header: {
    student: "City University of Hong Kong · Student project",
    course: "DSC5003 · Database Application Development",
    brandSubtitle: "Between-class route and time assessment",
    backTop: "Back to the top of the route planner",
    navLabel: "Page navigation",
    planner: "Route planner",
    method: "Data and method",
    about: "About the project",
    badge: "Course project prototype",
    unofficial: "Unofficial navigation service",
    language: "Display language",
    location: "You are here",
  },
  hero: {
    kicker: "BETWEEN-CLASS ROUTE PLANNER",
    firstLine: "Your next class.",
    secondLine: "Can you make the trip?",
    description:
      "Compare the time between classes with a route estimate based on documented CityUHK teaching venues and candidate connections. See both the result and its evidence limits.",
    action: "Plan a route",
  },
  form: {
    eyebrow: "ENTER YOUR CLASS BREAK",
    title: "From one classroom to the next",
    sectionIntro:
      "Enter two consecutive classrooms and their times to see what the current evidence supports.",
    intro:
      "Choose rooms from the venue directory to avoid ambiguous room numbers.",
    origin: "Previous classroom",
    destination: "Next classroom",
    originHint: "Try LI-1503, a building code or a room number",
    destinationHint: "Choose the exact venue from the results",
    timeHeading: "Class break",
    endTime: "Previous class ends",
    startTime: "Next class starts",
    available: "Time available",
    adjustTime: "Adjust the times",
    modeLegend: "Route mode",
    missingVenues: "Choose both classrooms from the venue directory.",
    invalidTime:
      "The next class cannot start before the previous one ends. Only same-day breaks are supported.",
    submit: "Assess route",
    submitting: "Assessing…",
    note: "Times are model assumptions. Live lift status and on-time arrival are not guaranteed.",
    examples: "Try an example",
    examplesSource: "From the repository's demo_cases.json",
  },
  venue: {
    placeholder: "Search building, classroom or venue ID",
    showOptions: "Show options for {label}",
    directory: "Venue directory",
    matches: "Matches",
    total: "Directory total",
    rooms: "venues",
    coverageLabel: "Venue coverage",
    connected: "Candidate nodes",
    all: "All venues",
    results: "Search results for {label}",
    searching: "Searching…",
    networkError: "Could not load venues. Check the route service.",
    noConnected:
      "No venues with candidate nodes match this search. Switch to All venues.",
    noMatches: "No matching venues. Try a building code or room number.",
    connectedBadge: "Candidate node",
    directoryOnly: "Venue details only",
    coverageNote:
      "A candidate node does not guarantee a continuous route between two classrooms.",
    unmappedHint:
      "This venue is in the directory but has no candidate route node. You can still select it to see the data gap.",
  },
  mode: {
    ordinary: {
      title: "Ordinary candidate route",
      detail: "Show a path connected in the current data",
    },
    step_free_candidate: {
      title: "Exclude known steps",
      detail: "Segments with unknown step status may remain",
    },
    step_free_confirmed: {
      title: "Confirmed step-free only",
      detail: "Every segment needs official step-free evidence",
    },
  },
  examples: {
    C024: {
      title: "Short route on one floor",
      detail: "Candidate route · 10-minute break",
    },
    C028: { title: "Same classroom", detail: "No travel between rooms" },
    C019: {
      title: "Insufficient data",
      detail: "A venue without a route node",
    },
    C022: {
      title: "Long route across buildings",
      detail: "Candidate route · tight break",
    },
  },
  result: {
    eyebrow: "ROUTE ASSESSMENT",
    loadingTitle: "Checking route data",
    loadingBody: "Querying candidate connections and the time model…",
    errorTitle: "Assessment unavailable",
    errorHeading: "Please try again",
    errorHelp:
      "For local use, start the FastAPI service and submit the query again.",
    emptyLabel: "Route result",
    emptyTitle: "Make your next trip clearer",
    emptyBody:
      "Choose two classrooms and their class times to see a candidate route, a time range and the limits of the available data.",
    guidanceRoute: "Connected path",
    guidanceRouteDetail: "Review each segment's evidence",
    guidanceTime: "Time range",
    guidanceTimeDetail: "Compare it with your class break",
    guidanceEvidence: "Evidence notes",
    guidanceEvidenceDetail: "Spot unconfirmed segments",
    emptyNote:
      "This DSC5003 student prototype does not replace official campus navigation or accessibility information.",
    candidateTitle: "Candidate route · access not fully confirmed",
    unconfirmedTitle: "Candidate route excluding known steps · unconfirmed",
    confirmedTitle: "Candidate step-free route supported by official evidence",
    sameTitle: "Same classroom",
    insufficientTitle: "Insufficient data for this mode",
    resultEyebrow: "ROUTE RESULT",
    candidateChip: "Candidate route",
    sameChip: "Same classroom",
    insufficientChip: "Insufficient data",
    origin: "Previous class",
    destination: "Next class",
    travelTime: "Model-based travel time",
    uncalibrated: "seconds · not calibrated against measured trips",
    breakTime: "Class break",
    buffer: "Preparation buffer",
    notGuarantee: "This assessment does not guarantee arrival on time.",
    stepWarning: "Step-free status is unconfirmed.",
    stepWarningDetail:
      "This mode excludes known steps but retains segments with unknown step status.",
    sameHeading: "Both classes use the same venue ID",
    sameBefore: "No travel between classrooms is needed. The",
    sameAfter:
      "preparation buffer still applies. This does not verify an accessible route.",
    insufficientFallback:
      "The available data cannot establish a reliable candidate path.",
    insufficientDetail:
      "Insufficient data does not mean the destination is unreachable. No travel-time estimate is provided.",
    alternativeLabel: "FOR COMPARISON · ORDINARY MODE",
    alternativeTitle: "An ordinary candidate route exists",
    alternativeEstimated: "Estimated",
    alternativeKnown: "known stepped segments and",
    alternativeUnknown:
      "segments with unknown step status. It does not meet the selected mode.",
    legsEyebrow: "ROUTE SEGMENTS",
    legsTitle: "Candidate path details",
    segment: "segments",
    legsIntro:
      "This is a data-derived node sequence, not a map you can navigate by.",
    waitIncluded: "Includes lift waiting",
    estimated: "Estimated",
    evidenceId: "Sources",
    collapse: "Show fewer segments",
    showAll: "Show all {count} segments",
    evidenceEyebrow: "EVIDENCE AND LIMITS",
    evidenceTitle: "How to read this result",
    currentMode: "Current mode:",
    timeModel: "Time model:",
    evidenceVaries:
      "Venue and connection evidence may have different strengths.",
    sourcesTitle: "Source materials",
    sourceFallback: "Source register",
    checked: "Source entry reviewed",
    indexed: "Public index only; original PDF not yet reviewed",
    sourceUnknown: "See the source register for evidence limits",
    openSource: "Open {id}: {title}",
    sourceHint:
      "Links open original materials. Read the segment labels above for route evidence strength.",
  },
  reason: {
    unknown_from_venue: "The starting venue was not found in the directory.",
    unknown_to_venue: "The destination was not found in the directory.",
    no_route_node_for_from_venue:
      "The starting classroom has no candidate route node.",
    no_route_node_for_to_venue:
      "The destination classroom has no candidate route node.",
    no_path_under_mode: "No continuous candidate path meets this route mode.",
    no_path_in_graph:
      "No continuous candidate path has been documented between these venues.",
  },
  edge: {
    corridor: "Corridor",
    lift: "Lift",
    stairs: "Stairs",
    escalator: "Escalator",
    inter_building: "Between buildings",
    cross_building: "Between buildings",
    composite: "Combined connection",
    entrance: "Entrance",
    access: "Access path",
    other: "Combined connection",
  },
  evidence: {
    official: "Official source",
    inferred: "Inferred from sources",
    project_assumption: "Project assumption",
    unknown: "Evidence unclear",
    not_step_free: "Known steps",
  },
  steps: {
    true: "Steps present",
    false: "No steps recorded",
    unknown: "Steps unknown",
  },
  assessment: {
    sufficient_under_assumptions: {
      label: "Model estimate: time available",
      detail: "The upper estimate plus buffer fits within the class break.",
    },
    insufficient_under_assumptions: {
      label: "Model estimate: not enough time",
      detail: "Even the lower estimate plus buffer exceeds the class break.",
    },
    uncertain_under_assumptions: {
      label: "Model estimate: uncertain",
      detail: "The break falls within the estimated range plus buffer.",
    },
    fallback: {
      label: "Route evidence insufficient",
      detail: "The current data cannot support a time assessment.",
    },
  },
  disclaimer: {
    model:
      "Travel time is an uncalibrated model estimate, not a confidence interval or an on-time guarantee.",
    candidate:
      "The candidate route comes from documents; connections, doorways and current access are not fully confirmed.",
    candidateStepFree:
      "Known stepped segments were excluded, but unknown-step segments remain. This is not a confirmed accessible route.",
    confirmedStepFree:
      "Each segment has official evidence and a no-steps record; current access may still change.",
    insufficient:
      "The available data cannot establish a route. This does not prove that travel is impossible.",
    sameRoom:
      "Zero travel time follows from the same venue ID; it does not verify accessibility.",
    lift: "There is no live lift status; waiting time is an assumed range.",
  },
  errors: {
    connection:
      "Cannot connect to the route service. Check that the backend is running.",
    loading: "The route service is loading data. Please try again shortly.",
    invalid:
      "The request could not be validated. Check the classrooms and times.",
    notFound: "This classroom is not in the venue directory.",
    unexpected:
      "Something went wrong while querying the route. Please try again.",
    http: "Request failed (HTTP {status}). Please try again.",
  },
  method: {
    eyebrow: "UNDERSTAND THE EVIDENCE",
    title: "Data and method",
    intro:
      "Each result keeps its sources and uncertainties visible. A listed venue does not automatically have a complete computable route.",
    directory: "Venue directory",
    directoryBody:
      "Search curated CityUHK teaching venues with building codes, room numbers and sources.",
    graph: "Candidate route graph",
    graphBody:
      "Nodes and connections come from documented material. A connected path does not confirm every doorway or current access condition.",
    model: "Time model",
    modelBody:
      "Add assumed time ranges for route segments, then compare with the class break and a separate preparation buffer.",
    warning: "A step-free candidate is not a confirmed accessible route",
    warningBody:
      "Exclude known steps retains segments whose step status is unknown. Confirmed step-free requires suitable official evidence for every segment.",
  },
  about: {
    eyebrow: "ABOUT THIS PROJECT",
    title: "A student research prototype",
    body: "This tool is a DSC5003 Track 1 group project. It searches venues and uses the route API to assess two classes entered by the user. A university-wide timetable API is not connected. Demo cases are repository samples, not anyone's personal schedule.",
    link: "View CityUHK wayfinding information",
  },
  footer: {
    project: "DSC5003 · Student project prototype",
    notice:
      "This is not an official City University of Hong Kong service. Check the university's latest guidance and on-site conditions before travelling.",
    top: "Back to top ↑",
  },
  time: { minute: "min", second: "sec", rangeMinute: "min" },
};

const zhHans: typeof en = {
  meta: {
    title: "课间路线评估 | CityUHK 课程项目原型",
    description: "查询香港城市大学课间候选路线，查看模型时间估算及证据限制。",
  },
  header: {
    student: "香港城市大学 · 学生项目",
    course: "DSC5003 · 数据库应用开发",
    brandSubtitle: "课间路线与赶课评估",
    backTop: "返回课间路线评估顶部",
    navLabel: "页面导航",
    planner: "路线评估",
    method: "资料与方法",
    about: "项目说明",
    badge: "课程项目原型",
    unofficial: "非官方导航服务",
    language: "显示语言",
    location: "当前位置",
  },
  hero: {
    kicker: "课间路线规划",
    firstLine: "下一堂课，",
    secondLine: "这段路有把握吗？",
    description:
      "以城大教学场地与有来源的候选路网为依据，比较课间时间与路线估算，并查看证据的限制。",
    action: "开始评估",
  },
  form: {
    eyebrow: "输入课间安排",
    title: "从教室到教室",
    sectionIntro: "输入相邻两堂课的教室与时间，系统会返回当前证据支持的结果。",
    intro: "请选择场地目录中的教室，避免相同房号产生歧义。",
    origin: "上一堂课的教室",
    destination: "下一堂课的教室",
    originHint: "可输入 LI-1503、楼宇代码或房号",
    destinationHint: "从搜索结果中选择准确场地",
    timeHeading: "课间时间",
    endTime: "上一堂课结束",
    startTime: "下一堂课开始",
    available: "可用课间",
    adjustTime: "请调整时间",
    modeLegend: "路线模式",
    missingVenues: "请从场地目录中分别选择两间教室。",
    invalidTime: "下一堂课不能早于上一堂课结束；当前仅支持同一天的课间。",
    submit: "评估课间路线",
    submitting: "正在评估…",
    note: "时间按模型假设估算，不提供实时升降机状态或准时保证。",
    examples: "快速试用",
    examplesSource: "来自仓库 demo_cases.json",
  },
  venue: {
    placeholder: "搜索楼宇、教室或场地编号",
    showOptions: "显示{label}选项",
    directory: "场地目录",
    matches: "匹配",
    total: "目录共",
    rooms: "间",
    coverageLabel: "场地覆盖范围",
    connected: "候选接入点",
    all: "全部场地",
    results: "{label}搜索结果",
    searching: "正在搜索…",
    networkError: "无法读取场地目录，请检查后端服务。",
    noConnected: "该搜索下没有候选接入点，可切换“全部场地”查看。",
    noMatches: "未找到匹配场地，请尝试楼宇代码或房号。",
    connectedBadge: "有候选节点",
    directoryOnly: "仅有场地资料",
    coverageNote: "有候选节点不保证两间教室之间有连续路线。",
    unmappedHint:
      "该场地仅有目录资料，尚无候选路网节点；仍可选择并查看资料不足结果。",
  },
  mode: {
    ordinary: { title: "普通候选路线", detail: "展示资料中可连通的候选路径" },
    step_free_candidate: {
      title: "排除已知台阶",
      detail: "仍可能包含台阶状态未知的路段",
    },
    step_free_confirmed: {
      title: "仅看已确认无台阶",
      detail: "每段均须有官方无台阶证据",
    },
  },
  examples: {
    C024: { title: "同楼层短距离", detail: "候选路线 · 10 分钟课间" },
    C028: { title: "同一间教室", detail: "无需教室间移动" },
    C019: { title: "资料不足", detail: "演示无路网节点的情况" },
    C022: { title: "跨楼长路线", detail: "候选路线 · 时间紧张" },
  },
  result: {
    eyebrow: "路线评估",
    loadingTitle: "正在整理路线资料",
    loadingBody: "正在查询候选路网与时间模型…",
    errorTitle: "暂时无法完成评估",
    errorHeading: "请稍后再试",
    errorHelp: "如在本地运行，请先启动 FastAPI 服务，再重新提交查询。",
    emptyLabel: "路线结果",
    emptyTitle: "让下一段路更清楚",
    emptyBody: "选择两间教室与课间时间，即可查看候选路线、估算时长及资料边界。",
    guidanceRoute: "连接路径",
    guidanceRouteDetail: "逐段查看路线依据",
    guidanceTime: "时间区间",
    guidanceTimeDetail: "与课间时长比较",
    guidanceEvidence: "证据提示",
    guidanceEvidenceDetail: "识别尚未确认的路段",
    emptyNote:
      "本页面是 DSC5003 课程项目原型，不能代替校园官方导航或现场无障碍信息。",
    candidateTitle: "候选路线 · 连接及通行状态未完全确认",
    unconfirmedTitle: "排除已知台阶的候选路线 · 未确认",
    confirmedTitle: "有官方证据支持的无台阶候选路线",
    sameTitle: "同一教室",
    insufficientTitle: "资料不足，无法评估该模式",
    resultEyebrow: "路线评估结果",
    candidateChip: "候选路线",
    sameChip: "同一教室",
    insufficientChip: "资料不足",
    origin: "上一堂课",
    destination: "下一堂课",
    travelTime: "按假设估算的移动时间",
    uncalibrated: "秒 · 未经实测校准",
    breakTime: "课间时长",
    buffer: "安全余量",
    notGuarantee: "该判断不是准时到达保证。",
    stepWarning: "无台阶状态未确认。",
    stepWarningDetail: "此模式仅排除已知台阶；未知路段仍保留。",
    sameHeading: "两堂课使用同一个场地编号",
    sameBefore: "无需教室间移动；仍保留",
    sameAfter: "的课前准备余量。这不等于无障碍路线已核验。",
    insufficientFallback: "当前资料无法建立可靠的候选路径。",
    insufficientDetail:
      "资料不足不表示现实中无法到达。此状态不提供移动时间估算。",
    alternativeLabel: "仅供对照 · 普通模式",
    alternativeTitle: "存在普通候选路线",
    alternativeEstimated: "估算",
    alternativeKnown: "段已知台阶、",
    alternativeUnknown: "段台阶未知。它不满足当前所选模式。",
    legsEyebrow: "路线分段",
    legsTitle: "候选路径明细",
    segment: "段",
    legsIntro: "这是根据资料整理的节点序列，不是可直接导航的地图路线。",
    waitIncluded: "含候梯时间",
    estimated: "估算",
    evidenceId: "证据",
    collapse: "收起分段",
    showAll: "查看全部 {count} 段",
    evidenceEyebrow: "证据与边界",
    evidenceTitle: "如何理解这次结果",
    currentMode: "当前查询使用",
    timeModel: "时间模型为",
    evidenceVaries: "路径上的场地与连接证据强度可能不同。",
    sourcesTitle: "涉及的资料来源",
    sourceFallback: "来源登记",
    checked: "已核对来源登记",
    indexed: "仅核对公开索引，原 PDF 待复核",
    sourceUnknown: "请查看来源登记的证据说明",
    openSource: "打开 {id} {title}",
    sourceHint:
      "来源链接对应原始资料；具体路段的证据强度请结合上方分段标签判断。",
  },
  reason: {
    unknown_from_venue: "起点未能与场地目录匹配。",
    unknown_to_venue: "终点未能与场地目录匹配。",
    no_route_node_for_from_venue: "起点教室尚未接入候选路网。",
    no_route_node_for_to_venue: "终点教室尚未接入候选路网。",
    no_path_under_mode: "现有资料中，没有满足当前模式的连续候选路径。",
    no_path_in_graph: "现有资料中，未建立这两处之间的连续候选路径。",
  },
  edge: {
    corridor: "走廊",
    lift: "升降机",
    stairs: "楼梯",
    escalator: "扶梯",
    inter_building: "跨楼连接",
    cross_building: "跨楼连接",
    composite: "复合连接",
    entrance: "入口连接",
    access: "通道",
    other: "复合连接",
  },
  evidence: {
    official: "官方资料",
    inferred: "根据资料推定",
    project_assumption: "项目假设",
    unknown: "证据未明",
    not_step_free: "已知有台阶",
  },
  steps: { true: "有台阶", false: "无台阶记录", unknown: "台阶未知" },
  assessment: {
    sufficient_under_assumptions: {
      label: "按模型估算：时间充足",
      detail: "时间上限加安全余量不超过课间时长。",
    },
    insufficient_under_assumptions: {
      label: "按模型估算：时间不足",
      detail: "时间下限加安全余量已超过课间时长。",
    },
    uncertain_under_assumptions: {
      label: "按模型估算：仍不确定",
      detail: "课间时长落在估算区间与安全余量之间。",
    },
    fallback: { label: "路线证据不足", detail: "现有资料不足以作时间判断。" },
  },
  disclaimer: {
    model: "时间为未经实测校准的模型估算，不是置信区间，也不保证准时到达。",
    candidate:
      "候选路线依据文档资料建立；连接、门口及当前通行限制尚未完全确认。",
    candidateStepFree:
      "已排除已知台阶路段，但仍含台阶情况未知的路段，不能视作已确认无台阶或无障碍路线。",
    confirmedStepFree:
      "该候选路线的每段均有官方资料及无台阶记录；仍需注意现场通行变化。",
    insufficient: "现有资料不能建立路线；这不代表现实中无法到达。",
    sameRoom: "同一教室的移动时间为零；这并非无障碍路线核验。",
    lift: "没有实时升降机状态；候梯时间按假设区间计算。",
  },
  errors: {
    connection: "无法连接路线服务，请确认后端已启动。",
    loading: "路线服务正在加载数据，请稍后重试。",
    invalid: "输入参数未通过检查，请核对教室和课间时间。",
    notFound: "该教室未收录在场地目录中。",
    unexpected: "查询时发生意外错误，请稍后重试。",
    http: "请求失败（HTTP {status}），请稍后重试。",
  },
  method: {
    eyebrow: "了解证据",
    title: "资料与方法",
    intro:
      "每个结果都保留来源与不确定性。场地被收录，不代表它已经具备完整的可计算路线。",
    directory: "场地目录",
    directoryBody:
      "从已整理的城大教学场地中搜索教室；结果保留楼宇代码、场地编号及来源。",
    graph: "候选路网",
    graphBody:
      "由有来源的节点和连接段构成。路径连续也不代表每一处门口和当前通行状态都已确认。",
    model: "时间模型",
    modelBody: "按各路段的假设时间区间求和，并与课间时长和独立的安全余量比较。",
    warning: "无台阶候选 ≠ 已确认无障碍",
    warningBody:
      "“排除已知台阶”模式仍保留台阶状态未知的路段。只有每段都有相应官方证据时，才会返回已确认无台阶候选。",
  },
  about: {
    eyebrow: "关于本项目",
    title: "为课程作业建立的研究原型",
    body: "本工具属于 DSC5003 Track 1 小组项目。当前界面通过场地搜索和路线 API 评估用户输入的相邻课堂；全校课程表查询尚未接入。演示案例来自项目仓库中的样本，不代表个人真实课表。",
    link: "查看城大导览资料",
  },
  footer: {
    project: "DSC5003 · 课程项目原型",
    notice:
      "本页面不是香港城市大学官方服务。出行前请以学校最新公布的信息及现场情况为准。",
    top: "返回顶部 ↑",
  },
  time: { minute: "分钟", second: "秒", rangeMinute: "分钟" },
};

const zhHant: typeof en = {
  meta: {
    title: "課間路線評估 | CityUHK 課程項目原型",
    description: "查詢香港城市大學課間候選路線，查看模型時間估算及證據限制。",
  },
  header: {
    student: "香港城市大學 · 學生項目",
    course: "DSC5003 · 數據庫應用開發",
    brandSubtitle: "課間路線與趕課評估",
    backTop: "返回課間路線評估頂部",
    navLabel: "頁面導覽",
    planner: "路線評估",
    method: "資料與方法",
    about: "項目說明",
    badge: "課程項目原型",
    unofficial: "非官方導覽服務",
    language: "顯示語言",
    location: "目前位置",
  },
  hero: {
    kicker: "課間路線規劃",
    firstLine: "下一堂課，",
    secondLine: "這段路趕得上嗎？",
    description:
      "以城大教學場地與有來源的候選路網為依據，比較課間時間與路線估算，並查看證據的限制。",
    action: "開始評估",
  },
  form: {
    eyebrow: "輸入課間安排",
    title: "從課室到課室",
    sectionIntro: "輸入相鄰兩堂課的課室與時間，系統會返回目前證據支持的結果。",
    intro: "請從場地目錄選擇課室，避免相同房號產生歧義。",
    origin: "上一堂課的課室",
    destination: "下一堂課的課室",
    originHint: "可輸入 LI-1503、樓宇代碼或房號",
    destinationHint: "從搜尋結果選擇正確場地",
    timeHeading: "課間時間",
    endTime: "上一堂課結束",
    startTime: "下一堂課開始",
    available: "可用課間",
    adjustTime: "請調整時間",
    modeLegend: "路線模式",
    missingVenues: "請從場地目錄分別選擇兩間課室。",
    invalidTime: "下一堂課不能早於上一堂課結束；目前只支援同一天的課間。",
    submit: "評估課間路線",
    submitting: "正在評估…",
    note: "時間按模型假設估算，不提供即時升降機狀態或準時保證。",
    examples: "快速試用",
    examplesSource: "來自儲存庫 demo_cases.json",
  },
  venue: {
    placeholder: "搜尋樓宇、課室或場地編號",
    showOptions: "顯示{label}選項",
    directory: "場地目錄",
    matches: "符合",
    total: "目錄共",
    rooms: "間",
    coverageLabel: "場地覆蓋範圍",
    connected: "候選接入點",
    all: "所有場地",
    results: "{label}搜尋結果",
    searching: "正在搜尋…",
    networkError: "無法讀取場地目錄，請檢查後端服務。",
    noConnected: "此搜尋沒有候選接入點，可切換至「所有場地」查看。",
    noMatches: "找不到相符場地，請嘗試樓宇代碼或房號。",
    connectedBadge: "有候選節點",
    directoryOnly: "只有場地資料",
    coverageNote: "有候選節點不保證兩間課室之間有連續路線。",
    unmappedHint:
      "此場地只有目錄資料，尚無候選路網節點；仍可選擇並查看資料不足的結果。",
  },
  mode: {
    ordinary: { title: "普通候選路線", detail: "顯示資料中可連通的候選路徑" },
    step_free_candidate: {
      title: "排除已知梯級",
      detail: "仍可能包含梯級狀態未知的路段",
    },
    step_free_confirmed: {
      title: "只看已確認無梯級",
      detail: "每段均須有官方無梯級證據",
    },
  },
  examples: {
    C024: { title: "同樓層短距離", detail: "候選路線 · 10 分鐘課間" },
    C028: { title: "同一間課室", detail: "毋須在課室之間移動" },
    C019: { title: "資料不足", detail: "示範沒有路網節點的情況" },
    C022: { title: "跨樓長路線", detail: "候選路線 · 時間緊迫" },
  },
  result: {
    eyebrow: "路線評估",
    loadingTitle: "正在整理路線資料",
    loadingBody: "正在查詢候選路網與時間模型…",
    errorTitle: "暫時無法完成評估",
    errorHeading: "請稍後再試",
    errorHelp: "如在本機運行，請先啟動 FastAPI 服務，再重新提交查詢。",
    emptyLabel: "路線結果",
    emptyTitle: "讓下一段路更清楚",
    emptyBody: "選擇兩間課室與課間時間，即可查看候選路線、估算時間及資料限制。",
    guidanceRoute: "連接路徑",
    guidanceRouteDetail: "逐段查看路線依據",
    guidanceTime: "時間區間",
    guidanceTimeDetail: "與課間時長比較",
    guidanceEvidence: "證據提示",
    guidanceEvidenceDetail: "識別尚未確認的路段",
    emptyNote:
      "本頁面是 DSC5003 課程項目原型，不能代替校園官方導覽或現場無障礙資訊。",
    candidateTitle: "候選路線 · 連接及通行狀態未完全確認",
    unconfirmedTitle: "排除已知梯級的候選路線 · 未確認",
    confirmedTitle: "有官方證據支持的無梯級候選路線",
    sameTitle: "同一間課室",
    insufficientTitle: "資料不足，無法評估此模式",
    resultEyebrow: "路線評估結果",
    candidateChip: "候選路線",
    sameChip: "同一間課室",
    insufficientChip: "資料不足",
    origin: "上一堂課",
    destination: "下一堂課",
    travelTime: "按假設估算的移動時間",
    uncalibrated: "秒 · 未經實測校準",
    breakTime: "課間時長",
    buffer: "預備時間",
    notGuarantee: "此判斷不保證準時到達。",
    stepWarning: "無梯級狀態未確認。",
    stepWarningDetail: "此模式只排除已知梯級；未知路段仍然保留。",
    sameHeading: "兩堂課使用同一個場地編號",
    sameBefore: "毋須在課室之間移動；仍保留",
    sameAfter: "的課前預備時間。這不代表無障礙路線已獲核實。",
    insufficientFallback: "現有資料無法建立可靠的候選路徑。",
    insufficientDetail:
      "資料不足不表示現實中無法到達。此狀態不提供移動時間估算。",
    alternativeLabel: "僅供對照 · 普通模式",
    alternativeTitle: "存在普通候選路線",
    alternativeEstimated: "估算",
    alternativeKnown: "段已知梯級、",
    alternativeUnknown: "段梯級狀態未知。它不符合目前所選模式。",
    legsEyebrow: "路線分段",
    legsTitle: "候選路徑詳情",
    segment: "段",
    legsIntro: "這是根據資料整理的節點序列，不是可直接導航的地圖路線。",
    waitIncluded: "包含候梯時間",
    estimated: "估算",
    evidenceId: "證據",
    collapse: "收起分段",
    showAll: "查看全部 {count} 段",
    evidenceEyebrow: "證據與限制",
    evidenceTitle: "如何理解這次結果",
    currentMode: "目前查詢使用",
    timeModel: "時間模型為",
    evidenceVaries: "路徑上的場地與連接證據強度可能不同。",
    sourcesTitle: "涉及的資料來源",
    sourceFallback: "來源登記",
    checked: "已核對來源登記",
    indexed: "僅核對公開索引，原 PDF 尚待覆核",
    sourceUnknown: "請查看來源登記的證據說明",
    openSource: "開啟 {id} {title}",
    sourceHint: "來源連結指向原始資料；具體路段的證據強度請參考上方分段標籤。",
  },
  reason: {
    unknown_from_venue: "起點未能與場地目錄配對。",
    unknown_to_venue: "終點未能與場地目錄配對。",
    no_route_node_for_from_venue: "起點課室尚未接入候選路網。",
    no_route_node_for_to_venue: "終點課室尚未接入候選路網。",
    no_path_under_mode: "現有資料中，沒有符合此模式的連續候選路徑。",
    no_path_in_graph: "現有資料中，尚未建立兩處之間的連續候選路徑。",
  },
  edge: {
    corridor: "走廊",
    lift: "升降機",
    stairs: "樓梯",
    escalator: "扶手電梯",
    inter_building: "跨樓連接",
    cross_building: "跨樓連接",
    composite: "複合連接",
    entrance: "入口連接",
    access: "通道",
    other: "複合連接",
  },
  evidence: {
    official: "官方資料",
    inferred: "根據資料推定",
    project_assumption: "項目假設",
    unknown: "證據未明",
    not_step_free: "已知有梯級",
  },
  steps: { true: "有梯級", false: "無梯級記錄", unknown: "梯級未知" },
  assessment: {
    sufficient_under_assumptions: {
      label: "按模型估算：時間充足",
      detail: "時間上限加預備時間不超過課間時長。",
    },
    insufficient_under_assumptions: {
      label: "按模型估算：時間不足",
      detail: "時間下限加預備時間已超過課間時長。",
    },
    uncertain_under_assumptions: {
      label: "按模型估算：仍不確定",
      detail: "課間時長落在估算區間與預備時間之間。",
    },
    fallback: { label: "路線證據不足", detail: "現有資料不足以作時間判斷。" },
  },
  disclaimer: {
    model: "時間為未經實測校準的模型估算，不是置信區間，也不保證準時到達。",
    candidate:
      "候選路線依據文件資料建立；連接、門口及現時通行限制尚未完全確認。",
    candidateStepFree:
      "已排除已知梯級路段，但仍有梯級情況未知的路段，不能視作已確認無梯級或無障礙路線。",
    confirmedStepFree:
      "此候選路線每段均有官方資料及無梯級記錄；仍須留意現場通行變化。",
    insufficient: "現有資料無法建立路線；這不代表現實中無法到達。",
    sameRoom: "同一間課室的移動時間為零；這並非無障礙路線核實。",
    lift: "沒有即時升降機狀態；候梯時間按假設區間計算。",
  },
  errors: {
    connection: "無法連接路線服務，請確認後端已啟動。",
    loading: "路線服務正在載入資料，請稍後再試。",
    invalid: "輸入參數未通過檢查，請核對課室與課間時間。",
    notFound: "此課室未收錄在場地目錄中。",
    unexpected: "查詢時發生錯誤，請稍後再試。",
    http: "請求失敗（HTTP {status}），請稍後再試。",
  },
  method: {
    eyebrow: "了解證據",
    title: "資料與方法",
    intro:
      "每個結果都保留來源與不確定性。場地被收錄，不代表已有完整的可計算路線。",
    directory: "場地目錄",
    directoryBody:
      "從已整理的城大教學場地中搜尋課室；結果保留樓宇代碼、場地編號及來源。",
    graph: "候選路網",
    graphBody:
      "由有來源的節點和連接段構成。路徑連續也不代表每一處門口和現時通行狀態都已確認。",
    model: "時間模型",
    modelBody: "按各路段的假設時間區間求和，並與課間時長及獨立的預備時間比較。",
    warning: "無梯級候選 ≠ 已確認無障礙",
    warningBody:
      "「排除已知梯級」模式仍保留梯級狀態未知的路段。只有每段都有相應官方證據時，才會返回已確認無梯級候選。",
  },
  about: {
    eyebrow: "關於本項目",
    title: "為課程作業建立的研究原型",
    body: "本工具屬 DSC5003 Track 1 小組項目。介面透過場地搜尋及路線 API 評估使用者輸入的相鄰課堂；全校課表查詢尚未接入。示範案例來自項目儲存庫的樣本，不代表個人真實課表。",
    link: "查看城大導覽資料",
  },
  footer: {
    project: "DSC5003 · 課程項目原型",
    notice:
      "本頁面不是香港城市大學官方服務。出行前請以學校最新公布的資訊及現場情況為準。",
    top: "返回頂部 ↑",
  },
  time: { minute: "分鐘", second: "秒", rangeMinute: "分鐘" },
};

const translations: Record<Language, typeof en> = {
  en,
  "zh-Hans": zhHans,
  "zh-Hant": zhHant,
};

export function getCopy(language: Language) {
  return translations[language];
}

export function interpolate(
  template: string,
  values: Record<string, string | number>,
) {
  return template.replace(/\{(\w+)\}/g, (_, key: string) =>
    String(values[key] ?? ""),
  );
}

export function formatSeconds(seconds: number, language: Language) {
  const unit = getCopy(language).time;
  if (seconds < 60) return `${seconds} ${unit.second}`;
  const minutes = Math.floor(seconds / 60);
  const remainder = seconds % 60;
  return remainder
    ? `${minutes} ${unit.minute} ${remainder} ${unit.second}`
    : `${minutes} ${unit.minute}`;
}

export function formatMinuteRange(
  min: number,
  max: number,
  language: Language,
) {
  const value = (seconds: number) =>
    Number((seconds / 60).toFixed(1)).toString();
  return `${value(min)}–${value(max)} ${getCopy(language).time.rangeMinute}`;
}

export function assessmentCopy(value: string | null, language: Language) {
  const assessment = getCopy(language).assessment;
  switch (value) {
    case "sufficient_under_assumptions":
      return { ...assessment.sufficient_under_assumptions, tone: "positive" };
    case "insufficient_under_assumptions":
      return { ...assessment.insufficient_under_assumptions, tone: "negative" };
    case "uncertain_under_assumptions":
      return { ...assessment.uncertain_under_assumptions, tone: "caution" };
    default:
      return { ...assessment.fallback, tone: "neutral" };
  }
}

export function routeTitle(result: RouteResult, language: Language) {
  const copy = getCopy(language).result;
  if (result.route_status === "same_room") return copy.sameTitle;
  if (result.route_status === "insufficient_data")
    return copy.insufficientTitle;
  if (result.step_free_status === "confirmed") return copy.confirmedTitle;
  if (result.step_free_status === "unconfirmed_candidate")
    return copy.unconfirmedTitle;
  return copy.candidateTitle;
}

const disclaimerPrefixes: [string, keyof typeof en.disclaimer][] = [
  ["Travel times are uncalibrated", "model"],
  ["Candidate route from documentary", "candidate"],
  ["Known stepped segments were excluded", "candidateStepFree"],
  ["Every edge on this path", "confirmedStepFree"],
  ["Available evidence does not establish", "insufficient"],
  ["Same venue identifier", "sameRoom"],
  ["No live lift status", "lift"],
];

export function translateDisclaimer(text: string, language: Language) {
  if (language === "en") return text;
  const match = disclaimerPrefixes.find(([prefix]) => text.startsWith(prefix));
  return match ? getCopy(language).disclaimer[match[1]] : text;
}

export function localizeNodeName(name: string, language: Language) {
  if (language === "en") return name;
  const traditional = language === "zh-Hant";
  return name
    .replace(
      /documented candidate vicinity/gi,
      traditional ? "有資料支持的候選位置" : "有资料支持的候选位置",
    )
    .replace(
      /official recommended-lift vicinity/gi,
      traditional ? "官方建議梯組附近" : "官方建议梯组附近",
    )
    .replace(/\bvicinity\b/gi, "附近")
    .replace(/\blanding\b/gi, traditional ? "接駁點" : "接驳点")
    .replace(/\bsegment\b/gi, "路段")
    .replace(/\bjunction\b/gi, traditional ? "交匯點" : "交汇点")
    .replace(
      /\bdirection connection\b/gi,
      traditional ? "方向連接點" : "方向连接点",
    );
}
