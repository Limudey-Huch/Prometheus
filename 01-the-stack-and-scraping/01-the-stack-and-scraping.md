# 01 — The Stack and Scraping

What one `helm install` put in the cluster, how Prometheus finds and scrapes its targets, and where it keeps the numbers.

**Before you start:** [chapter 00](../00-introduction/00-introduction.md) — why monitoring, and the stack installed ([installation guide](../installation-guide.md)).

This chapter explains. The hands-on part is in the [exercises](exercises/README.md).

---

## Goals

By the end of this chapter you can:

- Name the parts of the stack, and explain why each one runs as a Deployment, a StatefulSet or a DaemonSet.
- Describe a scrape: what a target serves, how often, and what the metric `up` means.
- Read the text format of `/metrics`, and tell a **counter** from a **gauge**.
- Explain which labels Prometheus adds to every series, and where they come from.
- Explain what the Prometheus Operator does, and where the data lives in our lab.

---

## 1. The parts

```text
                         ┌──────────────── namespace monitoring ────────────────┐
                         │                                                      │
  helm install ───────►  │  Prometheus Operator  ── watches ──►  Prometheus,    │
  (values file)          │        │                              Alertmanager,  │
                         │        │ creates                      ServiceMonitor │
                         │        ▼                              (new kinds)    │
                         │  Prometheus (StatefulSet) ── scrapes ──┐             │
                         │        │                               │             │
                         │        ├──► Alertmanager (StatefulSet) │             │
                         │        ▼                               ▼             │
                         │  Grafana (Deployment)      node-exporter (DaemonSet) │
                         │                            kube-state-metrics (Deploy)│
                         └──────────────────────────────────────────────────────┘
```

| Part | Kind | Why that kind |
|---|---|---|
| Prometheus | StatefulSet | Keeps data on a volume; a stable name `…-0` (Kubernetes course, chapter 13) |
| Alertmanager | StatefulSet | Keeps silences and notification state |
| node-exporter | DaemonSet | Measures the node it runs on, so one copy per node. Uses the node's network (`hostNetwork`) |
| kube-state-metrics | Deployment | Reads the Kubernetes API. Any one copy will do |
| Grafana | Deployment | Its dashboards come from ConfigMaps and the data from Prometheus (chapter 04) |
| Prometheus Operator | Deployment | A controller (section 5) |

Two helper containers you will meet:

| Container | In | Job |
|---|---|---|
| `config-reloader` | Prometheus, Alertmanager | When the config changes, tells the main process to reload it — no Pod restart |
| `grafana-sc-dashboard`, `grafana-sc-datasources` | Grafana | Load dashboards and data sources from ConfigMaps |

### Two exporters, two questions

| Exporter | Asks | Example metric |
|---|---|---|
| **node-exporter** | How is the **machine**? | `node_memory_MemAvailable_bytes`, `node_cpu_seconds_total` |
| **kube-state-metrics** | What do the **Kubernetes objects** say? | `kube_deployment_status_replicas_available`, `kube_pod_container_status_restarts_total` |

Container CPU and memory per Pod come from a third place: the **kubelet** (its built-in cAdvisor). Chapter 02 queries all three.

---

## 2. A scrape

A **target** is one HTTP endpoint. Every `scrape_interval` (30 seconds in our stack), Prometheus sends it `GET /metrics` and stores what comes back.

```text
 Prometheus                                 target
     │ ─────── GET http://172.16.71.10:9100/metrics ──────► node-exporter
     │ ◄────── 200 OK, plain text, ~2,000 lines ──────────
     │
     ├─ stores every value line as a sample, with a timestamp
     └─ writes  up{job="node-exporter", …} = 1     (scrape worked)
```

If the scrape fails (connection refused, timeout, wrong path), Prometheus stores nothing from that target and writes `up = 0`, with the reason on the **Target health** page.

