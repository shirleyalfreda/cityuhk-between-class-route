import { useEffect, useId, useRef, useState } from "react";
import { ChevronDown, LoaderCircle, MapPin, Search } from "lucide-react";
import { searchVenues } from "../api";
import { venueLabel } from "../content";
import type { Venue } from "../types";

interface Props {
  label: string;
  hint: string;
  value: Venue | null;
  onChange: (value: Venue | null) => void;
  invalid?: boolean;
}

export default function VenueCombobox({
  label,
  hint,
  value,
  onChange,
  invalid,
}: Props) {
  const id = useId();
  const listId = `${id}-list`;
  const [query, setQuery] = useState(value ? venueLabel(value) : "");
  const [items, setItems] = useState<Venue[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (value) setQuery(venueLabel(value));
  }, [value]);

  useEffect(() => {
    if (!open) return;
    const controller = new AbortController();
    const timer = window.setTimeout(
      () => {
        setLoading(true);
        setError("");
        searchVenues(value ? value.venue_id : query.trim(), controller.signal)
          .then(({ venues }) => {
            setItems(venues);
            setActive(-1);
          })
          .catch((cause: unknown) => {
            if (cause instanceof DOMException && cause.name === "AbortError")
              return;
            setItems([]);
            setError("无法读取场地目录，请检查后端服务。");
          })
          .finally(() => {
            if (!controller.signal.aborted) setLoading(false);
          });
      },
      value ? 0 : 180,
    );
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [open, query, value]);

  function choose(venue: Venue) {
    onChange(venue);
    setQuery(venueLabel(venue));
    setOpen(false);
    setActive(-1);
    inputRef.current?.focus();
  }

  return (
    <div className="venue-field">
      <label htmlFor={id} className="field-label">
        {label}
      </label>
      <div className={`combobox-shell ${invalid ? "is-invalid" : ""}`}>
        <MapPin size={18} aria-hidden="true" className="input-icon" />
        <input
          ref={inputRef}
          id={id}
          type="text"
          role="combobox"
          aria-autocomplete="list"
          aria-expanded={open}
          aria-controls={listId}
          aria-activedescendant={
            open && active >= 0 ? `${id}-option-${active}` : undefined
          }
          aria-invalid={invalid || undefined}
          autoComplete="off"
          value={query}
          placeholder="搜索楼宇、教室或场地编号"
          onFocus={() => setOpen(true)}
          onBlur={() => window.setTimeout(() => setOpen(false), 120)}
          onChange={(event) => {
            setQuery(event.target.value);
            onChange(null);
            setOpen(true);
          }}
          onKeyDown={(event) => {
            if (event.key === "Escape") {
              setOpen(false);
              return;
            }
            if (event.key === "ArrowDown") {
              event.preventDefault();
              setOpen(true);
              setActive((current) => Math.min(current + 1, items.length - 1));
            }
            if (event.key === "ArrowUp") {
              event.preventDefault();
              setActive((current) => Math.max(current - 1, 0));
            }
            if (event.key === "Enter" && open && active >= 0 && items[active]) {
              event.preventDefault();
              choose(items[active]);
            }
          }}
        />
        <button
          type="button"
          className="combobox-toggle"
          aria-label={`显示${label}选项`}
          onClick={() => {
            setOpen((current) => !current);
            inputRef.current?.focus();
          }}
        >
          <ChevronDown size={17} aria-hidden="true" />
        </button>
        {open && (
          <div
            className="suggestion-panel"
            id={listId}
            role="listbox"
            aria-label={`${label}搜索结果`}
          >
            <div className="suggestion-heading">
              <Search size={14} aria-hidden="true" /> 场地目录
            </div>
            {loading && (
              <p className="suggestion-message">
                <LoaderCircle size={16} className="spin" /> 正在搜索…
              </p>
            )}
            {!loading && error && (
              <p className="suggestion-message error-text">{error}</p>
            )}
            {!loading && !error && items.length === 0 && (
              <p className="suggestion-message">
                未找到匹配场地，请尝试楼宇代码或房号。
              </p>
            )}
            {!loading &&
              !error &&
              items.map((venue, index) => (
                <button
                  key={venue.venue_id}
                  id={`${id}-option-${index}`}
                  type="button"
                  role="option"
                  aria-selected={active === index}
                  className={`suggestion-item ${active === index ? "is-active" : ""}`}
                  onMouseDown={(event) => event.preventDefault()}
                  onClick={() => choose(venue)}
                >
                  <span>
                    <strong>{venueLabel(venue)}</strong>
                    <small>{venue.venue_id}</small>
                  </span>
                  {!venue.node_id && <em>路网资料不足</em>}
                </button>
              ))}
            {!loading && !error && items.length > 0 && (
              <div className="suggestion-footer">
                请从列表选择，避免同名教室混淆
              </div>
            )}
          </div>
        )}
      </div>
      <p className="field-hint">
        {value && !value.node_id
          ? "该场地已收录，但尚无可用于计算的路网节点。"
          : hint}
      </p>
    </div>
  );
}
