# Exercise 000 — Lab Setup: the `shop` Namespace

**Chapter:** 02 PromQL Essentials | **Time:** ~10 min

## Goal

Deploy a small workload that gives the queries something to find: one healthy app, one that uses CPU, and one that keeps crashing. The `shop` lab is used in chapters 02, 04 and 05.

**Needs:** the stack installed.

## Tasks

**1. (VM)** Write the manifest:

```bash
mkdir -p ~/labs/02 && cd ~/labs/02
cat > shop.yaml <<'EOF2'
apiVersion: v1
kind: Namespace
metadata:
  name: shop
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
  namespace: shop
spec:
  replicas: 2
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      containers:
        - name: nginx
          image: nginx:1.27
          resources:
            requests:
              cpu: 50m
              memory: 32Mi
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: worker
  namespace: shop
spec:
  replicas: 1
  selector:
    matchLabels:
      app: worker
  template:
    metadata:
      labels:
        app: worker
    spec:
      containers:
        - name: busy
          image: busybox:1.36
          command: ["sh", "-c", "while true; do :; done"]
          resources:
            requests:
              cpu: 100m
            limits:
              cpu: 200m
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: crasher
  namespace: shop
spec:
  replicas: 1
  selector:
    matchLabels:
      app: crasher
  template:
    metadata:
      labels:
        app: crasher
    spec:
      containers:
        - name: app
          image: busybox:1.36
          command: ["sh", "-c", "echo starting; sleep 20; echo failing; exit 1"]
EOF2
```

| Deployment | What it does | What you will see in Prometheus |
|---|---|---|
| `web` | nginx, 2 replicas, idle | Healthy, almost no CPU |
| `worker` | An endless shell loop, limited to `200m` CPU | CPU usage stuck at about 0.2 cores |
| `crasher` | Runs 20 seconds, then exits with an error | Restarts, `CrashLoopBackOff` |

**2. (VM)** Apply it and wait for `web` and `worker`:

```bash
kubectl apply -f shop.yaml
kubectl rollout status deploy/web deploy/worker -n shop
kubectl get pods -n shop
```

**3.** Wait **5 minutes** before exercise 002 — `rate()` needs a few minutes of samples. Exercise 001 can start now.

## Questions

1. Why will `worker` show about 0.2 cores and not a whole core?

<details>
<summary>Solution</summary>

1. The loop would use a whole core, but `limits.cpu: 200m` caps the container at 0.2 cores (200 millicores). A **request** (Kubernetes course, chapter 11) is what the scheduler reserves; a **limit** is a ceiling — above it the kernel throttles the container. In Prometheus you will see the cap, not what the loop wants.

</details>

## Cleanup

None. Keep `shop` for chapters 04 and 05. When the course is over:

```bash
kubectl delete -f ~/labs/02/shop.yaml
```
