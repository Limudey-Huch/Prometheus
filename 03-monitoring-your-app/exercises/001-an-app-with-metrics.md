# Exercise 001 — An App with Metrics

**Chapter:** 03 Monitoring Your Own App | **Time:** ~10 min

## Goal

Deploy `api` — an app that counts its own requests and serves the counts on `/metrics`.

**Needs:** the `shop` lab.

## Tasks

**1. (VM)** A Deployment and a Service. The app is [podinfo](https://github.com/stefanprodan/podinfo), a small demo web app that has Prometheus metrics built in:

```bash
mkdir -p ~/labs/03 && cd ~/labs/03
cat > api.yaml <<'EOF2'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api
  namespace: shop
spec:
  replicas: 2
  selector:
    matchLabels:
      app: api
  template:
    metadata:
      labels:
        app: api
    spec:
      containers:
        - name: podinfo
          image: ghcr.io/stefanprodan/podinfo:6.17.0
          ports:
            - name: http
              containerPort: 9898
---
apiVersion: v1
kind: Service
metadata:
  name: api
  namespace: shop
  labels:
    app: api
spec:
  selector:
    app: api
  ports:
    - name: http
      port: 80
      targetPort: http
EOF2
kubectl apply -f api.yaml
kubectl rollout status deploy/api -n shop
```

Two details matter for chapter 03:

| Field | Why |
|---|---|
| Service `metadata.labels: app: api` | The ServiceMonitor will find the **Service** by this label — not the Pods |
| Service port `name: http` | The ServiceMonitor will name the port, not its number |

**2. (VM)** Call the app, then read its metrics, from a temporary Pod inside the cluster:

```bash
kubectl run curl -n shop --image=busybox:1.36 --restart=Never --rm -i --quiet -- sh -c '
wget -qO- http://api/ | head -4
wget -qO- http://api/metrics | grep -E "^# (HELP|TYPE) http_requests_total"
wget -qO- http://api/metrics | grep "^http_requests_total"'
```

## Questions

1. Which metric counts the requests? What type is it, and which label does it have?
2. The Pods serve on port 9898. Why did `http://api/` work on port 80?
3. Is Prometheus scraping `api` now? How would you check?

<details>
<summary>Solution</summary>

1. `http_requests_total`, a **counter**, with the label `status` (`status="200"`). Its value is small — only your own `wget` calls. This is the app's own metric: nobody installed an exporter for it; the developers put it in the code.
2. The Service listens on port 80 and forwards to `targetPort: http`, the container port named `http` (9898) — Kubernetes course, chapter 06.
3. No. **Status → Target health** has no `api`, and the query `up{job="api"}` returns nothing. Serving `/metrics` is not enough — Prometheus has to be told to scrape it. That is the next exercise.

</details>

## Cleanup

None. Keep `api` for the next exercises.
