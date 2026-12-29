# 03 — Monitoring Your Own App

How an app serves its own metrics, how a `ServiceMonitor` tells Prometheus to scrape it, and the one label that decides whether anything happens.

**Before you start:** [chapter 02](../02-promql-essentials/02-promql-essentials.md) — `rate()`, `sum by`, math between series; and the `shop` lab.

This chapter explains. The hands-on part is in the [exercises](exercises/README.md).

---

## Goals

By the end of this chapter you can:

- Explain the difference between an app that is **instrumented** and one that needs an **exporter**.
- Write a `ServiceMonitor`, and explain each field and what it selects.
- Explain why a ServiceMonitor can be silently ignored, and how to check the selector.
- Describe the path from `kubectl apply` to a new target.
- Query the three standard signals of a service: rate, errors, duration.

---

## 1. Where metrics come from

In chapters 01 and 02, every metric came from a program written to watch something else:

| Way | Who writes the metrics | Example |
|---|---|---|
| **Exporter** | A separate program that reads the system and translates | node-exporter (the node), kube-state-metrics (the API), exporters for MySQL, Redis, nginx |
| **Instrumented app** | The app's own code, with a Prometheus client library | Prometheus, Grafana, Argo CD, CoreDNS — and the `api` in our lab |

An instrumented app counts what only it knows: requests, errors, how long each took, items in a queue. A developer adds a few lines with the client library (Go, Java, Python, Node.js …), and the library serves them on `/metrics`:

```text
# TYPE http_requests_total counter
http_requests_total{status="200"} 651
http_requests_total{status="500"} 77
# TYPE http_request_duration_seconds histogram
http_request_duration_seconds_bucket{le="0.005", …} 640
…
```

Our `api` is **podinfo**, a small demo app with these metrics built in, and an endpoint `/status/500` that fails on purpose.

> Serving `/metrics` is not enough. Nothing in Prometheus knows the app exists until something tells it.

---

## 2. The ServiceMonitor

A `ServiceMonitor` is a Kubernetes object, added by the Operator (chapter 01), that says what to scrape:

```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: api
  namespace: shop
  labels:
    release: prometheus        # ← who picks this ServiceMonitor up (section 3)
spec:
  selector:
    matchLabels:
      app: api                 # ← which Services: by the Service's labels
  endpoints:
    - port: http               # ← the Service port's NAME
      path: /metrics
      interval: 15s
```

It selects in two steps, like everything in Kubernetes:

```text
Prometheus object ── serviceMonitorSelector ──► ServiceMonitor (label release=prometheus)
                                                    │
                                                    │ spec.selector
                                                    ▼
                                                 Service (label app=api, port "http")
                                                    │
                                                    │ EndpointSlice
                                                    ▼
                                         Pod 10.244.0.173:9898   Pod 10.244.0.174:9898
                                              = target               = target
```

| Field | Selects | Common mistake |
|---|---|---|
| `metadata.labels` | Whether **Prometheus** uses this ServiceMonitor | Missing `release: prometheus` |
| `metadata.namespace` | Where to look for Services: by default only this namespace | ServiceMonitor in `monitoring`, app in `shop` |
| `spec.selector.matchLabels` | Which **Services** — by the Service's labels, not the Pods' | Labels only on the Pod template |
| `endpoints[].port` | Which Service port, by **name** | A number, or a port with no name |
| `endpoints[].path` | Where the metrics are (default `/metrics`) | The app serves them elsewhere |
| `endpoints[].interval` | How often (default: the global 30 s) | — |

Prometheus scrapes each **Pod** directly, at its own IP and container port. Not through the Service: that would reach a random Pod each time, and you would get a different Pod's counters on every scrape.

> There is also a `PodMonitor`, which selects Pods directly, with no Service. A ServiceMonitor is more common, because most apps already have a Service.

---

## 3. The label that decides

The `Prometheus` object (chapter 01) chooses which ServiceMonitors it uses:

```yaml
# kubectl get prometheus -n monitoring -o yaml   (part of it)
spec:
  serviceMonitorSelector:
    matchLabels:
      release: prometheus            # the Helm release name
  serviceMonitorNamespaceSelector: {} # every namespace
```

The chart set this so that its Prometheus picks up the chart's own ServiceMonitors — all labelled with the release name. A ServiceMonitor without the label is valid, is accepted by the API, and is **ignored**:

| What you see | Why |
|---|---|
| `kubectl apply` succeeds | The object is valid |
| No target, no error, no event | The Operator only acts on ServiceMonitors that match; the rest are simply not its business |
| `up{job="api"}` is empty | There is no job |

This is the most common "it does not work" with the Operator. Two fixes:

| Fix | When |
|---|---|
| Add `release: prometheus` to every ServiceMonitor | Our course. Simple; the label is part of the convention |
| Set `prometheus.prometheusSpec.serviceMonitorSelectorNilUsesHelmValues: false` in the values | Prometheus uses **every** ServiceMonitor in the cluster. Common in real clusters |

