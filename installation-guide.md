# Installation Guide — kube-prometheus-stack on the Lab VM

Install the `helm` CLI **v4.3.2** and the chart **kube-prometheus-stack 93.11.1** (Prometheus 3.16, Grafana 13.3, Alertmanager 0.35) on the single-node cluster from the earlier courses, and open the three UIs.

**Assumption:** the lab VM works (`kubectl get nodes` shows `Ready`), has internet access, and has at least 2 GB of free memory (`free -h`, column `available`).

All commands run **inside the VM**, except where marked **(host)**.

---

## Before you start — copy the course to the VM's shared folder

**(host)** Copy the whole Prometheus & Grafana course folder into the folder on your computer that is shared with the VM — the same one that holds the Kubernetes and Argo CD courses. Name it `Prometheus`:

```text
<shared folder>/
├── Kubernetes/
├── ArgoCD/
└── Prometheus/              ← this course
    ├── installation-guide.md
    ├── manifests/
    ├── scripts/
    ├── 00-introduction/
    └── …
```

In this course, `<mount-point>` means the path of that `Prometheus` folder **as the VM sees it** — the folder that contains `manifests`. For example: `~/course/Prometheus`.

Check it inside the VM, with your own path:

```bash
ls <mount-point>/manifests
```

You should see `kube-prometheus-stack-values.yaml`. If not, fix the copy or the path before you continue.

---

## Overview

```text
 Step 1   Snapshot: "before-monitoring"
 Step 2   Clean up the earlier lessons
 Step 3   Install the helm CLI
 Step 4   Add the chart repository
 Step 5   Install the stack with our values file
 Step 6   Open the UIs
 Step 7   Verify
 Step 8   Snapshot: "monitoring-ready"
```

The values file is in the course folder, in [`manifests/`](manifests/):

| File | What it is |
|---|---|
| `kube-prometheus-stack-values.yaml` | Only what we change from the chart defaults: NodePorts, the Grafana password, retention, and four targets that kubeadm hides |

---

## Step 1 — Snapshot

Take a VM snapshot named `before-monitoring`. If anything goes wrong, go back to it.

---

## Step 2 — Clean up the earlier lessons

The Kubernetes and Argo CD courses leave namespaces, Applications and Pods behind. They use memory, and they would show up in every query and dashboard of this course. First only **look** at what would be removed — this changes nothing:

```bash
bash <mount-point>/scripts/cleanup-previous-lessons.sh
```

Read the list. If something on it is still needed, stop here. Then remove it:

```bash
bash <mount-point>/scripts/cleanup-previous-lessons.sh --yes
```

It takes about two minutes and ends with `Clean.`

| Removed | Kept |
|---|---|
| Every namespace that is not part of Kubernetes, with all it holds — also ones you created yourself | `kube-*` and `default` (`default` is emptied) |
| Argo CD with its Applications and projects, Traefik | metrics-server |
| PersistentVolumes of those namespaces | Your files in `~/labs` and your Git repositories |

> This course does not use Argo CD. To keep it installed anyway, add `--keep-argocd`: its Applications and projects still go, Argo CD itself stays.

> Deleting an Application by hand is not enough: the root Application or the ApplicationSet creates it again (Argo CD course, chapters 03 and 07). The script stops the Argo CD controllers first.

---

## Step 3 — Install the helm CLI

In the Argo CD course you deployed a Helm chart without installing `helm`: the `argocd-repo-server` Pod has it built in and ran it for you. Here you install the chart yourself, from the VM, so the VM needs the command.

`dpkg --print-architecture` picks `amd64` or `arm64` for your VM. The checksum must say `OK` before you install:

```bash
mkdir -p ~/labs/monitoring-install && cd ~/labs/monitoring-install
ARCH=$(dpkg --print-architecture)
curl -fsSLO https://get.helm.sh/helm-v4.3.2-linux-${ARCH}.tar.gz
curl -fsSL https://get.helm.sh/helm-v4.3.2-linux-${ARCH}.tar.gz.sha256sum | sha256sum -c
tar xzf helm-v4.3.2-linux-${ARCH}.tar.gz
sudo install -m 555 linux-${ARCH}/helm /usr/local/bin/helm
rm -rf linux-${ARCH} helm-v4.3.2-linux-${ARCH}.tar.gz*
helm version --short
```

> `helm` uses your kubeconfig, like `kubectl`. It needs no extra login.

---

## Step 4 — Add the chart repository

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
```

| Command | What it does |
|---|---|
| `helm repo add` | Saves the repository's address under the name `prometheus-community` |
| `helm repo update` | Downloads the current list of charts and versions |

Nothing is installed in the cluster yet.

---

## Step 5 — Install the stack

Copy the values file and read it — it is short. Type your own path instead of `<mount-point>`; pasted as it is, the command fails with `No such file or directory`:

```bash
cd ~/labs/monitoring-install
cp <mount-point>/manifests/kube-prometheus-stack-values.yaml .
cat kube-prometheus-stack-values.yaml
```

| Value | Why |
|---|---|
| `*.service.type: NodePort` + `nodePort` | Open the UIs from the host without `port-forward` (32000, 32090, 32093) |
| `grafana.adminPassword` | A known password for the lab. Never put a real password in a values file |
| `prometheus.prometheusSpec.retention: 2d` | Keep two days of data. The lab disk is small |
| `kubeControllerManager`, `kubeScheduler`, `kubeEtcd`, `kubeProxy`: `enabled: false` | kubeadm binds these four to `127.0.0.1`. Prometheus cannot reach them, so they would show as `down` and fire alerts all day |

Install. The release is named `prometheus` and lives in namespace `monitoring`:

```bash
helm install prometheus prometheus-community/kube-prometheus-stack \
  --version 93.11.1 \
  --namespace monitoring --create-namespace \
  -f kube-prometheus-stack-values.yaml \
  --wait --timeout 10m
