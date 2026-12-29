# Exercise 001 — Select by Label

**Chapter:** 02 PromQL Essentials | **Time:** ~10 min

## Goal

Pick exactly the series you want with label matchers — the same idea as `kubectl get pods -l`.

**Needs:** the `shop` lab from exercise 000.

## Tasks

**1. (host)** In Prometheus, open **Query** — all the queries of this chapter run there. One series per Pod in the cluster, from kube-state-metrics. Look at how many results there are (above the table):

```promql
kube_pod_info
```

**2. (host)** Only the `shop` namespace:

```promql
kube_pod_info{namespace="shop"}
```

**3. (host)** Only the `web` Pods, with a regular expression. Then everything in `shop` **except** them:

```promql
kube_pod_info{namespace="shop", pod=~"web-.*"}
```

```promql
kube_pod_info{namespace="shop", pod!~"web-.*"}
```

**4. (host)** Count instead of listing:

```promql
count(kube_pod_info{namespace="shop"})
```

| Matcher | Meaning | Example |
|---|---|---|
| `=` | Equal | `namespace="shop"` |
| `!=` | Not equal | `container!=""` |
| `=~` | Matches a regular expression (the whole value) | `pod=~"web-.*"` |
| `!~` | Does not match | `pod!~"web-.*"` |

## Questions

1. How many series did task 2 return? Compare with `kubectl get pods -n shop`.
2. Why does `pod=~"web"` (without `-.*`) return nothing?
3. The value of every `kube_pod_info` series is `1`. Where is the information then?

<details>
<summary>Solution</summary>

1. 4 — one per Pod: two `web`, one `worker`, one `crasher`. The same list as `kubectl get pods -n shop`. Task 3 returned 2 and then 2.
2. A regular expression must match the **whole** label value. `web` is not the whole of `web-59986cbcb4-682vk`; `web-.*` is.
3. In the labels: `pod`, `namespace`, `node`, `created_by_name`, `pod_ip` … An "info" metric carries its data in labels and has the value 1, so that `count()` counts the objects.

</details>

## Cleanup

None.
