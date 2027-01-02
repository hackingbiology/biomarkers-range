#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Published methods that compare reference limits (package D of docs/PLAN.md).

Each function is one formula as its paper prints it. The paper, the place of
each formula and of each threshold, and the printed examples that the tests
reproduce are in method/partition/registry.json. No method here is approved:
a result is shown and decides nothing (DECISIONS D-9, FR-22).

Every function returns {"status", "reasons", "lower", "upper"} in the shape of
schema/statistical_run.schema.json. Numbers go in and come out as text or
Decimal, never as float. Nothing is estimated to fill a missing input: the
answer is then `not_applicable` with a reason.

Standard library only; no random number; no clock.
"""

import functools
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Context, Decimal, InvalidOperation, localcontext
from statistics import NormalDist

# Every constant of a formula, by method id. tests/test_methods.py fails when
# one differs from method/partition/registry.json, where its source is written.
THRESHOLDS = {
    "lahti-2002-distance": {
        "limit_in_sd": "1.96",
        "d_crit_nonpartitioning": "0.25",
        "d_crit_partitioning": "0.75",
        "sd_ratio_max": "1.5",
        "p_crit_nonpartitioning_percent": "3.2",
        "p_crit_partitioning_percent": "4.1",
    },
    "haeckel-2016-equivalence": {
        "width_in_sd": "3.92",
        "factor": "1.28",
        "cv_constant": "0.25",
        "sd_share_at_zero": "0.2",
    },
    "ifcc-2017-sdr-limit": {
        "width_in_sd": "3.92",
        "sdr_optimal": "0.125",
        "sdr_desirable": "0.25",
    },
    "ifcc-2017-sdr-anova": {
        "sdr_country_guide": "0.3",
    },
    "omuse-2020-bias-ratio": {
        "width_in_sd": "3.92",
        "br_threshold": "0.375",
    },
    "hba1c-master-equation": {
        "ngsp_slope": "0.09148",
        "ngsp_intercept": "2.152",
        "ifcc_slope": "10.93",
        "ifcc_intercept": "23.50",
        "ngsp_decimals": "1",
        "ifcc_decimals": "0",
    },
}

INPUTS_MISSING = "METHOD_INPUTS_MISSING"
FORMULA_NOT_DEFINED = "METHOD_FORMULA_NOT_DEFINED"
INPUT_INVALID = "METHOD_INPUT_INVALID"

_CONTEXT = Context(prec=40, rounding=ROUND_HALF_EVEN)
_PLACES = Decimal("0.000001")
_SCALES = ("identity", "log")


def _exact(function):
    """Run with a fixed decimal context, whatever the caller's context is."""
    @functools.wraps(function)
    def wrapper(*args, **kwargs):
        with localcontext(_CONTEXT):
            return function(*args, **kwargs)
    return wrapper


def _constant(method_id, name):
    return Decimal(THRESHOLDS[method_id][name])


def _number(value):
    """Decimal from text, integer or Decimal; None stays None; a float is refused."""
    if value is None:
        return None
    if isinstance(value, float):
        raise TypeError("a float is never a value: give text")
    return Decimal(str(value))


def _text(value, places=_PLACES):
    """Plain decimal text, six places, as the schema asks (no exponent)."""
    return format(value.quantize(places, rounding=ROUND_HALF_EVEN), "f")


def _result(status, reasons=(), lower=None, upper=None):
    return {"status": status, "reasons": list(reasons), "lower": lower, "upper": upper}


def _limit(statistic, value, threshold, verdict):
    return {
        "statistic": statistic,
        "value": None if value is None else _text(value),
        "threshold": None if threshold is None else _text(threshold),
        "verdict": verdict,
    }


def _bounds(interval):
    """(low, high) of an interval given as a mapping with `low` and `high`."""
    try:
        return _number(interval.get("low")), _number(interval.get("high"))
    except InvalidOperation:
        return "invalid", "invalid"


def is_central_95(interval):
    """True only when the source states the quantiles 0.025 and 0.975."""
    try:
        low, high = _number(interval.get("quantile_low")), _number(interval.get("quantile_high"))
    except InvalidOperation:
        return False
    return low == Decimal("0.025") and high == Decimal("0.975")


def _two_sided_central_95(*intervals):
    """None when every interval can enter a formula; else the result to return."""
    for interval in intervals:
        low, high = _bounds(interval)
        if "invalid" in (low, high):
            return _result("error", [INPUT_INVALID])
        if low is None or high is None or not is_central_95(interval):
            return _result("not_applicable", [INPUTS_MISSING])
        if low >= high:
            return _result("error", [INPUT_INVALID])
    return None


