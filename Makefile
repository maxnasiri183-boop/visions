# Build, test, release and deploy Visions on the T4 host.
#
#   make test               all component tests (or test-detector, test-feed, test-operator, test-deploy)
#   make build              images for the current commit (or build-detector, build-review, build-feed, build-operator)
#   make release            build everything and pin it in infra/t4/versions.env
#   make deploy             deploy every unit from versions.env (or deploy-<unit>)
#   make check              compare the running host with the unit files and versions
#   make rollback UNIT=feed restore the previous versions.env and redeploy one unit (or all)
#   make deploy-research    start the on-demand research instance; make research-clips, make stop-research
#
# Units: backend monitoring review simulator camera4 feed operator.
# Image versions live in infra/t4/versions.env (tracked); secrets and site
# settings in private/t4.env. See docs/deploy.md.

.RECIPEPREFIX = >
SHELL := /bin/bash
.SHELLFLAGS := -euo pipefail -c
.DEFAULT_GOAL := help
.PHONY: help test build release deploy check rollback frontend clean-tree research-clips stop-research \
        test-detector test-feed test-operator test-deploy \
        build-detector build-review build-feed build-operator

REV := $(shell git rev-parse HEAD)
VERSIONS := infra/t4/versions.env
SITE ?= private/t4.env
UNITS := backend monitoring review simulator camera4 feed operator
compose = docker compose --env-file $(VERSIONS) --env-file $(SITE) -f infra/units/$(1).yaml
version = $(shell sed -n 's/^$(1)=//p' $(VERSIONS))
# Revision of a pinned image is its tag; the check also compares the image label.
revisions = FEED_REVISION=$(lastword $(subst :, ,$(call version,T4_FEED_IMAGE))) \
  OPERATOR_REVISION=$(lastword $(subst :, ,$(call version,T4_OPERATOR_IMAGE)))

DETECTOR := visions-detector-gpu:$(REV)
REVIEW := visions-review-t4:$(REV)
FEED := visions-feed:$(REV)
OPERATOR := visions-operator:$(REV)
LABEL := --build-arg VISIONS_REVISION=$(REV)

help:
> @sed -n '2,14p' Makefile | sed 's/^# \{0,1\}//'

# ---------------------------------------------------------------- tests

test: test-deploy test-feed test-operator test-detector

test-detector:
> docker build --target test -f apps/detection-worker/Dockerfile.gpu .

# Feed tests run the working-tree source on the deployed feed runtime, with
# disposable state and disk thresholds that do not depend on the host disk.
test-feed:
> tar cf - apps/feed | docker run --rm -i --network none \
>   -e FEED_MIN_FREE_BYTES=1048576 -e FEED_RECOVER_FREE_BYTES=2097152 \
>   --entrypoint sh $(call version,T4_FEED_IMAGE) -c \
>   'mkdir /t && cd /t && tar xf - && export PYTHONPATH=/t/apps/feed/src && \
>    for t in apps/feed/tests/check_*.py; do echo "== $$t"; python "$$t" | grep -E "^PASS" || exit 1; done'

test-operator:
> npm --prefix apps/operator/frontend exec -- tsc --noEmit -p apps/operator/frontend
> tar cf - apps/feed/src apps/operator/src research/identity/src tools/check_identity_first.py | \
>   docker run --rm -i --network none --entrypoint sh $(call version,T4_OPERATOR_IMAGE) -c \
>   'mkdir /t && cd /t && tar xf - && \
>    PYTHONPATH=/t/apps/operator/src:/t/apps/feed/src:/t/research/identity/src python tools/check_identity_first.py'

# Every unit renders with the tracked versions, and build contexts admit exactly their inputs.
test-deploy:
> for unit in $(UNITS) research; do $(call compose,$$unit) --profile '*' config -q && echo "unit $$unit renders"; done
> python3 tools/check_build_contexts.py | grep -E '^(PASS|FAIL)'

# ---------------------------------------------------------------- images

# Images are tagged with the commit they were built from, so the tree must be committed.
clean-tree:
> @if [ -z "$${ALLOW_DIRTY:-}" ] && [ -n "$$(git status --porcelain --untracked-files=no)" ]; then \
>   echo "Commit tracked changes first: images are tagged with $(REV)."; exit 1; fi

