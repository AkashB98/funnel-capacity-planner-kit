# Funnel Capacity Planner Kit

A day-by-day queue simulation of a 4-stage operations funnel —
**acquisition → onboarding → screening → activation** — that answers
the three questions a Growth Strategy & Operations team actually asks:

1. **Where does the funnel bind?** Which stage's capacity limits the
   whole system, translated back into entry-volume units.
2. **How many people clear this backlog, and by when?** A staffing
   solver: headcount per stage needed to clear the current backlog in
   N days while keeping up with ongoing inflow.
3. **What breaks first if things change?** What-if scenarios — a 1.5×
   volume spike mid-period, and screener throughput dropping 30%.

Built as a proof of concept for funnel + capacity-forecasting work of
the kind described in Scale AI's Growth Strategy & Operations Manager
posting (Dec 2026): funnels, capacity, and operational trade-offs,
made concrete in runnable code.

## What it proves

- **Queue thinking, not spreadsheet averages.** Backlog is carried day
  by day; a stage that falls behind today starts tomorrow already
  behind, and downstream stages starve or flood accordingly.
- **Bottleneck math done correctly.** A stage's capacity is divided by
  the product of all conversion rates before it, so stages are compared
  in the same units (entry volume/day). Adding people to a non-binding
  stage changes nothing — the detector shows why.
- **Fixed inputs stay fixed.** Conversion rates are inputs, never
  reverse-engineered from event data; volume is a flat or step
  profile. The model is honest about what it assumes.
- **Decisions, not just diagnostics.** The solver turns a backlog and a
  deadline into a headcount number per stage, with the arithmetic
  visible.

## Run it

Python 3.10+, standard library only. No install, no API keys.

```bash
python -m funnel_planner demo    # full demo on synthetic data
python -m funnel_planner check   # smoke check, JSON output
python -m unittest discover -s tests -v
python evals/run_evals.py        # golden evals -> evals/eval_report.json
```

Demo headline (default synthetic config, 200 entries/day, 20 days):
screening is the binding stage (entry-equivalent capacity 160/day vs
200/day arriving), it ends with a 240-item backlog, 768 items reach
activation, and clearing the backlog in 10 days takes **7 screeners
instead of 4 (+3)** — while every other stage needs no extra people.

## How it works

| Piece | File |
|---|---|
| Simulation (stages, volume profiles, day loop) | `funnel_planner/model.py` |
| Binding-stage detection + staffing solver | `funnel_planner/solver.py` |
| What-if scenarios | `funnel_planner/scenarios.py` |
| CLI (`demo` / `check`) | `funnel_planner/cli.py` |
| Golden evals (byte-stable report) | `evals/run_evals.py`, `evals/golden.json` |

Same-day downstream flow: a stage's output becomes the next stage's
input later that same day; unprocessed work stays in that stage's
backlog. All data is synthetic and deterministic — repeated runs and
the eval report are byte-identical.

## Honest limits

- This is a **POC, not a production planning system.** No forecasting
  model, no backtest, no seasonality, no ramp-up time for new hires,
  no attrition, no per-person variance, no priority queues.
- Conversion rates and throughputs are point estimates you supply;
  real funnels have distributions, and the binding stage can move
  when they do. Run the what-ifs before trusting a single number.
- The staffing solver assumes the volume profile and conversion rates
  hold over the clearing window. It is a planning estimate with the
  arithmetic shown, not a hiring promise.
- There is deliberately **no retention stage and no sales-pipeline /
  forecast-cadence content** — the scope is the operations funnel and
  its capacity, nothing else.

## License

MIT — see `LICENSE`.
