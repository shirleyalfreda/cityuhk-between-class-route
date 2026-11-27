import { useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  Clock3,
  ExternalLink,
  Info,
  Layers3,
  MapPinned,
  Route as RouteIcon,
  ShieldAlert,
} from "lucide-react";
import {
  assessmentCopy,
  edgeCopy,
  evidenceCopy,
  formatMinuteRange,
  formatSeconds,
  modeCopy,
  reasonCopy,
  routeTitle,
  splitSourceIds,
  stepCopy,
  translateDisclaimer,
  venueLabel,
} from "../content";
import type { RouteResult as RouteData } from "../types";
import sourceIndex from "../data/sources.generated.json";

interface Props {
  result: RouteData | null;
  loading: boolean;
  error: string;
}

interface SourceEntry {
  title: string;
  url: string | null;
  verification_status: string;
  reliability_notes: string;
}

const sources = sourceIndex as Record<string, SourceEntry>;

export default function RouteResult({ result, loading, error }: Props) {
  const [expanded, setExpanded] = useState(false);
  useEffect(() => setExpanded(false), [result]);

  if (loading) {
    return (
      <section className="result-panel" aria-busy="true" aria-live="polite">
        <div className="result-panel-header">
          <span className="eyebrow">路线评估</span>
          <h2>正在整理路线资料</h2>
        </div>
        <div className="loading-state">
          <div className="skeleton line wide" />
          <div className="skeleton line" />
          <div className="skeleton block" />
          <p>正在查询候选路网与时间模型…</p>
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="result-panel" aria-live="polite">
        <div className="result-panel-header">
          <span className="eyebrow">路线评估</span>
          <h2>暂时无法完成评估</h2>
        </div>
        <div className="error-state" role="alert">
          <AlertCircle size={30} aria-hidden="true" />
          <h3>请稍后再试</h3>
          <p>{error}</p>
          <p className="muted">
            如在本地运行，请先启动 FastAPI 服务，再重新提交查询。
          </p>
        </div>
      </section>
    );
  }

  if (!result) {
    return (
      <section className="result-panel" aria-label="路线结果">
        <div className="result-panel-header">
          <span className="eyebrow">路线评估</span>
          <h2>让下一段路更清楚</h2>
          <p>
            选择两间教室与课间时间，即可查看候选路线、估算时长及资料的边界。
          </p>
        </div>
        <div className="empty-visual" aria-hidden="true">
          <div className="empty-node start">
            <MapPinned size={28} />
          </div>
          <span className="empty-path" />
          <div className="empty-node end">
            <Clock3 size={28} />
          </div>
        </div>
        <div className="empty-guidance">
          <div>
            <span className="guidance-icon">
              <RouteIcon size={20} />
            </span>
            <strong>连接路径</strong>
            <small>逐段查看路线依据</small>
          </div>
          <div>
            <span className="guidance-icon">
              <Clock3 size={20} />
            </span>
            <strong>时间区间</strong>
            <small>与课间时长比较</small>
          </div>
          <div>
            <span className="guidance-icon">
              <ShieldAlert size={20} />
            </span>
            <strong>证据提示</strong>
            <small>识别尚未确认的路段</small>
          </div>
        </div>
        <p className="empty-note">
          本页面是 DSC5003 课程项目原型，不能代替校园官方导航或现场无障碍信息。
        </p>
      </section>
    );
  }

  const candidate = result.route_status === "candidate_path";
  const sameRoom = result.route_status === "same_room";
  const assessment = assessmentCopy(result.simulation_assessment);
  const visibleLegs = expanded ? result.legs : result.legs.slice(0, 5);
  const sourceIds = [
    ...new Set([
      ...splitSourceIds(result.from_endpoint.venue?.source_id),
      ...splitSourceIds(result.to_endpoint.venue?.source_id),
      ...result.legs.flatMap((leg) => splitSourceIds(leg.source_id)),
    ]),
  ];

  return (
    <section className="result-panel" aria-live="polite" aria-label="路线结果">
      <div className="result-panel-header result-headed">
        <div>
          <span className="eyebrow">路线评估结果</span>
          <h2>{routeTitle(result)}</h2>
        </div>
        <span
          className={`status-chip ${candidate ? "status-candidate" : sameRoom ? "status-same" : "status-limited"}`}
        >
          {candidate ? "候选路线" : sameRoom ? "同一教室" : "资料不足"}
        </span>
      </div>

      <div className="endpoint-line">
        <div>
          <span>上一堂课</span>
          <strong>
            {result.from_endpoint.venue
              ? venueLabel(result.from_endpoint.venue)
              : result.from_endpoint.reference}
          </strong>
        </div>
        <ArrowRight size={20} aria-hidden="true" />
        <div>
          <span>下一堂课</span>
          <strong>
            {result.to_endpoint.venue
              ? venueLabel(result.to_endpoint.venue)
              : result.to_endpoint.reference}
          </strong>
        </div>
      </div>

      {candidate &&
        result.model_time_min_seconds !== null &&
        result.model_time_max_seconds !== null && (
          <>
            <div className="time-summary">
              <div className="time-primary">
                <span>按假设估算的移动时间</span>
                <strong>
                  {formatMinuteRange(
                    result.model_time_min_seconds,
                    result.model_time_max_seconds,
                  )}
                </strong>
                <small>
                  {result.model_time_min_seconds}–
                  {result.model_time_max_seconds} 秒 · 未经实测校准
                </small>
              </div>
              <div className="time-meta">
                <div>
                  <span>课间时长</span>
                  <strong>{result.gap_minutes ?? "—"} 分钟</strong>
                </div>
                <div>
                  <span>安全余量</span>
                  <strong>{formatSeconds(result.buffer_seconds)}</strong>
                </div>
              </div>
            </div>
            <div className={`assessment assessment-${assessment.tone}`}>
              {assessment.tone === "positive" ? (
                <CheckCircle2 size={20} aria-hidden="true" />
              ) : (
                <Info size={20} aria-hidden="true" />
              )}
              <div>
                <strong>{assessment.label}</strong>
                <p>{assessment.detail} 该判断不是准时到达保证。</p>
              </div>
            </div>
            {result.step_free_status === "unconfirmed_candidate" && (
              <div className="access-warning">
                <ShieldAlert size={19} aria-hidden="true" />
                <p>
                  <strong>无台阶状态未确认。</strong>
                  此模式仅排除已知台阶；未知路段仍保留。
                </p>
              </div>
            )}
          </>
        )}

      {sameRoom && (
        <div className="same-room-box">
          <CheckCircle2 size={26} aria-hidden="true" />
          <div>
            <strong>两堂课使用同一个场地编号</strong>
            <p>
              无需教室间移动；仍保留 {formatSeconds(result.buffer_seconds)}{" "}
              的课前准备余量。这不等于无障碍路线已核验。
            </p>
          </div>
        </div>
      )}

      {result.route_status === "insufficient_data" && (
        <div className="insufficient-box">
          <AlertCircle size={26} aria-hidden="true" />
          <div>
            <strong>
              {reasonCopy[result.reason ?? ""] ??
                "当前资料无法建立可靠的候选路径。"}
            </strong>
            <p>资料不足不表示现实中无法到达。此状态不提供移动时间估算。</p>
          </div>
        </div>
      )}

      {result.ordinary_alternative && (
        <div className="alternative-box">
          <span className="alternative-label">仅供对照 · 普通模式</span>
          <h3>存在普通候选路线</h3>
          <p>
            估算{" "}
            {formatMinuteRange(
              result.ordinary_alternative.time_min_seconds,
              result.ordinary_alternative.time_max_seconds,
            )}
            ，包含 {result.ordinary_alternative.known_step_legs} 段已知台阶、
            {result.ordinary_alternative.unknown_step_legs}{" "}
            段台阶未知。它不满足当前所选模式。
          </p>
        </div>
      )}

      {candidate && (
        <div className="route-detail">
          <div className="section-heading">
            <div>
              <span className="eyebrow">路线分段</span>
              <h3>候选路径明细</h3>
            </div>
            <span className="section-count">{result.legs.length} 段</span>
          </div>
          <p className="section-intro">
            这是根据资料整理的节点序列，不是可直接导航的地图路线。
          </p>
          <ol className="leg-list">
            {visibleLegs.map((leg) => (
              <li key={leg.edge_id} className="leg-item">
                <span className="leg-marker" aria-hidden="true" />
                <div className="leg-content">
                  <div className="leg-title">
                    <strong>{leg.from_node_name ?? leg.from_node_id}</strong>
                    <ArrowRight size={15} aria-hidden="true" />
                    <strong>{leg.to_node_name ?? leg.to_node_id}</strong>
                  </div>
                  <div className="leg-tags">
                    <span>{edgeCopy[leg.edge_type] ?? leg.edge_type}</span>
                    <span
                      className={
                        leg.has_steps === "unknown" ? "tag-warning" : ""
                      }
                    >
                      {stepCopy[leg.has_steps] ?? leg.has_steps}
                    </span>
                    <span>
                      {evidenceCopy[leg.evidence_status] ?? leg.evidence_status}
                    </span>
                    {leg.lift_wait_applied && <span>含候梯时间</span>}
                  </div>
                  <div className="leg-foot">
                    <span>
                      估算 {formatSeconds(leg.time_min_seconds)}–
                      {formatSeconds(leg.time_max_seconds)}
                    </span>
                    {leg.source_id && (
                      <span>
                        证据 {splitSourceIds(leg.source_id).join("、")}
                      </span>
                    )}
                  </div>
                </div>
              </li>
            ))}
          </ol>
          {result.legs.length > 5 && (
            <button
              type="button"
              className="expand-button"
              aria-expanded={expanded}
              onClick={() => setExpanded((current) => !current)}
            >
              <ChevronDown
                size={18}
                className={expanded ? "flipped" : ""}
                aria-hidden="true"
              />
              {expanded ? "收起分段" : `查看全部 ${result.legs.length} 段`}
            </button>
          )}
        </div>
      )}

      <div className="evidence-section">
        <div className="section-heading">
          <div>
            <span className="eyebrow">证据与边界</span>
            <h3>如何理解这次结果</h3>
          </div>
          <BookOpen size={21} aria-hidden="true" />
        </div>
        <div className="evidence-note">
          <Layers3 size={18} aria-hidden="true" />
          <p>
            当前查询使用 <strong>{modeCopy[result.mode].title}</strong>
            ；时间模型为 <strong>{result.model_id}</strong>
            。路径上的场地与连接证据强度可能不同。
          </p>
        </div>
        <ul className="disclaimer-list">
          {result.disclaimers.map((item) => (
            <li key={item}>{translateDisclaimer(item)}</li>
          ))}
        </ul>
        {sourceIds.length > 0 && (
          <div className="source-block">
            <h4>涉及的资料来源</h4>
            <div className="source-list">
              {sourceIds.map((id) => {
                const entry = sources[id];
                return (
                  <div className="source-item" key={id}>
                    <span className="source-id">{id}</span>
                    <div>
                      <strong>{entry?.title ?? "来源登记"}</strong>
                      <small>
                        {entry?.verification_status === "checked"
                          ? "已核对来源登记"
                          : entry?.verification_status === "indexed_only"
                            ? "仅核对公开索引，原 PDF 待复核"
                            : "请查看来源登记的证据说明"}
                      </small>
                    </div>
                    {entry?.url && (
                      <a
                        href={entry.url}
                        target="_blank"
                        rel="noreferrer"
                        aria-label={`打开 ${id} ${entry.title}`}
                      >
                        <ExternalLink size={18} aria-hidden="true" />
                      </a>
                    )}
                  </div>
                );
              })}
            </div>
            <p className="source-hint">
              来源链接对应原始资料；具体路段的证据强度请结合上方分段标签判断。
            </p>
          </div>
        )}
      </div>
    </section>
  );
}
