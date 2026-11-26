import type { RouteMode, RouteResult, Venue } from "./types";

export function venueLabel(venue: Venue) {
  const location = `${venue.building_code} ${venue.room_code_raw}`;
  return venue.display_name.toUpperCase().startsWith(location.toUpperCase())
    ? venue.display_name
    : `${location} · ${venue.display_name}`;
}

export function splitSourceIds(value: string | null | undefined) {
  return (
    value
      ?.split(";")
      .map((id) => id.trim())
      .filter(Boolean) ?? []
  );
}

export const modeCopy: Record<RouteMode, { title: string; detail: string }> = {
  ordinary: { title: "普通候选路线", detail: "展示资料中可连通的候选路径" },
  step_free_candidate: {
    title: "排除已知台阶",
    detail: "仍可能包含台阶状态未知的路段",
  },
  step_free_confirmed: {
    title: "仅看已确认无台阶",
    detail: "每段均须有官方无台阶证据",
  },
};

export const examples = [
  {
    id: "C024",
    title: "同楼层短距离",
    detail: "候选路线 · 10 分钟课间",
    from: "VEN-0071",
    to: "VEN-0072",
  },
  {
    id: "C028",
    title: "同一间教室",
    detail: "无需教室间移动",
    from: "VEN-0071",
    to: "VEN-0071",
  },
  {
    id: "C019",
    title: "资料不足",
    detail: "演示无路网节点的情况",
    from: "VEN-0067",
    to: "VEN-0105",
  },
  {
    id: "C022",
    title: "跨楼长路线",
    detail: "候选路线 · 时间不足",
    from: "VEN-0071",
    to: "VEN-0026",
  },
] as const;

export const reasonCopy: Record<string, string> = {
  unknown_from_venue: "起点未能与场地目录匹配。",
  unknown_to_venue: "终点未能与场地目录匹配。",
  no_route_node_for_from_venue: "起点教室尚未接入候选路网。",
  no_route_node_for_to_venue: "终点教室尚未接入候选路网。",
  no_path_under_mode: "现有资料中，没有满足当前模式的连续候选路径。",
  no_path_in_graph: "现有资料中，未建立这两处之间的连续候选路径。",
};

export const edgeCopy: Record<string, string> = {
  corridor: "走廊",
  lift: "升降机",
  stairs: "楼梯",
  escalator: "扶梯",
  inter_building: "跨楼连接",
  cross_building: "跨楼连接",
  composite: "复合连接",
  entrance: "入口连接",
  access: "通道",
};

export const evidenceCopy: Record<string, string> = {
  official: "官方资料",
  inferred: "根据资料推定",
  project_assumption: "项目假设",
  unknown: "证据未明",
};

export const stepCopy: Record<string, string> = {
  true: "有台阶",
  false: "无台阶记录",
  unknown: "台阶未知",
};

export function assessmentCopy(value: string | null) {
  switch (value) {
    case "sufficient_under_assumptions":
      return {
        label: "按假设估算：时间充足",
        tone: "positive",
        detail: "时间上限加安全余量不超过课间时长。",
      };
    case "insufficient_under_assumptions":
      return {
        label: "按假设估算：时间不足",
        tone: "negative",
        detail: "时间下限加安全余量已超过课间时长。",
      };
    case "uncertain_under_assumptions":
      return {
        label: "按假设估算：仍不确定",
        tone: "caution",
        detail: "课间时长落在估算区间与安全余量之间。",
      };
    default:
      return {
        label: "路线证据不足",
        tone: "neutral",
        detail: "现有资料不足以作时间判断。",
      };
  }
}

export function routeTitle(result: RouteResult) {
  if (result.route_status === "same_room") return "同一教室";
  if (result.route_status === "insufficient_data")
    return "资料不足，无法评估该模式";
  if (result.step_free_status === "confirmed")
    return "有官方证据支持的无台阶候选路线";
  if (result.step_free_status === "unconfirmed_candidate")
    return "排除已知台阶的候选路线 · 未确认";
  return "候选路线 · 连接及通行状态未完全确认";
}

export function formatSeconds(seconds: number) {
  if (seconds < 60) return `${seconds} 秒`;
  const minutes = Math.floor(seconds / 60);
  const remainder = seconds % 60;
  return remainder ? `${minutes} 分 ${remainder} 秒` : `${minutes} 分钟`;
}

export function formatMinuteRange(min: number, max: number) {
  const value = (seconds: number) =>
    Number((seconds / 60).toFixed(1)).toString();
  return `${value(min)}–${value(max)} 分钟`;
}

export function translateDisclaimer(text: string) {
  if (text.startsWith("Travel times are uncalibrated"))
    return "时间为未经实测校准的模型估算，不是置信区间，也不保证准时到达。";
  if (text.startsWith("Candidate route from documentary"))
    return "候选路线依据文档资料建立；连接、门口及当前通行限制尚未完全确认。";
  if (text.startsWith("Known stepped segments were excluded"))
    return "已排除已知台阶路段，但仍含台阶情况未知的路段，不能视作已确认无台阶或无障碍路线。";
  if (text.startsWith("Every edge on this path"))
    return "该候选路线的每段均有官方资料及无台阶记录；仍需注意现场通行变化。";
  if (text.startsWith("Available evidence does not establish"))
    return "现有资料不能建立路线；这不代表现实中无法到达。";
  if (text.startsWith("Same venue identifier"))
    return "同一教室的移动时间为零；这是课表比较结果，并非无障碍路线核验。";
  if (text.startsWith("No live lift status"))
    return "没有实时升降机状态；候梯时间按假设区间计算。";
  return text;
}
