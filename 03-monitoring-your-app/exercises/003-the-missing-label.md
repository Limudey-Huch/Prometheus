# Exercise 003 — The Missing Label

**Chapter:** 03 Monitoring Your Own App | **Time:** ~10 min

## Goal

Add the label the Prometheus object is looking for, and watch the target appear.

**Needs:** the ServiceMonitor from exercise 002.

## Tasks

**1. (VM)** Add `release: prometheus` to the ServiceMonitor's metadata:

```bash
cd ~/labs/03
cat > servicemonitor.yaml <<'EOF2'
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: api
  namespace: shop
  labels:
    release: prometheus        # the label the Prometheus object selects
spec:
  selector:
    matchLabels:
      app: api
  endpoints:
    - port: http
      path: /metrics
      interval: 15s
EOF2
kubectl apply -f servicemonitor.yaml
```

**2. (host)** Within about a minute, **Status → Target health** has a new pool `serviceMonitor/shop/api/0`. Look at its endpoints and labels.

Then go to the **Query** page and run these, one at a time:

```promql
up{job="api"}
```

```promql
http_requests_total{job="api"}
```

## Questions

1. How many targets does the pool have? Why that number?
2. What are the scrape URLs? Is that the Service's address?
3. Where did `job="api"` come from?
4. What happened between your `kubectl apply` and the new target? Which components took part?

<details>
<summary>Solution</summary>

1. 2 — one per Pod. The Service has 2 endpoints, and every endpoint is a target. Both `UP`.
2. `http://10.244.0.x:9898/metrics` — the **Pod** IPs and the container port, not the Service's ClusterIP and port 80. Prometheus reads the EndpointSlice and scrapes each Pod directly; through the Service it would reach a random Pod each time.
3. From the Service name, `api`. Each series also got `namespace="shop"`, `pod`, `service`, `instance` (chapter 01).
4. The **Operator** saw a ServiceMonitor that matches the selector, wrote a new scrape job into the configuration Secret. The kubelet updated the Secret file in the Pod, the **config-reloader** told Prometheus to reload, and **Prometheus** started discovering endpoints and scraping. That is why it takes up to a minute.

</details>

## Cleanup

None. Keep the ServiceMonitor.
