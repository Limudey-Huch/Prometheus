"""Builds 01-the-stack-and-scraping/images/01-components.excalidraw"""
import json, pathlib, zlib
from PIL import ImageFont

FONT = "/System/Library/Fonts/Helvetica.ttc"
OUT = pathlib.Path(__file__).resolve().parents[2] / "01-the-stack-and-scraping/images/01-components.excalidraw"
E, BOX = [], {}

C = dict(  # stroke, fill
    prom=("#e8590c", "#ffe8cc"), op=("#7048e8", "#f3f0ff"), obj=("#e67700", "#fff3bf"),
    exp=("#1971c2", "#d0ebff"), graf=("#2f9e44", "#d3f9d8"), alert=("#c2255c", "#ffdeeb"),
    grey=("#495057", "#f1f3f5"), white=("#868e96", "#ffffff"))
INK = "#212529"

def base(id, type, x, y, w, h, **k):
    s = zlib.crc32(id.encode())
    e = dict(id=id, type=type, x=x, y=y, width=w, height=h, angle=0, strokeColor=INK, backgroundColor="transparent",
             fillStyle="solid", strokeWidth=2, strokeStyle="solid", roughness=0, opacity=100, groupIds=[], frameId=None,
             roundness=None, seed=s, version=1, versionNonce=s, isDeleted=False, boundElements=[], updated=1,
             link=None, locked=False, index=None)
    e.update(k); E.append(e); return e

def size(t, fs):
    f = ImageFont.truetype(FONT, fs * 4)
    ls = t.split("\n"); return max(f.getlength(l) for l in ls) / 4 + 2, len(ls) * fs * 1.25

def text(id, x, y, t, fs=16, color=INK, align="left", container=None):
    w, h = size(t, fs)
    if align == "center": x -= w / 2
    return base(id, "text", x, y, w, h, strokeColor=color, text=t, originalText=t, fontSize=fs, fontFamily=2, textAlign=align,
                verticalAlign="middle" if container else "top", containerId=container, lineHeight=1.25, autoResize=True)

def box(id, x, y, w, h, title="", sub="", kind="white", fs=18, top=False, dash=False):
    st, bg = C[kind]
    r = base(id, "rectangle", x, y, w, h, strokeColor=st, backgroundColor=bg, roundness={"type": 3},
             strokeStyle="dashed" if dash else "solid")
    BOX[id] = r
    if title:
        tw, th = size(title, fs); sh = size(sub, 14)[1] + 6 if sub else 0
        assert tw < w - 8 and (not sub or size(sub, 14)[0] < w - 8), (id, tw, w)
        ty = y + 12 if top else y + (h - th - sh) / 2
        text(id + "-t", x + w / 2, ty, title, fs, st if kind != "white" else INK, "center")
        if sub: text(id + "-s", x + w / 2, ty + th + 6, sub, 14, INK, "center")
    return r

def arrow(id, a, b, pts, label="", at=None, kind="grey", dash=False):
    """pts: absolute points. a/b: ids of the boxes it connects."""
    x0, y0 = pts[0]; rel = [[x - x0, y - y0] for x, y in pts]
    xs, ys = [p[0] for p in rel], [p[1] for p in rel]
    def bind(i): return dict(elementId=i, focus=0, gap=4) if i else None
    base(id, "arrow", x0, y0, max(xs) - min(xs), max(ys) - min(ys), strokeColor=C[kind][0], points=rel, lastCommittedPoint=None,
         startBinding=bind(a), endBinding=bind(b), startArrowhead=None, endArrowhead="arrow", elbowed=False,
         strokeStyle="dashed" if dash else "solid")
    for i in (a, b):
        if i: BOX[i]["boundElements"].append(dict(id=id, type="arrow"))
    if label: text(id + "-l", at[0], at[1], label, 14, C[kind][0], "center")

# ---- title ------------------------------------------------------------------
text("title", 40, 20, "Chapter 01 — The stack and scraping", 32)
text("subtitle", 40, 66, "One helm install creates everything inside the dashed frame", 18, C["grey"][0])

# ---- namespace ---------------------------------------------------------------
box("ns", 370, 110, 1210, 800, kind="white", dash=True)
text("ns-t", 390, 122, "namespace: monitoring", 18, C["grey"][0])

# ---- outside, left -----------------------------------------------------------
box("helm", 40, 180, 220, 110, "helm install", "chart + values file\n(change things here)", "grey")
box("browser", 40, 520, 220, 150, "Browser", "Grafana  :32000\nPrometheus  :32090\nAlertmanager  :32093", "grey")

# ---- control: objects, operator, secret ---------------------------------------
box("objs", 430, 165, 330, 150, "New kinds of objects", "", "obj", top=True)
for i, (n, x, w) in enumerate((("Prometheus", 445, 145), ("Alertmanager", 600, 145))):
    box(f"o{i}", x, 210, w, 36, n, kind="white", fs=15)
box("sm", 445, 260, 145, 36, "ServiceMonitor", kind="white", fs=15)
box("rule", 600, 260, 145, 36, "PrometheusRule", kind="white", fs=15)
box("op", 900, 185, 270, 110, "Prometheus Operator", "Deployment · a controller:\nputs manual changes back", "op")
box("secret", 1310, 195, 230, 90, "config Secret", "the Prometheus config file", "obj")

# ---- the servers ---------------------------------------------------------------
box("graf", 430, 440, 260, 110, "Grafana", "Deployment · sidecars load\ndashboards from ConfigMaps", "graf")
box("am", 430, 640, 260, 110, "Alertmanager", "StatefulSet · sends alerts\n(chapter 05)", "alert")
box("pod", 830, 410, 710, 260, "Prometheus", "StatefulSet · Pod …-prometheus-0", "prom", fs=22, top=True)
box("server", 860, 490, 210, 90, "prometheus", "scrapes, stores,\nanswers PromQL", "white")
box("reload", 1310, 490, 200, 90, "config-reloader", "config changed?\n→ reload", "white", fs=17)
box("tsdb", 860, 600, 650, 50, "TSDB on an emptyDir — Pod deleted = history lost", kind="white", fs=16)

