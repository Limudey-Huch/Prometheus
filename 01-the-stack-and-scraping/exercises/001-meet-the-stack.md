# Exercise 001 — Meet the Stack

**Chapter:** 01 The Stack and Scraping | **Time:** ~10 min

## Goal

One `helm install` created six Pods. See which workload kind runs each one, and why.

**Needs:** the stack installed in namespace `monitoring`.

## Tasks

**1. (VM)** The workloads, grouped by kind:

```bash
mkdir -p ~/labs/01 && cd ~/labs/01
kubectl get deploy,sts,ds -n monitoring
```

**2. (VM)** The containers in each Pod:

```bash
kubectl get pods -n monitoring -o custom-columns=POD:.metadata.name,CONTAINERS:.spec.containers[*].name
```

**3. (VM)** node-exporter is special. Look at its IP:

```bash
kubectl get pod -n monitoring -l app.kubernetes.io/name=prometheus-node-exporter \
  -o custom-columns=POD:.metadata.name,IP:.status.podIP,HOSTNET:.spec.hostNetwork
kubectl get nodes -o wide | awk '{print $1, $6}'
```

## Questions

1. Which parts run as a Deployment, a StatefulSet and a DaemonSet? Why is node-exporter a DaemonSet?
2. Prometheus and Alertmanager both have a second container. What is its name, and what does it do?
3. Why does the node-exporter Pod have the node's IP and not a Pod IP?

<details>
<summary>Solution</summary>

1. Deployments: `prometheus-grafana`, `prometheus-kube-prometheus-operator`, `prometheus-kube-state-metrics` — stateless, any copy will do. StatefulSets: Prometheus and Alertmanager — each keeps data and has a stable name (`…-0`, Kubernetes course chapter 13). DaemonSet: node-exporter — it measures **the node it runs on**, so it needs exactly one copy on every node.
2. `config-reloader`. When the configuration changes, it tells the main process to reload it, so the Pod does not need a restart. Grafana has two other helpers: `grafana-sc-dashboard` and `grafana-sc-datasources` load dashboards and data sources from ConfigMaps (chapter 04).
3. `hostNetwork: true`. node-exporter reads the node's own network and disks, and serves its metrics on the node's address, port 9100. Its IP is the node's IP (`172.16.71.10` in our lab).

</details>

## Cleanup

None. You only looked.
