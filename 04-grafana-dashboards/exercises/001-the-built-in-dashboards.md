# Exercise 001 — The Built-in Dashboards

**Chapter:** 04 Grafana Dashboards | **Time:** ~10 min

## Goal

Read the `shop` namespace on a dashboard that came with the chart — and see that every panel is a PromQL query.

**Needs:** the `shop` lab.

## Tasks

**1. (host)** Open Grafana and log in. In the menu, open **Dashboards**. Count the dashboards, and look at their names.

**2. (host)** Open **Kubernetes / Compute Resources / Namespace (Pods)**. At the top, set **namespace** to `shop`. Set the time range (top right) to **Last 15 minutes**.

Find `worker` in the **CPU Usage** graph and in the **CPU Quota** table.

**3. (host)** Look at the query behind a panel. Point the mouse at the **CPU Usage** panel and press **e** (or: the panel's menu **⋮** → **Edit**). The editor opens with the query under **Queries**.

Read the query, then click **Discard** and **Back** — do not save.

## Questions

1. How many dashboards are there? Who created them?
2. How much CPU does `worker` use? What are its **CPU Requests %** and **CPU Limits %**, and what do they mean?
3. **Memory Utilisation (from limits)** shows `No data`. Why?
4. The query has `namespace="$namespace"`. What is `$namespace`?

<details>
<summary>Solution</summary>

1. 25 — Kubernetes, Node Exporter, Prometheus, Alertmanager, CoreDNS, Grafana itself. Nobody clicked them together: the chart installed them as ConfigMaps, and Grafana loaded them at start (section 4 of the chapter).
2. About `0.200` cores. **CPU Requests %** is `200%`: it uses twice what it asked for (`100m`). **CPU Limits %** is `100%`: it is at its limit (`200m`) and cannot get more — the same answer as chapter 02, exercise 003, without typing a query.
3. No Pod in `shop` has a memory limit, so there is nothing to divide by. `No data` is an answer too: the query returned no series.
4. A **variable** — the drop-down at the top. Grafana puts the chosen value into the query before sending it to Prometheus. One dashboard serves every namespace.

The query also uses names like `node_namespace_pod_container:container_cpu_usage_seconds_total:sum_rate5m`. Names with colons are **recording rules**: queries that Prometheus computes in advance and stores as new series, so big dashboards load fast.

</details>

## Cleanup

None. If Grafana asks whether to save changes, choose **Discard**.