# --- Lahti et al. 2002: distances between reference limits -------------------

def _distance_verdict(distance):
    if distance < _constant("lahti-2002-distance", "d_crit_nonpartitioning"):
        return "pool"
    if distance < _constant("lahti-2002-distance", "d_crit_partitioning"):
        return "indeterminate"
    return "partition"


def _on_scale(value, scale):
    return value.ln() if scale == "log" else value


@_exact
def lahti_distance(a, b, scale, sd_a=None, sd_b=None):
    """D_L and D_U: the distance between the two lower and between the two upper
    limits, in standard deviations of the narrower distribution.

    `a` and `b` are mappings with `low`, `high`, `quantile_low`, `quantile_high`.
    `scale` is `identity` or `log` (natural logarithm): the paper asks that both
    distributions are Gaussian on the scale used.

    The standard deviations are `sd_a` and `sd_b` when the source gives them (on
    the same scale). When it does not, each is the width of the central 95%
    interval over 2 x 1.96, which is what the limits of a Gaussian distribution
    are by the paper's definition; without the stated quantiles 0.025 and 0.975
    the answer is `not_applicable`.

    As printed: a ratio of the standard deviations above 1.5 is itself a
    recommendation to partition, and the distances are then not judged.
    D below 0.25: pool; from 0.25 to below 0.75: marginal (`indeterminate`);
    0.75 or more: partition. A limit that one side does not give is not compared.
    """
    if scale not in _SCALES:
        return _result("error", [INPUT_INVALID])
    try:
        sds = [_number(sd_a), _number(sd_b)]
    except InvalidOperation:
        return _result("error", [INPUT_INVALID])
    limits = [_bounds(a), _bounds(b)]
    if any("invalid" in pair for pair in limits):
        return _result("error", [INPUT_INVALID])
    if None in sds:
        refused = _two_sided_central_95(a, b)
        if refused:
            return refused
    present = [value for pair in limits for value in pair if value is not None]
    if scale == "log" and any(value <= 0 for value in present):
        return _result("not_applicable", [FORMULA_NOT_DEFINED])
    limits = [tuple(None if v is None else _on_scale(v, scale) for v in pair) for pair in limits]
    if None in sds:
        width = 2 * _constant("lahti-2002-distance", "limit_in_sd")
        sds = [(high - low) / width for low, high in limits]
    if any(sd <= 0 for sd in sds):
        return _result("error", [INPUT_INVALID])
    ratio = max(sds) / min(sds)
    ratio_max = _constant("lahti-2002-distance", "sd_ratio_max")
    if ratio > ratio_max:
        both = _limit("R, the larger standard deviation over the smaller", ratio, ratio_max, "partition")
        return _result("completed", [], dict(both), dict(both))
    out = []
    for side, name in ((0, "D_L"), (1, "D_U")):
        first, second = limits[0][side], limits[1][side]
        if first is None or second is None:
            out.append(None)
            continue
        distance = abs(first - second) / min(sds)
        threshold = _constant("lahti-2002-distance", "d_crit_partitioning")
        out.append(_limit(f"{name}, in standard deviations of the narrower distribution, {scale} scale",
                          distance, threshold, _distance_verdict(distance)))
    if out == [None, None]:
        return _result("not_applicable", [INPUTS_MISSING])
    return _result("completed", [], out[0], out[1])


def _z(percent):
    return NormalDist().inv_cdf(percent / 100)


def lahti_critical_distance(percent, ratio, fixed="narrower"):
    """OUR computation, not a formula read in the paper: the distance between the
    limits of two Gaussian subgroups of equal weight at which `percent` of one
    subgroup lies outside the common limit (and 5 - percent of the other).

    It follows from the definitions of Lahti 2002: the limits are at 1.96 SD, the
    common limit leaves 2.5% of the two subgroups together outside, and the
    distance is measured in SD of the narrower subgroup. `ratio` is the larger SD
    over the smaller. `fixed` says which subgroup has the larger share outside:
    the narrower one (Appendix Fig. 1A of the paper) or the broader one (Fig. 1B).
    The paper prints the results for 3.2% and 4.1%; its Appendix equations are
    images that we could not read. Floating point, so two decimals are the claim.
    """
    z_more, z_less, z_limit = _z(percent), _z(5 - percent), _z(2.5)
    if fixed == "narrower":
        distance = z_more - ratio * z_less + (ratio - 1) * z_limit
    elif fixed == "broader":
        distance = ratio * z_more - z_less + (1 - ratio) * z_limit
    else:
        raise ValueError("fixed is narrower or broader")
    return Decimal(repr(distance)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_EVEN)


