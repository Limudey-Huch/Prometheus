# Exercise 004 — A Dashboard as Code

**Chapter:** 04 Grafana Dashboards | **Time:** ~20 min

## Goal

Put the `api` dashboard in a ConfigMap. Grafana loads it within seconds, it survives restarts, and you change it by changing the file — not the UI.

**Needs:** `api` and `loadgen` running.

## Tasks

**1. (VM)** A ConfigMap with the dashboard's JSON. The label `grafana_dashboard: "1"` is what Grafana looks for:

```bash
cd ~/labs/04
cat > api-dashboard.yaml <<'EOF2'
apiVersion: v1
kind: ConfigMap
metadata:
  name: api-dashboard
  namespace: shop
  labels:
    grafana_dashboard: "1"
data:
  api-red.json: |
    {
      "uid": "api-red",
      "title": "api - RED (from Git)",
      "time": { "from": "now-30m", "to": "now" },
      "refresh": "30s",
      "panels": [
        {
          "type": "timeseries",
          "title": "Requests per second",
          "gridPos": { "x": 0, "y": 0, "w": 8, "h": 8 },
          "fieldConfig": { "defaults": { "unit": "reqps" } },
          "targets": [
            { "expr": "sum by (status) (rate(http_requests_total{job=\"api\"}[1m]))", "legendFormat": "{{status}}" }
          ]
        },
        {
          "type": "stat",
          "title": "Error ratio",
          "gridPos": { "x": 8, "y": 0, "w": 8, "h": 8 },
          "fieldConfig": { "defaults": { "unit": "percentunit" } },
          "targets": [
            { "expr": "sum(rate(http_requests_total{job=\"api\", status=~\"5..\"}[1m])) / sum(rate(http_requests_total{job=\"api\"}[1m]))" }
          ]
        },
        {
          "type": "timeseries",
          "title": "p95 response time",
          "gridPos": { "x": 16, "y": 0, "w": 8, "h": 8 },
          "fieldConfig": { "defaults": { "unit": "s" } },
          "targets": [
            { "expr": "histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{job=\"api\"}[1m])))", "legendFormat": "p95" }
          ]
        }
      ]
    }
EOF2
kubectl apply -f api-dashboard.yaml
kubectl logs -n monitoring deploy/prometheus-grafana -c grafana-sc-dashboard --tail=2
```

| Field | Meaning |
|---|---|
| `labels: grafana_dashboard: "1"` | The sidecar in the Grafana Pod watches ConfigMaps with this label, in **every** namespace |
| `data.api-red.json` | The dashboard, as Grafana's JSON. One ConfigMap can hold several files |
| `uid` | The dashboard's fixed ID — and its URL: `/d/api-red` |
| `panels[].type` | The visualization: `timeseries`, `stat`, `table`, `gauge` … |
| `panels[].gridPos` | Place and size. The width of the dashboard is 24 |
| `fieldConfig.defaults.unit` | The unit, by its ID: `reqps`, `percentunit`, `s`, `bytes` … |
| `targets[].expr` | The PromQL query. No data source is named, so the default (Prometheus) is used |
| `targets[].legendFormat` | The line's name; `{{status}}` is the value of the label `status` |

**2. (host)** Open `http://<vm-ip>:32000/d/api-red`. Try to change it in the UI: click **Edit**, point at a panel and press **e**, change its **Title**, and click **Save**. Read the message, then **Cancel** → **Discard** → **Exit edit**.

**3. (VM)** Change the dashboard the right way — in the file. This command adds thresholds to the error panel, so that the number turns red from 5% up:

```bash
cd ~/labs/04
sed -i 's|"unit": "percentunit" }|"unit": "percentunit", "thresholds": { "mode": "absolute", "steps": [ { "color": "green", "value": null }, { "color": "red", "value": 0.05 } ] } }|' api-dashboard.yaml
grep thresholds api-dashboard.yaml
kubectl apply -f api-dashboard.yaml
```

| Part | Meaning |
|---|---|
| `sed -i 's\|old\|new\|'` | Replaces text inside the file. Only the error panel has the unit `percentunit` |
| `"color": "green", "value": null` | The starting colour |
| `"color": "red", "value": 0.05` | Red from `0.05` up. The query returns a fraction, so 5% is `0.05` |

Reload the dashboard in the browser.

**4. (VM)** Restart Grafana as in exercise 003, and look for the dashboard again:

```bash
kubectl delete pod -n monitoring -l app.kubernetes.io/name=grafana
kubectl rollout status deploy/prometheus-grafana -n monitoring
```

## Questions

1. How long after `kubectl apply` did the dashboard appear? What did the sidecar log say?
2. Why could you not save the change in task 2?
3. What did the error ratio look like after task 3?
4. Did the dashboard survive the restart this time? Why?

<details>
<summary>Solution</summary>

1. A few seconds (about 4 in our test). The sidecar logged `Writing /tmp/dashboards/api-red.json`, then told Grafana to reload — `Dashboards config reloaded`. The sidecar watches the API, like a controller: no restart, no Helm.
2. *"This dashboard cannot be saved from the Grafana UI because it has been provisioned from another source."* The file is the source. A change in the UI would be lost on the next load anyway, so Grafana refuses — and offers **Copy JSON to clipboard**, to paste into the file. The same is true of the 25 built-in dashboards.
3. Red — about `9.6%`, above the 5% threshold. The change went from the file, through `kubectl apply`, to Grafana in seconds.
4. Yes. It lives in the ConfigMap, not in Grafana's database. The new Pod's sidecar wrote it again. Put `api-dashboard.yaml` in Git next to the app, and Argo CD can deploy it like any other manifest.

</details>

## Cleanup

None. Keep the ConfigMap — chapter 05 adds alerts for the same signals.
