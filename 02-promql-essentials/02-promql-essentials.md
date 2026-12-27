# 02 — PromQL Essentials

The small part of Prometheus' query language that answers most questions: select by label, turn counters into rates, aggregate, and do math between series.

**Before you start:** [chapter 01](../01-the-stack-and-scraping/01-the-stack-and-scraping.md) — what a target serves, counters and gauges, and the labels Prometheus adds.

This chapter explains. The hands-on part is in the [exercises](exercises/README.md).

---

## Goals

By the end of this chapter you can:

- Select series with label matchers, and explain instant vs range vectors.
- Explain why a counter needs `rate()` or `increase()`, and choose a window.
- Aggregate with `sum`, `avg`, `count`, `topk`, keeping only the labels you need with `by`.
- Do math between two metrics, and explain which series are matched.
- Tell which exporter answers which question: the node, the containers, or Kubernetes objects.

---

## 1. A query returns a list of series

Every query returns a set of time series. The simplest query is a metric name; labels in braces narrow it down:

```text
kube_pod_info                          → every Pod in the cluster      (26 series)
kube_pod_info{namespace="shop"}        → only shop                     (4 series)
count(kube_pod_info{namespace="shop"}) → one number                    (4)
```

| Matcher | Meaning | Example |
|---|---|---|
| `=` | Equal | `namespace="shop"` |
| `!=` | Not equal | `container!=""` |
| `=~` | Regular expression, must match the **whole** value | `pod=~"web-.*"` |
| `!~` | Does not match | `pod!~"web-.*"` |

This is `kubectl get pods -l app=web` (Kubernetes course, chapter 03), for metrics.

### Two shapes

| Shape | Written | Holds | Used for |
|---|---|---|---|
| **Instant vector** | `metric{…}` | The latest value of each series | Tables, graphs, math |
| **Range vector** | `metric{…}[5m]` | All samples of each series in the last 5 minutes | Input to `rate()`, `increase()`, `…_over_time()` |

A range vector cannot be drawn. It is the raw material for functions that look back in time.

---

## 2. Counters: `rate()` and `increase()`

A counter only goes up, and resets to 0 when the process restarts (chapter 01). Its raw value — "73 CPU-seconds since the container started" — says nothing about now. What you want is how fast it grows:

```text
samples of a counter in [5m]:     30 ─ 36 ─ 42 ─ 48 ─ 54 ─ 60  … (every 30 s)
rate(…[5m])     = grew by 60 in 300 s  = 0.2 per second
increase(…[5m]) = grew by 60           = rate × 300
```

| Function | Answers | Typical use |
|---|---|---|
| `rate(c[5m])` | Per second, averaged over the window | CPU cores used, requests per second |
| `increase(c[15m])` | How much in the window | Restarts in the last 15 minutes, errors in the last hour |

Both handle a **reset**: when the counter drops, they assume a restart and keep counting.

> `increase()` often gives a fraction (`1.09` restarts). It estimates the growth over exactly the window, extrapolating from the samples it has. Read it as "about one".

### Choosing the window

| Window | Effect |
|---|---|
| Short (`[1m]`) | Reacts fast, jumpy. Must hold at least 2 samples: with a 30-second scrape, `[1m]` is the minimum |
| Long (`[5m]`, `[15m]`) | Smooth, reacts slowly, hides short spikes |
| Longer than the data | In the first minutes after a target appears, the value is too low — the window is not full yet |

`[5m]` is a good default.

### CPU is a counter

`container_cpu_usage_seconds_total` counts CPU-seconds. Its rate is **CPU-seconds per second = cores**:

```text
rate(container_cpu_usage_seconds_total{…}[5m])  =  0.2   →   0.2 cores = 200m
```

The same unit as `requests` and `limits` in a Pod spec.

---

## 3. Aggregation

A single query often returns dozens of series. Aggregation turns them into a few:

```text
rate(container_cpu_usage_seconds_total{container!=""}[5m])      ~ 30 series, one per container
        │
        ├── sum by (namespace) (…)   →  6 series: one per namespace
        ├── sum by (pod) (…)         →  one per Pod
        ├── topk(3, sum by (pod)(…)) →  the 3 busiest Pods
        └── sum(…)                   →  1 series: the whole cluster
```

| Operator | Result |
|---|---|
| `sum` | Total |
| `avg`, `min`, `max` | Average, smallest, largest |
| `count` | How many series |
| `topk(n, …)`, `bottomk(n, …)` | The `n` highest / lowest series |

`by (label, …)` keeps only those labels; everything else is dropped and added together. `without (label)` is the opposite: drop only those.

### Rate first, then aggregate

```text
sum(rate(x[5m]))      ✔   each counter's rate, then add the rates
rate(sum(x)[5m])      ✘   a parse error — and if forced, a restart in one container looks like a drop in the sum
```

### Watch out for double counting

The kubelet reports CPU and memory for each container, **and** for the whole Pod (no `container` label), **and** for the Pod's hidden `pause` container. Add them all, and the Pod counts twice. Filter with `container!=""` — the most common filter in Kubernetes queries.

