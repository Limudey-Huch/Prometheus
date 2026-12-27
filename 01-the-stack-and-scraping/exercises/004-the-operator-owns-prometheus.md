# Exercise 004 — The Operator Owns Prometheus

**Chapter:** 01 The Stack and Scraping | **Time:** ~10 min

## Goal

Find out who created the Prometheus StatefulSet, and see what happens when you change it by hand.

**Needs:** the stack installed.

## Tasks

**1. (VM)** Helm did not create the Prometheus StatefulSet directly. It created an object of a new kind, `Prometheus`:

```bash
cd ~/labs/01
kubectl get prometheus -n monitoring
kubectl get sts prometheus-prometheus-kube-prometheus-prometheus -n monitoring \
  -o jsonpath='{.metadata.ownerReferences[0].kind}/{.metadata.ownerReferences[0].name}{"\n"}'
```

**2. (VM)** A few fields of the `Prometheus` object:

```bash
kubectl get prometheus prometheus-kube-prometheus-prometheus -n monitoring \
  -o jsonpath='replicas={.spec.replicas} retention={.spec.retention} serviceMonitorSelector={.spec.serviceMonitorSelector}{"\n"}'
```

**3. (VM)** Scale the StatefulSet to 2 by hand, and watch it for 15 seconds. **Copy the whole block at once:**

```bash
kubectl scale sts prometheus-prometheus-kube-prometheus-prometheus -n monitoring --replicas=2
for i in 1 2 3 4 5; do sleep 3; kubectl get sts prometheus-prometheus-kube-prometheus-prometheus -n monitoring --no-headers; done
```

## Questions

1. Who owns the StatefulSet? Who owns the `Prometheus` object?
2. What happened to your `--replicas=2`? Which controller did that, and what does it compare?
3. Where would you change the number of replicas or the retention so that it stays?

<details>
<summary>Solution</summary>

1. The StatefulSet's owner is `Prometheus/prometheus-kube-prometheus-prometheus`. The `Prometheus` object was created by Helm, from the chart and our values file (`retention=2d`).
2. It never got to 2 — the output stayed `1/1`. The **Prometheus Operator** watches `Prometheus` objects and the StatefulSets they own. It compared the StatefulSet (`replicas: 2`) with its desired state in the `Prometheus` object (`replicas: 1`) and put it back. This is the reconciliation loop from the Kubernetes course (chapter 02), one level up — like a Deployment that owns its ReplicaSet.
3. In the values file, then `helm upgrade` (`prometheus.prometheusSpec.replicas`, `…retention`). Helm updates the `Prometheus` object, and the Operator updates the StatefulSet. Changes made lower down are undone. The `serviceMonitorSelector` you saw (`release: prometheus`) is what chapter 03 is about.

</details>

## Cleanup

None. The Operator already undid the change.
