# Exercises — 04 Grafana Dashboards

Short, in-class exercises: read a built-in dashboard, build your own panels, lose them, and bring a dashboard back as code. Do them in order.

**Before you start:** the `shop` lab with `api` and `loadgen` running ([chapter 03, exercise 004](../../03-monitoring-your-app/exercises/004-traffic-and-errors.md)), and chapter [04-grafana-dashboards](../04-grafana-dashboards.md) read.

| # | Exercise | Time |
|---|---|---|
| 001 | [The built-in dashboards](001-the-built-in-dashboards.md) | 10 min |
| 002 | [Build a panel](002-build-a-panel.md) | 20 min |
| 003 | [The dashboard is gone](003-the-dashboard-is-gone.md) | 10 min |
| 004 | [A dashboard as code](004-a-dashboard-as-code.md) | 20 min |

Commands run in two places:

| Tag | Where | What runs there |
|---|---|---|
| **(host)** | Your computer | Grafana at `http://<vm-ip>:32000`, user `admin`, password `admin123` |
| **(VM)** | The lab VM, in `~/labs/04` | `kubectl` |

Each exercise has: a goal, tasks, questions to answer, a hidden solution, and a cleanup step.
Try to answer the questions **before** opening the solution.
