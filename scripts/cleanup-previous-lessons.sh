#!/usr/bin/env bash
# =============================================================================
# cleanup-previous-lessons.sh — empty the lab cluster before this course
#
# Removes what the Kubernetes and Argo CD courses left behind:
#   - Argo CD Applications, ApplicationSets and projects
#   - Every namespace that is not part of Kubernetes itself, with all it holds
#   - Objects left in the "default" namespace
#   - PersistentVolumes of those namespaces
#   - Argo CD, Traefik and local-path-provisioner (this course uses none of them)
#
# Keeps: kube-* and default namespaces, metrics-server, namespace "monitoring"
# (and "shop", if "monitoring" exists), and every file in your home directory
# and in Git.
#
# Usage:
#   bash cleanup-previous-lessons.sh                      # only SHOW what would go
#   bash cleanup-previous-lessons.sh --yes                # really remove it
#   bash cleanup-previous-lessons.sh --yes --keep-argocd  # keep Argo CD installed
#
# Run it on the lab cluster only, and take a VM snapshot first. Deleted objects
# do not come back. Safe to run more than once.
# =============================================================================
set -uo pipefail

APPLY=false
KEEP_ARGOCD=false
for arg in "$@"; do
  case "$arg" in
    --yes)         APPLY=true ;;
    --keep-argocd) KEEP_ARGOCD=true ;;
    -h|--help)     sed -n '3,22p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *)             echo "Unknown option: $arg (try --help)"; exit 2 ;;
  esac
done

NS_TIMEOUT=180       # seconds to wait for namespaces to disappear
FAILED=false

step() { printf '\n==> %s\n' "$*"; }
item() { if $APPLY; then echo "   [remove] $*"; else echo "   [would]  $*"; fi; }
fail() { echo "   [FAILED] $*"; FAILED=true; }

has()  { printf '%s\n' "$2" | grep -qxF -- "$1"; }          # has <item> <list>
crd()  { kubectl get crd "$1" >/dev/null 2>&1; }

# ---- Checks -----------------------------------------------------------------
command -v kubectl >/dev/null || { echo "kubectl not found — run this inside the VM."; exit 1; }
ALL_NS=$(kubectl get namespaces -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{end}' --request-timeout=15s) \
  || { echo "Cannot reach the cluster. Does 'kubectl get nodes' work?"; exit 1; }

echo "Cluster : $(kubectl config current-context)"
echo "Nodes   : $(kubectl get nodes -o jsonpath='{.items[*].metadata.name}')"
$APPLY && echo "Mode    : REMOVE" || echo "Mode    : show only — nothing is changed"

# ---- What stays, what goes --------------------------------------------------
KEEP_NS=default
if has monitoring "$ALL_NS"; then
  KEEP_NS=$(printf '%s\nmonitoring\nshop' "$KEEP_NS")
  echo "Note    : namespace 'monitoring' exists — you already started this course."
  echo "          'monitoring' and 'shop' stay."
fi
$KEEP_ARGOCD && KEEP_NS=$(printf '%s\nargocd' "$KEEP_NS")

DELETE_NS=""         # lab namespaces
PLATFORM_NS=""       # argocd, traefik, local-path-storage: removed last
for ns in $ALL_NS; do
  case "$ns" in kube-*) continue ;; esac
  has "$ns" "$KEEP_NS" && continue
  case "$ns" in
    argocd|traefik|local-path-storage) PLATFORM_NS="$PLATFORM_NS $ns" ;;
    *)                                 DELETE_NS="$DELETE_NS $ns" ;;
  esac
done

