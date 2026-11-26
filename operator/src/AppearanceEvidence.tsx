import { Image as ImageIcon } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useData } from "./hooks";
import { observePlayback, PlayButton } from "./playback";
import { date, fa } from "./types";

type Box = { bbox: string; width: number; height: number };
type Evidence = Box & { at: number; detection_id: string };
type Detail = {
  source: string;
  person: string;
  version: number;
  reference_id: string;
  score: number;
  evidence: Evidence | null;
};
type Span = {
  occurrence_id: string;
  media_url: string;
  media_range_s: [number, number];
  available_utc: [number, number];
  boxes: (Box & { media_pts_s: number })[];
};
type Manifest = {
  availability: string;
  requested_utc: [number, number];
  spans: Span[];
};

function Outline({ box }: { box: Box }) {
  const [x, y, w, h] = JSON.parse(box.bbox) as number[];
  return (
    <svg
      aria-label="چهره انتخاب‌شده"
      className="identity-outline"
      viewBox={`0 0 ${box.width} ${box.height}`}
    >
      <rect
        x={x}
        y={y}
        width={w}
        height={h}
        fill="none"
        stroke="#b8f7bc"
        strokeWidth={3}
        vectorEffect="non-scaling-stroke"
      />
    </svg>
  );
}

function Clip({ span, next }: { span: Span; next: () => void }) {
  const video = useRef<HTMLVideoElement>(null),
    [time, setTime] = useState(-1);
  const [playing, setPlaying] = useState(false);
  const [error, setError] = useState(false);
  const [start, end] = span.media_range_s;
  const nextRef = useRef(next);
  nextRef.current = next;
  useEffect(() => {
    const v = video.current!;
    let finished = false;
    function update(t: number) {
      if (t >= end && !finished) {
        finished = true;
        v.pause();
        setTime(-1);
        nextRef.current();
        return;
      }
      if (!v.seeking) setTime(t);
    }
    const unsubscribe = observePlayback(v, (t, presented) => {
      if (presented || t >= end) update(t);
    });
    const limit = () => {
      if (v.currentTime >= end) update(v.currentTime);
    };
    const ended = () => update(end);
    v.addEventListener("timeupdate", limit);
    v.addEventListener("ended", ended);
    const replay = () => {
      if (finished) {
        finished = false;
        v.currentTime = start;
      }
    };
    v.addEventListener("play", replay);
    return () => {
      unsubscribe();
      v.removeEventListener("timeupdate", limit);
      v.removeEventListener("ended", ended);
      v.removeEventListener("play", replay);
    };
  }, [start, end]);
  const box = span.boxes.find(
    (b) =>
      video.current?.videoWidth === b.width &&
      video.current?.videoHeight === b.height &&
      Math.abs(b.media_pts_s - time) < 0.0001 &&
      time >= start &&
      time < end,
  );
  return (
    <>
      <div className="identity-frame">
        <video
          ref={video}
          muted
          playsInline
          onLoadedMetadata={() => {
            video.current!.currentTime = start;
            void video.current!.play().catch(() => {});
          }}
          onPlay={() => setPlaying(true)}
          onPause={() => setPlaying(false)}
          onSeeking={() => setTime(-1)}
          onError={() => setError(true)}
          src={span.media_url}
        />
        {box && <Outline box={box} />}
      </div>
      {error && <p role="alert">ویدیو در دسترس نیست.</p>}
      <PlayButton
        playing={playing}
        toggle={() => {
          const v = video.current!;
          if (v.paused) void v.play().catch(() => setError(true));
          else v.pause();
        }}
      />
      <input
        dir="ltr"
        type="range"
        aria-label="زمان ویدیو"
        min={start}
        max={end}
        step="0.01"
        value={Math.max(start, Math.min(end, time))}
        onChange={(e) => {
          setTime(-1);
          video.current!.currentTime = Number(e.target.value);
        }}
      />
    </>
  );
}

function EvidenceImage({
  src,
  caption,
  box,
}: {
  src: string;
  caption: string;
  box?: Box;
}) {
  const [failed, setFailed] = useState(false);
  const [aligned, setAligned] = useState(false);
  if (failed)
    return (
      <p role="status">
        {caption} در دسترس نیست.{" "}
        <button onClick={() => setFailed(false)}>تلاش دوباره</button>
      </p>
    );
  return (
    <div className={box ? "identity-frame" : undefined}>
      <img
        src={src}
        alt={caption}
        onError={() => {
          setFailed(true);
          setAligned(false);
        }}
        onLoad={(e) =>
          setAligned(
            !!box &&
              e.currentTarget.naturalWidth === box.width &&
              e.currentTarget.naturalHeight === box.height,
          )
        }
      />
      {box && aligned && <Outline box={box} />}
    </div>
  );
}

