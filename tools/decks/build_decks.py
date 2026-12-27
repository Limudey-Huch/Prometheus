"""Build the chapter decks.

Usage (from anywhere):  python3 tools/decks/build_decks.py [01 02 ... 06]
No arguments = build every deck. Decks have no speaker notes (Keynote rejects python-pptx notes).
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from deckkit import *

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

def out(folder, name):
    return os.path.join(ROOT, folder, name)

# ---------------------------------------------------------------- art helpers (cover right side)
def art_chain(labels, fills):
    def f(s):
        for i, (lb, fl) in enumerate(zip(labels, fills)):
            y = 1.7 + i * 1.15
            box(s, 9.2, y, 2.9, 0.7, fill=fl, t=lb, size=14, color=WHITE)
            if i < len(labels) - 1: arrow(s, 10.65, y + 0.72, 10.65, y + 1.13, color="46505F", w=1.5)
    return f

def art_hub(center, around):
    def f(s):
        box(s, 9.0, 2.45, 3.2, 2.6, fill=None, line="46505F", shape=MSO_SHAPE.OVAL)
        box(s, 9.85, 3.4, 1.5, 0.6, fill=BLUE, t=center, size=14, color=WHITE)
        pos = [(9.85, 1.95), (11.45, 4.6), (8.25, 4.6)]
        for (x, y), (lb, fl) in zip(pos, around):
            box(s, x, y, 1.5, 0.6, fill=fl, t=lb, size=13, color=WHITE)
    return f


# ================================================================ 01 The Stack and Scraping
def deck01():
    d = Deck()
    cover(d, "01", "The Stack and Scraping", "parts · targets · /metrics · the Operator",
          art_chain(["target /metrics", "scrape (30 s)", "Prometheus", "Grafana"], ["46505F", BLUE, BLUE_D, ORANGE]))

    s = d.slide(); header(s, "The parts", "One helm install, six parts")
    rows(s, [["Part", "Kind", "Job"],
             ["Prometheus", "StatefulSet", "Scrapes, stores, answers queries, evaluates rules"],
             ["Alertmanager", "StatefulSet", "Receives alerts, sends notifications"],
             ["node-exporter", "DaemonSet", "The machine: CPU, memory, disk — one per node"],
             ["kube-state-metrics", "Deployment", "Kubernetes objects: replicas, restarts"],
             ["Grafana", "Deployment", "Dashboards"],
             ["Prometheus Operator", "Deployment", "Turns Prometheus / ServiceMonitor objects into running config"]],
         y=1.8, col_w=[3.0, 2.3, 6.83], row_h=0.58)

    s = d.slide(); header(s, "A scrape", "Prometheus pulls, every 30 seconds")
    chain(s, ["ServiceMonitor", "Service", "EndpointSlice", "target", "Prometheus"], 2.0,
          fills=[ORANGE_L, WHITE, WHITE, BLUE_L, NAVY], size=14, h=0.9,
          subs=["what to scrape", "by label", "Pod IP:port", "GET /metrics", "stores + up=1/0"])
    code(s, 0.6, 3.6, 12.13, 1.5,
         ["# TYPE node_cpu_seconds_total counter",
          'node_cpu_seconds_total{cpu="0",mode="idle"} 76404.98',
          "# TYPE node_memory_MemAvailable_bytes gauge",
          "node_memory_MemAvailable_bytes 4.814057472e+09"])
    footer(s, "up is written by Prometheus itself: 1 = the scrape worked, 0 = it failed.", 5.6)

    s = d.slide(); header(s, "Two types", "Counter and gauge")
    two_cards(s, {"title": "Counter", "tag": "only goes up", "body": "node_cpu_seconds_total\nhttp_requests_total",
                  "foot": "look at how fast it grows: rate()", "tone": "green"},
                 {"title": "Gauge", "tag": "up and down", "body": "node_memory_MemAvailable_bytes\nnumber of Pods",
                  "foot": "look at the value now", "tone": "red"}, h=2.9)
    footer(s, "Prometheus adds job, instance, namespace, pod … to every series at scrape time.", 5.4)

    s = d.slide(); header(s, "The Operator", "The reconciliation loop, one level up")
    steps(s, [("values file", "what you change", ORANGE),
              ("helm upgrade", "updates the Prometheus object", None),
              ("Operator", "compares and fixes", None),
              ("StatefulSet", "change it by hand → undone", ORANGE)])
    footer(s, "Our lab keeps the data on an emptyDir: a new Pod starts with no history.", 5.4)

    s = d.slide(); header(s, "In the lab", "What the exercises show")
    lab_cards(s, [("002 Targets", "Status → Target health", "14 targets UP, every 30 s; up == 0 empty", "blue"),
                  ("003 /metrics", "curl :9100/metrics", "~1,500 values; counter grows, gauge moves", "orange"),
                  ("004 Operator", "scale sts to 2", "stays 1/1 — the Operator puts it back", "blue"),
                  ("005 Data", "delete the Pod", "history: 6 min → 1 min (emptyDir)", "orange")],
              label="YOU DO")
    closing(d, "Prometheus pulls, labels and stores — the Operator keeps it that way.",
            ["Check up first when data is missing",
             "Counter → rate; gauge → value",
             "Change the values file, not the StatefulSet"])
    d.save(out("01-the-stack-and-scraping", "01-presentation_the-stack-and-scraping.pptx"))

# ================================================================ 02 PromQL Essentials
def deck02():
    d = Deck()
    cover(d, "02", "PromQL Essentials", "select · rate · aggregate · math",
          art_chain(["{namespace=\"shop\"}", "[5m]", "rate()", "sum by (pod)"], ["46505F", BLUE, BLUE_D, ORANGE]))

    s = d.slide(); header(s, "Select", "Label matchers, like kubectl -l")
    rows(s, [["Matcher", "Meaning", "Example"],
             ["=", "Equal", 'namespace="shop"'],
             ["!=", "Not equal", 'container!=""'],
             ["=~", "Regex, whole value", 'pod=~"web-.*"'],
             ["!~", "Regex, does not match", 'pod!~"web-.*"']],
         y=1.9, col_w=[2.0, 4.2, 5.93])
    footer(s, "x = the latest value of each series.  x[5m] = all samples of the last 5 minutes.", 5.9)

    s = d.slide(); header(s, "Counters", "rate() and increase()")
    two_cards(s, {"title": "rate(c[5m])", "tag": "per second", "body": "CPU cores, requests per second",
                  "foot": "CPU-seconds per second = cores", "tone": "green"},
                 {"title": "increase(c[15m])", "tag": "in the window", "body": "restarts in 15 min, errors in 1 h",
                  "foot": "= rate × seconds; often a fraction", "tone": "red"}, h=2.9)
    footer(s, "Both handle resets. Use them only on counters. [5m] is a good default window.", 5.4)

    s = d.slide(); header(s, "Aggregate", "Many series in, a few out")
    steps(s, [("rate per container", "~30 series", None),
              ("sum by (namespace)", "one per namespace", None),
              ("sum by (pod)", "one per Pod", None),
              ("topk(3, …)", "the 3 busiest", ORANGE)])
    footer(s, "Rate first, then aggregate. Filter container!=\"\" — or Pods count twice.", 5.4)

    s = d.slide(); header(s, "Who answers what", "Three sources")
    rows(s, [["Source", "Question", "Metric"],
             ["kubelet (cAdvisor)", "Container CPU / memory", "container_cpu_usage_seconds_total"],
             ["kube-state-metrics", "Desired vs available, restarts", "kube_deployment_spec_replicas"],
             ["node-exporter", "Node CPU, memory, disk", "node_cpu_seconds_total"]],
         y=1.9, col_w=[3.0, 4.0, 5.13])
    footer(s, "a - b pairs series with equal labels.  up == 0 keeps only what is true — the base of alerts.", 5.0)

    s = d.slide(); header(s, "In the lab", "What the exercises show")
    lab_cards(s, [("002 rate", "rate(cpu[5m])", "worker ≈ 0.2 cores = its 200m limit", "blue"),
                  ("003 sum by", "sum by (namespace)", "shop is the busiest; 11 → 3 series with container!=\"\"", "orange"),
                  ("004 kube-state", "spec - available", "crasher = 1 missing; restarts climb", "blue"),
                  ("005 node", "100 - idle", "CPU ≈ 12%, memory ≈ 40%, disk 71% free", "orange")],
              label="YOU DO")
    closing(d, "Select, rate, aggregate — most questions are these three steps.",
            ["Counters need rate() or increase()",
             "sum by (label) keeps only that label",
             "container!=\"\" avoids double counting"])
    d.save(out("02-promql-essentials", "02-presentation_promql-essentials.pptx"))

# ================================================================ 03 Monitoring Your Own App
def deck03():
    d = Deck()
    cover(d, "03", "Monitoring Your Own App", "instrumented app · ServiceMonitor · the release label",
          art_chain(["ServiceMonitor", "Service", "EndpointSlice", "Pods = targets"], [ORANGE, BLUE, BLUE_D, "46505F"]))

    s = d.slide(); header(s, "Where metrics come from", "Exporter or instrumented app")
    two_cards(s, {"title": "Exporter", "tag": "a translator next to the system", "body": "node-exporter, kube-state-metrics\nMySQL, Redis, nginx exporters",
                  "foot": "for systems that have no metrics", "tone": "green"},
                 {"title": "Instrumented app", "tag": "the app's own code", "body": "http_requests_total{status}\nhttp_request_duration_seconds",
                  "foot": "a client library serves /metrics", "tone": "red"}, h=2.9)
    footer(s, "Serving /metrics is not enough — Prometheus must be told to scrape it.", 5.4)

    s = d.slide(); header(s, "The ServiceMonitor", "Two selections")
    chain(s, ["Prometheus object", "ServiceMonitor", "Service", "Pods"], 2.0,
          fills=[NAVY, ORANGE_L, WHITE, BLUE_L], size=14, h=0.9,
          subs=["release=prometheus", "selector app=api", "port name http", "one target each"])
    rows(s, [["Field", "Selects", "Common mistake"],
             ["metadata.labels", "Whether Prometheus uses it", "No release: prometheus"],
             ["spec.selector", "Services — by the Service's labels", "Labels only on the Pods"],
             ["endpoints[].port", "A Service port, by name", "A number, or no name"]],
         y=3.5, col_w=[3.0, 4.6, 4.53])

    s = d.slide(); header(s, "Apply to target", "Up to a minute, then automatic")
    steps(s, [("Operator", "matches → writes the scrape job", None),
              ("kubelet", "updates the Secret in the Pod", None),
              ("config-reloader", "POST /-/reload", None),
              ("Prometheus", "one target per Pod endpoint", ORANGE)])
    footer(s, "Scale the app → new endpoints → new targets. Nobody edits Prometheus.", 5.4)

    s = d.slide(); header(s, "Three questions", "Rate, errors, duration")
    rows(s, [["Signal", "Query"],
             ["Rate", "sum(rate(http_requests_total{job=\"api\"}[1m]))"],
             ["Errors", "sum(rate(…{status=~\"5..\"}[1m])) / sum(rate(…[1m]))"],
             ["Duration", "histogram_quantile(0.95, sum by (le) (rate(…_bucket[1m])))"]],
         y=1.9, col_w=[2.2, 9.93])
    footer(s, "A ratio, not a count. The 95th percentile, not the average.", 5.3)

    s = d.slide(); header(s, "In the lab", "What the exercises show")
    lab_cards(s, [("002 Ignored", "SM without the label", "applied, no error, no target", "blue"),
                  ("003 The label", "release: prometheus", "2 targets UP — the Pod IPs, port 9898", "orange"),
                  ("004 RED", "loadgen, 10% errors", "≈ 5 req/s, error ratio 0.1, p95 ≈ 5 ms", "blue"),
                  ("005 Scale", "replicas 3 → 2", "targets 3 → 2 within 15 s", "orange")],
              label="YOU DO")
    closing(d, "A ServiceMonitor finds the Service; Prometheus scrapes every Pod behind it.",
            ["release: prometheus, or it is ignored",
             "Select the Service, name the port",
             "Rate, errors, duration"])
    d.save(out("03-monitoring-your-app", "03-presentation_monitoring-your-app.pptx"))

def deck04():
    d = Deck()
    cover(d, "04", "Grafana Dashboards", "panels · built-in dashboards · dashboards as code",
          art_chain(["ConfigMap", "sidecar", "Grafana", "PromQL → Prometheus"], [ORANGE, BLUE, BLUE_D, "46505F"]))

    s = d.slide(); header(s, "Prometheus answers, Grafana shows", "Grafana stores no metrics")
    chain(s, ["Browser", "Grafana", "Prometheus", "TSDB"], 2.0,
          fills=[WHITE, ORANGE_L, BLUE_L, NAVY], size=14, h=0.9,
          subs=["dashboard", "data source", "range query", "the numbers"])
    rows(s, [["Grafana does", "Grafana does not"],
             ["Keeps dashboards, users, folders", "Store metrics"],
             ["Sends PromQL to data sources", "Scrape anything"],
             ["Draws graphs, numbers, tables", "Change the query's answer"]],
         y=3.5, col_w=[6.07, 6.06])

    s = d.slide(); header(s, "A panel", "Query + visualization + unit")
    rows(s, [["Part", "Example"],
             ["Query", "sum by (status) (rate(http_requests_total{job=\"api\"}[1m]))"],
             ["Visualization", "Time series · Stat · Gauge · Table"],
             ["Unit", "requests/sec · Percent (0.0-1.0) · seconds"],
             ["Variable", "namespace=\"$namespace\" — the drop-down at the top"]],
         y=1.9, col_w=[2.6, 9.53])
    footer(s, "0.101 with no unit · 10.1% with Percent (0.0-1.0) · 0.1% with the wrong one.", 5.8)

    s = d.slide(); header(s, "Where a dashboard lives", "A click or a file")
    two_cards(s, {"title": "Saved in the UI", "tag": "Grafana's database", "body": "/var/lib/grafana = emptyDir\nno history, no review",
                  "foot": "gone when the Pod is replaced", "tone": "red"},
                 {"title": "Provisioned", "tag": "a ConfigMap, label grafana_dashboard", "body": "loaded by the sidecar in seconds\nthe UI cannot save over it",
                  "foot": "survives restarts · lives in Git", "tone": "green"}, h=2.9)
    footer(s, "The 25 built-in dashboards are ConfigMaps too.", 5.4)

    s = d.slide(); header(s, "Dashboards as code", "From a click to Git")
    steps(s, [("Build", "in the UI — exercise 002", None),
              ("Export", "Export as code → copy JSON", None),
              ("ConfigMap", "label grafana_dashboard: \"1\" · fixed uid", None),
              ("Git", "next to the app → Argo CD syncs it", ORANGE)])
    footer(s, "The dashboard travels with the app: same repo, same review, same sync.", 5.4)

    s = d.slide(); header(s, "In the lab", "What the exercises show")
    lab_cards(s, [("001 Built-in", "Namespace (Pods), shop", "worker 0.2 CPU — 200% of request, 100% of limit", "blue"),
                  ("002 A panel", "api - RED in the UI", "≈ 4.5 + 0.5 req/s · error ratio 10%", "orange"),
                  ("003 Restart", "delete the Grafana Pod", "api - RED gone · 25 built-in back", "blue"),
                  ("004 As code", "ConfigMap + label", "in Grafana in ~4 s · threshold → red · survives", "orange")],
              label="YOU DO")
    closing(d, "Grafana draws PromQL; the dashboard itself belongs in a file.",
            ["Panel = query + visualization + unit",
             "Built-in dashboards first",
             "ConfigMap with grafana_dashboard: \"1\""])
    d.save(out("04-grafana-dashboards", "04-presentation_grafana-dashboards.pptx"))

def deck05():
    d = Deck()
    cover(d, "05", "Alerts", "PrometheusRule · pending and firing · Alertmanager",
          art_chain(["PrometheusRule", "Prometheus", "Alertmanager", "receiver"], [ORANGE, BLUE, BLUE_D, "46505F"]))

    s = d.slide(); header(s, "Who watches the dashboard?", "Two jobs, two programs")
    two_cards(s, {"title": "Prometheus", "tag": "whether something is wrong", "body": "rules: PromQL + threshold + for\nevaluated every 30 s",
                  "foot": "configured by PrometheusRule", "tone": "green"},
                 {"title": "Alertmanager", "tag": "who hears about it", "body": "group · route · inhibit · silence\nSlack, e-mail, PagerDuty, webhook",
                  "foot": "configured by AlertmanagerConfig", "tone": "red"}, h=2.9)
    footer(s, "Every series the query returns is an alert. No series — no alert.", 5.4)

    s = d.slide(); header(s, "The alert rule", "A query with a threshold")
    rows(s, [["Field", "Example", "Meaning"],
             ["expr", "error ratio > 0.05", "every series = one alert"],
             ["for", "2m", "must hold this long"],
             ["labels", "severity: warning", "Alertmanager routes by them"],
             ["annotations", "{{ $value | humanizePercentage }}", "text for people"]],
         y=1.9, col_w=[2.4, 5.2, 4.53])
    footer(s, "Label release: prometheus — or the rule is ignored, like a ServiceMonitor.", 5.8)

    s = d.slide(); header(s, "Inactive, pending, firing", "for keeps the noise out")
    steps(s, [("Inactive", "the query returns nothing", None),
              ("Pending", "true, but not for 2m yet", None),
              ("Firing", "sent to Alertmanager", ORANGE),
              ("Resolved", "the series is gone", None)])
    footer(s, "Watchdog always fires: when it stops, the alert path is broken.", 5.4)

    s = d.slide(); header(s, "Alertmanager", "Routing by namespace")
    chain(s, ["firing alert", "route", "shop/shop-alerts", "alert-log"], 2.0,
          fills=[WHITE, BLUE_L, ORANGE_L, NAVY], size=14, h=0.9,
          subs=["namespace=shop", "matchers", "AlertmanagerConfig", "webhook"])
    rows(s, [["Setting", "Meaning"],
             ["group_wait 30s", "wait for more alerts before the first message"],
             ["group_interval 1m", "wait before telling about changes"],
             ["repeat_interval 1h", "send again while it still fires"]],
         y=3.5, col_w=[3.4, 8.73])

    s = d.slide(); header(s, "In the lab", "What the exercises show")
    lab_cards(s, [("001 Built-in", "134 rules from the chart", "Watchdog + KubePodCrashLooping (crasher)", "blue"),
                  ("002 A rule", "ApiHighErrorRate, for 2m", "pending at 0.09 → firing 2 min later", "orange"),
                  ("003 A receiver", "AlertmanagerConfig in shop", "JSON in alert-log ≈ 80 s later", "blue"),
                  ("004–005", "stop errors · silence", "resolved ≈ 2 min · suppressed, still firing", "orange")],
              label="YOU DO")
    closing(d, "Prometheus decides whether; Alertmanager decides who.",
            ["Every series is an alert",
             "for: pending before firing",
             "Out of the box, everything goes to null"])
    d.save(out("05-alerts", "05-presentation_alerts.pptx"))

def deck06():
    d = Deck()
    cover(d, "06", "Troubleshooting", "empty is an answer · walk the layers · the quiet alert",
          art_chain(["scrape", "query", "panel", "alert"], [ORANGE, BLUE, BLUE_D, "46505F"]))

    s = d.slide(); header(s, "Empty is an answer", "Value, empty, error")
    rows(s, [["Answer", "Example", "Means"],
             ["A value", "up{job=\"api\"} = 0", "the series exists — here, the scrape failed"],
             ["Empty", "up{job=\"api\"} → nothing", "no series matched — not found, or a wrong query"],
             ["An error", "parse error …", "not valid PromQL — the easy case"]],
         y=1.9, col_w=[2.2, 4.4, 5.53])
    footer(s, "A typo, a missing target and a dead app all return nothing — and nothing looks quiet.", 5.0)

    s = d.slide(); header(s, "Walk the layers", "From the bottom up, one tool each")
    steps(s, [("Target", "Service · ServiceMonitor · discovery", None),
              ("Scrape", "Target health · up", None),
              ("Query", "Query page — take it apart", None),
              ("Screen", "Grafana · rule · Alertmanager", ORANGE)])
    footer(s, "If the scrape is broken, nothing above it can work.", 5.4)

    s = d.slide(); header(s, "No target, or target down?", "Ask up first")
    two_cards(s, {"title": "up = 0", "tag": "target down", "body": "found, scrape failed\nTarget health → Error: 404, refused …",
                  "foot": "path · port · the app", "tone": "red"},
                 {"title": "up empty", "tag": "no target", "body": "never found — or found and dropped\nStatus → Service discovery",
                  "foot": "release label · selector · port name", "tone": "green"}, h=2.9)

    s = d.slide(); header(s, "The query returns nothing", "Take it apart from the inside out")
    rows(s, [["Bug", "Example", "Fix"],
             ["Exact match, not regex", "status=\"5..\"", "status=~\"5..\""],
             ["Window too short", "rate(…[15s]), scrape 15 s", "≥ 2× the interval"],
             ["Missing suffix", "…_duration_seconds", "…_seconds_bucket"],
             ["Wrong label value", "job=\"api-svc\"", "read the real labels"]],
         y=1.9, col_w=[3.4, 4.6, 4.13])

    s = d.slide(); header(s, "The quiet alert", "No series — no alert")
    chain(s, ["api scaled to 0", "no targets", "error ratio: nothing", "RESOLVED"], 2.0,
          fills=[WHITE, BLUE_L, ORANGE_L, NAVY], size=14, h=0.9,
          subs=["the worst failure", "no http_requests_total", "nothing is not > 5%", "looks like good news"])
    footer(s, "absent(up{job=\"api\"} == 1) — a rule for the missing signal.", 3.6)

    s = d.slide(); header(s, "In the lab", "What the exercises show")
    lab_cards(s, [("001 Bad path", "/metric", "up = 0 · 404 Not Found", "blue"),
                  ("002 Bad port", "port: metrics", "up empty · 2 endpoints dropped", "orange"),
                  ("003 No data", "three broken panels", "=~ · [1m] · _bucket", "blue"),
                  ("004 App gone", "replicas 0", "error alert resolves · ApiDown fires", "orange")],
              label="YOU DO")
    closing(d, "Find the layer first; the fix is usually one line.",
            ["Empty is not an error",
             "up = 0 vs up empty",
             "A rule for every missing signal"])
    d.save(out("06-troubleshooting", "06-presentation_troubleshooting.pptx"))

ALL = {"01": deck01, "02": deck02, "03": deck03, "04": deck04, "05": deck05, "06": deck06}

if __name__ == "__main__":
    for k in (sys.argv[1:] or ALL):
        ALL[k](); print("built", k)
