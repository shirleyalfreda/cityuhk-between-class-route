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
import { splitSourceIds, venueLabel } from "../content";
import {
  assessmentCopy,
  formatMinuteRange,
  formatSeconds,
  getCopy,
  interpolate,
  localizeNodeName,
  routeTitle,
  translateDisclaimer,
} from "../i18n";
import type { Language } from "../i18n";
import type { RouteResult as RouteData } from "../types";
import sourceIndex from "../data/sources.generated.json";

interface Props {
  result: RouteData | null;
  loading: boolean;
  error: string;
  language: Language;
}

interface SourceEntry {
  title: string;
  url: string | null;
  verification_status: string;
  reliability_notes: string;
}

const sources = sourceIndex as Record<string, SourceEntry>;

export default function RouteResult({
  result,
  loading,
  error,
  language,
}: Props) {
  const [expanded, setExpanded] = useState(false);
  useEffect(() => setExpanded(false), [result]);
  const copy = getCopy(language);

  if (loading) {
    return (
      <section className="result-panel" aria-busy="true" aria-live="polite">
        <div className="result-panel-header">
          <span className="eyebrow">{copy.result.eyebrow}</span>
          <h2>{copy.result.loadingTitle}</h2>
        </div>
        <div className="loading-state">
          <div className="skeleton line wide" />
          <div className="skeleton line" />
          <div className="skeleton block" />
          <p>{copy.result.loadingBody}</p>
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="result-panel" aria-live="polite">
        <div className="result-panel-header">
          <span className="eyebrow">{copy.result.eyebrow}</span>
          <h2>{copy.result.errorTitle}</h2>
        </div>
        <div className="error-state" role="alert">
          <AlertCircle size={30} aria-hidden="true" />
          <h3>{copy.result.errorHeading}</h3>
          <p>{error}</p>
          <p className="muted">{copy.result.errorHelp}</p>
        </div>
      </section>
    );
  }

  if (!result) {
    return (
      <section className="result-panel" aria-label={copy.result.emptyLabel}>
        <div className="result-panel-header">
          <span className="eyebrow">{copy.result.eyebrow}</span>
          <h2>{copy.result.emptyTitle}</h2>
          <p>{copy.result.emptyBody}</p>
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
            <strong>{copy.result.guidanceRoute}</strong>
            <small>{copy.result.guidanceRouteDetail}</small>
          </div>
          <div>
            <span className="guidance-icon">
              <Clock3 size={20} />
            </span>
            <strong>{copy.result.guidanceTime}</strong>
            <small>{copy.result.guidanceTimeDetail}</small>
          </div>
          <div>
            <span className="guidance-icon">
              <ShieldAlert size={20} />
            </span>
            <strong>{copy.result.guidanceEvidence}</strong>
            <small>{copy.result.guidanceEvidenceDetail}</small>
          </div>
        </div>
        <p className="empty-note">{copy.result.emptyNote}</p>
      </section>
    );
  }

  const candidate = result.route_status === "candidate_path";
  const sameRoom = result.route_status === "same_room";
  const assessment = assessmentCopy(result.simulation_assessment, language);
  const visibleLegs = expanded ? result.legs : result.legs.slice(0, 5);
  const sourceIds = [
    ...new Set([
      ...splitSourceIds(result.from_endpoint.venue?.source_id),
      ...splitSourceIds(result.to_endpoint.venue?.source_id),
      ...result.legs.flatMap((leg) => splitSourceIds(leg.source_id)),
    ]),
  ];

  return (
    <section
      className="result-panel"
      aria-live="polite"
      aria-label={copy.result.emptyLabel}
    >
      <div className="result-panel-header result-headed">
        <div>
          <span className="eyebrow">{copy.result.resultEyebrow}</span>
          <h2>{routeTitle(result, language)}</h2>
        </div>
        <span
          className={`status-chip ${candidate ? "status-candidate" : sameRoom ? "status-same" : "status-limited"}`}
        >
          {candidate
            ? copy.result.candidateChip
            : sameRoom
              ? copy.result.sameChip
              : copy.result.insufficientChip}
        </span>
      </div>

      <div className="endpoint-line">
        <div>
          <span>{copy.result.origin}</span>
          <strong>
            {result.from_endpoint.venue
              ? venueLabel(result.from_endpoint.venue)
              : result.from_endpoint.reference}
          </strong>
        </div>
        <ArrowRight size={20} aria-hidden="true" />
        <div>
          <span>{copy.result.destination}</span>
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
                <span>{copy.result.travelTime}</span>
                <strong>
                  {formatMinuteRange(
                    result.model_time_min_seconds,
                    result.model_time_max_seconds,
                    language,
                  )}
                </strong>
                <small>
                  {result.model_time_min_seconds}–
                  {result.model_time_max_seconds} {copy.result.uncalibrated}
                </small>
              </div>
              <div className="time-meta">
                <div>
                  <span>{copy.result.breakTime}</span>
                  <strong>
                    {result.gap_minutes ?? "—"} {copy.time.minute}
                  </strong>
                </div>
                <div>
                  <span>{copy.result.buffer}</span>
                  <strong>
                    {formatSeconds(result.buffer_seconds, language)}
                  </strong>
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
                <p>
                  {assessment.detail} {copy.result.notGuarantee}
                </p>
              </div>
            </div>
            {result.step_free_status === "unconfirmed_candidate" && (
              <div className="access-warning">
                <ShieldAlert size={19} aria-hidden="true" />
                <p>
                  <strong>{copy.result.stepWarning}</strong>
                  {copy.result.stepWarningDetail}
                </p>
              </div>
            )}
          </>
        )}

      {sameRoom && (
        <div className="same-room-box">
          <CheckCircle2 size={26} aria-hidden="true" />
          <div>
            <strong>{copy.result.sameHeading}</strong>
            <p>
              {copy.result.sameBefore}{" "}
              {formatSeconds(result.buffer_seconds, language)}{" "}
              {copy.result.sameAfter}
            </p>
          </div>
        </div>
      )}

      {result.route_status === "insufficient_data" && (
        <div className="insufficient-box">
          <AlertCircle size={26} aria-hidden="true" />
          <div>
            <strong>
              {copy.reason[result.reason as keyof typeof copy.reason] ??
                copy.result.insufficientFallback}
            </strong>
            <p>{copy.result.insufficientDetail}</p>
          </div>
        </div>
      )}

      {result.ordinary_alternative && (
        <div className="alternative-box">
          <span className="alternative-label">
            {copy.result.alternativeLabel}
          </span>
          <h3>{copy.result.alternativeTitle}</h3>
          <p>
            {copy.result.alternativeEstimated}{" "}
            {formatMinuteRange(
              result.ordinary_alternative.time_min_seconds,
              result.ordinary_alternative.time_max_seconds,
              language,
            )}
            {language === "en" ? ", " : "，"}
            {result.ordinary_alternative.known_step_legs}{" "}
            {copy.result.alternativeKnown}{" "}
            {result.ordinary_alternative.unknown_step_legs}{" "}
            {copy.result.alternativeUnknown}
          </p>
        </div>
      )}

      {candidate && (
        <div className="route-detail">
          <div className="section-heading">
            <div>
              <span className="eyebrow">{copy.result.legsEyebrow}</span>
              <h3>{copy.result.legsTitle}</h3>
            </div>
            <span className="section-count">
              {result.legs.length} {copy.result.segment}
            </span>
          </div>
          <p className="section-intro">{copy.result.legsIntro}</p>
          <ol className="leg-list">
            {visibleLegs.map((leg) => (
              <li key={leg.edge_id} className="leg-item">
                <span className="leg-marker" aria-hidden="true" />
                <div className="leg-content">
                  <div className="leg-title">
                    <strong>
                      {localizeNodeName(
                        leg.from_node_name ?? leg.from_node_id,
                        language,
                      )}
                    </strong>
                    <ArrowRight size={15} aria-hidden="true" />
                    <strong>
                      {localizeNodeName(
                        leg.to_node_name ?? leg.to_node_id,
                        language,
                      )}
                    </strong>
                  </div>
                  <div className="leg-tags">
                    <span>
                      {copy.edge[leg.edge_type as keyof typeof copy.edge] ??
                        leg.edge_type}
                    </span>
                    <span
                      className={
                        leg.has_steps === "unknown" ? "tag-warning" : ""
                      }
                    >
                      {copy.steps[leg.has_steps as keyof typeof copy.steps] ??
                        leg.has_steps}
                    </span>
                    <span>
                      {copy.evidence[
                        leg.evidence_status as keyof typeof copy.evidence
                      ] ?? leg.evidence_status}
                    </span>
                    {leg.lift_wait_applied && (
                      <span>{copy.result.waitIncluded}</span>
                    )}
                  </div>
                  <div className="leg-foot">
                    <span>
                      {copy.result.estimated}{" "}
                      {formatSeconds(leg.time_min_seconds, language)}–
                      {formatSeconds(leg.time_max_seconds, language)}
                    </span>
                    {leg.source_id && (
                      <span>
                        {copy.result.evidenceId}{" "}
                        {splitSourceIds(leg.source_id).join(", ")}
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
              {expanded
                ? copy.result.collapse
                : interpolate(copy.result.showAll, {
                    count: result.legs.length,
                  })}
            </button>
          )}
        </div>
      )}

      <div className="evidence-section">
        <div className="section-heading">
          <div>
            <span className="eyebrow">{copy.result.evidenceEyebrow}</span>
            <h3>{copy.result.evidenceTitle}</h3>
          </div>
          <BookOpen size={21} aria-hidden="true" />
        </div>
        <div className="evidence-note">
          <Layers3 size={18} aria-hidden="true" />
          <p>
            {copy.result.currentMode}
            {language === "en" ? " " : ""}
            <strong>{copy.mode[result.mode].title}</strong>
            {language === "en" ? "; " : "；"}
            {copy.result.timeModel}
            {language === "en" ? " " : ""}
            <strong>{result.model_id}</strong>
            {language === "en" ? ". " : "。"}
            {copy.result.evidenceVaries}
          </p>
        </div>
        <ul className="disclaimer-list">
          {result.disclaimers.map((item) => (
            <li key={item}>{translateDisclaimer(item, language)}</li>
          ))}
        </ul>
        {sourceIds.length > 0 && (
          <div className="source-block">
            <h4>{copy.result.sourcesTitle}</h4>
            <div className="source-list">
              {sourceIds.map((id) => {
                const entry = sources[id];
                return (
                  <div className="source-item" key={id}>
                    <span className="source-id">{id}</span>
                    <div>
                      <strong>
                        {entry?.title ?? copy.result.sourceFallback}
                      </strong>
                      <small>
                        {entry?.verification_status === "checked"
                          ? copy.result.checked
                          : entry?.verification_status === "indexed_only"
                            ? copy.result.indexed
                            : copy.result.sourceUnknown}
                      </small>
                    </div>
                    {entry?.url && (
                      <a
                        href={entry.url}
                        target="_blank"
                        rel="noreferrer"
                        aria-label={interpolate(copy.result.openSource, {
                          id,
                          title: entry.title,
                        })}
                      >
                        <ExternalLink size={18} aria-hidden="true" />
                      </a>
                    )}
                  </div>
                );
              })}
            </div>
            <p className="source-hint">{copy.result.sourceHint}</p>
          </div>
        )}
      </div>
    </section>
  );
}
