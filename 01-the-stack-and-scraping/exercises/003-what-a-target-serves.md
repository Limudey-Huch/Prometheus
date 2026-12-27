# Exercise 003 — What a Target Serves

**Chapter:** 01 The Stack and Scraping | **Time:** ~15 min

## Goal

Read what a target sends to Prometheus — plain text — and see which labels Prometheus adds when it stores it.

**Needs:** the stack installed.

## Tasks

**1. (VM)** node-exporter measures the node — CPU, memory, disk, network — and serves the results as a plain text page on port 9100. This is the page Prometheus reads at every scrape. Look at a few of its lines:

```bash
curl -s localhost:9100/metrics | grep 'node_memory_Mem' | head -9
```

Now count its lines — first all of them, then only the ones that hold a value:

```bash
curl -s localhost:9100/metrics | wc -l
curl -s localhost:9100/metrics | grep -v '^#' | wc -l
```

| Part of the command | What it does |
|---|---|
| `curl -s` | Gets the page, without the progress bar |
| `grep -v '^#'` | Drops the lines that start with `#` — they are explanations, not values |
| `wc -l` | Counts the lines that are left, and prints only that number |

**2. (VM)** Two metrics, with their help and type lines:

```bash
curl -s localhost:9100/metrics | grep -E '^# (HELP|TYPE) node_(cpu_seconds_total|memory_MemAvailable_bytes) '
curl -s localhost:9100/metrics | grep -E '^node_memory_MemAvailable_bytes|^node_cpu_seconds_total\{cpu="0"'
```

| Part of a line | Meaning |
|---|---|
| `# HELP` | A sentence about the metric |
| `# TYPE` | `counter` (only goes up) or `gauge` (goes up and down) |
| `name{key="value",…}` | The metric name and its labels |
| the number | The value at the moment of the scrape |

**3. (VM)** Run the counter line twice, 10 seconds apart. Then the gauge, twice:

```bash
curl -s localhost:9100/metrics | grep '^node_cpu_seconds_total{cpu="0",mode="idle"}'; sleep 10
curl -s localhost:9100/metrics | grep '^node_cpu_seconds_total{cpu="0",mode="idle"}'
curl -s localhost:9100/metrics | grep '^node_memory_MemAvailable_bytes'; sleep 10
curl -s localhost:9100/metrics | grep '^node_memory_MemAvailable_bytes'
```

**4. (host)** In Prometheus, **Query**, run the same gauge and compare its labels with what `curl` showed:

```promql
node_memory_MemAvailable_bytes
```

## Questions

1. About how many lines does node-exporter serve, and how many are actual values?
2. What happened to the counter in 10 seconds? Why is its raw value almost useless on its own?
3. The gauge in `curl` had no labels at all. Which labels does it have in Prometheus, and where did they come from?

<details>
<summary>Solution</summary>

1. Around 2,000 lines, around 1,500 of them values (`2072` and `1468` in our test); the rest are `# HELP` and `# TYPE`. Your numbers will differ: they depend on the CPUs, disks and network interfaces of the node, and every running Pod adds a network interface. Prometheus stores every value line as its own time series.
2. It grew by a little under 10 (in our test, `76404.98` → `76413.86`) — CPU 0 spent almost all of those 10 seconds idle. A counter counts since the node booted. The total says little; **how fast it grows** says a lot. Chapter 02 turns counters into rates with `rate()`.
3. In Prometheus it has `container`, `endpoint`, `instance`, `job`, `namespace`, `pod` and `service`. node-exporter did not send them. **Prometheus adds them at scrape time**, from the target it found through Kubernetes: the Service, the Pod, the address. That is how you can later ask "per pod" or "per namespace".

</details>

## Cleanup

None.
