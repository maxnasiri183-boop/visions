import {
  Camera,
  Check,
  ChevronLeft,
  ChevronRight,
  Clock3,
  Layers,
  Search,
  UsersRound,
  X,
} from "lucide-react";
import { routeUrl } from "./navigation";
import { AppearanceEvidence } from "./AppearanceEvidence";
import { useEffect, useRef, useState } from "react";
import { date, fa, Link, Route } from "./types";
import { useData } from "./hooks";

const root = "/api/operator/identified";
type Person = {
  person: string;
  display_name: string;
  source: string;
  last: number;
  appearances: number;
  reference_id: string;
};
type Visit = { id: string; source: string; first: number; last: number };
type Page<T> = { items: T[]; next_offset: number | null; snapshot: number };

function offsetParam(value?: string) {
  const n = Number(value);
  return Number.isSafeInteger(n) && n > 0 ? n : 0;
}

export function Identified({ route, go }: { route: Route; go: Link }) {
  const hours = [1, 24, 168].includes(Number(route.q)) ? Number(route.q) : 24;
  const camera = route.source || "";
  const term = route.term || "";
  const page = offsetParam(route.after),
    visitPage = offsetParam(route.visits);
  const fullHistory = route.visits !== undefined;
  const [draft, setDraft] = useState(term);
  const [playing, setPlaying] = useState("");
  const inspectorTitle = useRef<HTMLHeadingElement>(null);
  const list = useRef<HTMLElement>(null);
  const returnTo = useRef<string | undefined>(history.state?.returnPerson);
  const returnScroll = useRef<number>(history.state?.listScroll || 0);
  const filter = new URLSearchParams({ hours: String(hours), camera });
  const until = route.until;
  if (until) filter.set("snapshot", until);
  const people = useData<Page<Person> & { cameras: string[] }>(
    root +
      "/people?" +
      filter +
      "&limit=25&offset=" +
      page +
      "&term=" +
      encodeURIComponent(term),
    until || route.person || page ? 0 : 5000,
  );
  const anchor = until ?? people.value?.snapshot?.toString();
  const visitFilter = new URLSearchParams(filter);
  if (anchor) visitFilter.set("snapshot", anchor);
  const personQuery = "&person=" + encodeURIComponent(route.person || "");
  const visits = useData<Page<Visit>>(
    route.person && anchor
      ? root +
          "/appearances?" +
          visitFilter +
          personQuery +
          "&limit=" +
          (fullHistory ? 20 : 3) +
          "&offset=" +
          visitPage
      : null,
  );
  const latest = useData<Page<Visit>>(
    route.person && !fullHistory
      ? root +
          "/appearances?limit=1&hours=" +
          hours +
          "&camera=" +
          encodeURIComponent(camera) +
          personQuery
      : null,
    5000,
  );
  const selected = route.appearance || visits.value?.items[0]?.id;
  const currentPerson = people.value?.items.find(
    (p) => p.person === route.person,
  );
  const showNew =
    latest.value?.items[0] &&
    visits.value &&
    latest.value.items[0].id !== visits.value.items[0]?.id;

  useEffect(() => setDraft(term), [term]);
  useEffect(() => {
    function stop() {
      setPlaying("");
    }
    window.addEventListener("popstate", stop);
    return () => window.removeEventListener("popstate", stop);
  }, []);
  useEffect(() => {
    if (!route.person) return;
    inspectorTitle.current?.focus({ preventScroll: true });
    const pane = inspectorTitle.current?.closest("aside");
    if (pane) pane.scrollTop = 0;
    if (window.matchMedia("(max-width: 1180px)").matches) window.scrollTo(0, 0);
  }, [route.person]);
  useEffect(() => {
    if (route.person || !people.value || !returnTo.current) return;
    const button = list.current?.querySelector<HTMLButtonElement>(
      '[data-person="' + CSS.escape(returnTo.current) + '"]',
    );
    button?.focus({ preventScroll: true });
    window.scrollTo(0, returnScroll.current);
    returnTo.current = undefined;
  }, [route.person, people.value]);

  function filters(changes: Partial<Route>) {
    setPlaying("");
    go({
      view: "identified",
      q: String(hours),
      source: camera || undefined,
      term: term || undefined,
      ...changes,
    });
  }
  function open(p: Person) {
    returnTo.current = p.person;
    returnScroll.current = window.scrollY;
    setPlaying("");
    if (!route.person) {
      history.replaceState(
        {
          ...history.state,
          returnPerson: p.person,
          listScroll: window.scrollY,
        },
        "",
        routeUrl({ ...route, until: anchor }),
      );
    }
    go({
      ...route,
      person: p.person,
      appearance: undefined,
      visits: undefined,
      until: anchor,
    });
  }
  function close() {
    returnTo.current = route.person;
    setPlaying("");
    go({
      ...route,
      person: undefined,
      appearance: undefined,
      visits: undefined,
      until: anchor,
    });
  }
  function select(id: string, play: boolean) {
    setPlaying(play ? id : "");
    if (route.appearance !== id) go({ ...route, appearance: id, until: anchor });
  }
  function paginate(field: "after" | "visits", offset: number) {
    setPlaying("");
    go({
      ...route,
      [field]: String(offset),
      until: anchor,
    });
  }
  return (
    <>
      <div className="page-head">
        <h1>افراد شناسایی‌شده</h1>
      </div>
      <form
        className="identity-filters"
        role="search"
        onSubmit={(e) => {
          e.preventDefault();
          filters({ term: draft.trim() || undefined });
        }}
      >
        <div className="identity-search">
          <Search aria-hidden="true" />
          <input
            type="search"
            value={draft}
            aria-label="نام یا شناسهٔ فرد"
            placeholder="نام یا شناسهٔ فرد"
            onChange={(e) => setDraft(e.target.value)}
          />
          <button type="submit" aria-label="جست‌وجوی افراد">
            جست‌وجو
          </button>
        </div>
        <label>
          <Camera aria-hidden="true" />
          <span className="sr">دوربین</span>
          <select
            value={camera}
            onChange={(e) => filters({ source: e.target.value || undefined })}
          >
            <option value="">همهٔ دوربین‌ها</option>
            {Array.from(
              new Set([
                ...(people.value?.cameras || []),
                ...(camera ? [camera] : []),
              ]),
            ).map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </label>
        <label>
          <Clock3 aria-hidden="true" />
          <span className="sr">بازه زمانی</span>
          <select
            value={hours}
            onChange={(e) => filters({ q: e.target.value })}
          >
            {[1, 24, 168].map((h) => (
              <option key={h} value={h}>
                {fa(h)} ساعت گذشته
              </option>
            ))}
          </select>
        </label>
        {until && !route.person && (
          <button type="button" onClick={() => filters({})}>
            به‌روزرسانی فهرست
          </button>
        )}
      </form>
      <div
        className={"identity-workspace" + (route.person ? " inspecting" : "")}
      >
        <section
          className="identity-list"
          ref={list}
          aria-label="افراد شناسایی‌شده"
        >
          {people.error && (
            <div role="alert">
              {people.error}{" "}
              {people.retryable && (
                <button onClick={people.retry}>تلاش دوباره</button>
              )}
            </div>
          )}
          {!people.value && !people.error && (
            <p role="status">در حال دریافت افراد…</p>
          )}
          {people.value?.items.length === 0 && !people.error && (
            <div className="identity-empty">
              <UsersRound aria-hidden="true" />
              <h2>در این محدوده حضوری تأیید نشده است.</h2>
              <p>
                {term
                  ? "نام یا شناسه را تغییر دهید."
                  : "دوربین یا بازهٔ زمانی دیگری را بررسی کنید."}
              </p>
              {(term || camera || hours !== 168) && (
                <button
                  onClick={() =>
                    filters({ source: undefined, term: undefined, q: "168" })
                  }
                >
                  همهٔ دوربین‌ها · هفت روز گذشته
                </button>
              )}
            </div>
          )}
          {!!people.value?.items.length && (
            <div className="identity-columns" aria-hidden="true">
              <span>فرد</span>
              <span>تعداد حضورها</span>
              <span>آخرین دوربین</span>
              <span>آخرین حضور</span>
            </div>
          )}
          {people.value?.items.map((p) => (
            <button
              className="record-row person-row"
              key={p.person}
              data-person={p.person}
              aria-pressed={route.person === p.person}
              onClick={() => open(p)}
            >
              <span className="person-name">
                <img
                  loading="lazy"
                  alt="تصویر مرجع"
                  src={
                    "/api/identity/references/" +
                    encodeURIComponent(p.reference_id) +
                    "/face-thumbnail"
                  }
                />
                <strong>
                  <bdi>{p.display_name || p.person}</bdi>
                </strong>
              </span>
              <span>
                <Layers aria-hidden="true" />
                {fa(p.appearances)} حضور
              </span>
              <span>
                <Camera aria-hidden="true" />
                <bdi>{p.source}</bdi>
              </span>
              <time dateTime={new Date(p.last * 1000).toISOString()}>
                {date(p.last)}
              </time>
            </button>
          ))}
          {(page > 0 || people.value?.next_offset != null) && (
            <nav className="identity-pages" aria-label="صفحه‌های افراد">
              {page > 0 && (
                <button
                  onClick={() => paginate("after", Math.max(0, page - 25))}
                >
                  <ChevronRight />
                  قبلی
                </button>
              )}
              {people.value?.next_offset != null && (
                <button
                  onClick={() => paginate("after", people.value!.next_offset!)}
                >
                  بعدی
                  <ChevronLeft />
                </button>
              )}
            </nav>
          )}
        </section>
        {route.person && (
          <aside
            className="person-inspector"
            aria-labelledby="inspector-person"
            onKeyDown={(e) => {
              if (e.key === "Escape") {
                e.preventDefault();
                close();
              }
            }}
          >
            <header>
              <h2 id="inspector-person" tabIndex={-1} ref={inspectorTitle}>
                <bdi>{currentPerson?.display_name || route.person}</bdi>
              </h2>
              <button
                className="icon-only"
                onClick={close}
                aria-label="بازگشت به افراد"
                title="بازگشت به افراد"
              >
                <X />
              </button>
            </header>
            {currentPerson && (
              <p className="reviewed-mark">
                <Check />
                حضور تأییدشده
              </p>
            )}
            {selected && (
              <AppearanceEvidence
                key={selected}
                id={selected}
                person={route.person}
                play={playing === selected}
              />
            )}
            <section className="visit-history">
              <h3>{fullHistory ? "تاریخچهٔ حضورها" : "حضورهای اخیر"}</h3>
              {showNew && (
                <button
                  onClick={() =>
                    go({
                      ...route,
                      until: String(latest.value!.snapshot),
                      appearance: selected,
                    })
                  }
                >
                  حضور تازه در دسترس است
                </button>
              )}
              {visits.error && (
                <div role="alert">
                  {visits.error}{" "}
                  {visits.retryable && (
                    <button onClick={visits.retry}>تلاش دوباره</button>
                  )}
                </div>
              )}
              {!visits.error && !people.error && !visits.value && (
                <p role="status">در حال دریافت حضورها…</p>
              )}
              {visits.value?.items.length === 0 && (
                <p>در این محدوده حضوری برای این فرد پیدا نشد.</p>
              )}
              {visits.value?.items.map((v) => (
                <div className="visit-row" key={v.id}>
                  <button
                    className="visit-choice"
                    aria-pressed={selected === v.id}
                    onClick={() => select(v.id, false)}
                  >
                    <bdi>{v.source}</bdi>
                    <small>
                      {date(v.first)} تا {date(v.last)}
                    </small>
                  </button>
                  <button
                    className="visit-play"
                    onClick={() => select(v.id, true)}
                  >
                    مشاهده ویدیو
                  </button>
                </div>
              ))}
              {selected &&
                visits.value &&
                !visits.value.items.some((v) => v.id === selected) && (
                  <button onClick={() => select(selected, true)}>
                    مشاهده ویدیوی حضور انتخاب‌شده
                  </button>
                )}
              {!fullHistory && visits.value?.next_offset != null && (
                <button onClick={() => paginate("visits", 0)}>
                  همهٔ حضورها
                </button>
              )}
              {fullHistory && (
                <nav className="identity-pages" aria-label="صفحه‌های حضورها">
                  <button onClick={() => go({ ...route, visits: undefined })}>
                    حضورهای اخیر
                  </button>
                  {visitPage > 0 && (
                    <button
                      onClick={() =>
                        paginate("visits", Math.max(0, visitPage - 20))
                      }
                    >
                      قبلی
                    </button>
                  )}
                  {visits.value?.next_offset != null && (
                    <button
                      onClick={() =>
                        paginate("visits", visits.value!.next_offset!)
                      }
                    >
                      بعدی
                    </button>
                  )}
                </nav>
              )}
            </section>
          </aside>
        )}
      </div>
    </>
  );
}
