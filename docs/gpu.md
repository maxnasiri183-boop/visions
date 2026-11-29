# GPU face detection on the T4

All detection runs on one Tesla T4 (GPU 0) through the Java detector image, `infra/t4/versions.env` `T4_DETECTOR_IMAGE`. It uses the Java ONNX Runtime GPU artifact 1.20.0 with CUDA 12.8 and cuDNN 9 from the image. The NVIDIA kernel driver belongs on the host. Docker reaches the GPU through the snap's `nvidia` runtime (`runtime: nvidia` with `NVIDIA_VISIBLE_DEVICES=0` in the unit files).

Three processes use the detector code:

| Process | Unit | Use |
|---|---|---|
| Feed worker (`visions-feed` image, built on the detector image) | `feed` | Continuous detection on recorded RTSP segments |
| Review jobs | `review` | One engineering job at a time from the browser |
| `detector-gpu` (profile `gpu`) | `review` | On-demand job for `tools/acceptance.py`, `check_frame_events.py` and `characterize_worker.py` |

## Verify the host and container

```sh
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
docker compose --env-file infra/t4/versions.env --env-file private/t4.env \
  -f infra/units/backend.yaml -f infra/units/review.yaml \
  run --rm --no-deps --entrypoint nvidia-smi detector-gpu -L
```

## Verify actual model execution

The worker profiles the first real inference in each GPU session, counts CUDA and CPU operator executions, and prints both totals. The session fails if the CUDA provider is unavailable, and the profile check fails on zero CUDA kernels.

```sh
docker logs visions-operator-feed-operator-worker-1 2>&1 | grep ort_profile
grep -H 'ort_profile_cuda_kernels=' private/.review/review-*.log
```

On this host YuNet executes **106 CUDA kernels and 0 CPU kernels** (verified 2026-11-29 for the feed worker, Review and the on-demand job).

To trace one detection through S3, Kafka and StarRocks with the on-demand job, run the acceptance tools from the Review environment (`pip install ./apps/review`). They use the T4 units by default.

```sh
python tools/acceptance.py --speed 1
python tools/check_frame_events.py
python tools/characterize_worker.py
```

For the CUDA/cuDNN combination see the [ONNX Runtime compatibility table](https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html).
