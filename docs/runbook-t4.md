# T4 host runbook

## Docker is a snap

Docker on this host is the `docker` snap (`/snap/bin/docker`, data root `/var/snap/docker/common/var-lib-docker`). A snapd refresh can reload AppArmor profiles under the running daemon.

**Symptom:** `docker stop` or a recreate fails with `cannot stop container … permission denied`, and the kernel log shows `apparmor="DENIED" operation="signal" profile="docker-default" … peer="snap.docker.dockerd"`.

```sh
sudo dmesg | grep DENIED | grep -v htop | tail
```

**Fix:** `sudo snap restart docker`. This restarts every container on the host, including other projects.

**After the restart:** containers with `restart: unless-stopped` may fail with `runc create failed: container with given ID already exists`, because the old daemon's runtime state survived. A plain `docker start <name>` succeeds. Start Visions in dependency order and confirm stop works with a throwaway container:

```sh
docker run -d --rm --name stop-probe alpine sleep 60 && docker stop -t 2 stop-probe
docker start visions-s3-1 visions-kafka-1 visions-starrocks-1      # wait until healthy
# Check Routine Load before anything produces data (next section)
docker start visions-review-1 visions-prometheus-1 visions-grafana-1 visions-gpu-monitor-1 visions-container-monitor-1
docker start visions-simulator-rtsp-1 && docker start visions-simulator-publish-shib-1 visions-simulator-publish-shib2-1 visions-simulator-camera4-publish-camera4-1
docker start visions-operator-recognition-1 visions-operator-operator-ui-1
make deploy-feed          # or docker start the four visions-operator-feed-* containers
make check
```

A process from the old daemon can survive outside Docker's control in its systemd scope (`systemctl status 'docker-<id>*.scope'`). Visions processes run as UID 1000 and can be ended with `kill -TERM`. Leave other projects' processes to their owners.

## Routine Load: check offsets before resuming

Never resume `visions_operator.load_detections` without comparing offsets. A job resumed past a gap skips rows silently.

```sh
docker exec visions-starrocks-1 mysql -h127.0.0.1 -P9030 -uroot -e "SHOW ROUTINE LOAD FROM visions_operator\G" | grep -E 'State|Progress|ReasonOfStateChanged'
docker exec visions-kafka-1 /opt/kafka/bin/kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic face.operator.v1 --time -2   # earliest
docker exec visions-kafka-1 /opt/kafka/bin/kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic face.operator.v1 --time -1   # end
```

`Progress` is the last loaded offset. If `Progress + 1` is at least Kafka's earliest offset, resume with `RESUME ROUTINE LOAD FOR visions_operator.load_detections`. Otherwise the gap is lost from Kafka. Recover it from `feed.sqlite` with the procedure in [refactoring-plan.md](refactoring-plan.md#manual-sql-recovery-procedure-until-the-tool-exists) before resuming. StarRocks pauses the job itself when its disk is full, and Kafka keeps operator detections for 72 h by default.

## Stopping the recorder safely

To stop new recordings without letting retention delete anything (for example when disk space is critically low and you do not want cleanup to run):

```sh
docker pause visions-operator-feed-operator-feeder-1     # cgroup freezer; works even when signals are denied
docker unpause visions-operator-feed-operator-feeder-1
```

Retention (12 GiB cap, emergency cleanup below 8 GiB free) runs in the worker, not in the recorder. Pausing the recorder only stops new segments.

## Disk

Recordings stay at or below about 12 GiB. Image builds need several GiB of build cache, and each SHA-tagged CUDA image shares most layers with the previous one. Check free space before `make build`, and remove old image tags only after a release is accepted: `docker image rm visions-feed:<old-sha>`.
