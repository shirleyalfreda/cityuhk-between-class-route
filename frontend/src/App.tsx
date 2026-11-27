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
import { examples } from "./content";
import { defaultLanguage, getCopy, interpolate, languageOptions } from "./i18n";
import type { Language } from "./i18n";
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

function errorMessage(error: unknown, language: Language) {
  const copy = getCopy(language).errors;
  if (!(error instanceof ApiError)) return copy.unexpected;
  if (error.status === 0) return copy.connection;
  if (error.status === 503) return copy.loading;
  if (error.status === 422) return copy.invalid;
  if (error.status === 404) return copy.notFound;
  return interpolate(copy.http, { status: error.status });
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
  const [language, setLanguage] = useState<Language>(() => {
    try {
      const stored = window.localStorage.getItem("cityuhk-route-language");
      return languageOptions.some((option) => option.value === stored)
        ? (stored as Language)
        : defaultLanguage;
    } catch {
      return defaultLanguage;
    }
  });
  const [fromVenue, setFromVenue] = useState<Venue | null>(null);
  const [toVenue, setToVenue] = useState<Venue | null>(null);
  const [fromTime, setFromTime] = useState("11:50");
  const [toTime, setToTime] = useState("12:00");
  const [mode, setMode] = useState<RouteMode>("ordinary");
  const [result, setResult] = useState<RouteData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [formError, setFormError] = useState<"venues" | "time" | null>(null);
  const requestRef = useRef<AbortController | null>(null);

  useEffect(() => () => requestRef.current?.abort(), []);

  useEffect(() => {
    document.documentElement.lang = language;
    document.title = getCopy(language).meta.title;
    document
      .querySelector('meta[name="description"]')
      ?.setAttribute("content", getCopy(language).meta.description);
    try {
      window.localStorage.setItem("cityuhk-route-language", language);
    } catch {
      // The page still works when browser storage is unavailable.
    }
  }, [language]);

  const gapMinutes = minutesBetween(fromTime, toTime);
  const copy = getCopy(language);

  function clearResult() {
    requestRef.current?.abort();
    setLoading(false);
    setResult(null);
    setError(null);
    setFormError(null);
  }

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!fromVenue || !toVenue) {
      setFormError("venues");
      return;
    }
    if (gapMinutes === null || gapMinutes < 0) {
      setFormError("time");
      return;
    }
    requestRef.current?.abort();
    const controller = new AbortController();
    requestRef.current = controller;
    setFormError(null);
    setResult(null);
    setError(null);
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
      if (!controller.signal.aborted) setError(cause);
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
      if (!controller.signal.aborted) setError(cause);
    } finally {
      if (!controller.signal.aborted) setLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <div className="utility-bar">
        <div className="container utility-content">
          <span>{copy.header.student}</span>
          <span>{copy.header.course}</span>
        </div>
      </div>
      <header className="site-header">
        <div className="container header-inner">
          <a className="brand" href="#top" aria-label={copy.header.backTop}>
            <span className="brand-mark" aria-hidden="true">
              <span />
              <span />
              <span />
            </span>
            <span className="brand-copy">
              <strong>
                CityUHK <em>Class Routes</em>
              </strong>
              <small>{copy.header.brandSubtitle}</small>
            </span>
          </a>
          <nav aria-label={copy.header.navLabel}>
            <a href="#planner">{copy.header.planner}</a>
            <a href="#method">{copy.header.method}</a>
            <a href="#about">{copy.header.about}</a>
          </nav>
          <label className="language-switcher">
            <span className="sr-only">{copy.header.language}</span>
            <select
              aria-label={copy.header.language}
              value={language}
              onChange={(event) => setLanguage(event.target.value as Language)}
            >
              {languageOptions.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
          <span className="header-badge">{copy.header.badge}</span>
        </div>
      </header>

      <main id="top">
        <div className="container breadcrumb" aria-label={copy.header.location}>
          <span>CityUHK</span>
          <ChevronRight size={15} aria-hidden="true" />
          <span>{copy.header.planner}</span>
        </div>
        <section className="hero">
          <div className="container hero-inner">
            <div className="hero-copy">
              <span className="hero-kicker">
                <span className="kicker-dot" /> {copy.hero.kicker}
              </span>
              <h1>
                {copy.hero.firstLine}
                <br />
                <span>{copy.hero.secondLine}</span>
              </h1>
              <p>{copy.hero.description}</p>
              <a className="hero-link" href="#planner">
                {copy.hero.action} <ArrowRight size={18} aria-hidden="true" />
              </a>
            </div>
            <HeroIllustration />
          </div>
        </section>

        <section id="planner" className="planner-section container">
          <div className="section-lead">
            <div>
              <span className="eyebrow">{copy.form.eyebrow}</span>
              <h2>{copy.header.planner}</h2>
              <p>{copy.form.sectionIntro}</p>
            </div>
            <span className="prototype-note">
              <Info size={17} aria-hidden="true" /> {copy.header.unofficial}
            </span>
          </div>
          <div className="planner-grid">
            <aside className="form-panel" aria-labelledby="form-title">
              <div className="form-panel-heading">
                <span className="eyebrow">{copy.form.eyebrow}</span>
                <h3 id="form-title">{copy.form.title}</h3>
                <p>{copy.form.intro}</p>
              </div>
              <form onSubmit={submit} noValidate>
                <VenueCombobox
                  label={copy.form.origin}
                  hint={copy.form.originHint}
                  language={language}
                  value={fromVenue}
                  invalid={Boolean(formError && !fromVenue)}
                  onChange={(value) => {
                    clearResult();
                    setFromVenue(value);
                  }}
                />
                <VenueCombobox
                  label={copy.form.destination}
                  hint={copy.form.destinationHint}
                  language={language}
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
                    <strong>{copy.form.timeHeading}</strong>
                  </div>
                  <div className="time-inputs">
                    <label>
                      {copy.form.endTime}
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
                      {copy.form.startTime}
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
                    <span>{copy.form.available}</span>
                    <strong>
                      {gapMinutes !== null && gapMinutes >= 0
                        ? `${gapMinutes} ${copy.time.minute}`
                        : copy.form.adjustTime}
                    </strong>
                  </div>
                </div>
                <fieldset className="mode-fieldset">
                  <legend>{copy.form.modeLegend}</legend>
                  <div className="mode-options">
                    {(Object.keys(copy.mode) as RouteMode[]).map((key) => (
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
                          <strong>{copy.mode[key].title}</strong>
                          <small>{copy.mode[key].detail}</small>
                        </span>
                      </label>
                    ))}
                  </div>
                </fieldset>
                {formError && (
                  <p className="form-error" role="alert">
                    {formError === "venues"
                      ? copy.form.missingVenues
                      : copy.form.invalidTime}
                  </p>
                )}
                <button
                  type="submit"
                  className="submit-button"
                  disabled={loading}
                >
                  <SearchCheck size={20} aria-hidden="true" />
                  {loading ? copy.form.submitting : copy.form.submit}
                </button>
                <p className="form-note">{copy.form.note}</p>
              </form>
              <div className="examples">
                <div className="examples-heading">
                  <span>{copy.form.examples}</span>
                  <small>{copy.form.examplesSource}</small>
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
                        <strong>{copy.examples[example.id].title}</strong>
                        <small>{copy.examples[example.id].detail}</small>
                      </span>
                      <ChevronRight size={18} aria-hidden="true" />
                    </button>
                  ))}
                </div>
              </div>
            </aside>
            <RouteResult
              result={result}
              loading={loading}
              error={error ? errorMessage(error, language) : ""}
              language={language}
            />
          </div>
        </section>

        <section id="method" className="method-section">
          <div className="container">
            <div className="method-top">
              <div>
                <span className="eyebrow">{copy.method.eyebrow}</span>
                <h2>{copy.method.title}</h2>
              </div>
              <p>{copy.method.intro}</p>
            </div>
            <div className="method-cards">
              <article>
                <span className="method-icon">
                  <MapPin size={24} />
                </span>
                <h3>{copy.method.directory}</h3>
                <p>{copy.method.directoryBody}</p>
              </article>
              <article>
                <span className="method-icon">
                  <Compass size={24} />
                </span>
                <h3>{copy.method.graph}</h3>
                <p>{copy.method.graphBody}</p>
              </article>
              <article>
                <span className="method-icon">
                  <Clock3 size={24} />
                </span>
                <h3>{copy.method.model}</h3>
                <p>{copy.method.modelBody}</p>
              </article>
            </div>
            <div className="method-callout">
              <ShieldCheck size={24} aria-hidden="true" />
              <div>
                <strong>{copy.method.warning}</strong>
                <p>{copy.method.warningBody}</p>
              </div>
            </div>
          </div>
        </section>

        <section id="about" className="about-section container">
          <div className="about-icon">
            <Database size={28} aria-hidden="true" />
          </div>
          <div>
            <span className="eyebrow">{copy.about.eyebrow}</span>
            <h2>{copy.about.title}</h2>
            <p>{copy.about.body}</p>
          </div>
          <a
            href="https://www.cityu.edu.hk/visit/way-finding-system-on-campus"
            target="_blank"
            rel="noreferrer"
          >
            {copy.about.link} <ArrowRight size={17} aria-hidden="true" />
          </a>
        </section>
      </main>
      <footer className="site-footer">
        <div className="container footer-inner">
          <div>
            <strong>CityUHK Class Routes</strong>
            <span>{copy.footer.project}</span>
          </div>
          <p>{copy.footer.notice}</p>
          <a href="#top">{copy.footer.top}</a>
        </div>
      </footer>
    </div>
  );
}