def gaussian_percent_outside(bias_in_sd):
    """OUR computation: the percentages of a Gaussian distribution outside its
    own 1.96 SD limits after it is moved by `bias_in_sd`. (smaller, larger)."""
    gaussian, limit = NormalDist(), 1.96
    smaller = 100 * gaussian.cdf(-limit - bias_in_sd)
    larger = 100 * gaussian.cdf(-limit + bias_in_sd)
    return tuple(Decimal(repr(p)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_EVEN) for p in (smaller, larger))


# --- Haeckel, Wosniok, Arzideh 2016: equivalence limits ----------------------

def _haeckel_permissible(low, high):
    """(CVE*, pD1, pD2) by equations 5, 8, 9, 10, 12, 3 and 4; None when the
    empirical CV is below the constant of equation 9 (the root is not defined)."""
    method = "haeckel-2016-equivalence"
    sd_ln = (high.ln() - low.ln()) / _constant(method, "width_in_sd")          # eq. 5
    cve = 100 * ((sd_ln * sd_ln).exp() - 1).sqrt()                              # eq. 8
    if cve < _constant(method, "cv_constant"):
        return cve, None, None
    pcva = (cve - _constant(method, "cv_constant")).sqrt()                      # eq. 9
    median = (low * high).sqrt()
    psa_median = pcva * Decimal("0.01") * median                                # eq. 10
    share = _constant(method, "sd_share_at_zero")

    def psa(x):                                                                 # eq. 12
        return (psa_median - share * psa_median) / median * x + share * psa_median

    factor = _constant(method, "factor")
    return cve, factor * psa(low), factor * psa(high)                           # eq. 3, 4


def _comparable(other, index):
    """The limit of `other` on one side, when it is the 2.5th or the 97.5th percentile."""
    name, quantile = (("low", "quantile_low"), ("high", "quantile_high"))[index]
    try:
        value, stated = _number(other.get(name)), _number(other.get(quantile))
    except InvalidOperation:
        return None
    return value if stated == (Decimal("0.025"), Decimal("0.975"))[index] else None


@_exact
def haeckel_equivalence(reference, other=None):
    """The permissible difference at each limit of `reference`, and whether the
    limits of `other` are within it. The model is the paper's: log-normal
    distribution, central 95% interval, no bias or the same bias on both sides.

    `reference` is procedure A of the paper (the established limits) and needs
    both limits. `other` may give one limit only: the other side is then null.
    Without `other` only the permissible differences are returned (`value` is
    null). A difference that does not exceed the permissible one is
    `within_margin`. The paper's formula has no value when the empirical CV is
    below 0.25: then `not_applicable`.
    """
    refused = _two_sided_central_95(reference)
    if refused:
        return refused
    low, high = _bounds(reference)
    if low <= 0:
        return _result("not_applicable", [FORMULA_NOT_DEFINED])
    _, pd_low, pd_high = _haeckel_permissible(low, high)
    if pd_low is None:
        return _result("not_applicable", [FORMULA_NOT_DEFINED])
    out = []
    for name, pd, index in (("RL1", pd_low, 0), ("RL2", pd_high, 1)):
        statistic = f"D at {name} against pD = 1.28 x psA at {name} of the reference"
        if other is None:
            out.append(_limit(statistic, None, pd, "not_applicable"))
            continue
        value = _comparable(other, index)
        if value is None:
            out.append(None)
            continue
        difference = abs((low, high)[index] - value)
        out.append(_limit(statistic, difference, pd, "within_margin" if difference <= pd else "outside_margin"))
    if out == [None, None]:
        return _result("not_applicable", [INPUTS_MISSING])
    return _result("completed", [], out[0], out[1])


@_exact
def haeckel_cve(low, high):
    """CVE*, the empirical biological CV in percent on the linear scale (eq. 8)."""
    return _text(_haeckel_permissible(_number(low), _number(high))[0])


# --- IFCC global study, part 1 (2017): SDR of a limit; SDR by ANOVA ----------

