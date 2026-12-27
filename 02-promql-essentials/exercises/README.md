# Exercises — 02 PromQL Essentials

Short, in-class exercises: select series by label, turn counters into rates, add them up per pod and per namespace, and ask Kubernetes and the node questions. Do them in order.

**Before you start:** the stack installed, and chapter [02-promql-essentials](../02-promql-essentials.md) read.

| # | Exercise | Time |
|---|---|---|
| 000 | [Lab setup: the `shop` namespace](000-lab-setup.md) | 10 min |
| 001 | [Select by label](001-select-by-label.md) | 10 min |
| 002 | [Counters need rate](002-counters-need-rate.md) | 15 min |
| 003 | [Add it up](003-add-it-up.md) | 15 min |
| 004 | [What Kubernetes says](004-what-kubernetes-says.md) | 15 min |
| 005 | [The node in percent](005-the-node-in-percent.md) | 10 min |

Commands run in two places:

| Tag | Where | What runs there |
|---|---|---|
| **(host)** | Your computer | Prometheus at `http://<vm-ip>:32090`, page **Query** |
| **(VM)** | The lab VM, in `~/labs/02` | `kubectl` |

Type each query in the **Query** page and press **Execute**. The **Table** tab shows the value now; the **Graph** tab shows it over time.

Each exercise has: a goal, tasks, questions to answer, a hidden solution, and a cleanup step.
Try to answer the questions **before** opening the solution.
