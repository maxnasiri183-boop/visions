import { Camera, ChevronLeft } from "lucide-react";
import { useData } from "./hooks";
import { routeUrl } from "./navigation";
import { Link, Route } from "./types";
import { labels } from "./Shell";

export function Cameras({ route, go }: { route: Route; go: Link }) {
  const listing = useData<{ sources: string[] }>(
    route.source ? null : "/api/operator/recordings",
  );
  function link(target: Route, label: string) {
    return (
      <a
        key={label}
        href={routeUrl(target)}
        onClick={(e) => {
          if (!e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey) {
            e.preventDefault();
            go(target);
          }
        }}
      >
        {label}
      </a>
    );
  }
  return (
    <>
      <div className="page-head">
        <h1>{route.source ? <bdi>{route.source}</bdi> : labels.cameras}</h1>
        {route.source && link({ view: "cameras" }, "همهٔ دوربین‌ها")}
      </div>
      <div className="camera-actions">
        {(["live", "recordings", "detections"] as const).map((view) =>
          link({ view, source: route.source }, labels[view]),
        )}
        {route.source &&
          document.documentElement.dataset.identityPilot &&
          link(
            { view: "identified", source: route.source },
            "افراد این دوربین",
          )}
      </div>
      {!route.source && (
        <section className="source-list" aria-label="دوربین‌ها">
          {listing.error && <p role="alert">{listing.error}</p>}
          {!listing.value && !listing.error && (
            <p role="status">در حال دریافت دوربین‌ها…</p>
          )}
          {listing.value?.sources.length === 0 && <p>دوربینی ثبت نشده است.</p>}
          {listing.value?.sources.map((source) => (
            <div key={source}>
              <Camera aria-hidden="true" />
              {link({ view: "cameras", source }, source)}
              <ChevronLeft aria-hidden="true" />
            </div>
          ))}
        </section>
      )}
    </>
  );
}