delete_namespaces() {        # delete_namespaces <ns>...
  [ $# -eq 0 ] && return
  local ns left end
  for ns in "$@"; do item "namespace $ns"; done
  $APPLY || return
  kubectl delete namespace "$@" --ignore-not-found --wait=false >/dev/null
  end=$((SECONDS + NS_TIMEOUT))
  while :; do
    left=$(kubectl get namespace "$@" --ignore-not-found -o name)
    [ -z "$left" ] && return
    [ $SECONDS -ge $end ] && break
    sleep 3
  done
  for ns in $left; do
    fail "$ns is stuck in Terminating:"
    kubectl get "$ns" -o jsonpath='{range .status.conditions[?(@.status=="True")]}              {.message}{"\n"}{end}'
  done
}

# ---- 1. Argo CD objects -----------------------------------------------------
# First stop the controllers: with them running, the root Application and the
# ApplicationSets would create everything again.
step "Argo CD Applications, ApplicationSets and projects"
STOPPED=false
restart_argocd() {
  $STOPPED && $KEEP_ARGOCD || return 0
  kubectl scale -n argocd statefulset/argocd-application-controller --replicas=1 >/dev/null
  kubectl scale -n argocd deployment/argocd-applicationset-controller --replicas=1 >/dev/null
  STOPPED=false
}
trap restart_argocd EXIT

if $APPLY && has argocd "$ALL_NS"; then
  STOPPED=true
  kubectl scale -n argocd statefulset/argocd-application-controller --replicas=0 >/dev/null 2>&1
  kubectl scale -n argocd deployment/argocd-applicationset-controller --replicas=0 >/dev/null 2>&1
  for c in application-controller applicationset-controller; do
    kubectl wait -n argocd pod -l "app.kubernetes.io/name=argocd-$c" --for=delete --timeout=90s >/dev/null 2>&1
  done
fi
for kind in applicationsets applications appprojects; do
  crd "$kind.argoproj.io" || continue
  while read -r ns name; do
    [ -z "$name" ] && continue
    [ "$kind/$name" = appprojects/default ] && continue
    item "$kind/$name"
    $APPLY || continue
    # Without its controller, nobody would complete a finalizer. Remove it.
    kubectl patch "$kind.argoproj.io" "$name" -n "$ns" --type merge -p '{"metadata":{"finalizers":null}}' >/dev/null
    kubectl delete "$kind.argoproj.io" "$name" -n "$ns" --ignore-not-found --timeout=60s >/dev/null || fail "$kind/$name"
  done <<< "$(kubectl get "$kind.argoproj.io" -A -o jsonpath='{range .items[*]}{.metadata.namespace} {.metadata.name}{"\n"}{end}')"
done

# ---- 2. Lab namespaces ------------------------------------------------------
step "Lab namespaces, with everything in them"
# shellcheck disable=SC2086
delete_namespaces $DELETE_NS

# ---- 3. The default namespace -----------------------------------------------
step "Objects in namespace default"
# Owners first, so that nothing is created again.
for kind in horizontalpodautoscalers cronjobs jobs deployments statefulsets daemonsets replicasets pods \
            ingresses services networkpolicies poddisruptionbudgets persistentvolumeclaims \
            configmaps secrets rolebindings roles serviceaccounts resourcequotas limitranges; do
  while read -r name owner; do
    [ -z "$name" ] && continue
    [ -n "$owner" ] && continue          # goes away with its owner
    obj="$kind/$name"
    case "$obj" in
      services/kubernetes|configmaps/kube-root-ca.crt|serviceaccounts/default) continue ;;
    esac
    item "$obj"
    $APPLY || continue
    kubectl delete "$obj" -n default --ignore-not-found --timeout=60s >/dev/null || fail "$obj"
  done <<< "$(kubectl get "$kind" -n default -o jsonpath='{range .items[*]}{.metadata.name} {.metadata.ownerReferences[0].name}{"\n"}{end}' 2>/dev/null)"
done

# ---- 4. PersistentVolumes ---------------------------------------------------
step "PersistentVolumes"
while read -r pv claim_ns; do
  [ -z "$pv" ] && continue
  # A volume that belongs to a namespace we keep stays (default was emptied above).
  if [ -n "$claim_ns" ] && [ "$claim_ns" != default ]; then
    case "$claim_ns" in kube-*) continue ;; esac
    has "$claim_ns" "$KEEP_NS" && continue
  fi
  item "persistentvolume/$pv"
  $APPLY || continue
  kubectl delete persistentvolume "$pv" --ignore-not-found --timeout=60s >/dev/null || fail "persistentvolume/$pv"
done <<< "$(kubectl get persistentvolumes -o jsonpath='{range .items[*]}{.metadata.name} {.spec.claimRef.namespace}{"\n"}{end}')"

# ---- 5. The platform --------------------------------------------------------
step "Platform from the earlier courses"
# shellcheck disable=SC2086
delete_namespaces $PLATFORM_NS

CLUSTER_OBJECTS="ingressclass/traefik clusterrole/traefik clusterrolebinding/traefik
  clusterrole/web-reader storageclass/local-path
  clusterrole/local-path-provisioner-role clusterrolebinding/local-path-provisioner-bind"
if ! $KEEP_ARGOCD; then
  CLUSTER_OBJECTS="$CLUSTER_OBJECTS
    $(kubectl get clusterrolebindings,clusterroles,crd -l app.kubernetes.io/part-of=argocd -o name)"
fi
for obj in $CLUSTER_OBJECTS; do
  kubectl get "$obj" >/dev/null 2>&1 || continue
  item "$obj"
  $APPLY || continue
  kubectl delete "$obj" --ignore-not-found --timeout=60s >/dev/null || fail "$obj"
done
restart_argocd

# ---- Result -----------------------------------------------------------------
step "Result"
if [ -d /mnt/k8s-lab/stateful ]; then
  echo "   The StatefulSets chapter left files on the disk. To remove them:"
  echo "       sudo rm -rf /mnt/k8s-lab/stateful"
fi
if ! $APPLY; then
  echo "   Nothing was changed. To remove the objects above, run again with --yes."
  exit 0
fi
echo "   Namespaces now: $(kubectl get namespaces -o jsonpath='{.items[*].metadata.name}')"
if $FAILED; then
  echo "   NOT clean — see the [FAILED] lines above."
  exit 1
fi
echo "   Clean. Continue with the installation guide."
