# Exercise 003 — Add It Up

**Chapter:** 02 PromQL Essentials | **Time:** ~15 min

## Goal

Turn many series into a few with `sum by (…)`: CPU per Pod, per namespace, and the top consumers.

**Needs:** the `shop` lab running.

## Tasks

**1. (host)** CPU per Pod in `shop`:

```promql
sum by (pod) (rate(container_cpu_usage_seconds_total{namespace="shop", container!=""}[5m]))
```

(`sum by (pod)` adds up the CPU of all containers in each Pod and keeps only the label `pod`. The other labels are dropped, because each line is now a total of several containers.)

**2. (host)** One number for the whole namespace:

```promql
sum(rate(container_cpu_usage_seconds_total{namespace="shop", container!=""}[5m]))
```

**3. (host)** Every namespace in the cluster, then the 3 busiest Pods anywhere:

```promql
sum by (namespace) (rate(container_cpu_usage_seconds_total{container!=""}[5m]))
```

```promql
topk(3, sum by (pod) (rate(container_cpu_usage_seconds_total{container!=""}[5m])))
```

**4. (host)** Memory per Pod in `shop`, in MiB. Memory is a gauge — no `rate()`:

```promql
sum by (pod) (container_memory_working_set_bytes{namespace="shop", container!=""}) / 1024 / 1024
```

(`container_memory_working_set_bytes` is how much memory a container is using right now, in bytes.)

| Part | Meaning |
|---|---|
| `sum(…)` | Add all series into one. All labels are dropped |
| `sum by (pod)(…)` | One result per value of `pod`. Only `pod` is kept |
| `topk(3, …)` | The 3 series with the highest value |
| `/ 1024 / 1024` | Math on every series: bytes → MiB |

## Questions

1. Which labels does the result of task 1 have? And of task 2?
2. Which namespace uses the most CPU? Which Pods are the top 3?
3. Why does task 4 use no `rate()`? How much memory do the `web` Pods use?
4. Order matters: what would `rate(sum(…)[5m])` mean, and why is `sum(rate(…))` the right order?

<details>
<summary>Solution</summary>

1. Task 1: only `pod` (`worker-…` ≈ 0.2, both `web-…` 0). Task 2: no labels at all — one number, ≈ 0.2.
2. `shop`, because of `worker` (≈ 0.2). Next come `kube-system` (≈ 0.09) and `monitoring` (≈ 0.03). The top 3 Pods are usually `worker-…`, `kube-apiserver-k8s-lab` and `etcd-k8s-lab`. Exact numbers vary.
3. `container_memory_working_set_bytes` is a **gauge** — it already says "now". Each `web` Pod uses about 5 MiB, `worker` under 1 MiB.
4. First `rate`, then `sum`. `rate()` needs the original counters to detect a reset — a restarted container starts again from 0. Summing first hides the reset, and the sum would seem to drop. (PromQL does not even accept `rate(sum(…)[5m])` without a special syntax.) Rule: **rate, then aggregate**.

</details>

## Cleanup

None.
