"""Tests for the label-free applicability diagnostic.

The important tests here are the ones that keep the module from overclaiming:
``rho == 0`` must veto, and a high score must *not* be reported as a licence,
because road traffic scores at the top of the range and recovers nothing.
"""

from __future__ import annotations

import pytest

from tpv.log.synth import (
    enterprise_log,
    helpdesk_gt,
    loop_process_gt,
    running_example_log,
)
from tpv.log.types import TranslucentLog
from tpv.views.applicability import (
    DEFAULT_MIN_SUPPORT,
    applicability,
    variant_splits,
)


def _log(traces) -> TranslucentLog:
    return TranslucentLog.from_traces(traces)


# --------------------------------------------------------------------------- #
# the veto
# --------------------------------------------------------------------------- #
def test_identical_enabled_sets_give_no_signal():
    """Same execution, same enabled sets -> nothing for kappa to recover."""
    trace = (("a", frozenset({"a", "b"})), ("b", frozenset({"b"})))
    a = applicability(_log([trace] * 10))
    assert a.resolution == 0.0
    assert a.score == 0.0
    assert a.verdict() == "NO SIGNAL"
    assert "nothing for kappa to recover" in a.explain()


def test_loop_log_has_no_hidden_context_to_find():
    """The rework-loop log differs only in iteration count, not in context."""
    log, _, _ = loop_process_gt(n_cases=200, seed=1)
    assert applicability(log).verdict() == "NO SIGNAL"


def test_split_variant_is_detected():
    """One executed sequence, two different local choice sets."""
    v1 = (("a", frozenset({"a", "b"})), ("c", frozenset({"c"})))
    v2 = (("a", frozenset({"a", "d"})), ("c", frozenset({"c"})))
    a = applicability(_log([v1] * 5 + [v2] * 5))
    assert a.variants == 1
    assert a.split_variants == 1
    assert a.resolution == 1.0
    assert a.recurrence == 1.0
    assert a.verdict() == "SPLITS RECUR"


# --------------------------------------------------------------------------- #
# the anti-overclaim guards
# --------------------------------------------------------------------------- #
def test_no_verdict_promises_applicability():
    """No verdict may read as a licence -- road traffic tops the score at ARI 0.065."""
    log, _, _ = running_example_log()
    a = applicability(log)
    assert a.score > 0.5
    assert a.verdict() == "SPLITS RECUR"
    assert "APPLICABLE" not in a.verdict()
    # the explanation must carry the caveat, not just the number
    assert "cannot be decided without the label" in a.explain()


def test_support_is_global_not_per_variant():
    """Identifiers recur *across* variants; per-variant support is the wrong count.

    Two executed orders of the same parallel block, ``a,b,c`` and ``b,a,c``, both
    map to ``seq(and(a, b), c)`` -- this is the mechanism by which kappa merges
    variants.  Each order is also seen once without the mutual enablement, which
    splits both variants.  The shared identifier backs two cases in the log and
    one case inside each variant, so per-variant counting reports 0.0 where the
    correct answer is 0.5.
    """
    F = frozenset
    par_abc = (("a", F({"a", "b"})), ("b", F({"b", "c"})), ("c", F({"c"})))
    par_bac = (("b", F({"a", "b"})), ("a", F({"a", "c"})), ("c", F({"c"})))
    ser_abc = (("a", F({"a"})), ("b", F({"b"})), ("c", F({"c"})))
    ser_bac = (("b", F({"b"})), ("a", F({"a"})), ("c", F({"c"})))
    a = applicability(_log([par_abc, par_bac, ser_abc, ser_bac]))
    assert a.variants == 2
    assert a.split_variants == 2
    assert a.support["seq(and(a, b), c)"] == 2
    assert a.recurrence == pytest.approx(0.5), "per-variant support would give 0.0"


def test_enterprise_log_is_not_called_shredded():
    """Regression: kappa scores ARI 1.000 on `enterprise`, so it must not be vetoed.

    This log has many near-unique variants; an earlier version of the module
    counted identifier support per variant and reported SHREDDED.
    """
    log, _, _ = enterprise_log()
    a = applicability(log)
    assert a.recurrence == 1.0
    assert a.verdict() != "SHREDDED"


# --------------------------------------------------------------------------- #
# noise
# --------------------------------------------------------------------------- #
def test_noise_shrinks_group_size_not_resolution():
    """Noise *raises* rho and collapses group size -- rho alone cannot see it."""
    clean, _, _ = helpdesk_gt(seed=1, noise=0.0)
    noisy, _, _ = helpdesk_gt(seed=1, noise=0.4)
    a_clean, a_noisy = applicability(clean), applicability(noisy)
    assert a_noisy.resolution >= a_clean.resolution
    assert a_noisy.mean_group_size < a_clean.mean_group_size / 10


def test_min_support_threshold_is_respected():
    v1 = (("a", frozenset({"a", "b"})), ("c", frozenset({"c"})))
    v2 = (("a", frozenset({"a", "d"})), ("c", frozenset({"c"})))
    log = _log([v1] * 5 + [v2])
    assert applicability(log, min_support=2).recurrence == pytest.approx(5 / 6)
    assert applicability(log, min_support=6).recurrence == 0.0


# --------------------------------------------------------------------------- #
# mechanics
# --------------------------------------------------------------------------- #
def test_variant_splits_cover_every_case():
    log, _, _ = running_example_log()
    splits = variant_splits(log)
    assert sum(s.cases for s in splits) == log.n_cases
    assert all(sum(s.identifiers.values()) == s.cases for s in splits)


def test_empty_log_does_not_divide_by_zero():
    a = applicability(TranslucentLog())
    assert (a.resolution, a.recurrence, a.score, a.mean_group_size) == (0.0, 0.0, 0.0, 0.0)
    assert a.verdict() == "NO SIGNAL"


def test_loops_flag_is_threaded_through():
    """Folding changes the identifiers, so it may change the split structure."""
    log, _, _ = loop_process_gt(n_cases=120, seed=1)
    for mode in (False, True, "enabled"):
        a = applicability(log, loops=mode)
        assert 0.0 <= a.score <= 1.0
        assert a.cases == log.n_cases


def test_default_min_support_is_two():
    assert DEFAULT_MIN_SUPPORT == 2
