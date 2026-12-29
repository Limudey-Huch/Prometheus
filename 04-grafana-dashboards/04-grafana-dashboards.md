# 04 — Grafana Dashboards

How Grafana turns PromQL into dashboards, what the chart's dashboards show, and why a dashboard should be a file and not a click.

**Before you start:** [chapter 03](../03-monitoring-your-app/03-monitoring-your-app.md) — `api` scraped, the three RED queries; and the `shop` lab with `api` and `loadgen` running.

This chapter explains. The hands-on part is in the [exercises](exercises/README.md).

---

## Goals

By the end of this chapter you can:

- Explain what Grafana does and what it does **not** do (store metrics).
- Describe a panel: a query, a visualization, a unit — and a dashboard: panels, a time range, variables.
- Use the built-in dashboards to answer questions about the cluster and a namespace.
- Explain where Grafana keeps a dashboard, and why a dashboard made in the UI is lost.
- Deliver a dashboard as code: a ConfigMap that the Grafana sidecar loads.

---

## 1. Prometheus answers, Grafana shows

Grafana has no metrics of its own. Every panel sends a PromQL query to Prometheus and draws the answer:

```text
 browser ──► Grafana ── PromQL (range query) ──► Prometheus ──► TSDB
                ▲                                     │
                └──────────── numbers ◄───────────────┘
```

| Grafana does | Grafana does not |
|---|---|
| Keeps dashboards, users, folders | Store metrics |
| Sends queries to **data sources** | Scrape anything |
| Draws graphs, numbers, tables | Change the query's answer |

A **data source** is a connection to a backend. The chart created two: `Prometheus` (the default) and `Alertmanager`. Grafana can also read Loki (logs), Tempo (traces), SQL databases and many more — one screen for all of them.

> If a query is wrong in Prometheus's **Query** page, it is wrong in Grafana too. Grafana is the place to *show* a query; Prometheus is still a good place to *write* one.

---

## 2. A dashboard, piece by piece

```text
Dashboard "api - RED"          time range: Last 30 minutes   refresh: 30s
├── variable  $namespace       (drop-down at the top)
├── Panel "Requests per second"   query + Time series + unit req/s
├── Panel "Error ratio"           query + Stat        + unit percent (0.0-1.0)
└── Panel "p95 response time"     query + Time series + unit seconds
```

### The panel

| Part | What it is | Example |
|---|---|---|
| **Query** | PromQL, sent to a data source | `sum by (status) (rate(http_requests_total{job="api"}[1m]))` |
| **Visualization** | How to draw the answer | Time series, Stat, Gauge, Table, Bar chart |
| **Unit** | How to print the numbers | `requests/sec`, `Percent (0.0-1.0)`, `seconds`, `bytes` |
| **Legend** | The name of each line — by default its labels | `{{status}}` → `200`, `500` |
| **Thresholds** | Colours by value | green below 0.05, red above |

Which visualization for which question:

| Question | Visualization |
|---|---|
| How did it change over time? | **Time series** |
| What is it now, as one number? | **Stat** or **Gauge** |
| Which Pods, with several values each? | **Table** |

The unit matters more than it looks. The error query returns `0.101`. Without a unit the panel shows `0.101`; with **Percent (0.0-1.0)** it shows `10.1%`. **Percent (0-100)** is for numbers that are already in percent — choose the wrong one and the panel shows `0.1%`.

### The dashboard

| Part | What it does |
|---|---|
| **Time range** | Every query runs over it: Last 15 minutes, Last 6 hours … |
| **Refresh** | Runs the queries again every N seconds |
| **Variables** | A drop-down whose value goes into the queries: `namespace="$namespace"`. One dashboard for every namespace |

Grafana sends each query as a **range query** over the time range, with a step that fits the width of the panel. That is the same as the **Graph** tab in Prometheus.

---

## 3. The built-in dashboards

The chart installed 25 dashboards. Nobody needs to build them, and most questions about the cluster have one:

| Dashboard | Answers |
|---|---|
| **Kubernetes / Compute Resources / Cluster** | Which namespaces use the most CPU and memory? |
| **Kubernetes / Compute Resources / Namespace (Pods)** | In this namespace: each Pod's CPU and memory, against its requests and limits |
| **Kubernetes / Compute Resources / Pod** | One Pod, per container |
| **Node Exporter / Nodes** | The node: CPU, memory, disk, network |
| **Prometheus / Overview** | Prometheus itself: targets, samples, query time |

Each panel is a query you can read: open the panel's editor (point at it and press **e**). Two things you will see there:

| In the query | Meaning |
|---|---|
| `namespace="$namespace"` | A variable — the drop-down at the top |
| `node_namespace_pod_container:container_cpu_usage_seconds_total:sum_rate5m` | A **recording rule**: a query that Prometheus computes in advance and stores as a new series, so big dashboards load fast. Names with colons are a convention for them |

You can change a built-in dashboard on the screen, but you cannot save it. Section 4 explains why.

---

## 4. Where a dashboard lives

Grafana has two places for dashboards:

| | Saved in the UI | Provisioned from a file |
|---|---|---|
| Where | Grafana's database (a SQLite file in `/var/lib/grafana`) | A JSON file Grafana reads at start and on reload |
| Made by | Clicking **Save** | A file — here, a ConfigMap |
| Change it | In the UI | In the file. The UI refuses: *"cannot be saved … provisioned from another source"* |
| In our lab, after the Pod restarts | **Gone** — `/var/lib/grafana` is an `emptyDir` | Back — loaded again from the file |
| History, review | None | Git |

