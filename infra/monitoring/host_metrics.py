"""Serve host, GPU and container health as Prometheus metrics.

The privileged collectors (container-monitor with the Docker socket and no
network, gpu-monitor with the GPU) write JSON/CSV files into private/monitor.
This server only reads those files and /proc, so the networked process holds
no Docker or GPU access. Metric names are those the earlier Operations page
served, so dashboards and alerts keep working.
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path
import threading
import time

TELEMETRY = Path(os.getenv("TELEMETRY", "/telemetry"))
PORT = int(os.getenv("PORT", "9105"))
STALE = 10
_lock = threading.Lock()
_cpu = None


def cpu_percent():
    """Host CPU busy share since the previous scrape (/proc/stat is not namespaced)."""
    global _cpu
    fields = list(map(int, Path("/proc/stat").read_text().splitlines()[0].split()[1:9]))
    total, idle = sum(fields), fields[3] + fields[4]
    with _lock:
        previous, _cpu = _cpu, (total, idle)
    if previous and total > previous[0]:
        return 100 * (1 - (idle - previous[1]) / (total - previous[0]))
    return None


def memory_used():
    values = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, rest = line.split(":", 1)
        values[key] = 1024 * int(rest.split()[0])
    return values["MemTotal"] - values["MemAvailable"]


def snapshot(now):
    metrics = []

    def add(name, value, help_text, labels=""):
        if value is not None and math.isfinite(float(value)):
            metrics.append((name, help_text, labels, float(value)))

    add("host_cpu_percent", cpu_percent(), "CPU busy percentage on the host since the preceding sample.")
    add("host_memory_used_bytes", memory_used(), "Host memory in use, computed as total minus available.")
    disk = os.statvfs(TELEMETRY)
    add("volume_available_bytes", disk.f_bavail * disk.f_frsize, "Available bytes on the private data filesystem.")

    gpu = TELEMETRY / "gpu.csv"
    try:
        age = now - gpu.stat().st_mtime
        add("telemetry_age_seconds", age, "Seconds since a collector last wrote its file.", '{source="gpu"}')
        if age <= STALE:
            _, util, used, _ = [piece.strip() for piece in gpu.read_text().strip().split(",")]
            add("gpu_utilization_percent", float(util), "Device-wide utilization sampled by the NVIDIA driver.")
            add("gpu_memory_used_mib", float(used), "Device-wide allocated GPU memory in MiB.")
    except (OSError, ValueError):
        pass

    try:
        states = json.loads((TELEMETRY / "containers.json").read_text())
        age = now - states["at"]
        add("telemetry_age_seconds", age, "Seconds since a collector last wrote its file.", '{source="containers"}')
        if age <= STALE:
            for key, container in sorted(states["services"].items()):
                project, _, service = key.rpartition("/")
                labels = f'{{project="{project or "visions"}",service="{service}"}}'
                add("container_running", container["state"] == "running",
                    "One when the Docker Engine reports the service container running.", labels)
                if container["health"] != "none":
                    add("container_healthy", container["health"] == "healthy",
                        "One when the configured Docker health check has passed.", labels)
    except (OSError, ValueError, TypeError, KeyError):
        pass

    lines, seen = [], set()
    for name, help_text, labels, value in metrics:
        if name not in seen:
            lines += [f"# HELP visions_{name} {help_text}", f"# TYPE visions_{name} gauge"]
            seen.add(name)
        lines.append(f"visions_{name}{labels} {value:.12g}")
    return "\n".join(lines) + "\n"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ("/metrics", "/health"):
            self.send_error(404)
            return
        body = (snapshot(time.time()) if self.path == "/metrics" else "ok\n").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