export function AppearanceEvidence({
  id,
  person,
  play,
}: {
  id: string;
  person: string;
  play: boolean;
}) {
  const url = "/api/operator/identified/appearances/" + encodeURIComponent(id);
  const detail = useData<Detail>(url),
    manifest = useData<Manifest>(
      play && detail.value?.person === person ? url + "/playback" : null,
    );
  const [expanded, expand] = useState(false),
    [part, setPart] = useState(0);
  const d = detail.value,
    e = d?.evidence,
    span = manifest.value?.spans[part],
    nextSpan = manifest.value?.spans[part + 1];
  const gap =
    span &&
    nextSpan &&
    nextSpan.available_utc[0] - span.available_utc[1] > 0.001;
  if (detail.error)
    return (
      <div role="alert">
        {detail.error}{" "}
        {detail.retryable && (
          <button onClick={detail.retry}>تلاش دوباره</button>
        )}
      </div>
    );
  if (!d) return <p role="status">در حال دریافت شواهد…</p>;
  if (d.person !== person)
    return <p role="alert">این حضور به فرد انتخاب‌شده تعلق ندارد.</p>;
  return (
    <section className="identity-evidence">
      <h3>شواهد حضور</h3>
      <div className="identity-pair">
        <figure>
          <EvidenceImage
            src={
              "/api/identity/references/" +
              encodeURIComponent(d.reference_id) +
              "/face"
            }
            caption="چهره مرجع ثبت‌شده"
          />
          <figcaption>چهره مرجع · نسخه {fa(d.version)}</figcaption>
        </figure>
        {e && (
          <figure>
            <EvidenceImage
              src={"/api/operator/crops/" + e.detection_id}
              caption="چهره دیده‌شده"
            />
            <figcaption>چهرهٔ ثبت‌شده</figcaption>
          </figure>
        )}
      </div>
      {e && (
        <p className="evidence-origin">
          <bdi>{d.source}</bdi> · {date(e.at)}
        </p>
      )}
      <p className="score-caption">
        امتیاز شباهت{" "}
        <bdi>
          {d.score.toLocaleString("fa-IR", { maximumFractionDigits: 3 })}
        </bdi>{" "}
        · دامنه از منفی یک تا یک
      </p>
      {e ? (
        <button onClick={() => expand(!expanded)} aria-expanded={expanded}>
          <ImageIcon aria-hidden="true" /> نمایش فریم کامل
        </button>
      ) : (
        <p>شواهد تصویری منقضی شده است.</p>
      )}
      {expanded && e && (
        <figure>
          <EvidenceImage
            src={"/api/operator/original/" + e.detection_id + ".png"}
            caption="فریم کامل دوربین"
            box={e}
          />
          <figcaption>
            {d.source} · {date(e.at)}
          </figcaption>
        </figure>
      )}
      {play && !manifest.value && !manifest.error && (
        <p role="status">در حال دریافت ویدیو…</p>
      )}
      {play && manifest.error && (
        <div role="alert">
          {manifest.error}{" "}
          {manifest.retryable && (
            <button onClick={manifest.retry}>تلاش دوباره</button>
          )}
        </div>
      )}
      {manifest.value?.availability === "partial" && (
        <p>بخشی از ویدیو در دسترس نیست.</p>
      )}
      {span && manifest.value && (
        <>
          <details className="clip-times">
            <summary>بازهٔ ویدیو · زمان تهران</summary>
            <p>
              درخواست‌شده: {date(manifest.value.requested_utc[0])} تا{" "}
              {date(manifest.value.requested_utc[1])}
            </p>
            <p>
              بخش در دسترس: {date(span.available_utc[0])} تا{" "}
              {date(span.available_utc[1])}
            </p>
          </details>
          <Clip
            key={span.occurrence_id}
            span={span}
            next={() => {
              if (nextSpan && !gap) setPart(part + 1);
            }}
          />
          {gap && (
            <button onClick={() => setPart(part + 1)}>
              پخش بخش بعد از وقفه · {date(nextSpan.available_utc[0])}
            </button>
          )}
        </>
      )}
    </section>
  );
}