---

## 4. Math between series

Arithmetic works on every series: `bytes / 1024 / 1024` turns bytes into MiB, `* 100` makes a percentage.

Between **two** metrics, Prometheus pairs series whose labels are **exactly equal** on both sides:

```text
kube_deployment_spec_replicas{namespace="shop", deployment="crasher", …}             1
  -
kube_deployment_status_replicas_available{namespace="shop", deployment="crasher", …} 0
  =
{namespace="shop", deployment="crasher", …}                                          1   ← one missing
```

Each Deployment meets itself, because the label sets match. The metric name is dropped from the result. If the labels do not match (different exporters, different labels), the result is empty — aggregate both sides first (`sum by (…)`) so that only common labels remain.

### Compare: filter by value

A comparison keeps only the series where it is true:

```text
up == 0                        → only the targets that are down
kube_pod_container_status_restarts_total > 3
```

This is the core of an alert rule (chapter 05).

---

## 5. Who answers what

| Question | Source | Metric | Type |
|---|---|---|---|
| CPU used by a container | kubelet (cAdvisor) | `container_cpu_usage_seconds_total` | counter → `rate` |
| Memory used by a container | kubelet (cAdvisor) | `container_memory_working_set_bytes` | gauge |
| Desired / available replicas | kube-state-metrics | `kube_deployment_spec_replicas`, `…_status_replicas_available` | gauge |
| Restarts | kube-state-metrics | `kube_pod_container_status_restarts_total` | counter → `increase` |
| Why the container ended last time | kube-state-metrics | `kube_pod_container_status_last_terminated_reason` | info (value 1) |
| Node CPU | node-exporter | `node_cpu_seconds_total` | counter → `rate` |
| Node memory / disk | node-exporter | `node_memory_MemAvailable_bytes`, `node_filesystem_avail_bytes` | gauge |

Three queries worth knowing by heart:

```promql
# CPU cores per Pod in a namespace
sum by (pod) (rate(container_cpu_usage_seconds_total{namespace="shop", container!=""}[5m]))

# Node CPU in use, percent
100 - avg(rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100

# Node memory in use, percent
100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)
```

Node CPU is `100 - idle` because each CPU spends exactly one second per second in some mode. Idle is one mode; busy is seven.

### Histograms, in one paragraph

Latency is stored as a **histogram**: a set of counters, one per bucket (`…_bucket{le="0.1"}` = requests faster than 0.1 s). `histogram_quantile(0.95, sum by (le) (rate(x_bucket[5m])))` gives the 95th percentile. You will meet it in the built-in dashboards (chapter 04); you do not need to write one in this course.

---

## Summary

- A query returns series. Label matchers (`=`, `!=`, `=~`, `!~`) choose which.
- `[5m]` makes a range vector. Counters need `rate()` (per second) or `increase()` (in the window). CPU rate = cores.
- `sum by (label)` keeps one series per value of that label. Rate first, then aggregate. Filter `container!=""`.
- Math between metrics pairs series with equal labels. Comparisons (`== 0`, `> 3`) filter — the base of alerts.
- kubelet → containers, kube-state-metrics → Kubernetes objects, node-exporter → the node.

### Check yourself

1. What is the difference between `x` and `x[5m]`? Which one can you draw?
2. A counter shows `73`. Why is that not useful, and what do you write instead?
3. `rate(container_cpu_usage_seconds_total{…}[5m])` returns `0.2`. In what unit?
4. Why do Kubernetes CPU queries filter `container!=""`?
5. You subtract two metrics and get no data. What is the likely reason?

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `ranges only allowed for vector selectors` | `[5m]` after a function or an aggregation | Put the range right after the metric: `sum(rate(x[5m]))` |
| `rate()` is empty | Window too short (fewer than 2 samples), or the metric is a gauge | Use at least `[1m]`; use `rate` only on counters |
| A value is too low in the first minutes | The `[5m]` window is not full yet | Wait, or use a shorter window |
| CPU per Pod is double what `kubectl top` shows | Pod-level and pause series were summed too | Add `container!=""` |
| `a - b` returns nothing | The label sets of `a` and `b` differ | `sum by (common_label) (a) - sum by (common_label) (b)` |
| `pod=~"web"` returns nothing | The regex must match the whole value | `pod=~"web-.*"` |

---

## Exercises

From a label selector to node percentages, on a small lab namespace: [exercises/](exercises/README.md)

---

## Further reading

- [Prometheus — Querying basics](https://prometheus.io/docs/prometheus/latest/querying/basics/)
- [Prometheus — Operators (aggregation, vector matching)](https://prometheus.io/docs/prometheus/latest/querying/operators/)
- [Prometheus — Functions](https://prometheus.io/docs/prometheus/latest/querying/functions/)
- [PromLabs — PromQL cheat sheet](https://promlabs.com/promql-cheat-sheet/)
- [kube-state-metrics — Pod metrics](https://github.com/kubernetes/kube-state-metrics/blob/main/docs/metrics/workload/pod-metrics.md)
