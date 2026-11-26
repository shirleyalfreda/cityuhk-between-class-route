import { useEffect, useRef, useState } from "react";
import {
  ArrowRight,
  ChevronRight,
  Clock3,
  Compass,
  Database,
  Info,
  MapPin,
  SearchCheck,
  ShieldCheck,
} from "lucide-react";
import { ApiError, getRoute, getVenue } from "./api";
import VenueCombobox from "./components/VenueCombobox";
import RouteResult from "./components/RouteResult";
import { examples, modeCopy } from "./content";
import type { RouteMode, RouteResult as RouteData, Venue } from "./types";

function minutesBetween(from: string, to: string) {
  if (!from || !to) return null;
  const [fromHour, fromMinute] = from.split(":").map(Number);
  const [toHour, toMinute] = to.split(":").map(Number);
  if (
    [fromHour, fromMinute, toHour, toMinute].some(
      (value) => !Number.isFinite(value),
    )
  )
    return null;
  return toHour * 60 + toMinute - (fromHour * 60 + fromMinute);
}

function errorMessage(error: unknown) {
  return error instanceof ApiError
    ? error.message
    : "查询时发生意外错误，请稍后重试。";
}

function HeroIllustration() {
  return (
    <svg
      className="hero-illustration"
      viewBox="0 0 430 270"
      fill="none"
      aria-hidden="true"
    >
      <circle cx="336" cy="84" r="110" fill="white" fillOpacity=".06" />
      <circle
        cx="351"
        cy="77"
        r="70"
        stroke="white"
        strokeOpacity=".14"
        strokeWidth="1"
      />
      <path
        d="M43 214H399"
        stroke="white"
        strokeOpacity=".17"
        strokeWidth="2"
      />
      <path
        d="M75 206V93L126 71L176 92V206M100 93V206M151 94V206"
        stroke="white"
        strokeOpacity=".33"
        strokeWidth="2"
      />
      <path
        d="M214 206V47L262 27L309 49V206M238 47V206M286 48V206"
        stroke="white"
        strokeOpacity=".46"
        strokeWidth="2"
      />
      <path
        d="M332 206V106L368 91L401 106V206"
        stroke="white"
        strokeOpacity=".25"
        strokeWidth="2"
      />
      <path
        d="M77 130H177M77 163H177M214 90H309M214 133H309M214 174H309M332 143H401M332 175H401"
        stroke="white"
        strokeOpacity=".24"
      />
      <path
        d="M110 211C135 191 159 209 187 194C219 177 225 205 257 181C288 157 317 186 351 151"
        stroke="#ffce7d"
        strokeWidth="4"
        strokeLinecap="round"
        strokeDasharray="1 10"
      />
      <circle
        cx="110"
        cy="211"
        r="10"
        fill="#ffce7d"
        stroke="white"
        strokeWidth="3"
      />
      <circle
        cx="351"
        cy="151"
        r="10"
        fill="white"
        stroke="#ffce7d"
        strokeWidth="3"
      />
      <path d="M106 210h8M347 151h8" stroke="#8d174f" strokeWidth="2" />
    </svg>
  );
}

