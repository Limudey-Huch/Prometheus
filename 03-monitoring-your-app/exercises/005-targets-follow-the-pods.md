# Exercise 005 — Targets Follow the Pods

**Chapter:** 03 Monitoring Your Own App | **Time:** ~10 min

## Goal

Scale `api` and see that nobody has to tell Prometheus about the new Pod.

**Needs:** `api` scraped (exercise 003).

## Tasks

**1. (VM)** Scale to 3 and look at the endpoints:

```bash
kubectl scale deploy api -n shop --replicas=3
kubectl rollout status deploy/api -n shop
kubectl get endpointslices -n shop -l kubernetes.io/service-name=api
```

**2. (host)** After about 15 seconds, open **Status → Target health** and look at the pool `serviceMonitor/shop/api/0`.

Then go to the **Query** page and run these, one at a time:

```promql
count(up{job="api"})
```

```promql
sum by (pod) (rate(http_requests_total{job="api"}[1m]))
```

**3. (VM)** Scale back to 2:

```bash
kubectl scale deploy api -n shop --replicas=2
```

**4. (host)** After about 15 seconds, run `count(up{job="api"})` again in **Query**.

## Questions

1. How many targets after scaling to 3? Did you change anything in Prometheus or the ServiceMonitor?
2. What did the per-Pod query show for the new Pod in the first minute?
3. After scaling back, what happened to the removed Pod's target and its `up` series?

<details>
<summary>Solution</summary>

1. 3, all `UP`, within about 15 seconds. Nothing else changed: the ServiceMonitor selects the **Service**, and Prometheus follows the Service's EndpointSlice. A new Pod is a new endpoint, so a new target — the same as a Service sending traffic to it (Kubernetes course, chapter 06).
2. A third line appears, starting low and growing: the new Pod gets a third of the traffic, and `rate(…[1m])` needs a minute of samples to be full.
3. The target disappeared, and `count(up{job="api"})` is `2` again. Prometheus marks the removed target's series as ended (stale), so they stop showing in queries right away. Their history stays in the database until retention removes it.

</details>

## Cleanup

None. `api` is back at 2 replicas.
