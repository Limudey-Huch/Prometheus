# Exercise 004 — What Kubernetes Says

**Chapter:** 02 PromQL Essentials | **Time:** ~15 min

## Goal

Ask kube-state-metrics the questions `kubectl` answers — desired vs available replicas, restarts — but over time.

**Needs:** the `shop` lab running.

## Tasks

**1. (host)** Desired and available replicas of the `shop` Deployments:

```promql
kube_deployment_spec_replicas{namespace="shop"}
```

```promql
kube_deployment_status_replicas_available{namespace="shop"}
```

**2. (host)** Subtract one from the other — only what is missing:

```promql
kube_deployment_spec_replicas{namespace="shop"} - kube_deployment_status_replicas_available{namespace="shop"}
```

**3. (host)** Restarts. The counter, then how many in the last 15 minutes:

```promql
kube_pod_container_status_restarts_total{namespace="shop"}
```

```promql
increase(kube_pod_container_status_restarts_total{namespace="shop"}[15m])
```

**4. (host + VM)** Why did it end last time? Compare with `kubectl`:

```promql
kube_pod_container_status_last_terminated_reason{namespace="shop"}
```

```bash
kubectl get pods -n shop
```

## Questions

1. In task 2, which Deployment shows a non-zero value? Why is it sometimes 0?
2. How can Prometheus subtract two different metrics? Which labels must match?
3. What does `increase(…[15m])` show for `crasher`? Why is it not a whole number?
4. What did task 4 show, and what does `kubectl get pods` add?

<details>
<summary>Solution</summary>

1. `crasher`: `1` — one desired, none available. It flips to `0` for the 20 seconds the container runs (Running and ready), and back to `1` when it fails. Run it in the Graph tab to see the flipping. `web` and `worker` are `0`.
2. A binary operator matches series whose labels are **exactly the same** on both sides. Here both sides have the same `namespace`, `deployment`, `job`, `instance` … so each Deployment is matched with itself. The metric name is dropped from the result.
3. About how many times it restarted in that window. With CrashLoopBackOff the wait between restarts doubles up to 5 minutes, so once it has run a while it is about 2–3 per 15 minutes. It is not whole (`1.09…` in our test) because `increase()` estimates the growth over exactly the window — it extrapolates from the samples it has. It is `rate() × seconds`.
4. `reason="Error"` for `crasher`, value 1 — the container exited with an error (exit code 1). `kubectl` shows the current state, `CrashLoopBackOff`, and the restart count. Prometheus keeps the history: you can see **when** each restart happened in the Graph tab.

</details>

## Cleanup

None. Keep `shop` for later chapters.
