# Exercise 002 — Build a Panel

**Chapter:** 04 Grafana Dashboards | **Time:** ~20 min

## Goal

Build a dashboard for `api` in the UI: one panel for the request rate and one for the error ratio. A panel is a query, a visualization and a unit.

**Needs:** `api` and `loadgen` running (chapter 03, exercise 004).

## Tasks

**1. (host)** Create a dashboard: the **+** at the top right → **New dashboard**. In the **Add** pane on the right, click the **Panel** tile, then **Configure visualization**.

**2. (host)** The query. **Data source** is already `Prometheus` (the default). Switch the editor from **Builder** to **Code**, type the query, and click **Run queries**:

```promql
sum by (status) (rate(http_requests_total{job="api"}[1m]))
```

**3. (host)** The look. In the pane on the right:

| Option | Value |
|---|---|
| Visualization (top of the pane) | **Time series** |
| **Title** | `Requests per second` |
| **Standard options → Unit** | **Throughput → requests/sec (rps)** |

Tip: the 🔍 at the top of the pane searches the options — type `unit`.

Click **Back** to see the dashboard.

**4. (host)** A second panel: the error ratio as one big number. Add another panel: the blue **+** on the right edge (*Add new element*) → the **Panel** tile → **Configure visualization**. Set:

| Option | Value |
|---|---|
| Query (Code) | `sum(rate(http_requests_total{job="api", status=~"5.."}[1m])) / sum(rate(http_requests_total{job="api"}[1m]))` |
| Visualization | **All visualizations** → **Stat** |
| **Title** | `Error ratio` |
| **Standard options → Unit** | **Misc → Percent (0.0-1.0)** |

**Standard options** is further down the pane, below **Stat styles**. Quicker: click the 🔍 at the top of the pane, type `unit`, click the **Unit** field and type `percent`. (**Misc** is a group inside the Unit list, not a section of the pane.)

Click **Save**, name the dashboard `api - RED`, and **Save** again.

## Questions

1. In task 2, how many lines did the graph have? Where do their names come from?
2. What does the Stat panel show? Why does the unit say **0.0-1.0**?
3. The query in task 4 is the same as in chapter 03. What did Grafana add?

<details>
<summary>Solution</summary>

1. Two: `200` (about 4.5 req/s) and `500` (about 0.5 req/s). One line per series; the legend shows the label that is left after `sum by (status)`.
2. About `10%` (`10.1%` in our test). The query returns `0.101`; the unit **Percent (0.0-1.0)** multiplies by 100 and adds `%`. **Percent (0-100)** is for numbers already in percent. With no unit you would see `0.101`.
3. Nothing in the query. Grafana sends it to Prometheus as a **range query** over the time range of the dashboard, and draws the answer. It adds the look — visualization, title, unit, colours — and keeps it all in the dashboard.

</details>

## Cleanup

None. Keep `api - RED` for the next exercise.