build: build-detector build-review build-feed build-operator

build-detector: clean-tree
> docker build -f apps/detection-worker/Dockerfile.gpu $(LABEL) -t $(DETECTOR) .

build-review: build-detector
> docker build -f apps/review/Dockerfile --build-arg WORKER_IMAGE=$(DETECTOR) \
>   --build-arg REVIEW_RUNTIME=cuda $(LABEL) -t $(REVIEW) .

build-feed: build-detector
> docker build -f apps/feed/Dockerfile --target worker --build-arg DETECTOR_IMAGE=$(DETECTOR) \
>   $(LABEL) -t $(FEED) .

# Docker Hub and its mirror are not reachable from the T4 host for a Node image,
# so the frontend builds on the host from its lockfile.
frontend:
> @node -e 'process.exit(+process.versions.node.split(".")[0] >= 20 ? 0 : 1)' || \
>   { echo "Node 20 or later is required for the operator frontend"; exit 1; }
> npm --prefix apps/operator/frontend ci --no-audit --no-fund
> npm --prefix apps/operator/frontend run build

build-operator: clean-tree frontend
> docker build -f apps/operator/Dockerfile $(LABEL) -t $(OPERATOR) .

# Pin all Visions images to this commit. Commit infra/t4/versions.env afterwards;
# its history is the deployment history.
release: build
> sed -i -e 's|^VISIONS_REVISION=.*|VISIONS_REVISION=$(REV)|' \
>   -e 's|^T4_DETECTOR_IMAGE=.*|T4_DETECTOR_IMAGE=$(DETECTOR)|' \
>   -e 's|^T4_REVIEW_IMAGE=.*|T4_REVIEW_IMAGE=$(REVIEW)|' \
>   -e 's|^T4_FEED_IMAGE=.*|T4_FEED_IMAGE=$(FEED)|' \
>   -e 's|^T4_OPERATOR_IMAGE=.*|T4_OPERATOR_IMAGE=$(OPERATOR)|' $(VERSIONS)
> @echo "Pinned $(REV) in $(VERSIONS). Review, commit, then: make deploy"

# ---------------------------------------------------------------- deployment

# Order matters: backend owns the shared network and volumes.
deploy: $(addprefix deploy-,$(UNITS))
> $(revisions) tools/check_deployed_revision.sh

deploy-%:
> @test -f infra/units/$*.yaml || { echo "Unknown unit $*. Units: $(UNITS)"; exit 1; }
> @for image in $$($(call compose,$*) config --images); do \
>   docker image inspect $$image >/dev/null 2>&1 || { echo "Missing image $$image (make build or docker pull)"; exit 1; }; done
> $(call compose,$*) up -d --no-build --wait
> python3 tools/check_units.py $*

# Prometheus and the collectors read their configuration from bind mounts, which
# Compose does not compare; reload them after the unit is up.
deploy-monitoring:
> $(call compose,monitoring) up -d --no-build --wait
> docker kill -s HUP visions-prometheus-1 >/dev/null
> docker restart visions-container-monitor-1 visions-host-metrics-1 >/dev/null
> python3 tools/check_units.py monitoring

# On-demand research instance (infra/units/research.yaml); not part of `make deploy`.
# Register the clips listed in private/research/catalog.json, then evaluate with
# OPERATOR_ROOT=private/research python -m identity.evaluate ...
RESEARCH_SPEED ?= 1
research-clips:
> $(call compose,research) run --rm --no-deps -T --entrypoint python research-worker -m visions_feed.clips /data/catalog.json --speed $(RESEARCH_SPEED)

stop-research:
> $(call compose,research) stop

check:
> python3 tools/check_units.py
> $(revisions) tools/check_deployed_revision.sh

# Restore versions.env from TO (default: the previous change to it) and redeploy
# UNIT (default: every unit). Older SHA-tagged images stay on the host.
TO ?= $(shell git log -n 2 --format=%H -- $(VERSIONS) | tail -1)
UNIT ?=
rollback:
> git show $(TO):$(VERSIONS) > $(VERSIONS)
> @echo "Restored $(VERSIONS) from $(TO)"
> $(MAKE) $(if $(UNIT),deploy-$(UNIT),deploy)
