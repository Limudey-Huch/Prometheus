# Exercises — 01 The Stack and Scraping

Short, in-class exercises: meet the parts of the stack, see what Prometheus scrapes and what a target serves, and find out who owns Prometheus and where its data lives. Do them in order.

**Before you start:** the stack installed ([installation guide](../../installation-guide.md)), and chapter [01-the-stack-and-scraping](../01-the-stack-and-scraping.md) read.

| # | Exercise | Time |
|---|---|---|
| 001 | [Meet the stack](001-meet-the-stack.md) | 10 min |
| 002 | [The targets](002-the-targets.md) | 10 min |
| 003 | [What a target serves](003-what-a-target-serves.md) | 15 min |
| 004 | [The Operator owns Prometheus](004-the-operator-owns-prometheus.md) | 10 min |
| 005 | [Where the data lives](005-where-the-data-lives.md) | 10 min |

Commands run in two places:

| Tag | Where | What runs there |
|---|---|---|
| **(host)** | Your computer | A browser: Prometheus at `http://<vm-ip>:32090` |
| **(VM)** | The lab VM, in `~/labs/01` | `kubectl` and `curl` |

Each exercise has: a goal, tasks, questions to answer, a hidden solution, and a cleanup step.
Try to answer the questions **before** opening the solution.
