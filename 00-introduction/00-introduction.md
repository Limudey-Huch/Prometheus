# 00 — Introduction to Monitoring with Prometheus and Grafana

Why "Synced and Healthy" is not enough, and how Prometheus and Grafana show what the cluster and the apps do over time.

**Before you start:** the Kubernetes course — labels and selectors (chapter 03), Services and Endpoints (chapter 06), StatefulSets (chapter 13); and the Argo CD course — sync vs health (chapter 01), Helm charts (chapter 07).

---

## 1. Where we are coming from

In the Argo CD course, every change went through Git, and Argo CD told you two things about each app:

| Status | Question it answers |
|---|---|
| Sync | Does the cluster match Git? |
| Health | Do the objects report that they work, **right now**? |

That is a good start, and it is all you get. Questions it cannot answer:

| Question | Why `kubectl` and Argo CD cannot answer it |
|---|---|
| How much CPU does the app use? Is it growing? | `kubectl` shows objects, not usage over time |
| The node ran out of disk at 03:00. When did it start to fill up? | There is no history — only the current state |
| The app is `Healthy`, but users say it is slow | Health checks say "alive", not "fast" |
| A Pod restarted 40 times this week | You see the counter today, not when it happened |
| Something breaks at night | Nobody is looking at the UI |

```text
kubectl / Argo CD    →   a photo:  what is true now
monitoring           →   a video:  what was true every 30 seconds, kept for days
                         + someone who watches the video for you (alerts)
```

---

## 2. Metrics

A **metric** is a number with a name and labels, measured again and again:

```text
node_memory_MemAvailable_bytes{instance="172.16.71.10:9100"}   4.62e+09    at 10:00:00
node_memory_MemAvailable_bytes{instance="172.16.71.10:9100"}   4.58e+09    at 10:00:30
node_memory_MemAvailable_bytes{instance="172.16.71.10:9100"}   4.31e+09    at 10:01:00
```

One name plus one set of labels is a **time series**. Labels work like the labels you know from Kubernetes (chapter 03): you select and group by them.

Metrics are one of three kinds of observability data:

| Kind | What it is | Example | Tool in this course |
|---|---|---|---|
| **Metrics** | Numbers over time | CPU seconds, requests per second | **Prometheus** |
| Logs | Text lines about events | `GET /api 500 12ms` | — (`kubectl logs`) |
| Traces | The path of one request through services | frontend → api → db | — |

This course is about metrics: cheap to store, fast to query, and the base for dashboards and alerts.

---

## 3. Prometheus pulls

Prometheus **pulls** (scrapes) metrics. Every app that has metrics serves them as plain text on an HTTP endpoint, usually `/metrics`. Every 30 seconds Prometheus fetches it and stores the numbers.

```text
            every 30 s: GET /metrics
 Prometheus ─────────────────────────►  node-exporter     (the node)
     │      ─────────────────────────►  kube-state-metrics (Kubernetes objects)
     │      ─────────────────────────►  your app
     │
     ├──► stores time series (its own database)
     ├──► answers queries (PromQL)  ◄──── Grafana draws them
     └──► evaluates alert rules ────────► Alertmanager ──► email / Slack / …
```

The same idea as Argo CD: the agent in the cluster **pulls**, nothing pushes into it. And Prometheus finds what to scrape through the Kubernetes API — when a Pod moves, the target moves with it.

---

## 4. The stack

We install everything with one Helm chart, **kube-prometheus-stack**:

| Part | Job | Chapter |
|---|---|---|
| **Prometheus** | Scrapes, stores, answers queries, evaluates rules | 01, 02 |
| **Prometheus Operator** | Turns Kubernetes objects (`ServiceMonitor`, `PrometheusRule`) into Prometheus config | 01, 03 |
| **node-exporter** | Metrics about the node: CPU, memory, disk, network | 01, 02 |
| **kube-state-metrics** | Metrics about Kubernetes objects: desired vs ready replicas, restarts | 02 |
| **Grafana** | Dashboards | 04 |
| **Alertmanager** | Receives alerts and sends notifications | 05 |

> In the Argo CD course, Argo CD rendered Helm charts itself (chapter 07). Here we install with the `helm` CLI, so the focus stays on monitoring. The same chart can be deployed by an Argo CD Application later.

---

## 5. Our lab

```text
┌──────────────── host (your computer) ─────────────────┐
│   browser ── http://<vm-ip>:32090   Prometheus        │
│           ── http://<vm-ip>:32000   Grafana           │
│           ── http://<vm-ip>:32093   Alertmanager      │
└──────────────────────────┬────────────────────────────┘
                           │ NodePorts (Kubernetes course, chapter 08)
┌──────────────── lab VM ──┴────────────────────────────┐
│   kubectl, helm                                       │
│   namespace monitoring:  the whole stack              │
│   namespace shop:        the lab apps we monitor      │
└───────────────────────────────────────────────────────┘
```

| Where | What runs there |
|---|---|
| **host** | A browser only |
| **VM** | `kubectl` and `helm` — the same single-node cluster from the earlier courses |

Install the stack with the [installation guide](../installation-guide.md) before chapter 01.

---

## 6. Course map

Three lessons, two chapters each:

| Lesson | # | Chapter | New question |
|---|---|---|---|
| 1 | 01 | [The stack and scraping](../01-the-stack-and-scraping/01-the-stack-and-scraping.md) | What runs, what is scraped, where is the data? |
| 1 | 02 | [PromQL essentials](../02-promql-essentials/02-promql-essentials.md) | How do I ask questions about the numbers? |
| 2 | 03 | [Monitoring your own app](../03-monitoring-your-app/03-monitoring-your-app.md) | How does Prometheus find a new app? |
| 2 | 04 | [Grafana dashboards](../04-grafana-dashboards/04-grafana-dashboards.md) | How do I show the answers, and keep the dashboards in Git? |
| 3 | 05 | [Alerts](../05-alerts/05-alerts.md) | Who watches when nobody is looking? |
| 3 | 06 | [Troubleshooting](../06-troubleshooting/06-troubleshooting.md) | "No data" — which layer failed? |

---

## 7. Key terms

| Term | Meaning |
|---|---|
| Metric | A named number, measured repeatedly |
| Label | A key=value pair on a metric; selects and groups series |
| Time series | One metric name + one set of labels, with its values over time |
| Target | One endpoint that Prometheus scrapes |
| Scrape | One `GET /metrics` of a target |
| Exporter | A program that serves metrics for something that has none (a node, a database) |
| PromQL | Prometheus' query language |

---

## 8. Further reading

- [Prometheus — Overview](https://prometheus.io/docs/introduction/overview/)
- [Grafana — Introduction](https://grafana.com/docs/grafana/latest/introduction/)
- [kube-prometheus-stack chart](https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack)
