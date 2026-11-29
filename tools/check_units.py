"""Compare each deployment unit with the containers it would manage.

For every service of every unit in infra/units, render the service hash that
`docker compose up` uses to decide on recreation and compare it with the
running container. For a difference, show the service model differences that
are visible from the running container (image, command, environment, mounts,
ports, runtime) so a switch to the unit files is a reviewed, expected change.
Exit 1 if any running service would change and --expect does not list it.
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UNITS = ["backend", "review", "monitoring", "simulator", "camera4", "feed", "operator"]


def compose(unit, *args):
    env = []
    for name in ("infra/t4/versions.env", os.environ.get("SITE_ENV", "private/t4.env")):
        env += ["--env-file", str(ROOT / name)]
    return subprocess.run(
        ["docker", "compose", *env, "-f", str(ROOT / "infra/units" / f"{unit}.yaml"), "--profile", "*", *args],
        check=True, capture_output=True, text=True, cwd=ROOT,
    ).stdout


def inspect(name):
    result = subprocess.run(["docker", "inspect", name], capture_output=True, text=True)
    return json.loads(result.stdout)[0] if result.returncode == 0 else None


def image_revision(image_id):
    return subprocess.run(
        ["docker", "image", "inspect", image_id, "--format", '{{index .Config.Labels "org.opencontainers.image.revision"}}'],
        capture_output=True, text=True,
    ).stdout.strip()


def running_view(info):
    config, host = info["Config"], info["HostConfig"]
    return {
        "image": config["Image"],
        "entrypoint": config.get("Entrypoint") or [],
        "command": config.get("Cmd") or [],
        "user": config.get("User", ""),
        "runtime": host.get("Runtime"),
        "mounts": sorted(
            (m.get("Name") or os.path.realpath(m["Source"]) if m["Type"] == "volume" else os.path.realpath(m["Source"]), m["Destination"], m.get("RW", True))
            for m in info["Mounts"]
        ),
        "raw_sources": {m["Destination"]: m["Source"] for m in info["Mounts"] if m["Type"] == "bind"},
    }


def unit_view(project, service):
    volumes = []
    for v in service.get("volumes", []):
        source = v.get("source", "")
        if v["type"] == "volume":
            source = f"{project}_{source}"
        else:
            source = os.path.realpath(source)
        volumes.append((source, v["target"], not v.get("read_only", False)))
    return {
        "image": service["image"],
        "entrypoint": service.get("entrypoint") or [],
        "command": service.get("command") or [],
        "user": service.get("user", ""),
        "runtime": service.get("runtime") or "runc",
        "mounts": sorted(volumes),
        "raw_sources": {v["target"]: v.get("source", "") for v in service.get("volumes", []) if v["type"] == "bind"},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("units", nargs="*", default=UNITS)
    parser.add_argument("--expect", nargs="*", default=[], help="containers allowed to change")
    args = parser.parse_args()
    unexpected = 0
    for unit in args.units:
        model = json.loads(compose(unit, "config", "--format", "json"))
        hashes = dict(line.split() for line in compose(unit, "config", "--hash", "*").splitlines())
        for name, service in model["services"].items():
            container = f"{model['name']}-{name}-1"
            info = inspect(container)
            if info is None:
                print(f"{unit:10} {container}: not running" + (" (on-demand job)" if service.get("profiles") else ""))
                continue
            tag = service["image"].rsplit(":", 1)[-1]
            if len(tag) == 40 and all(c in "0123456789abcdef" for c in tag):
                label = image_revision(info["Image"])
                if label != tag:
                    print(f"{unit:10} {container}: image {service['image']} is labelled {label}  [unexpected]")
                    unexpected += 1
            if info["Config"]["Labels"].get("com.docker.compose.config-hash") == hashes[name]:
                print(f"{unit:10} {container}: unchanged")
                continue
            live, want = running_view(info), unit_view(model["name"], service)
            # An unset entrypoint, command or user in the unit means the image default.
            changes = [
                k for k in live
                if k != "raw_sources" and live[k] != want[k]
                and not (k in ("entrypoint", "command", "user") and not want[k])
            ]
            # Compare the variables the unit sets; the image supplies the rest.
            env = dict(item.split("=", 1) for item in info["Config"].get("Env") or [])
            for key, value in sorted((service.get("environment") or {}).items()):
                if env.get(key) != (value if value is None else str(value)):
                    changes.append(f"environment {key} ({'added' if key not in env else 'changed'})")
            paths_only = live["raw_sources"] != want["raw_sources"]
            detail = ", ".join(changes) if changes else ("bind source path spelling only (same files)" if paths_only else "compose metadata only")
            expected = container in args.expect
            print(f"{unit:10} {container}: WILL RECREATE: {detail}" + ("" if expected else "  [unexpected]"))
            for k in changes:
                if k in live:
                    print(f"    {k}: running={live[k]}\n    {' ' * len(k)}  unit   ={want[k]}")
            if paths_only and not changes:
                for target, source in sorted(want["raw_sources"].items()):
                    if live["raw_sources"].get(target) != source:
                        print(f"    {target}: {live['raw_sources'].get(target)} -> {source}")
            unexpected += not expected
    sys.exit(1 if unexpected else 0)


if __name__ == "__main__":
    main()