The chart did not turn on persistence for Grafana, so its database lives and dies with the Pod — the same as Prometheus's data in chapter 01. A PersistentVolume (`grafana.persistence.enabled: true`) would keep it, but the dashboard would still be a click in one Grafana: no history, no review, and a rebuilt cluster starts empty.

The built-in dashboards were never in the database. They are **ConfigMaps**, and that is the way to deliver your own too.

---

## 5. Dashboards as code

The Grafana Pod has a sidecar container, `grafana-sc-dashboard`. It works like a small controller:

```text
kubectl apply -f api-dashboard.yaml          ConfigMap, label grafana_dashboard: "1"
   │
   ▼
grafana-sc-dashboard   watches ConfigMaps with the label — in every namespace
   │                   writes each data key as a file: /tmp/dashboards/api-red.json
   ▼
POST /api/admin/provisioning/dashboards/reload
   │
   ▼
Grafana   loads the file → dashboard "api - RED (from Git)" at /d/api-red     (seconds)
```

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: api-dashboard
  namespace: shop                 # next to the app — any namespace works
  labels:
    grafana_dashboard: "1"        # ← what the sidecar looks for
data:
  api-red.json: |
    {
      "uid": "api-red",           # fixed ID → fixed URL /d/api-red
      "title": "api - RED (from Git)",
      "panels": [
        {
          "type": "stat",
          "title": "Error ratio",
          "gridPos": { "x": 8, "y": 0, "w": 8, "h": 8 },
          "fieldConfig": { "defaults": { "unit": "percentunit" } },
          "targets": [ { "expr": "sum(rate(…5..…[1m])) / sum(rate(…[1m]))" } ]
        }
      ]
    }
```

| Field | Meaning |
|---|---|
| `labels.grafana_dashboard: "1"` | Without it the sidecar ignores the ConfigMap — like `release: prometheus` in chapter 03 |
| `uid` | The dashboard's ID. Keep it fixed, so links to it keep working |
| `panels[].type` | `timeseries`, `stat`, `table`, `gauge` … |
| `panels[].gridPos` | Place and size; the dashboard is 24 units wide |
| `fieldConfig.defaults.unit` | The unit's ID: `reqps`, `percentunit`, `s`, `bytes` |
| `targets[].expr` | The PromQL. With no data source named, the default (Prometheus) is used |

Nobody writes the whole JSON by hand. The usual way:

```text
1. Build or change the dashboard in the UI         (exercise 002)
2. Export → Export as code → copy the JSON
3. Paste it into the ConfigMap; set a fixed uid
4. Commit it next to the app's manifests           → Argo CD syncs it like any manifest
```

The dashboard now travels with the app: the same repository, the same review, the same sync. That is the GitOps of the Argo CD course, applied to dashboards.

> The chart creates the data sources the same way — ConfigMaps with the label `grafana_datasource`, read by the second sidecar, `grafana-sc-datasources`.

---

## Summary

- Grafana stores no metrics: every panel is a PromQL query to a **data source**, drawn as a visualization.
- A panel = query + visualization + unit (+ legend, thresholds). A dashboard = panels + time range + variables.
- The 25 built-in dashboards answer most questions about the cluster; each panel's query can be read in its editor.
- A dashboard saved in the UI lives in Grafana's database — in our lab an `emptyDir`, lost with the Pod.
- A ConfigMap with `grafana_dashboard: "1"` is loaded by the sidecar within seconds, survives restarts, and is changed by changing the file — so it belongs in Git.

### Check yourself

1. Grafana shows `No data` for a panel. Name two places to look.
2. The error ratio panel shows `0.1%`, but Prometheus returns `0.1`. What is wrong?
3. What is `$namespace` in a built-in dashboard's query?
4. You saved a dashboard in the UI, and the next day it is gone. What happened?
5. A ConfigMap with a dashboard is applied, and nothing appears in Grafana. What do you check first?

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Panel shows `No data` | The query returns nothing — wrong label, or no data in the time range | Run the query in Prometheus's **Query** page; widen the time range |
| Number is 100× too small or too big | Wrong unit: **Percent (0-100)** vs **Percent (0.0-1.0)** | Match the unit to the query's answer |
| *"Cannot be saved … provisioned"* | The dashboard comes from a file (ConfigMap) | Change the file; **Copy JSON** from the dialog to start |
| Dashboard saved in the UI is gone | Grafana's database is an `emptyDir`; the Pod was replaced | Deliver it as a ConfigMap |
| ConfigMap applied, no dashboard | Label missing or wrong value (`grafana_dashboard: "1"`, a string) | `kubectl get cm -A -l grafana_dashboard=1`; sidecar logs: `kubectl logs deploy/prometheus-grafana -c grafana-sc-dashboard -n monitoring` |
| Dashboard appears, then another one replaces it | Two ConfigMaps with the same `uid` | One `uid` per dashboard |
| Sidecar logs a JSON error | Invalid JSON, often a missing `\"` inside `expr` | Check the JSON: `python3 -m json.tool < file.json` |

---

## Exercises

Read a built-in dashboard, build the `api` dashboard, lose it, and deliver it as code: [exercises/](exercises/README.md)

---

## Further reading

- [Grafana — Dashboards](https://grafana.com/docs/grafana/latest/dashboards/)
- [Grafana — Visualizations](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/)
- [Grafana — Provisioning dashboards](https://grafana.com/docs/grafana/latest/administration/provisioning/#dashboards)
- [Grafana Helm chart — sidecar for dashboards](https://github.com/grafana/helm-charts/tree/main/charts/grafana#sidecar-for-dashboards)
- [Prometheus — Recording rules](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/)