---

## 4. From `kubectl apply` to a target

```text
kubectl apply servicemonitor.yaml
   │
   ▼
Operator      matches the selector → writes a new scrape job into the config Secret
   │
   ▼
kubelet       updates the Secret's file inside the Prometheus Pod     (up to ~1 min)
   │
   ▼
config-reloader  sees the file change → POST /-/reload
   │
   ▼
Prometheus    discovers the Service's endpoints → one target per Pod → scrapes every 15 s
```

Each step is a controller reacting to a change. That is why a new target takes up to a minute, and why the `Target health` page is the place to check — not `kubectl`.

After that, the target list follows the EndpointSlice on its own: scale to 3 and a third target appears; a Pod is replaced and the target moves to the new IP. Nobody edits Prometheus.

### Labels on the app's series

| Label | From |
|---|---|
| `job` | The Service name (`api`) |
| `namespace`, `service`, `pod`, `container`, `endpoint`, `instance` | The target, as in chapter 01 |
| `status` | The app itself |

So `http_requests_total{job="api", namespace="shop"}` works without the app knowing its own namespace.

---

## 5. Three questions for every service

For any service that answers requests, three signals tell most of the story — often called **RED**:

| Signal | Question | Query |
|---|---|---|
| **R**ate | How many requests per second? | `sum(rate(http_requests_total{job="api"}[1m]))` |
| **E**rrors | Which share of them fails? | `sum(rate(http_requests_total{job="api", status=~"5.."}[1m])) / sum(rate(http_requests_total{job="api"}[1m]))` |
| **D**uration | How long do they take? | `histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{job="api"}[1m])))` |

| Detail | Why |
|---|---|
| `sum(…) / sum(…)` for errors | The two sides have different labels (`status`, `pod`). Summing both to one number makes the division work (chapter 02) |
| A ratio, not a count | "50 errors per second" means little without the total; "10% fail" is clear |
| The 95th percentile, not the average | An average hides the slow requests. p95 = 95% were faster than this |

These three are the panels of a service dashboard (chapter 04) and the conditions of its alerts (chapter 05).

---

## Summary

- An **exporter** translates a system that has no metrics; an **instrumented** app serves its own on `/metrics`.
- A `ServiceMonitor` selects **Services** by label, names a **port by name**, and Prometheus then scrapes every **Pod** behind it.
- The `Prometheus` object uses only ServiceMonitors with `release: prometheus`. Without it the ServiceMonitor is silently ignored.
- apply → Operator → config Secret → config-reloader → Prometheus: up to a minute. Then the targets follow the endpoints by themselves.
- Rate, errors (as a ratio), duration (p95) — the three questions for every service.

### Check yourself

1. What is the difference between node-exporter and the metrics of `api`?
2. A ServiceMonitor is applied, no error, and no target appears. What do you check first?
3. The ServiceMonitor's selector matches the Pods' labels but not the Service's. What happens?
4. Why does Prometheus scrape the Pods and not the Service's ClusterIP?
5. Why is the error query a ratio of two sums?

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| No target, no error | ServiceMonitor without `release: prometheus` | `kubectl get servicemonitors -A -L release`; add the label |
| No target, label is there | `spec.selector` does not match the **Service's** labels, or the Service is in another namespace | `kubectl get svc -n <ns> --show-labels` |
| No target, but **Status → Service discovery** lists the endpoints as *dropped* | `endpoints[].port` names a port the Service does not have | `kubectl get svc <svc> -o yaml` — compare the port `name` |
| No target, nothing dropped | The Service has no endpoints (no ready Pods) | `kubectl get endpointslices -n <ns>` |
| Target `DOWN`, `404` | Wrong `path` | `wget -qO- http://<svc>/<path>` from a Pod |
| Target appears after a minute, not at once | Normal: Operator → Secret → reload | Wait; check `Target health` |
| Error ratio returns nothing | No errors yet (no `5..` series), or labels do not match | `sum(…) / sum(…)`; check the numerator alone |

---

## Exercises

Deploy an instrumented app, scrape it, miss the label, and ask it the RED questions: [exercises/](exercises/README.md)

---

## Further reading

- [Prometheus Operator — ServiceMonitor API](https://prometheus-operator.dev/docs/api-reference/api/#monitoring.coreos.com/v1.ServiceMonitor)
- [Prometheus Operator — Getting started (ServiceMonitors)](https://prometheus-operator.dev/docs/developer/getting-started/)
- [Prometheus — Instrumentation best practices](https://prometheus.io/docs/practices/instrumentation/)
- [Prometheus — Client libraries](https://prometheus.io/docs/instrumenting/clientlibs/)
- [podinfo](https://github.com/stefanprodan/podinfo)