@_exact
def sdr_limit(se_limit, low, high, limit="lower"):
    """SDR_LL or SDR_UL: the standard error of a limit over (UL - LL) / 3.92.

    `se_limit` is the standard error that the source itself gives for the limit.
    It is never worked out here from a confidence interval. Without it the
    answer is `not_applicable`. At most 0.25 ("desirable" in the paper) is
    `within_margin`; the paper calls at most 0.125 "optimal".
    """
    method = "ifcc-2017-sdr-limit"
    if limit not in ("lower", "upper"):
        return _result("error", [INPUT_INVALID])
    try:
        se, low, high = _number(se_limit), _number(low), _number(high)
    except InvalidOperation:
        return _result("error", [INPUT_INVALID])
    if se is None or low is None or high is None:
        return _result("not_applicable", [INPUTS_MISSING])
    if low >= high or se < 0:
        return _result("error", [INPUT_INVALID])
    sdr = se / ((high - low) / _constant(method, "width_in_sd"))
    desirable = _constant(method, "sdr_desirable")
    name = "SDR_LL" if limit == "lower" else "SDR_UL"
    found = _limit(f"{name} = SE of the limit over (UL - LL) / 3.92", sdr, desirable,
                   "within_margin" if sdr <= desirable else "outside_margin")
    return _result("completed", [], found if limit == "lower" else None, found if limit == "upper" else None)


def sdr_nested_anova(a, b):
    """SDR between countries by (nested) ANOVA needs the values of single
    people. Two published intervals do not hold them: `not_applicable`.
    `a` and `b` are not read. The analysis itself is not written here
    (DECISIONS D-10)."""
    return _result("not_applicable", [INPUTS_MISSING])


# --- Omuse et al. 2020: bias ratio -------------------------------------------

def _ratio_verdict(ratio, threshold):
    """The paper says `> 0.375` in its text and `>= 0.375` in its figures."""
    if ratio == threshold:
        return "indeterminate"
    return "outside_margin" if ratio > threshold else "within_margin"


@_exact
def bias_ratio(subgroup, unsplit, other=None):
    """BR_LL and BR_UL: the difference between the limits of two subgroups over
    the SD of the unsplit interval of the same study, (UL - LL) / 3.92.

    The printed formula needs three intervals: `subgroup`, the `other` subgroup,
    and `unsplit` (all people together). Without one of them, or without central
    95% intervals, the answer is `not_applicable`. The absolute value is
    returned, as in the formula; the paper's table prints the sign.
    Above 0.375: `outside_margin`. Exactly 0.375: `indeterminate`, because the
    paper gives both `>` and `>=`. The bias ratio alone is not the paper's rule
    for partitioning, which also asks for SDR and for three reporting units.
    """
    if other is None or unsplit is None:
        return _result("not_applicable", [INPUTS_MISSING])
    refused = _two_sided_central_95(subgroup, other, unsplit)
    if refused:
        return refused
    method = "omuse-2020-bias-ratio"
    low, high = _bounds(unsplit)
    sd = (high - low) / _constant(method, "width_in_sd")
    threshold = _constant(method, "br_threshold")
    out = []
    for name, index in (("BR_LL", 0), ("BR_UL", 1)):
        ratio = abs(_bounds(subgroup)[index] - _bounds(other)[index]) / sd
        out.append(_limit(f"{name} = difference of the subgroup limits over (UL - LL) / 3.92 of the unsplit interval",
                          ratio, threshold, _ratio_verdict(ratio, threshold)))
    return _result("completed", [], out[0], out[1])


# --- HbA1c: master equation between the IFCC and the NGSP systems ------------

def _converted(value, slope, intercept, decimals):
    try:
        number = _number(value)
    except InvalidOperation:
        number = None
    if number is None or number < 0:
        return {**_result("error", [INPUT_INVALID]), "value": None}
    places = Decimal(1).scaleb(-int(decimals))
    result = (slope * number + intercept).quantize(places, rounding=ROUND_HALF_UP)
    return {**_result("completed"), "value": format(result, "f")}


@_exact
def hba1c_ngsp_from_ifcc(value):
    """NGSP % = 0.09148 x IFCC mmol/mol + 2.152, to one decimal.
    The result is under `value`; half is rounded up (the sources do not say)."""
    method = "hba1c-master-equation"
    return _converted(value, _constant(method, "ngsp_slope"), _constant(method, "ngsp_intercept"),
                      THRESHOLDS[method]["ngsp_decimals"])


@_exact
def hba1c_ifcc_from_ngsp(value):
    """IFCC mmol/mol = 10.93 x NGSP % - 23.50, with no decimal.
    The result is under `value`; half is rounded up (the sources do not say)."""
    method = "hba1c-master-equation"
    return _converted(value, _constant(method, "ifcc_slope"), -_constant(method, "ifcc_intercept"),
                      THRESHOLDS[method]["ifcc_decimals"])
