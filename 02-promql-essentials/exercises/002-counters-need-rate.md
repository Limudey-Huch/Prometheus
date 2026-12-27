# Exercise 002 — Counters Need Rate

**Chapter:** 02 PromQL Essentials | **Time:** ~15 min

## Goal

See why the raw value of a counter is useless, and turn it into "per second" with `rate()`.

**Needs:** the `shop` lab running for at least 5 minutes.

## Tasks

**1. (host)** The CPU counter of the `shop` containers, from the kubelet. Look at the **Table**, then the **Graph** tab:

```promql
container_cpu_usage_seconds_total{namespace="shop"}
```

**2. (host)** The same, without the extra series that have no `container` label:

```promql
container_cpu_usage_seconds_total{namespace="shop", container!=""}
```

**3. (host)** Seconds of CPU per second, over the last 5 minutes. Table, then Graph:

```promql
rate(container_cpu_usage_seconds_total{namespace="shop", container!=""}[5m])
```

**4. (host)** The same with a 1-minute window. Compare the Graph of both:

```promql
rate(container_cpu_usage_seconds_total{namespace="shop", container!=""}[1m])
```

| Part | Meaning |
|---|---|
| `[5m]` | A **range**: all samples of the last 5 minutes, not only the latest |
| `rate(…)` | How much the counter grew per second, on average, over that range. Handles counter resets |

## Questions

1. What does the Graph of task 1 look like? What does `worker`'s raw value mean?
2. Task 1 returned more series than task 2. What are the extra ones?
3. What value does `worker` have in task 3? Why that number?
4. What is the difference between the `[5m]` and `[1m]` graphs?

<details>
<summary>Solution</summary>

1. Lines that only go up — the `worker` line is steep, the others are flat. The raw value is the total seconds of CPU since the container started (`73` in our test). It grows forever and says nothing about "now".
2. 11 vs 3 in our test. The kubelet also reports one series per **Pod** (the Pod's cgroup, no `container` label) and one for each Pod's hidden **pause** container. Without `container!=""`, a sum per Pod counts the same CPU twice. The `crasher` container is often missing too — it only has a series while its container exists.
3. About `0.2` — 0.2 seconds of CPU every second, i.e. 0.2 cores. That is the `limits.cpu: 200m` from the lab. `web` is `0`.
4. `[1m]` is jumpier — each point averages only a minute. `[5m]` is smoother but reacts later. The window must hold at least 2 samples; with a 30-second scrape, `[1m]` is the shortest safe one. In the first minutes after the lab starts, `[5m]` shows less than 0.2: the window is not full yet.

</details>

## Cleanup

None.