export default function App() {
  const [fromVenue, setFromVenue] = useState<Venue | null>(null);
  const [toVenue, setToVenue] = useState<Venue | null>(null);
  const [fromTime, setFromTime] = useState("11:50");
  const [toTime, setToTime] = useState("12:00");
  const [mode, setMode] = useState<RouteMode>("ordinary");
  const [result, setResult] = useState<RouteData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const requestRef = useRef<AbortController | null>(null);

  useEffect(() => () => requestRef.current?.abort(), []);

  const gapMinutes = minutesBetween(fromTime, toTime);

  function clearResult() {
    requestRef.current?.abort();
    setLoading(false);
    setResult(null);
    setError("");
    setFormError("");
  }

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!fromVenue || !toVenue) {
      setFormError("请从场地目录中分别选择上一堂课和下一堂课的教室。");
      return;
    }
    if (gapMinutes === null || gapMinutes < 0) {
      setFormError(
        "下一堂课的开始时间不能早于上一堂课的结束时间；当前仅支持同一天的课间。",
      );
      return;
    }
    requestRef.current?.abort();
    const controller = new AbortController();
    requestRef.current = controller;
    setFormError("");
    setResult(null);
    setError("");
    setLoading(true);
    try {
      const data = await getRoute(
        fromVenue.venue_id,
        toVenue.venue_id,
        mode,
        gapMinutes,
        controller.signal,
      );
      if (!controller.signal.aborted) setResult(data);
    } catch (cause) {
      if (!controller.signal.aborted) setError(errorMessage(cause));
    } finally {
      if (!controller.signal.aborted) setLoading(false);
    }
  }

  async function loadExample(example: (typeof examples)[number]) {
    clearResult();
    const controller = new AbortController();
    requestRef.current = controller;
    setLoading(true);
    try {
      const [origin, destination] = await Promise.all([
        getVenue(example.from, controller.signal),
        getVenue(example.to, controller.signal),
      ]);
      if (controller.signal.aborted) return;
      setFromVenue(origin);
      setToVenue(destination);
      setFromTime("11:50");
      setToTime("12:00");
      setMode("ordinary");
      const data = await getRoute(
        origin.venue_id,
        destination.venue_id,
        "ordinary",
        10,
        controller.signal,
      );
      if (!controller.signal.aborted) setResult(data);
    } catch (cause) {
      if (!controller.signal.aborted) setError(errorMessage(cause));
    } finally {
      if (!controller.signal.aborted) setLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <div className="utility-bar">
        <div className="container utility-content">
          <span>City University of Hong Kong · Student project</span>
          <span>DSC5003 · Database Application Development</span>
        </div>
      </div>
      <header className="site-header">
        <div className="container header-inner">
          <a className="brand" href="#top" aria-label="返回课间路线评估顶部">
            <span className="brand-mark" aria-hidden="true">
              <span />
              <span />
              <span />
            </span>
            <span className="brand-copy">
              <strong>
                CityUHK <em>Class Routes</em>
              </strong>
              <small>课间路线与赶课评估</small>
            </span>
          </a>
          <nav aria-label="页面导航">
            <a href="#planner">路线评估</a>
            <a href="#method">资料与方法</a>
            <a href="#about">项目说明</a>
          </nav>
          <span className="header-badge">课程项目原型</span>
        </div>
      </header>

      <main id="top">
        <div className="container breadcrumb" aria-label="当前位置">
          <span>CityUHK</span>
          <ChevronRight size={15} aria-hidden="true" />
          <span>课间路线评估</span>
        </div>
        <section className="hero">
          <div className="container hero-inner">
            <div className="hero-copy">
              <span className="hero-kicker">
                <span className="kicker-dot" /> BETWEEN-CLASS ROUTE PLANNER
              </span>
              <h1>
                下一堂课，
                <br />
                <span>这段路有把握吗？</span>
              </h1>
              <p>
                以城大教学场地与有来源的候选路网为依据，比较课间时间与路线估算。看清资料能够说明什么，也看清尚未确认的地方。
              </p>
              <a className="hero-link" href="#planner">
                开始评估 <ArrowRight size={18} aria-hidden="true" />
              </a>
            </div>
            <HeroIllustration />
          </div>
        </section>

        <section id="planner" className="planner-section container">
          <div className="section-lead">
            <div>
              <span className="eyebrow">PLAN YOUR NEXT CLASS</span>
              <h2>课间路线评估</h2>
              <p>输入相邻两堂课的教室与时间，系统会返回当前证据支持的结果。</p>
            </div>
            <span className="prototype-note">
              <Info size={17} aria-hidden="true" /> 非官方导航服务
            </span>
          </div>
          <div className="planner-grid">
            <aside className="form-panel" aria-labelledby="form-title">
              <div className="form-panel-heading">
                <span className="eyebrow">输入课间安排</span>
                <h3 id="form-title">从教室到教室</h3>
                <p>请选择场地目录中的教室，避免相同房号产生歧义。</p>
              </div>
              <form onSubmit={submit} noValidate>
                <VenueCombobox
                  label="上一堂课的教室"
                  hint="可输入 LI-1503、楼宇代码或房号"
                  value={fromVenue}
                  invalid={Boolean(formError && !fromVenue)}
                  onChange={(value) => {
                    clearResult();
                    setFromVenue(value);
                  }}
                />
                <VenueCombobox
                  label="下一堂课的教室"
                  hint="从搜索结果中选择准确场地"
                  value={toVenue}
                  invalid={Boolean(formError && !toVenue)}
                  onChange={(value) => {
                    clearResult();
                    setToVenue(value);
                  }}
                />
                <div className="time-group">
                  <div className="time-heading">
                    <Clock3 size={18} aria-hidden="true" />
                    <strong>课间时间</strong>
                  </div>
                  <div className="time-inputs">
                    <label>
                      上一堂课结束
                      <input
                        type="time"
                        value={fromTime}
                        onChange={(event) => {
                          clearResult();
                          setFromTime(event.target.value);
                        }}
                      />
                    </label>
                    <label>
                      下一堂课开始
                      <input
                        type="time"
                        value={toTime}
                        onChange={(event) => {
                          clearResult();
                          setToTime(event.target.value);
                        }}
                      />
                    </label>
                  </div>
                  <div
                    className={`gap-display ${gapMinutes !== null && gapMinutes < 0 ? "gap-invalid" : ""}`}
                  >
                    <span>可用课间</span>
                    <strong>
                      {gapMinutes !== null && gapMinutes >= 0
                        ? `${gapMinutes} 分钟`
                        : "请调整时间"}
                    </strong>
                  </div>
                </div>
                <fieldset className="mode-fieldset">
                  <legend>路线模式</legend>
                  <div className="mode-options">
                    {(Object.keys(modeCopy) as RouteMode[]).map((key) => (
                      <label
                        key={key}
                        className={`mode-option ${mode === key ? "selected" : ""}`}
                      >
                        <input
                          type="radio"
                          name="route-mode"
                          value={key}
                          checked={mode === key}
                          onChange={() => {
                            clearResult();
                            setMode(key);
                          }}
                        />
                        <span className="radio-visual" aria-hidden="true" />
                        <span>
                          <strong>{modeCopy[key].title}</strong>
                          <small>{modeCopy[key].detail}</small>
                        </span>
                      </label>
                    ))}
                  </div>
                </fieldset>
                {formError && (
                  <p className="form-error" role="alert">
                    {formError}
                  </p>
                )}
                <button
                  type="submit"
                  className="submit-button"
                  disabled={loading}
                >
                  <SearchCheck size={20} aria-hidden="true" />
                  {loading ? "正在评估…" : "评估课间路线"}
                </button>
                <p className="form-note">
                  系统使用模型假设估算时间，不提供实时升降机状态或准时保证。
                </p>
              </form>
              <div className="examples">
                <div className="examples-heading">
                  <span>快速试用</span>
                  <small>来自仓库 demo_cases.json</small>
                </div>
                <div className="example-list">
                  {examples.map((example) => (
                    <button
                      type="button"
                      key={example.id}
                      disabled={loading}
                      onClick={() => loadExample(example)}
                    >
                      <span>
                        <strong>{example.title}</strong>
                        <small>{example.detail}</small>
                      </span>
                      <ChevronRight size={18} aria-hidden="true" />
                    </button>
                  ))}
                </div>
              </div>
            </aside>
            <RouteResult result={result} loading={loading} error={error} />
          </div>
        </section>

        <section id="method" className="method-section">
          <div className="container">
            <div className="method-top">
              <div>
                <span className="eyebrow">UNDERSTAND THE EVIDENCE</span>
                <h2>资料与方法</h2>
              </div>
              <p>
                每个结果都保留来源与不确定性。场地被收录，不代表它已经具备完整的可计算路线。
              </p>
            </div>
            <div className="method-cards">
              <article>
                <span className="method-icon">
                  <MapPin size={24} />
                </span>
                <h3>场地目录</h3>
                <p>
                  从已整理的城大教学场地中搜索教室；结果保留楼宇代码、场地编号及来源。
                </p>
              </article>
              <article>
                <span className="method-icon">
                  <Compass size={24} />
                </span>
                <h3>候选路网</h3>
                <p>
                  由有来源的节点和连接段构成。路径连续也不代表每一处门口和当前通行状态都已确认。
                </p>
              </article>
              <article>
                <span className="method-icon">
                  <Clock3 size={24} />
                </span>
                <h3>时间模型</h3>
                <p>
                  按各路段的假设时间区间求和，并与课间时长和独立的安全余量比较。
                </p>
              </article>
            </div>
            <div className="method-callout">
              <ShieldCheck size={24} aria-hidden="true" />
              <div>
                <strong>无台阶候选 ≠ 已确认无障碍</strong>
                <p>
                  “排除已知台阶”模式仍保留台阶状态未知的路段。只有每段都有相应官方证据时，才会返回已确认无台阶候选。
                </p>
              </div>
            </div>
          </div>
        </section>

        <section id="about" className="about-section container">
          <div className="about-icon">
            <Database size={28} aria-hidden="true" />
          </div>
          <div>
            <span className="eyebrow">ABOUT THIS PROJECT</span>
            <h2>为课程作业建立的研究原型</h2>
            <p>
              本工具属于 DSC5003 Track 1 小组项目。当前界面通过场地搜索和路线
              API
              评估用户输入的相邻课堂；全校课程表查询尚未接入。演示案例来自项目仓库中的样本，不代表个人真实课表。
            </p>
          </div>
          <a
            href="https://www.cityu.edu.hk/visit/way-finding-system-on-campus"
            target="_blank"
            rel="noreferrer"
          >
            查看城大导览资料 <ArrowRight size={17} aria-hidden="true" />
          </a>
        </section>
      </main>
      <footer className="site-footer">
        <div className="container footer-inner">
          <div>
            <strong>CityUHK Class Routes</strong>
            <span>DSC5003 · 课程项目原型</span>
          </div>
          <p>
            本页面不是香港城市大学官方服务。出行前请以学校最新公布的信息及现场情况为准。
          </p>
          <a href="#top">返回顶部 ↑</a>
        </div>
      </footer>
    </div>
  );
}