```

| Part | Meaning |
|---|---|
| `prometheus` | The release name. Every object name starts with it: `prometheus-grafana`, … |
| `--version 93.11.1` | Pin the chart version. Without it you get whatever is newest today |
| `-f` | Our values, on top of the chart's defaults |
| `--wait` | Return only when the Deployments and StatefulSets are ready (1–3 minutes) |

```bash
helm list -n monitoring
kubectl get pods -n monitoring
```

Expected: 6 Pods, all `Running`:

| Pod | Containers |
|---|---|
| `prometheus-prometheus-kube-prometheus-prometheus-0` | 2/2 |
| `alertmanager-prometheus-kube-prometheus-alertmanager-0` | 2/2 |
| `prometheus-grafana-…` | 3/3 |
| `prometheus-kube-prometheus-operator-…` | 1/1 |
| `prometheus-kube-state-metrics-…` | 1/1 |
| `prometheus-prometheus-node-exporter-…` | 1/1 |

---

## Step 6 — Open the UIs

```bash
kubectl get svc -n monitoring | grep NodePort
```

**(host)** Open in the browser:

| UI | Address | Login |
|---|---|---|
| Prometheus | `http://<vm-ip>:32090` | none |
| Grafana | `http://<vm-ip>:32000` | `admin` / `admin123` |
| Alertmanager | `http://<vm-ip>:32093` | none |

> Ports 30080 and 30443 are Traefik's, and 31443 is Argo CD's, from the earlier courses. Our ports do not collide with them, also if you kept them.

---

## Step 7 — Verify

```bash
kubectl get pods -n monitoring
kubectl get crd | grep -c monitoring.coreos.com
curl -s localhost:32090/-/ready; echo
curl -s localhost:32000/api/health | grep version
```

| Check | Expected |
|---|---|
| Pods | 6, all `Running` |
| CRDs | `10` |
| Prometheus | `Prometheus Server is Ready.` |
| Grafana | `"version": "13.3.2"` |

**(host)** In Prometheus, open **Status → Target health**: 14 targets, all `UP`. Right after the install the page can be empty for up to 3 minutes — Prometheus starts before its configuration is written, and picks it up on the next reload. Then open **Alerts**: only `Watchdog` is firing. That one is on purpose — chapter 05 explains it.

---

## Step 8 — Snapshot

Take a VM snapshot named `monitoring-ready`.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Target health is empty right after the install | The configuration is not loaded yet | Wait 3 minutes and reload the page |
| `sha256sum: WARNING: 1 computed checksum did NOT match` | The download was cut off | Delete the file and download again |
| `Error: INSTALLATION FAILED: context deadline exceeded` | Images download slowly | `kubectl get pods -n monitoring`; wait, then `helm upgrade` with the same flags |
| Pods `Pending` | Not enough memory on the VM | `kubectl describe pod <pod> -n monitoring`; free memory or give the VM more |
| `provided port is already allocated` | Another Service uses the NodePort | `kubectl get svc -A \| grep <port>`; change the port in the values file, `helm upgrade` |
| `cannot re-use a name that is still in use` | The release already exists | `helm list -A`; use `helm upgrade` instead of `install` |
| Some targets `DOWN` with `connection refused` on ports 10257, 10259, 2381, 10249 | Installed without our values file | `helm upgrade` with `-f kube-prometheus-stack-values.yaml` |

To change a value later, edit the file and run the same command with `upgrade` instead of `install`:

```bash
helm upgrade prometheus prometheus-community/kube-prometheus-stack \
  --version 93.11.1 -n monitoring -f kube-prometheus-stack-values.yaml --wait
```

---

## Uninstall

```bash
helm uninstall prometheus -n monitoring
kubectl get crd -o name | grep monitoring.coreos.com | xargs kubectl delete
kubectl delete namespace monitoring
kubectl delete svc prometheus-kube-prometheus-kubelet -n kube-system
```

`helm uninstall` does not delete CRDs — Helm never removes them, so that data in other namespaces is not lost by accident. Delete them by hand only when nothing else uses them.

The last command removes a Service the Operator created by itself in `kube-system`, to find the kubelets. Helm did not create it, so Helm does not delete it.

---

## Further reading

- [Helm — Installing Helm](https://helm.sh/docs/intro/install/)
- [kube-prometheus-stack chart](https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack)
- [Prometheus Operator — Getting started](https://prometheus-operator.dev/docs/getting-started/introduction/)
