# Exercise 002 — A ServiceMonitor That Is Ignored

**Chapter:** 03 Monitoring Your Own App | **Time:** ~10 min

## Goal

Write a `ServiceMonitor` for `api`, apply it, and see that nothing happens. Find out why.

**Needs:** `api` from exercise 001.

## Tasks

**1. (VM)** The ServiceMonitor:

```bash
cd ~/labs/03
cat > servicemonitor.yaml <<'EOF2'
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: api
  namespace: shop
spec:
  selector:
    matchLabels:
      app: api
  endpoints:
    - port: http
      path: /metrics
      interval: 15s
EOF2
kubectl apply -f servicemonitor.yaml
kubectl get servicemonitors -A
```

| Field | Meaning |
|---|---|
| `metadata.namespace` | Lives next to the app. It finds Services in its own namespace |
| `spec.selector.matchLabels` | Which **Services** to scrape — by the Service's labels |
| `endpoints[].port` | The **name** of the Service port |
| `endpoints[].path` | Where the metrics are. `/metrics` is the default |
| `endpoints[].interval` | Scrape this target every 15 s instead of the default 30 s |

**2. (host)** Wait one minute. Open **Status → Target health** and look for a pool named `serviceMonitor/shop/api/0` (`apiserver` is Kubernetes itself, not your app).

Then go to the **Query** page and run this there — the search box in Target health only filters the list, it does not run PromQL:

```promql
up{job="api"}
```

**3. (VM)** Ask the `Prometheus` object which ServiceMonitors it uses, and compare the labels of yours with one of the chart's:

```bash
kubectl get prometheus -n monitoring -o jsonpath='{.items[0].spec.serviceMonitorSelector}{"\n"}'
kubectl get servicemonitors -A -L release
```

## Questions

1. Did a target for `api` appear? Was there any error?
2. Which ServiceMonitors does this Prometheus use?
3. What is the difference between your ServiceMonitor and the chart's?

<details>
<summary>Solution</summary>

1. No target, no data (`up{job="api"}` is empty), and **no error anywhere** — not on `apply`, not in Prometheus. A ServiceMonitor that does not match is silently ignored. That makes this the most common mistake with the Operator.
2. Only those with the label `release: prometheus` — `{"matchLabels":{"release":"prometheus"}}`. The chart set this selector so that this Prometheus picks up the chart's own ServiceMonitors (`release` = the Helm release name). It looks in all namespaces.
3. In the `RELEASE` column, every chart ServiceMonitor has `prometheus`; yours is empty.

</details>

## Cleanup

None. The next exercise fixes it.
