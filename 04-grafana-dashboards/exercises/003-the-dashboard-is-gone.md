# Exercise 003 — The Dashboard Is Gone

**Chapter:** 04 Grafana Dashboards | **Time:** ~10 min

## Goal

Restart Grafana and see which dashboards survive — and why.

**Needs:** the `api - RED` dashboard (exercise 002).

## Tasks

**1. (VM)** Delete the Grafana Pod. The Deployment creates a new one:

```bash
mkdir -p ~/labs/04 && cd ~/labs/04
kubectl delete pod -n monitoring -l app.kubernetes.io/name=grafana
kubectl rollout status deploy/prometheus-grafana -n monitoring
```

**2. (host)** Reload Grafana (log in again if it asks). Open **Dashboards** and search for `api`.

**3. (VM)** Where does Grafana keep its data?

```bash
kubectl get deploy prometheus-grafana -n monitoring \
  -o jsonpath='{.spec.template.spec.volumes[?(@.name=="storage")]}'; echo
```

## Questions

1. Is `api - RED` still there? Are the 25 built-in dashboards?
2. Why did one survive and the other not?
3. Would a PersistentVolume solve the problem? Fully?

<details>
<summary>Solution</summary>

1. `api - RED` is gone. The built-in dashboards are all back — 25 of them.
2. Grafana keeps what you save in the UI in its own database, a file under `/var/lib/grafana`. Here that is an `emptyDir` (`{"emptyDir":{},"name":"storage"}`), deleted with the Pod — the same as Prometheus's data in chapter 01. The built-in dashboards are not in the database: they are ConfigMaps in the cluster, and the new Pod loaded them again.
3. A PersistentVolume (`grafana.persistence.enabled: true` in the values) keeps the database across restarts. But the dashboard is still a click-made object in one Grafana: no history, no review, gone if someone deletes it or the cluster is rebuilt. The chart's own dashboards show the better way — keep them as files. Next exercise.

</details>

## Cleanup

None.