# ---- targets --------------------------------------------------------------------
box("ne", 830, 780, 300, 100, "node-exporter", "DaemonSet · one per node\nHow is the machine?", "exp")
box("ksm", 1220, 780, 320, 100, "kube-state-metrics", "Deployment\nWhat do the objects say?", "exp")
box("others", 1680, 410, 280, 260, "More targets", "", "exp", top=True)
box("kubelet", 1700, 455, 240, 60, "kubelet (cAdvisor)", "CPU + memory per container", "white", fs=16)
box("api", 1700, 525, 240, 60, "API server", "the Kubernetes API", "white", fs=16)
box("dns", 1700, 595, 240, 60, "CoreDNS", "2 Pods = 2 targets", "white", fs=16)

# ---- arrows ----------------------------------------------------------------------
arrow("a-helm", "helm", "objs", [(264, 235), (426, 235)], "creates", (315, 212))
arrow("a-watch", "op", "objs", [(896, 240), (764, 240)], "watches", (830, 217), "op")
arrow("a-cfg", "op", "secret", [(1174, 240), (1306, 240)], "writes", (1240, 217), "op")
arrow("a-sts", "op", "pod", [(1035, 299), (1035, 406)], "creates", (1072, 343), "op")
arrow("a-reload", "secret", "reload", [(1425, 289), (1425, 486)], "mounted as a file", (1488, 343), "op")
arrow("a-post", "reload", "server", [(1306, 535), (1074, 535)], "reload", (1190, 512), "op")
arrow("a-b1", "browser", "graf", [(264, 550), (345, 550), (345, 495), (426, 495)])
arrow("a-b2", "browser", "pod", [(264, 595), (826, 595)])
arrow("a-b3", "browser", "am", [(264, 640), (345, 640), (345, 695), (426, 695)])
arrow("a-q", "graf", "pod", [(694, 495), (826, 495)], "PromQL", (760, 472), "graf")
arrow("a-al", "pod", "am", [(826, 650), (764, 650), (764, 695), (694, 695)], "alerts", (795, 673), "alert")
arrow("a-s1", "pod", "ne", [(980, 674), (980, 776)], kind="exp")
arrow("a-s2", "pod", "ksm", [(1380, 674), (1380, 776)], kind="exp")
text("scrape-l", 1180, 703, "scrape: GET /metrics every 30 s", 16, C["exp"][0], "center")
arrow("a-s3", "pod", "others", [(1544, 540), (1676, 540)], "scrape", (1632, 517), "exp")
arrow("a-ksm", "ksm", "api", [(1544, 830), (1980, 830), (1980, 555), (1944, 555)], "reads the objects", (1760, 807), "grey", True)

# ---- three explanations ------------------------------------------------------------
box("k1", 40, 960, 880, 290, kind="white")
text("k1-t", 60, 976, "How does Prometheus find its targets?", 20)
for i, (n, sub, kd, x, w) in enumerate((("ServiceMonitor", "selects by label", "obj", 60, 180), ("Service", "", "grey", 290, 120),
                                       ("EndpointSlice", "", "grey", 460, 160), ("Pod IP : port", "= one target", "exp", 670, 230))):
    box(f"f{i}", x, 1025, w, 70, n, sub, kd, fs=17)
for i, (a, b) in enumerate(((240, 290), (410, 460), (620, 670))):
    arrow(f"a-f{i}", f"f{i}", f"f{i+1}", [(a + 4, 1060), (b - 4, 1060)])
text("k1-b", 60, 1118, "9 ServiceMonitors  →  14 targets\n"
     "Prometheus adds labels to every series: job, instance, namespace, pod, service\n"
     "up = 1   the scrape worked\nup = 0   it failed: nothing was stored from that target", 16)

box("k2", 950, 960, 1030, 290, kind="white")
text("k2-t", 970, 976, "What does a target send? Plain text", 20)
box("k2-code", 970, 1015, 990, 62, kind="grey")
text("k2-c", 985, 1026, '# TYPE node_cpu_seconds_total counter\nnode_cpu_seconds_total{cpu="0",mode="idle"} 76404.98', 16)
box("cnt", 970, 1095, 485, 135, "Counter", "only goes up — ask how fast it grows: rate()\nnode_cpu_seconds_total", "prom")
box("gau", 1475, 1095, 485, 135, "Gauge", "goes up and down — ask what it is now\nnode_memory_MemAvailable_bytes", "graf")

# ---- legend --------------------------------------------------------------------------
x = 40
text("leg", x, 1275, "Arrows:", 16); x += 75
for n, k in (("scrape (Prometheus pulls)", "exp"), ("managed by the Operator", "op"), ("queries", "graf"), ("alerts", "alert"), ("other access", "grey")):
    base("lg-" + k, "line", x, 1285, 40, 0, strokeColor=C[k][0], strokeWidth=4, points=[[0, 0], [40, 0]], lastCommittedPoint=None,
         startBinding=None, endBinding=None, startArrowhead=None, endArrowhead=None)
    text("lt-" + k, x + 50, 1275, n, 16); x += 50 + size(n, 16)[0] + 35

OUT.write_text(json.dumps(dict(type="excalidraw", version=2, source="https://excalidraw.com", elements=E,
               appState=dict(viewBackgroundColor="#ffffff", gridSize=None), files={}), ensure_ascii=False, indent=1))
print(OUT, len(E))
