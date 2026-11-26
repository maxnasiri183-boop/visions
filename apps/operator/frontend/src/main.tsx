import { routeUrl } from "./navigation";
import { Cameras } from "./Cameras";
import { Detections } from "./Detections";
import { Identified } from "./Identified";
import { GalleryPage } from "./Gallery";
import { Health } from "./Health";
import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { Route, View } from "./types";
import { VideoPage } from "./Video";
import { Search } from "./Search";
import "./style.css";
import { homeView, labels, ShellHeader } from "./Shell";
function read(): Route {
  const q = new URLSearchParams(location.search),
    view = q.get("view") as View;
  return {
    view: document.documentElement.dataset.galleryFixture
      ? "gallery"
      : Object.hasOwn(labels, view) &&
          (view !== "identified" ||
            document.documentElement.dataset.identityPilot)
        ? view
        : q.has("occ") || q.has("frame") || q.has("face") || q.has("source")
          ? "live"
          : homeView(),
    source: q.get("source") || undefined,
    occ: q.get("occ") || undefined,
    frame: q.has("frame") ? Number(q.get("frame")) : undefined,
    face: q.get("face") || undefined,
    q: q.get("q") || undefined,
    status: q.get("status") || undefined,
    after: q.get("after") || undefined,
    appearance: q.get("appearance") || undefined,
    person: q.get("person") || undefined,
    version: q.get("version") || undefined,
    term: q.get("term") || undefined,
    until: q.get("until") || undefined,
    visits: q.get("visits") || undefined,
    originSource: q.get("originSource") || undefined,
    originOcc: q.get("originOcc") || undefined,
    originFrame: q.has("originFrame")
      ? Number(q.get("originFrame"))
      : undefined,
    originFace: q.get("originFace") || undefined,
    originView: q.has("originView")
      ? q.get("originView") === "live"
        ? "live"
        : "recordings"
      : undefined,
  };
}
function App() {
  const [route, setRoute] = useState(read);
  function go(r: Route) {
    history.pushState({ visions: true }, "", routeUrl(r));
    setRoute(r);
  }
  useEffect(() => {
    const pop = () => setRoute(read());
    window.addEventListener("popstate", pop);
    return () => window.removeEventListener("popstate", pop);
  }, []);
  useEffect(() => {
    document.title = labels[route.view] + " | Visions";
  }, [route.view]);
  return (
    <div
      className={
        document.documentElement.dataset.galleryFixture
          ? "fixture-shell"
          : "app-shell"
      }
    >
      {document.documentElement.dataset.galleryFixture ? (
        <header className="top">
          <strong dir="ltr">Visions</strong>
          <span>گالری آزمایشی · داده‌های ساختگی برای آزمون کارایی</span>
        </header>
      ) : (
        <ShellHeader route={route} go={go} />
      )}
      <main>
        {route.view === "cameras" ? (
          <Cameras route={route} go={go} />
        ) : route.view === "detections" ? (
          <Detections route={route} go={go} />
        ) : route.view === "identified" ? (
          <Identified route={route} go={go} />
        ) : route.view === "gallery" ? (
          <GalleryPage route={route} go={go} />
        ) : route.view === "health" ? (
          <Health go={go} />
        ) : route.view === "search" ? (
          <Search go={go} />
        ) : (
          <VideoPage route={route} go={go} />
        )}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
