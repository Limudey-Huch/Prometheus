# Exercise 004 — Traffic and Errors

**Chapter:** 03 Monitoring Your Own App | **Time:** ~15 min

## Goal

Send steady traffic to `api` — some of it failing — and answer the three questions every service gets asked: how many requests, how many errors, how fast.

**Needs:** `api` scraped (exercise 003).

## Tasks

**1. (VM)** A load generator. Every 10th request goes to `/status/500`, which podinfo answers with an error on purpose:

```bash
cd ~/labs/03
cat > loadgen.yaml <<'EOF2'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: loadgen
  namespace: shop
spec:
  replicas: 1
  selector:
    matchLabels:
      app: loadgen
  template:
    metadata:
      labels:
        app: loadgen
    spec:
      containers:
        - name: loadgen
          image: busybox:1.36
          command:
            - sh
            - -c
            - |
              i=0
              while true; do
                i=$((i+1))
                if [ $((i % 10)) -eq 0 ]; then
                  wget -q -O /dev/null http://api/status/500
                else
                  wget -q -O /dev/null http://api/
                fi
                sleep 0.2
              done
EOF2
kubectl apply -f loadgen.yaml
```

Wait 2 minutes.

**2. (host)** In Prometheus, open **Query** — all the queries of this exercise run there. Requests per second, by status, and by Pod:

```promql
sum by (status) (rate(http_requests_total{job="api"}[1m]))
```

```promql
sum by (pod) (rate(http_requests_total{job="api"}[1m]))
```

**3. (host)** The error ratio — errors divided by all requests:

```promql
sum(rate(http_requests_total{job="api", status=~"5.."}[1m]))
  /
sum(rate(http_requests_total{job="api"}[1m]))
```

**4. (host)** How fast — the 95th percentile of the response time, in seconds:

```promql
histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{job="api"}[1m])))
```

## Questions

1. How many requests per second does `api` get, and how are they split by status? By Pod?
2. What is the error ratio? Does it match the load generator?
3. Why `sum(…) / sum(…)` and not `rate(…500…) / rate(…)` directly?
4. What does the result of task 4 mean?

<details>
<summary>Solution</summary>

1. About 5 per second: about 4.5 with `200` and about 0.5 with `500`. The two Pods share it, roughly half each (`2.3` and `2.7` in our test) — the Service spreads the requests.
2. About `0.1` — 10%, every 10th request (`0.106` in our test). Multiply by 100 for percent.
3. The two sides have different labels (`status="500"` vs `"200"`, two Pods). Division pairs series with equal labels (chapter 02), so the direct version matches nothing useful. `sum` on both sides leaves no labels, so one number is divided by one number.
4. 95% of the requests were answered faster than this — about `0.005` s (5 ms) in our test. `http_request_duration_seconds` is a histogram: `histogram_quantile` reads its buckets. Rates, errors and duration are the "RED" signals of a service.

</details>

## Cleanup

None. Keep `api` and `loadgen` — chapters 04 and 05 use them.
