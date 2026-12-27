# Exercise 005 — Where the Data Lives

**Chapter:** 01 The Stack and Scraping | **Time:** ~10 min

## Goal

Find where Prometheus keeps its time series in our lab, and see what a Pod restart does to them.

**Needs:** the stack installed for at least 15 minutes.

## Tasks

**1. (VM)** The data volume of the Prometheus Pod, and any PVCs in the namespace:

```bash
cd ~/labs/01
kubectl get pod prometheus-prometheus-kube-prometheus-prometheus-0 -n monitoring \
  -o jsonpath='{range .spec.volumes[*]}{.name}{" "}{.emptyDir}{.persistentVolumeClaim}{"\n"}{end}' | grep db
kubectl get pvc -n monitoring
```

**2. (host)** In Prometheus, **Query**, run this and note the number — the age of the oldest data, in minutes:

```promql
(time() - min(prometheus_tsdb_lowest_timestamp_seconds)) / 60
```

Then switch to the **Graph** tab, run `up{job="apiserver"}` and set the range to **1h**. Note where the line starts.

**3. (VM)** Delete the Prometheus Pod. The StatefulSet creates it again:

```bash
kubectl delete pod prometheus-prometheus-kube-prometheus-prometheus-0 -n monitoring
kubectl wait --for=condition=Ready pod/prometheus-prometheus-kube-prometheus-prometheus-0 -n monitoring --timeout=180s
```

**4. (host)** Wait one minute. Run both queries from task 2 again.

## Questions

1. What kind of volume holds the data? Is there a PVC?
2. What was the age of the oldest data before and after the delete? What happened to the graph?
3. What would you change for a real cluster, and which Kubernetes course chapter is that from?

<details>
<summary>Solution</summary>

1. `prometheus-prometheus-kube-prometheus-prometheus-db {}` — an `emptyDir`. `No resources found`: there is no PVC. This is the chart's default.
2. Before: about the time since you installed. After: about 1 minute (in our test: from 6 minutes down to 1). The graph now starts a minute ago — all history is gone. An `emptyDir` lives and dies with the Pod: the new Pod `…-0` has the same name, but an empty volume.
3. Give Prometheus a PersistentVolumeClaim, so the new Pod gets the same disk back — the StatefulSet `volumeClaimTemplates` from chapter 13. In the chart: `prometheus.prometheusSpec.storageSpec.volumeClaimTemplate`. In our lab two days of data on an `emptyDir` is enough; just know that a restart loses it.

</details>

## Cleanup

None. The new Pod is already scraping.
