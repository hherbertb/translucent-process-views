# When can κ work? A label-free test, and what it cannot do

## Why

`check_overlap.py` answers *did this log demonstrate the claim* — it takes
`--label role` and measures contested traces against the true context. The
method's premise is that the context is **gone**, so a criterion for deciding
whether κ is applicable to a given log cannot use it. This note reports an
attempt at a label-free criterion, what it establishes, and the counterexample
that bounds it.

Module: `tpv/views/applicability.py`. Tests: `tests/test_applicability.py` (12).

## The construction

Group the traces by executed projection (the classical variant) and ask whether
κ assigns more than one identifier inside a group. A split variant is a place
where the enabled activities say something the activity names do not — the
method's whole claim, stated without reference to what the split *means*.

| statistic | definition |
|---|---|
| **resolution** ρ | share of cases in a classical variant that κ splits |
| **recurrence** s | share of those cases whose identifier is backed by ≥ 2 cases **in the whole log** |
| score | ρ · s |

Support is global, not per variant. An identifier is shared *across* variants —
two executed orders of one parallel block both map to `seq(and(a,b), c)`, which
is how κ merges variants into a view. An earlier version counted support inside
each variant and reported `enterprise` as unusable, a log where κ scores ARI
1.000; `test_support_is_global_not_per_variant` pins the corrected behaviour.

## What it establishes

ρ = 0 is a sound veto. If the enabled sets agree wherever execution agrees, κ
provably cannot separate anything: it can only reproduce or coarsen the variant
partition. The rework-loop log is the clean case — ρ = 0, and indeed it carries
no hidden context, only iteration counts.

On the twelve labelled synthetic logs every verdict agrees with the outcome:

| log | ρ | s | score | mean group size | κ ARI |
|---|---:|---:|---:|---:|---:|
| running_example | 0.825 | 1.000 | 0.825 | 500 | 1.000 |
| k_view_k2 … k5 | 0.44–0.60 | 1.000 | 0.44–0.60 | 360–400 | 1.000 |
| partial_parallel | 0.644 | 1.000 | 0.644 | 400 | 1.000 |
| enterprise | 0.139 | 1.000 | 0.139 | 600 | 1.000 |
| hidden_context | 0.594 | 1.000 | 0.594 | 420 | 1.000 |
| task_mining_helpdesk | 0.778 | 1.000 | 0.778 | 275 | 1.000 |
| loop_process | **0.000** | 0.000 | 0.000 | 0 | — (no hidden label) |

But ARI is constant at 1.000 across that set, so it validates nothing. The test
has to be judged where ARI varies.

## What it does not establish

**A high score promises nothing.** Road traffic is the counterexample and it is
stark:

| log | ρ | s | score | mean group size | verdict | **κ ARI** |
|---|---:|---:|---:|---:|---|---:|
| hospital billing | 0.494 | 1.000 | 0.494 | 365 | SPLITS RECUR | 0.870 |
| road traffic | **0.996** | 1.000 | **0.996** | 7134 | SPLITS RECUR | **0.065** |

Road traffic carries the highest score of any log measured and recovers its
hidden attribute at 0.065. The enabled sets there hold a large, recurring,
reproducible structure that simply is not the context of interest. **No
label-free statistic can separate those two cases, because separating them is
exactly the job of the label that is missing.** The criterion is a veto and a
diagnostic; it is not a licence, and the module's verdicts were renamed to stop
implying otherwise (there is deliberately no `APPLICABLE`).

## Why κ actually loses road traffic

Not noise, not absence of signal. Measured:

- `vehicleClass` is **97.74 %** one value (A 97.74 %, C 1.45 %, M 0.81 %), so
  **99.97 %** of all same-class case pairs lie inside that one class. Recovering
  the label means keeping A intact and peeling off two small classes.
- κ instead cuts A roughly in half: its group-size profile is
  **52.5 / 37.6 / 4.2 / 3.1 %**. ARI 0.065 is the arithmetic consequence.
  `κ_supported` does not help (5 groups, 52.8 / 38.1 %, ARI 0.049) — both large
  views clear θ, so the support filter has nothing to merge.
- The baseline that wins there, trace2vec@k at ARI 0.924, is **not** the
  degenerate one-big-cluster solution: simulated on the same label distribution,
  one huge cluster plus two small ones scores **0.003**, and a single cluster
  scores 0.000. It is a real separation.

So the diagnosis is: **κ has no budget.** It splits wherever the local choice
sets differ, with no criterion for whether a split is worth making. A clustering
method asked for *k* = 3 must spend its three groups where they separate the most
mass. On a log whose hidden context is carried by a 2 % minority, κ's
indiscriminate splitting is fatal and θ-filtering cannot repair it, because the
unwanted split is between two *large* views.

## Consequence for the method

The useful extension is not a better applicability test — that direction is
bounded by the impossibility above. It is a **split criterion**: a rule deciding
whether an enabled-set difference is systematic enough to be worth a view
boundary, as opposed to κ's current behaviour of splitting on any difference.
The support filter θ is a crude version applied *after* the fact and to small
views only; what is missing is a criterion applied *at* the split.

## Reproducing

```powershell
venv\Scripts\python -m pytest tests/test_applicability.py -q
```

```powershell
venv\Scripts\python -c "from tpv.log.synth import running_example_log; from tpv.views.applicability import applicability; log,_,_ = running_example_log(); a = applicability(log); print(a.verdict()); print(a.explain())"
```

The two real-log rows need the original XES files (`Hospital Billing - Event
Log.xes`, `Road_Traffic_Fine_Management_Process.xes`) and go through
`evaluation/run_semireal.py`'s enrichment, so they inherit its caveat: the
enabled sets there are produced by replaying per-group models, not observed.
