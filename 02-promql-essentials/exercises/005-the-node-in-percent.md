# Exercise 005 — The Node in Percent

**Chapter:** 02 PromQL Essentials | **Time:** ~10 min

## Goal

Build the three classic node questions — CPU, memory, disk — as percentages, from node-exporter.

**Needs:** the stack installed.

## Tasks

**1. (host)** How many CPUs, and how much of each mode, in CPU-seconds per second:

```promql
count(node_cpu_seconds_total{mode="idle"})
```

```promql
sum by (mode) (rate(node_cpu_seconds_total[5m]))
```

**2. (host)** CPU in use, in percent:

```promql
100 - avg(rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100
```

**3. (host)** Memory in use and disk space free, in percent:

```promql
100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)
```

```promql
100 * node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"}
```

**4. (VM)** Compare with what the node itself says:

```bash
nproc
free -m | head -2
df -h /
```

## Questions

1. How many CPUs? What is the sum of all modes in task 1, and why?
2. Read task 2 from the inside out. Why `100 - idle` and not "add up user + system"?
3. Do task 3's numbers match `free` and `df`?

<details>
<summary>Solution</summary>

1. 4 CPUs. The modes add up to about 4: each CPU spends exactly one second per second in *some* mode. Most of it is `idle`.
2. `rate(…{mode="idle"}[5m])` — idle seconds per second, per CPU (0 to 1). `avg(…)` — the average over the 4 CPUs. `* 100` — percent idle. `100 -` — percent busy. Idle is one mode; "busy" is seven (user, system, iowait, irq …), so one subtraction is simpler and misses none. In our lab: about 12%.
3. Yes, roughly. Memory: `1 - available/total` matches `free` (`used` + the cache that cannot be freed). In our test: memory 40% (`free`: 3005 of 7395 MiB used), disk 71% free (`df`: 26% used — `df` hides a small reserved part). The numbers move a little because `free`/`df` are "now" and the query uses the last scrape.

</details>

## Cleanup

None.