> `up` is not served by any target. Prometheus writes it itself, one series per target, after every scrape. It is the first thing to check when data is missing.

---

## 3. The text format

What a target serves is plain text, one value per line:

```text
# HELP node_cpu_seconds_total Seconds the CPUs spent in each mode.
# TYPE node_cpu_seconds_total counter
node_cpu_seconds_total{cpu="0",mode="idle"} 76404.98
node_cpu_seconds_total{cpu="0",mode="user"} 2427.24
# HELP node_memory_MemAvailable_bytes Memory information field MemAvailable_bytes.
# TYPE node_memory_MemAvailable_bytes gauge
node_memory_MemAvailable_bytes 4.814057472e+09
```

| Part | Meaning |
|---|---|
| `# HELP` | One sentence about the metric |
| `# TYPE` | The metric type |
| `name` | What is measured. Convention: unit at the end (`_seconds`, `_bytes`), `_total` for counters |
| `{cpu="0",mode="idle"}` | Labels. Each different set is a separate time series |
| the number | The value at the moment of the scrape |

### Counter and gauge

| Type | Behaviour | Example | The useful question |
|---|---|---|---|
| **Counter** | Only goes up. Resets to 0 when the process restarts | `node_cpu_seconds_total`, `http_requests_total` | How fast does it grow? (`rate()`, chapter 02) |
| **Gauge** | Goes up and down | `node_memory_MemAvailable_bytes`, number of Pods | What is it now? Min, max, average? |

The raw value of a counter is rarely interesting: "76,404 seconds idle since boot" says little. How many seconds per second it grew says a lot.

> Two more types — histogram and summary — are built from several counters. Chapter 02 shows one.

---

## 4. Finding the targets

Nobody writes a list of IP addresses. The list comes from the Kubernetes API, the same way a Service finds its Pods (Kubernetes course, chapter 06):

```text
ServiceMonitor  ── selects by label ──►  Service  ──►  EndpointSlice  ──►  Pod IP:port
 (what to scrape)                                                         = a target
```

A `ServiceMonitor` says: "scrape the Services with these labels, on this port, on this path". The Operator turns it into Prometheus configuration, and Prometheus follows the endpoints: when a Pod is replaced and gets a new IP, the target moves with it.

| Fact | Consequence |
|---|---|
| A target is one **endpoint**, not one ServiceMonitor | 9 ServiceMonitors produce 14 targets: 2 CoreDNS Pods, 3 kubelet paths, … |
| Prometheus learns the target from Kubernetes | It knows the namespace, the Pod, the Service |

### Labels added at scrape time

node-exporter sends `node_memory_MemAvailable_bytes` with no labels. In Prometheus the same series has:

```text
node_memory_MemAvailable_bytes{container="node-exporter", endpoint="http-metrics",
    instance="172.16.71.10:9100", job="node-exporter", namespace="monitoring",
    pod="prometheus-prometheus-node-exporter-nhzmx", service="prometheus-prometheus-node-exporter"}
```

| Label | From |
|---|---|
| `job` | The Service (by default its name, or a label the ServiceMonitor names) |
| `instance` | The address that was scraped |
| `namespace`, `pod`, `service`, `container`, `endpoint` | The Kubernetes objects behind the target |

These are what let you ask later "per namespace", "per pod", "for this job only".

Writing your own ServiceMonitor is chapter 03.

---

## 5. The Prometheus Operator

Prometheus itself knows nothing about Kubernetes objects like `ServiceMonitor`. It reads a config file. The **Operator** is the bridge: a controller that adds new kinds to the API and turns them into running Prometheus and its config.

| Kind | Meaning | Chapter |
|---|---|---|
| `Prometheus` | "Run a Prometheus server like this": replicas, retention, which ServiceMonitors to use | 01 |
| `Alertmanager` | The same, for Alertmanager | 05 |
| `ServiceMonitor` | What to scrape | 03 |
| `PrometheusRule` | Alert rules | 05 |

