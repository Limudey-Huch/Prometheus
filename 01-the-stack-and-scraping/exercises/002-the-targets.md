# Exercise 002 — The Targets

**Chapter:** 01 The Stack and Scraping | **Time:** ~10 min

## Goal

See the list of endpoints Prometheus scrapes, how often, and the one metric that says whether each scrape worked.

**Needs:** the stack installed.

## Tasks

**1. (host)** Open `http://<vm-ip>:32090` and go to **Status → Target health**. Count the targets and look at the **State** column. Open one target's labels.

**2. (host)** Go to **Status → Configuration** and find, near the top, under `global:`:

```text
scrape_interval
evaluation_interval
```

**3. (host)** Go to **Query** and run:

```promql
up
```

Then only the failed ones:

```promql
up == 0
```

**4. (VM)** Count the `ServiceMonitor` objects. Each one tells the Operator to scrape some Services:

```bash
kubectl get servicemonitors -n monitoring
kubectl get servicemonitors -n monitoring --no-headers | wc -l
```

## Questions

1. How many targets are there, and in what state? How often is each one scraped?
2. What does the metric `up` mean? Which target produced it — and who wrote it?
3. There are 9 ServiceMonitors but 14 targets. How can that be?

<details>
<summary>Solution</summary>

1. 14 targets, all `UP`. Each one every 30 seconds: `scrape_interval: 30s`. Rules are evaluated every 30 seconds too (`evaluation_interval`, chapter 05).
2. `up` is `1` if the last scrape of that target worked, `0` if it failed. No target serves `up` — Prometheus writes it itself after every scrape, one series per target. `up == 0` returned no data: nothing is down. That makes `up` the first query to run when something is missing (chapter 06).
3. A ServiceMonitor selects Services, and a target is one **endpoint** behind them. `kubelet` has 3 paths on the same port (`/metrics`, `/metrics/cadvisor`, `/metrics/probes`), CoreDNS has 2 Pods, Prometheus and Alertmanager each have 2 ports (the app and its `config-reloader`). The scrape pool name on the targets page shows the ServiceMonitor and the endpoint index: `serviceMonitor/monitoring/prometheus-kube-prometheus-kubelet/2`.

</details>

## Cleanup

None.
