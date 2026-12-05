# Visions

[راهنمای فارسی معماری و بازبینی تصمیم‌ها](docs/fa/README.md) · [Agent working agreements](AGENTS.md)

Visions records RTSP cameras on a single Tesla T4 host, detects faces with YuNet on the GPU, publishes each detection through Kafka to StarRocks, and recognizes people against a versioned reference gallery. Operators use a Persian web workspace for live video, retained recordings and gallery search. Engineers use the Review workspace and Grafana.

- **Build, test and deploy.** Everything runs through the root `Makefile` (`make test`, `make build`, `make deploy-<unit>`, `make check`). See the [deployment guide](docs/deploy.md) and the [host runbook](docs/runbook-t4.md).
- **Find a component.** The [packaging guide](docs/packaging.md) maps each command to its source, dependencies and deployment unit. The [contributor guide](AGENTS.md) explains where new code belongs. The [refactoring plan](docs/refactoring-plan.md) records the current architecture decisions.
- **Decisions and how we work.** All work is committed to `main`; there are no other branches. Significant choices are discussed in GitHub issues and recorded in Persian in [docs/fa/decisions](docs/fa/decisions/). The proposed workflow for AI-assisted development is [decision 002](docs/fa/decisions/002-ai-development-workflow.md).
- **Cameras and retention.** The [feed simulator guide](apps/feed-simulator/README.md) covers the RTSP test cameras, the 12 GiB recording cap, live face overlays and recognition.

## Operator workspace

Watch a camera, inspect a face against the reference gallery, or find historical appearances from an independent photo. Use the SSH tunnel described in the [operator guide](docs/operator.md). Reviewed people and their evidence are described in the [identity guide](docs/identity-first.md).

## Engineering Review and monitoring

Play the fixed clip, inspect a frame and its stored crop, trace an observation through Kafka and SQL, or replay it from the [Review workspace](docs/review.md). Grafana on loopback port 13000 opens on the operator dashboard, with pipeline rates, SQL visibility, retention, host, GPU and container health, and alert rules for a stalled pipeline. The [throughput guide](docs/throughput.md) explains the charts.

## Standalone photo example

From the repository root with Python 3.10 or newer, run the CPU example. It detects faces with YuNet and compares two aligned face embeddings with SFace. Internet access is needed to fetch models and sample photos on first use.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r research/portraits/requirements.txt
python -m research.portraits.samples huggingface
python -m research.portraits.vision detect samples/huggingface/reference.jpg
python -m research.portraits.vision verify samples/huggingface/reference.jpg samples/huggingface/same.jpg
python -m research.portraits.vision verify samples/huggingface/reference.jpg samples/huggingface/different.jpg
```

For the Kaggle example, run `python -m research.portraits.samples kaggle` and use the files in `samples/kaggle/` with the same commands. Both sources contain a version of Labeled Faces in the Wild, so their samples may overlap. These examples demonstrate inference. To measure performance, use held-out labeled pairs and report false matches and missed matches at the chosen threshold. Use `--threshold` on verify to change the default cosine cutoff of 0.363. A similarity score is not a probability.

Data and models: [LFW on Hugging Face](https://huggingface.co/datasets/marcelohaps/lfw) · [LFW on Kaggle](https://www.kaggle.com/datasets/jessicali9530/lfw-dataset) · [YuNet](https://huggingface.co/opencv/face_detection_yunet) · [SFace](https://huggingface.co/opencv/face_recognition_sface)

## Research

The published VidTIMIT research trial used 28 enrolled people and 102 independently recorded studio clips. The [corpus and evaluation report](docs/vidtimit43.md) lists the frozen threshold and held-out results, including false identifications. Research code lives in `research/` and is not part of the runtime images. Evaluation runs in an on-demand research instance (`make deploy-research`, then `make research-clips`) that processes the research clips with the production worker and recognition, separate from live data; see the [research guide](research/identity/README.md).