```text
helm  ──► Prometheus object ──► Operator ──► StatefulSet ──► Pod
          (desired state)         (loop)       (owned by the Prometheus object)

ServiceMonitors ──► Operator ──► config Secret ──► config-reloader ──► Prometheus reloads
```

This is the reconciliation loop again (Kubernetes course, chapter 02). The StatefulSet is owned by the `Prometheus` object, like a ReplicaSet is owned by a Deployment. Change the StatefulSet by hand, and the Operator puts it back. To change Prometheus, change the values file and run `helm upgrade`:

```text
values file  ──► helm upgrade ──► Prometheus object ──► Operator ──► StatefulSet
   ▲                                                                       │
   └──────── change here ──────────── never here (undone) ─────────────────┘
```

---

## 6. Where the data lives

Prometheus stores its time series in its own database (the **TSDB**), in a folder on the Pod's volume. Recent data is in memory and in a write-ahead log, older data in blocks on disk. `retention` (2 days in our values file) says when old data is deleted.

| | Our lab (chart default) | A real cluster |
|---|---|---|
| Volume | `emptyDir` | A PersistentVolumeClaim (`volumeClaimTemplates`, chapter 13) |
| Pod deleted or moved | **All history is lost** | The new Pod gets the same disk back |
| Set in | — | `prometheus.prometheusSpec.storageSpec` in the values file |

> For a lab, an `emptyDir` is fine. In production, a Prometheus without a PVC forgets everything on every restart — exactly when you need the history most.

---

## Summary

- One chart installs six parts: Prometheus, Alertmanager, Grafana, node-exporter, kube-state-metrics, and the Operator that manages them.
- Prometheus **pulls**: every 30 seconds a `GET /metrics` per target. `up` says whether the scrape worked.
- `/metrics` is plain text. A **counter** only goes up — look at its rate. A **gauge** goes up and down — look at its value.
- Targets come from the Kubernetes API through `ServiceMonitor`s. Prometheus adds `job`, `instance`, `namespace`, `pod` … to every series.
- The Operator reconciles `Prometheus` objects into StatefulSets. Change the values file, not the StatefulSet. In our lab the data is on an `emptyDir` and a restart loses it.

### Check yourself

1. Why is node-exporter a DaemonSet and Prometheus a StatefulSet?
2. A target's `up` is `0`. Is there any data from that target for that scrape?
3. Is `node_cpu_seconds_total` a counter or a gauge? Why is its raw value not useful?
4. Where does the label `namespace` on a node-exporter series come from?
5. You scaled the Prometheus StatefulSet to 2 and it went back to 1. Who did that, and where should you make the change?

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| A target `DOWN`, `connection refused` | Nothing listens on that address and port | Check the Pod and its port; for control-plane parts see the [installation guide](../installation-guide.md) |
| A target `DOWN`, `context deadline exceeded` | The target answered too slowly (over 10 s) or the network blocks it | `curl` the address from the VM |
| A metric returns no data | The target is down, or the name is wrong | Query `up` first, then check the name in the query box autocomplete |
| A manual change to the Prometheus StatefulSet disappears | The Operator reconciles it from the `Prometheus` object | Change the values file, `helm upgrade` |
| History is gone after a restart | The data is on an `emptyDir` | Use a PVC (`storageSpec`) |

---

## Exercises

Meet the parts, read a target, change the StatefulSet and lose the history: [exercises/](exercises/README.md)

---

## Further reading

- [Prometheus — Data model](https://prometheus.io/docs/concepts/data_model/)
- [Prometheus — Metric types](https://prometheus.io/docs/concepts/metric_types/)
- [Prometheus — Exposition format](https://prometheus.io/docs/instrumenting/exposition_formats/)
- [Prometheus Operator — Design](https://prometheus-operator.dev/docs/getting-started/design/)
- [Prometheus — Storage](https://prometheus.io/docs/prometheus/latest/storage/)
