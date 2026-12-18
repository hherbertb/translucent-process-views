"""Can kappa recover anything on this log?  A necessary condition, not a sufficient one.

The method's premise is that the view-defining context is *hidden* -- redacted,
unavailable, or never recorded.  A criterion deciding whether kappa is applicable
must therefore be computable without it.  ``evaluation/check_overlap.py`` is not:
it takes ``--label role`` and measures contested traces against the true label,
which answers "did this log demonstrate the claim" after the fact, not "can it".

What *is* computable without the label is the thing kappa does:

    group the traces by their executed projection (the classical variant), and
    ask whether kappa assigns more than one identifier inside a group.

A classical variant that kappa splits is a place where the enabled activities
say something the activity names do not.  Two statistics follow:

``resolution`` (rho)
    Share of cases in a classical variant that kappa splits.  ``rho == 0`` means
    the enabled sets agree wherever execution agrees: there is nothing to
    recover that the activity names do not already give, and kappa can only
    reproduce or coarsen the variant partition.

``recurrence`` (s)
    Share of those cases whose identifier is backed by ``min_support`` cases in
    the whole log.  Support is global, not per variant: an identifier is shared
    across variants -- that is how kappa merges variants into a view -- so
    counting it per variant marks a log of nearly unique variants (``enterprise``,
    where kappa scores ARI 1.000) as unusable.

**What this test can and cannot do, measured rather than argued.**

``rho == 0`` is a sound veto: kappa provably cannot separate anything.

A high score promises *nothing*.  Road traffic is the counterexample, and it is
stark: rho 0.996, recurrence 1.000, mean group size 7134 -- the highest score of
any log measured -- and kappa recovers the hidden attribute at ARI 0.065.  The
enabled sets there carry a large, recurring, reproducible structure that is
simply not the context of interest.  No label-free statistic can tell the two
apart, because telling them apart is exactly what the missing label would do.

Why kappa loses that log is worth stating, since it is not noise and not absence
of signal.  ``vehicleClass`` is 97.74 % one value, so 99.97 % of all same-class
case pairs lie inside that one class; recovering it means keeping that class
intact and peeling off two small ones.  kappa instead cuts it 52.5 / 37.6,
because the local choice sets differ within it for reasons unrelated to vehicle
class.  kappa has no budget: it splits wherever the enabled sets differ, with no
criterion for whether a split is worth making.  A clustering method asked for
k = 3 is forced to spend its splits where they separate the most mass, which is
why trace2vec reaches 0.924 on the same log -- and that is a real separation, not
the degenerate one-big-cluster solution, which scores 0.003 here.

So read this module as a veto and a diagnostic, never as a licence.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Dict, List, Tuple

from tpv.log.types import TranslucentLog, executed_projection
from tpv.views.abstraction import kappa

#: An identifier must back this many cases to count as recurring.
DEFAULT_MIN_SUPPORT = 2

#: ``score`` at or above this is reported as applicable.
DEFAULT_MIN_SCORE = 0.05


@dataclass(frozen=True)
class VariantSplit:
    """One classical variant and the identifiers kappa gives its cases."""

    variant: Tuple[str, ...]
    cases: int
    identifiers: Counter  # canonical identifier string -> cases

    @property
    def n_identifiers(self) -> int:
        return len(self.identifiers)

    @property
    def is_split(self) -> bool:
        return self.n_identifiers > 1

    def recurring_cases(
        self,
        global_support: "Counter | None" = None,
        min_support: int = DEFAULT_MIN_SUPPORT,
    ) -> int:
        """Cases in this variant whose identifier recurs.

        Support is counted over the **whole log**, not inside this variant.  An
        identifier is a global object: the same one appears across many
        classical variants, which is precisely how kappa merges variants into a
        view.  Counting support per variant would mark a log whose variants are
        nearly all unique -- ``enterprise``, where kappa still scores ARI 1.000 --
        as unusable, because no identifier can repeat inside a variant seen once.
        """
        support = global_support if global_support is not None else self.identifiers
        return sum(n for ident, n in self.identifiers.items()
                   if support[ident] >= min_support)


@dataclass(frozen=True)
class Applicability:
    """The label-free verdict on a log."""

    cases: int
    variants: int
    split_variants: int
    cases_in_split: int
    recurring_cases: int
    min_support: int
    splits: Tuple[VariantSplit, ...]
    #: identifier -> cases backing it in the whole log
    support: Counter = None  # type: ignore[assignment]

    @property
    def resolution(self) -> float:
        """rho -- share of cases in a classical variant that kappa splits."""
        return self.cases_in_split / self.cases if self.cases else 0.0

    @property
    def recurrence(self) -> float:
        """s -- share of those cases whose identifier recurs."""
        return self.recurring_cases / self.cases_in_split if self.cases_in_split else 0.0

    @property
    def score(self) -> float:
        """rho * s -- share of cases both ambiguous and recurrently resolved."""
        return self.recurring_cases / self.cases if self.cases else 0.0

    @property
    def mean_group_size(self) -> float:
        """Mean cases backing each identifier that a split variant produces.

        Counted over the whole log, for the reason given in
        ``VariantSplit.recurring_cases``.
        """
        if self.support is None:
            return 0.0
        idents = {i for s in self.splits if s.is_split for i in s.identifiers}
        return (sum(self.support[i] for i in idents) / len(idents)) if idents else 0.0

    def verdict(self, min_score: float = DEFAULT_MIN_SCORE) -> str:
        """``NO SIGNAL`` is a veto; the others are diagnostics, not licences.

        There is deliberately no ``APPLICABLE``: road traffic scores higher here
        than any other log measured and recovers its hidden attribute at ARI
        0.065.  See the module docstring.
        """
        if self.resolution == 0.0:
            return "NO SIGNAL"
        if self.recurrence < 0.5:
            return "SHREDDED"
        if self.score < min_score:
            return "THIN"
        return "SPLITS RECUR"

    def explain(self, min_score: float = DEFAULT_MIN_SCORE) -> str:
        v = self.verdict(min_score)
        if v == "NO SIGNAL":
            return ("kappa never splits a classical variant on this log: wherever the "
                    "executed activities agree, the enabled activities agree too. There "
                    "is nothing for kappa to recover that the activity names do not "
                    "already say, so it can only reproduce or coarsen the variants.")
        if v == "SHREDDED":
            return (f"kappa splits {self.resolution:.1%} of the cases, but only "
                    f"{self.recurrence:.1%} of those land in an identifier backed by "
                    f"{self.min_support}+ cases (mean group size "
                    f"{self.mean_group_size:.2f}). The splits are near-unique per case, "
                    "which is what noise in the enabled sets looks like; no partition "
                    "estimated from them will be stable.")
        if v == "THIN":
            return (f"kappa splits {self.resolution:.1%} of the cases and the splits do "
                    f"recur ({self.recurrence:.1%} at {self.min_support}+ cases), but the "
                    f"resolved population is only {self.score:.1%} of the log -- enough to "
                    "see an effect, not enough to carry a claim.")
        return (f"{self.score:.1%} of the cases are execution-ambiguous and resolved by a "
                f"recurring identifier (rho {self.resolution:.1%}, s {self.recurrence:.1%}, "
                f"mean group size {self.mean_group_size:.2f}). There is reproducible "
                "structure in the enabled sets; whether it is the context you are after "
                "cannot be decided without the label -- on road traffic this same reading "
                "accompanies ARI 0.065.")


def variant_splits(log: TranslucentLog, loops: bool | str = False) -> List[VariantSplit]:
    """Per classical variant, the identifiers kappa assigns and their case counts."""
    by_variant: Dict[Tuple[str, ...], Counter] = defaultdict(Counter)
    for trace, multiplicity in log.variants.items():
        ident = kappa(trace, loops=loops).canonical_str()
        by_variant[executed_projection(trace)][ident] += multiplicity
    return [
        VariantSplit(variant=v, cases=sum(ids.values()), identifiers=ids)
        for v, ids in sorted(by_variant.items(), key=lambda kv: -sum(kv[1].values()))
    ]


def applicability(
    log: TranslucentLog,
    loops: bool | str = False,
    min_support: int = DEFAULT_MIN_SUPPORT,
) -> Applicability:
    """Label-free test of whether kappa can recover a hidden context on ``log``.

    Computes nothing from a ground-truth label, so it may be run on a log whose
    context has been redacted -- which is the setting the method assumes.
    """
    splits = variant_splits(log, loops=loops)
    split = [s for s in splits if s.is_split]
    global_support: Counter = Counter()
    for s in splits:
        global_support.update(s.identifiers)
    return Applicability(
        cases=sum(s.cases for s in splits),
        variants=len(splits),
        split_variants=len(split),
        cases_in_split=sum(s.cases for s in split),
        recurring_cases=sum(s.recurring_cases(global_support, min_support) for s in split),
        min_support=min_support,
        splits=tuple(splits),
        support=global_support,
    )


__all__ = [
    "Applicability",
    "VariantSplit",
    "applicability",
    "variant_splits",
    "DEFAULT_MIN_SUPPORT",
    "DEFAULT_MIN_SCORE",
]
