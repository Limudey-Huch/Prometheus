# Exercises — 03 Monitoring Your Own App

Short, in-class exercises: deploy an app that serves its own metrics, make Prometheus scrape it with a `ServiceMonitor`, and ask it questions. Do them in order.

**Before you start:** the `shop` lab ([chapter 02, exercise 000](../../02-promql-essentials/exercises/000-lab-setup.md)), and chapter [03-monitoring-your-app](../03-monitoring-your-app.md) read.

| # | Exercise | Time |
|---|---|---|
| 001 | [An app with metrics](001-an-app-with-metrics.md) | 10 min |
| 002 | [A ServiceMonitor that is ignored](002-a-servicemonitor-that-is-ignored.md) | 10 min |
| 003 | [The missing label](003-the-missing-label.md) | 10 min |
| 004 | [Traffic and errors](004-traffic-and-errors.md) | 15 min |
| 005 | [Targets follow the Pods](005-targets-follow-the-pods.md) | 10 min |

Commands run in two places:

| Tag | Where | What runs there |
|---|---|---|
| **(host)** | Your computer | Prometheus at `http://<vm-ip>:32090` |
| **(VM)** | The lab VM, in `~/labs/03` | `kubectl` |

Each exercise has: a goal, tasks, questions to answer, a hidden solution, and a cleanup step.
Try to answer the questions **before** opening the solution.
