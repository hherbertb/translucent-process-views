# Odoo role-overlap experiment — results

Why: all three ICPM reviewers attacked the evaluation as circular (synthetic logs
built around κ) or artificial (public logs enriched by replay). The Odoo
simulation answers both — enabled sets come from Odoo's own state machine and
`res.groups` access rights — but the shipped scenarios gave every role a private
set of activities, so the executed sequence already identified the role and the
enabled activities had nothing to contribute.

`sim/p2p_shared.py` changes **only who acts**, at the one state where two roles
can do the same thing and still be told apart.

## The mechanism

`PurchaseToPay.rules` gates `Approve Order` on `purchase.group_purchase_manager`.
At state *to approve* on a purchase order:

| role | enabled set |
|---|---|
| buyer | `Cancel Order, Change Order` |
| manager | `Cancel Order, Change Order, `**`Approve Order`** |

So `Change Order` / `Cancel Order` performed there are the same executed activity
under two roles, separated only by what else was on offer. Orders are drawn above
the 5000 approval threshold so every case reaches that state.

Two placements were ruled out by the rules, not by preference:

- `Create Bill` needs `MOVE` create rights, which the buyer lacks — the server
  would refuse it.
- At *draft*/*sent* buyer and manager are **identical**; overlapping there would
  create shared activities with no discriminator and actively hurt.

## Results

Traces are handoff segments: maximal runs of consecutive events by one role.
Ground truth is the role; it is dropped before grouping.

### Whole log (`shared_n250`, 250 cases, 1392 segments)

| grouping | groups | ARI | NMI |
|---|---:|---:|---:|
| executed sequence (no enabled info) | 65 | 0.479 | 0.660 |
| κ / GUI (screen) | 57 | **0.544** | 0.706 |
| κ / backend, document scope | 65 | 0.521 | 0.691 |
| κ / backend, case scope | 78 | 0.475 | 0.641 |

For comparison, the earlier 40-case run (`shared_n40b`, 213 segments): baseline
0.530, κ/GUI 0.585, κ/document 0.542, κ/case 0.495. The ordering of the four
groupings is the same at both sizes.

### Contested traces only — identical executed sequence, >1 role

| run | segments | contested | baseline | κ/GUI | κ/doc | κ/case |
|---|---:|---:|---:|---:|---:|---:|
| n24 (truncated) | — | 8 | −0.149 | 0.401 | 0.401 | −0.149 |
| n40, seed 23 | 213 | 24 | −0.038 | 0.628 | 0.599 | 0.074 |
| n40b, seed 31 | 213 | 16 | 0.200 | 0.640 | 0.605 | 0.214 |
| n75, seed 31 (partial) | 407 | 47 | 0.027 | 0.581 | 0.569 | 0.099 |
| **n250, seed 31** | **1392** | **131** | **0.009** | **0.625** | **0.619** | **0.086** |

The last row is the one to quote: `shared_n250`, 250 of 250 cases, no aborted
case and no caught exception, the first run to clear the **PASS** bar of
`check_overlap.py` (≥ 100 contested). Whole log: baseline 0.479, κ/GUI
**0.544**, κ/document 0.521, κ/case 0.475.

Across five independent runs the gain on contested traces is 0.40–0.64. The
baseline's absolute value is noise at small sample sizes — it scatters between
−0.149 and 0.200 at 8–24 contested traces — and converges to zero as the sample
grows: 0.027 at 47 contested, **0.009 at 131**. That is what a baseline with no
information to work with should do, and it is now measured rather than argued.

The three contested sequences and how the roles split within them:

| executed sequence | traces | buyer | manager |
|---|---:|---:|---:|
| `Change Order` | 84 | 35 | 49 |
| `Cancel Order` | 33 | 19 | 14 |
| `Change Order -> Change Order` | 14 | 4 | 10 |

Each is genuinely ambiguous — neither role dominates — so the baseline cannot do
better than chance on any of them, and κ's 0.625 comes entirely from what else
was on offer at those moments.

Where the executed sequence cannot separate the roles, the enabled activities do.

### Before the intervention, for comparison

On the shipped `purchase_to_pay` log κ **lost** to the blind baseline:

| grouping | ARI |
|---|---:|
| executed sequence | 0.679 |
| κ / GUI | 0.695 |
| κ / backend, document | 0.665 |
| κ / backend, case | 0.608 |

### The negative control (`o2c_shared`, 250 cases, 1073 segments)

`p2p_shared` places the overlap where the roles' *access rights* differ.
`o2c_shared` places it where they do not: the sales roles hold identical rights
on every document of order-to-cash and differ only in who acts by convention.
κ must therefore score at the blind baseline, and a method that scored above it
would be fitting noise.

| grouping | groups | ARI | NMI |
|---|---:|---:|---:|
| executed sequence (no enabled info) | 109 | 0.193 | 0.494 |
| κ / GUI (screen) | 103 | 0.193 | 0.495 |
| κ / backend, document scope | 103 | 0.193 | 0.495 |
| κ / backend, case scope | 150 | 0.111 | 0.422 |

Contested traces only, **248 of 1073 (23.1 %)**:

| grouping | ARI on contested |
|---|---:|
| executed sequence (no enabled info) | 0.197 |
| κ / GUI | 0.197 |
| κ / backend, document | 0.197 |
| κ / backend, case | 0.160 |

κ lands on the blind baseline to three decimals. Where the roles differ only by
convention, the enabled sets carry no information about which of them acted, and
κ neither gains nor loses by reading them.

### The dissociation, stated as a gain

The statistic that compares across scenarios is the **gain over the blind
baseline** on contested traces, not κ's absolute ARI -- the absolute depends on
how the contested sequences happen to split between roles, which differs per
scenario:

| scenario | overlap | contested | baseline | κ / GUI | gain |
|---|---|---:|---:|---:|---:|
| `p2p_shared` | rights-gated (`purchase.group_purchase_manager`) | 131 | 0.009 | 0.625 | **+0.616** |
| `o2c_shared` | convention only (identical rights) | 248 | 0.197 | 0.197 | **0.000** |

Both at 250 cases, same seed, same settings; the control is the better-sampled
of the two. The gain appears exactly where the roles differ in access rights and
is absent where they differ by habit, which is the property κ claims and not a
property of a scenario written to produce a number.

**Correction to the 40-case reading of this control.** At 40 cases κ scored
0.000 on the control's 16 contested traces, which was reported as "exactly
zero". That held only because the control's *baseline* also sat near zero at
that size. At 250 cases the baseline is 0.197 and κ matches it: the claim that
survives the larger sample is zero **gain**, not a zero score. Quote the gain.

Which placements in order-to-cash were ruled out, and why, is in the docstring of
`simulation/sim/o2c_shared.py`; the short version is that `sales` and
`sales_manager` are indistinguishable on every document of the process, and the
one role whose rights do differ (`warehouse`) is refused the sales-order *screen*
by the web client although the server accepts its writes.

## Findings

1. **Document scope is the right semantics for "enabled".** Case scope sits at or
   near the blind baseline in every run. Unioning over the case's documents
   inflates every local choice set and erases the discriminator. This agrees with
   the screenshot motivation, so the empirical and the conceptual argument point
   the same way.
2. **Tickets cannot serve this experiment.** `tickets.rules()` derives the enabled
   set from `can_write` plus ticket state only, so any two internal roles who can
   write a ticket get identical sets. Agent/specialist/lead are indistinguishable
   by construction; no group change fixes it.
3. **GUI noise is two-sided.** Earlier runs showed only over-reporting (screen
   offers what the server refuses). Seed 23 surfaced 11 **backend-only** events —
   server allows, screen does not show — all buyer, all at *to approve*. Cause:
   `rules` grants `Approve Order` to any writer once `amount_total` drops below
   the double-validation amount, and edit factors below 1 shrank orders under it.
   Fixed by requiring factors > 1; the anomaly disappears.

## Limitation to state in the paper

Contested traces are 9–11 % of the log, against the ≥99 % the paper reports for
hospital billing and road traffic. p2p cannot close that gap: most purchase steps
are legitimately role-private and buyer/manager differ at exactly one state. The
Odoo claim should therefore be carried by the contested-only number — *where
execution is ambiguous, enabled activities resolve it* — not by a whole-log ARI.
What the 250-case run settles is the *sample*, not the fraction: 131 contested
traces is enough to quote, where 16 was not.

## Reproducing

```bash
# in simulation/ , Docker running
.venv\Scripts\python -m sim.bootstrap
SIM_TIMEOUT_MS=60000 .venv\Scripts\python -m sim.run --scenario p2p_shared \
    --cases 250 --seed 31 --concurrency 4 --think-scale 0 --out output/shared_n250b
```

```bash
# in translucent_process_views/
venv\Scripts\python evaluation\check_overlap.py    <events.csv> --unit segment
venv\Scripts\python evaluation\compare_channels.py <events.csv> --unit segment
```

`check_overlap.py` gates on a contested *count* (PASS >= 100, THIN >= 30) rather
than the >= 50 % fraction placeholder, because the fraction is the wrong bar for
a generated log and the contested ARI is what needs the sample. Under that gate
both 40-case runs FAIL (big enough to see the effect, too small to quote) and
the 75-case partial reaches THIN. The completed 250-case run reaches **PASS** at
131 contested segments, and is banked as `evaluation/odoo/shared_n250/`.

Two earlier attempts at 250 cases failed for host reasons, not Odoo, and both
are worth knowing about when reproducing: the first lost every browser at once
after 75 cases (178 Playwright `TargetClosedError`, host out of memory), the
second could not load the login page inside Playwright's 20 s default while the
host sat at 100 % CPU with 0.3 GB free -- Odoo serves that same page in 0.04 s
on an idle host. The timeout is now `SIM_TIMEOUT_MS` (default unchanged at
20000). Run this on a quiet machine.
