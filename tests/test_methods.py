# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""FR-20 to FR-22, O7: the published methods give their printed numbers.

The printed numbers are in method/partition/registry.json, each with the place
where we read it. Only an example with `read_by_us` true is used. Every other
datum here is invented and looks invented ("Marker B", "Standard A").
Each test has a changed copy of its data that makes the same check fail.
"""

import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import brlib  # noqa: E402
import compare  # noqa: E402
import methods  # noqa: E402

REGISTRY = compare.read_registry()
Q = {"quantile_low": "0.025", "quantile_high": "0.975"}


def rounded(value, decimals):
    """Half up to the decimals that the source prints."""
    return format(Decimal(str(value)).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP), "f")


def absolute(text):
    return text.lstrip("-")


def computed(example):
    """What our code gives for the input of an example, in the shape of its `expected`."""
    function, given, decimals = example["function"], example["input"], example.get("decimals")
    if function == "lahti_distance":
        result = methods.lahti_distance(given["a"], given["b"], given["scale"], given.get("sd_a"), given.get("sd_b"))
        return rounded(result[given["limit"]]["value"], decimals)
    if function == "lahti_critical_distance":
        found = [methods.lahti_critical_distance(float(given["percent"]), float(r), given["fixed"]) for r in given["ratios"]]
        return rounded(sum(found) / len(found), decimals)
    if function == "gaussian_percent_outside":
        return [rounded(p, decimals) for p in methods.gaussian_percent_outside(float(given["bias_in_sd"]))]
    if function == "haeckel_cve":
        return rounded(methods.haeckel_cve(given["low"], given["high"]), decimals)
    if function == "haeckel_equivalence":
        result = methods.haeckel_equivalence(given["reference"], given.get("other"))
        if "upper_verdict" in example["expected"]:
            return {"upper_verdict": result["upper"]["verdict"]}
        return {side: rounded(result[side]["threshold"], decimals) for side in example["expected"]}
    if function == "bias_ratio":
        result = methods.bias_ratio(given["subgroup"], given["unsplit"], given["other"])
        return {side: rounded(result[side]["value"], decimals) for side in ("lower", "upper")}
    if function in ("hba1c_ngsp_from_ifcc", "hba1c_ifcc_from_ngsp"):
        return getattr(methods, function)(given["value"])["value"]
    raise ValueError(f"no such function: {function}")


def printed(example, key="expected"):
    """The printed number; the sign of a bias ratio is dropped (the formula is an absolute value)."""
    expected = example[key]
    if example["function"] == "bias_ratio":
        return {side: absolute(value) for side, value in expected.items()}
    return expected


def check_example(example):
    """Messages; empty when our code gives the printed number. Refuses what we did not read."""
    if example.get("read_by_us") is not True:
        raise ValueError("an example that we did not read cannot be used in a test")
    ours = computed(example)
    return [] if ours == printed(example) else [f"{example['where']}: printed {example['expected']}, ours {ours}"]


def changed(expected):
    """Another printed number of the same shape, to prove that a check can fail."""
    if isinstance(expected, dict):
        first = sorted(expected)[0]
        return {**expected, first: changed(expected[first])}
    if isinstance(expected, list):
        return [changed(expected[0])] + expected[1:]
    if expected in ("within_margin", "outside_margin"):
        return "outside_margin" if expected == "within_margin" else "within_margin"
    return expected[:-1] + ("1" if expected[-1] != "1" else "2")


def read_examples():
    return [(method["id"], example) for method in REGISTRY for example in method["examples"] if example["read_by_us"] is True]


class RegistryRules(unittest.TestCase):
    def test_registry_keeps_its_rules(self):
        self.assertEqual(compare.registry_problems(REGISTRY), [])
        self.assertEqual(len(REGISTRY), 6)

    def test_no_method_is_approved(self):
        # FR-22
        self.assertTrue(all(method["approved"] is False for method in REGISTRY))
        broken = copy.deepcopy(REGISTRY)
        broken[0]["approved"] = True
        self.assertTrue(any("approved" in message for message in compare.registry_problems(broken)))

    def test_thresholds_of_code_and_registry_are_the_same(self):
        self.assertEqual(sorted(methods.THRESHOLDS), sorted(method["id"] for method in REGISTRY))
        broken = copy.deepcopy(REGISTRY)
        broken[0]["thresholds"][0]["value"] = "0.26"
        self.assertTrue(any("differ" in message for message in compare.registry_problems(broken)))

    def test_every_threshold_and_example_has_its_place(self):
        for method in REGISTRY:
            for item in method["thresholds"] + method["examples"]:
                self.assertTrue(item["where"].strip(), method["id"])
                self.assertTrue(item["source_doi"] or item.get("source_url"), f"{method['id']}: {item['where']}")
        broken = copy.deepcopy(REGISTRY)
        del broken[1]["thresholds"][0]["where"]
        self.assertTrue(any("no where" in message for message in compare.registry_problems(broken)))

    def test_reproduced_means_a_read_example_and_else_a_reason(self):
        states = {method["id"]: method["reproduced"] for method in REGISTRY}
        self.assertEqual(states, {
            "lahti-2002-distance": True, "haeckel-2016-equivalence": True, "omuse-2020-bias-ratio": True,
            "hba1c-master-equation": True, "ifcc-2017-sdr-limit": False, "ifcc-2017-sdr-anova": False})
        broken = copy.deepcopy(REGISTRY)
        for example in broken[1]["examples"]:
            example["read_by_us"] = False
        self.assertTrue(any("reproduced without" in message for message in compare.registry_problems(broken)))
        broken = copy.deepcopy(REGISTRY)
        del broken[2]["not_reproduced_reason"]
        self.assertTrue(any("no written reason" in message for message in compare.registry_problems(broken)))

    def test_a_method_that_compare_does_not_run_is_found(self):
        broken = copy.deepcopy(REGISTRY) + [{**copy.deepcopy(REGISTRY[3]), "id": "method-z-0000"}]
        self.assertTrue(any("method-z-0000" in message for message in compare.problems([], broken)))
        self.assertEqual(compare.problems([], REGISTRY), [])


class PrintedExamples(unittest.TestCase):
    def test_each_example_that_we_read_gives_its_printed_number(self):
        # O7
        examples = read_examples()
        self.assertEqual(len(examples), 56)
        for method_id, example in examples:
            with self.subTest(method=method_id, where=example["where"]):
                self.assertEqual(check_example(example), [])

    def test_each_reproduced_method_has_examples(self):
        with_examples = {method_id for method_id, _ in read_examples()}
        for method in REGISTRY:
            self.assertEqual(method["reproduced"], method["id"] in with_examples, method["id"])

    def test_a_changed_printed_number_fails(self):
        for method_id, example in read_examples():
            with self.subTest(method=method_id, where=example["where"]):
                broken = {**example, "expected": changed(example["expected"])}
                self.assertNotEqual(check_example(broken), [])

    def test_an_example_that_we_did_not_read_is_refused(self):
        _, example = read_examples()[0]
        with self.assertRaises(ValueError):
            check_example({**example, "read_by_us": False})

    def test_recorded_differences_are_what_our_code_gives(self):
        differences = [d for method in REGISTRY for d in method.get("differences", [])]
        self.assertEqual(len(differences), 5)
        for difference in differences:
            with self.subTest(where=difference["where"]):
                ours = computed({**difference, "expected": difference["printed"]})
                self.assertEqual(ours, difference["ours"])
                self.assertNotEqual(ours, printed(difference, "printed"))

    def test_no_printed_hba1c_value_is_a_rounded_half(self):
        # the registry says so; a half would make the result depend on our choice of rounding
        slope, intercept = Decimal("0.09148"), Decimal("2.152")
        for _, example in read_examples():
            value = Decimal(example["input"].get("value", "0")) if isinstance(example["input"], dict) else None
            if example["function"] == "hba1c_ngsp_from_ifcc":
                self.assertNotEqual((slope * value + intercept) * 10 % 1, Decimal("0.5"))
            if example["function"] == "hba1c_ifcc_from_ngsp":
                self.assertNotEqual((Decimal("10.93") * value - Decimal("23.50")) % 1, Decimal("0.5"))
        self.assertEqual(methods.hba1c_ifcc_from_ngsp("5.0")["value"], "31")
        self.assertEqual(methods.hba1c_ifcc_from_ngsp("2.196")["value"], "1")  # 0.50228: above the half


class Lahti(unittest.TestCase):
    def call(self, low_b, high_b, scale="identity", **more):
        a = {"low": "0", "high": "3.92", **Q}
        return methods.lahti_distance(a, {"low": low_b, "high": high_b, **Q, **more}, scale)

    def test_the_inequalities_as_printed(self):
        # both standard deviations are 1, so D is the difference of the limits
        self.assertEqual(self.call("0.2499", "4.1699")["lower"]["verdict"], "pool")
        self.assertEqual(self.call("0.25", "4.17")["lower"]["verdict"], "indeterminate")
        self.assertEqual(self.call("0.7499", "4.6699")["upper"]["verdict"], "indeterminate")
        self.assertEqual(self.call("0.75", "4.67")["upper"]["verdict"], "partition")
        self.assertEqual(self.call("0.75", "4.67")["lower"]["value"], "0.750000")

    def test_lower_and_upper_are_judged_apart(self):
        result = self.call("0.1", "4.8")  # sd 1.199: ratio below 1.5
        self.assertEqual((result["lower"]["verdict"], result["upper"]["verdict"]), ("pool", "partition"))

    def test_sd_ratio_above_the_limit_is_partition_and_the_limit_itself_is_not(self):
        at_limit = self.call("0", "5.88")
        self.assertIn("D_L", at_limit["lower"]["statistic"])
        above = self.call("0", "5.89")
        self.assertEqual(above["status"], "completed")
        self.assertTrue(above["lower"]["statistic"].startswith("R,"))
        self.assertEqual((above["lower"]["verdict"], above["upper"]["verdict"]), ("partition", "partition"))
        self.assertEqual(above["lower"]["threshold"], "1.500000")

    def test_not_applicable_without_a_central_95_interval(self):
        for more in ({"quantile_low": "0.05"}, {"quantile_high": None}, {"quantile_low": None, "quantile_high": None}):
            result = self.call("0.1", "4.0", **more)
            self.assertEqual((result["status"], result["reasons"], result["lower"]), ("not_applicable", ["METHOD_INPUTS_MISSING"], None))
        self.assertEqual(self.call("0.1", "4.0")["status"], "completed")

    def test_a_missing_bound_is_not_zero(self):
        result = methods.lahti_distance({"low": None, "high": "3.92", **Q}, {"low": "0", "high": "3.92", **Q}, "identity")
        self.assertEqual((result["status"], result["reasons"]), ("not_applicable", ["METHOD_INPUTS_MISSING"]))

    def test_log_scale(self):
        a, b = {"low": "10", "high": "20", **Q}, {"low": "11", "high": "23", **Q}
        log, plain = methods.lahti_distance(a, b, "log"), methods.lahti_distance(a, b, "identity")
        self.assertEqual(log["lower"]["value"], "0.539014")
        self.assertNotEqual(log["lower"]["value"], plain["lower"]["value"])
        zero = methods.lahti_distance({"low": "0", "high": "20", **Q}, b, "log")
        self.assertEqual((zero["status"], zero["reasons"]), ("not_applicable", ["METHOD_FORMULA_NOT_DEFINED"]))

    def test_wrong_inputs_are_errors_and_a_float_is_refused(self):
        self.assertEqual(methods.lahti_distance({"low": "1", "high": "2", **Q}, {"low": "1", "high": "2", **Q}, "cube")["status"], "error")
        self.assertEqual(self.call("5", "4")["status"], "error")
        with self.assertRaises(TypeError):
            self.call(0.1, "4.0")

    def test_given_standard_deviations_are_used(self):
        narrow = methods.lahti_distance({"low": "1"}, {"low": "2"}, "identity", "2", "2.5")
        self.assertEqual(narrow["lower"]["value"], "0.500000")
        self.assertIsNone(narrow["upper"])
        ratio = methods.lahti_distance({"low": "1"}, {"low": "2"}, "identity", "2", "4")
        self.assertEqual((ratio["lower"]["value"], ratio["lower"]["verdict"]), ("2.000000", "partition"))


class Haeckel(unittest.TestCase):
    def test_guard_when_the_cv_is_below_the_constant(self):
        # DECISIONS E-11: the root of a negative number
        narrow = methods.haeckel_equivalence({"low": "139.9", "high": "140.1", **Q})
        self.assertEqual((narrow["status"], narrow["reasons"]), ("not_applicable", ["METHOD_FORMULA_NOT_DEFINED"]))
        self.assertLess(Decimal(methods.haeckel_cve("139.9", "140.1")), Decimal("0.25"))
        self.assertEqual(methods.haeckel_equivalence({"low": "135", "high": "145", **Q})["status"], "completed")

    def test_each_limit_has_its_own_margin_and_the_reference_matters(self):
        a, b = {"low": "10", "high": "35", **Q}, {"low": "11", "high": "39", **Q}
        forward, back = methods.haeckel_equivalence(a, b), methods.haeckel_equivalence(b, a)
        self.assertEqual((forward["lower"]["verdict"], forward["upper"]["verdict"]), ("outside_margin", "outside_margin"))
        self.assertLess(Decimal(forward["lower"]["threshold"]), Decimal(forward["upper"]["threshold"]))
        self.assertNotEqual(forward["upper"]["threshold"], back["upper"]["threshold"])
        self.assertEqual(forward["upper"]["value"], back["upper"]["value"])
        close = methods.haeckel_equivalence(a, {"low": "10.5", "high": "36", **Q})
        self.assertEqual((close["lower"]["verdict"], close["upper"]["verdict"]), ("within_margin", "within_margin"))

    def test_not_applicable_without_what_the_formula_needs(self):
        for reference in ({"low": "10", "high": "35"}, {"low": None, "high": "35", **Q}, {"low": "10", "high": "35", "quantile_low": "0.05", "quantile_high": "0.95"}):
            result = methods.haeckel_equivalence(reference, {"low": "11", "high": "36", **Q})
            self.assertEqual((result["status"], result["reasons"]), ("not_applicable", ["METHOD_INPUTS_MISSING"]))
        other_without_quantiles = methods.haeckel_equivalence({"low": "10", "high": "35", **Q}, {"low": "11", "high": "36"})
        self.assertEqual(other_without_quantiles["status"], "not_applicable")
        zero = methods.haeckel_equivalence({"low": "0", "high": "35", **Q}, {"low": "1", "high": "36", **Q})
        self.assertEqual(zero["reasons"], ["METHOD_FORMULA_NOT_DEFINED"])


class StandardDeviationRatios(unittest.TestCase):
    def test_sdr_of_a_limit(self):
        self.assertEqual(methods.sdr_limit("0.5", "10", "20")["lower"]["value"], "0.196000")
        at = methods.sdr_limit("1", "0", "15.68", limit="upper")
        self.assertEqual((at["upper"]["value"], at["upper"]["verdict"], at["lower"]), ("0.250000", "within_margin", None))
        self.assertEqual(methods.sdr_limit("1.01", "0", "15.68")["lower"]["verdict"], "outside_margin")

    def test_sdr_of_a_limit_needs_the_standard_error(self):
        # FR-21: nothing is estimated to fill the gap
        missing = methods.sdr_limit(None, "10", "20")
        self.assertEqual((missing["status"], missing["reasons"]), ("not_applicable", ["METHOD_INPUTS_MISSING"]))
        self.assertEqual(methods.sdr_limit("0.5", "20", "10")["status"], "error")

    def test_sdr_by_nested_anova_on_two_published_intervals(self):
        # FR-21, as written in REQUIREMENTS
        result = methods.sdr_nested_anova({"low": "10", "high": "20", **Q}, {"low": "11", "high": "21", **Q})
        self.assertEqual(result, {"status": "not_applicable", "reasons": ["METHOD_INPUTS_MISSING"], "lower": None, "upper": None})


class BiasRatio(unittest.TestCase):
    unsplit = {"low": "0", "high": "3.92", **Q}  # SD of the interval is 1

    def sub(self, low, high):
        return {"low": low, "high": high, **Q}

    def test_needs_both_subgroups_and_the_unsplit_interval(self):
        for call in (methods.bias_ratio(self.sub("1", "3"), self.unsplit), methods.bias_ratio(self.sub("1", "3"), None, self.sub("1", "4"))):
            self.assertEqual((call["status"], call["reasons"]), ("not_applicable", ["METHOD_INPUTS_MISSING"]))
        no_quantiles = methods.bias_ratio(self.sub("1", "3"), {"low": "0", "high": "3.92"}, self.sub("1", "4"))
        self.assertEqual(no_quantiles["status"], "not_applicable")

    def test_threshold_and_the_value_on_which_the_paper_disagrees_with_itself(self):
        result = methods.bias_ratio(self.sub("1", "3"), self.unsplit, self.sub("1.375", "3.376"))
        self.assertEqual((result["lower"]["value"], result["lower"]["verdict"]), ("0.375000", "indeterminate"))
        self.assertEqual((result["upper"]["value"], result["upper"]["verdict"]), ("0.376000", "outside_margin"))
        below = methods.bias_ratio(self.sub("1", "3"), self.unsplit, self.sub("0.626", "3"))
        self.assertEqual((below["lower"]["verdict"], below["upper"]["verdict"]), ("within_margin", "within_margin"))

    def test_the_unsplit_interval_is_the_scale(self):
        wide = methods.bias_ratio(self.sub("1", "3"), {"low": "0", "high": "7.84", **Q}, self.sub("2", "3"))
        self.assertEqual(wide["lower"]["value"], "0.500000")


class HbA1c(unittest.TestCase):
    def test_wrong_value(self):
        for value in ("-1", "many", None):
            self.assertEqual(methods.hba1c_ngsp_from_ifcc(value)["status"], "error")
        self.assertEqual(methods.hba1c_ngsp_from_ifcc("42")["status"], "completed")

    def test_stated_decimals(self):
        self.assertEqual(methods.hba1c_ngsp_from_ifcc("48")["value"], "6.5")    # 6.54304
        self.assertEqual(methods.hba1c_ifcc_from_ngsp("6.5")["value"], "48")    # 47.545


# --- compare.py on invented data ---------------------------------------------

TEMPLATE = json.loads((ROOT / "schema" / "examples" / "evidence.example.json").read_text(encoding="utf-8"))
SOURCE = json.loads((ROOT / "schema" / "examples" / "source.example.json").read_text(encoding="utf-8"))
SHA = "d" * 64


def row(source, low, high, **changes):
    """An invented reference interval of Marker B, women 18 to 65 years, of an invented standard."""
    found = copy.deepcopy(TEMPLATE)
    found.update({"id": f"marker-b.{source}.ri.women-18-65", "source_id": source, "low": low, "high": high})
    found.update(changes)
    return found


def source(name, cluster):
    return {**copy.deepcopy(SOURCE), "id": name, "independence_cluster": cluster}


SOURCES = [source("standard-a-0000", "cluster-a"), source("standard-c-0000", "cluster-c"), source("standard-e-0000", "cluster-a")]
A = row("standard-a-0000", "10.0", "20.0")
C = row("standard-c-0000", "11.0", "23.0")


def runs_of(evidence, sources=None):
    return compare.compare(evidence, sources or SOURCES, REGISTRY, SHA)


def age(start, end, start_in=True, end_in=False, unit="years"):
    return {"state": "stated", "from": start, "from_included": start_in, "to": end, "to_included": end_in, "unit": unit}


class ComparePairs(unittest.TestCase):
    def test_a_pair_gives_a_run_of_every_pair_method_and_each_is_valid(self):
        runs = runs_of([A, C])
        self.assertEqual(len(runs), 6)
        self.assertEqual(sorted({run["method_id"] for run in runs}),
                         ["haeckel-2016-equivalence", "ifcc-2017-sdr-anova", "ifcc-2017-sdr-limit", "lahti-2002-distance"])
        self.assertEqual(compare.problems(runs, REGISTRY), [])
        broken = copy.deepcopy(runs)
        broken[0]["status"] = "decided"
        broken[1]["lower"] = {"statistic": "D", "value": 0.5, "threshold": None, "verdict": "pool"}
        self.assertEqual(len(compare.problems(broken, REGISTRY)), 2)

    def test_inputs_name_both_rows_in_order_with_their_revision(self):
        for run in runs_of([C, A]):
            self.assertEqual(run["inputs"], [
                {"evidence_id": A["id"], "revision": 1, "role": "a"},
                {"evidence_id": C["id"], "revision": 1, "role": "b"}])
            self.assertEqual(run["code_sha256"], SHA)

    def test_an_assumption_that_nobody_verified_leaves_the_number_and_no_verdict(self):
        runs = {run["id"]: run for run in runs_of([A, C])}
        log = next(run for run in runs.values() if run["method_id"] == "lahti-2002-distance" and run["config"] == {"scale": "log"})
        self.assertEqual((log["status"], log["reasons"]), ("not_applicable", ["ASSUMPTION_NOT_VERIFIED"]))
        self.assertEqual((log["lower"]["value"], log["lower"]["verdict"]), ("0.539014", "not_applicable"))
        self.assertEqual((log["upper"]["value"], log["upper"]["verdict"]), ("0.790405", "not_applicable"))
        self.assertIn({"code": "CENTRAL_95_INTERVAL", "verified": True}, log["assumptions"])
        self.assertIn({"code": "GAUSSIAN_ON_SCALE", "verified": False}, log["assumptions"])
        for run in runs.values():
            self.assertNotEqual(run["status"], "completed", run["id"])
            for side in ("lower", "upper"):
                self.assertIn(run[side] and run[side]["verdict"], (None, "not_applicable"))

    def test_the_verdict_stays_when_every_assumption_is_verified(self):
        verified = [{"code": "CENTRAL_95_INTERVAL", "verified": True}]
        result = methods.lahti_distance(A, C, "log")
        self.assertEqual(compare._settle(result, verified), result)
        self.assertEqual(result["upper"]["verdict"], "partition")

    def test_haeckel_runs_once_for_each_reference(self):
        found = {run["config"]["reference"]: run for run in runs_of([A, C]) if run["method_id"] == "haeckel-2016-equivalence"}
        self.assertEqual(sorted(found), ["a", "b"])
        self.assertNotEqual(found["a"]["upper"]["threshold"], found["b"]["upper"]["threshold"])
        self.assertEqual(found["a"]["upper"]["value"], "3.000000")

    def test_methods_without_their_inputs_say_so(self):
        for run in runs_of([A, C]):
            if run["method_id"].startswith("ifcc-2017"):
                self.assertEqual((run["status"], run["reasons"], run["lower"], run["upper"]),
                                 ("not_applicable", ["METHOD_INPUTS_MISSING"], None, None))

    def test_an_interval_without_stated_quantiles_is_not_compared_by_formula(self):
        bare = row("standard-c-0000", "11.0", "23.0", quantile_low=None, quantile_high=None)
        for run in runs_of([A, bare]):
            self.assertEqual(run["status"], "not_applicable")
            self.assertEqual(run["reasons"], ["METHOD_INPUTS_MISSING"])
            if run["method_id"] == "lahti-2002-distance":
                self.assertIn({"code": "CENTRAL_95_INTERVAL", "verified": False}, run["assumptions"])

    def test_what_is_not_a_pair(self):
        self.assertEqual(len(runs_of([A, C])), 6)
        not_pairs = {
            "one independence cluster": row("standard-e-0000", "11.0", "23.0"),
            "another unit": row("standard-c-0000", "11.0", "23.0", unit="g/L"),
            "another sex": row("standard-c-0000", "11.0", "23.0", sex="male"),
            "sex not reported": row("standard-c-0000", "11.0", "23.0", sex="not_reported"),
            "another measure": row("standard-c-0000", "11.0", "23.0", measure_id="marker-d"),
            "not verified": row("standard-c-0000", "11.0", "23.0", status="imported_unverified"),
            "contested": row("standard-c-0000", "11.0", "23.0", status="contested"),
            "another kind": row("standard-c-0000", "11.0", "23.0", kind="population_percentiles"),
            "ages apart": row("standard-c-0000", "11.0", "23.0", age=age("65", "80")),
            "age not reported": row("standard-c-0000", "11.0", "23.0",
                                    age={"state": "not_reported", "from": None, "from_included": None, "to": None, "to_included": None, "unit": None}),
            "age in months": row("standard-c-0000", "11.0", "23.0", age=age("216", "780", unit="months")),
        }
        for name, other in not_pairs.items():
            with self.subTest(name):
                self.assertEqual(runs_of([A, other]), [])

    def test_only_rows_found_again_by_a_program_are_compared(self):
        self.assertEqual(len(runs_of([A, row("standard-c-0000", "11.0", "23.0", status="machine_verified")])), 6)
        self.assertEqual(runs_of([A, row("standard-c-0000", "11.0", "23.0", status="contested")]), [])

    def test_ages(self):
        band = age("18", "65")
        self.assertTrue(compare.ages_overlap(band, age("60", "80")))
        self.assertFalse(compare.ages_overlap(band, age("65", "80")))                      # 65 is outside the first band
        self.assertTrue(compare.ages_overlap(age("18", "65", end_in=True), age("65", "80")))
        self.assertFalse(compare.ages_overlap(age("18", "65", end_in=True), age("65", "80", start_in=None)))
        self.assertTrue(compare.ages_overlap(band, age("40", None, end_in=None)))
        self.assertTrue(compare.ages_overlap(band, {"state": "all", "from": None, "from_included": None, "to": None, "to_included": None, "unit": None}))
        self.assertFalse(compare.ages_overlap(band, {"state": "unknown", "from": None, "from_included": None, "to": None, "to_included": None, "unit": None}))

    def test_the_current_revision_is_compared(self):
        old = {**copy.deepcopy(C), "status": "superseded"}
        new = {**copy.deepcopy(C), "revision": 2, "supersedes": 1, "high": "26.0"}
        runs = runs_of([A, old, new])
        self.assertEqual({run["inputs"][1]["revision"] for run in runs}, {2})
        haeckel = next(run for run in runs if run["method_id"] == "haeckel-2016-equivalence" and run["config"] == {"reference": "a"})
        self.assertEqual(haeckel["upper"]["value"], "6.000000")

    def test_three_sources_give_three_pairs_and_the_order_of_input_changes_nothing(self):
        third = row("standard-g-0000", "9.0", "19.0")
        sources = SOURCES + [source("standard-g-0000", "cluster-g")]
        first = runs_of([A, C, third], sources)
        second = runs_of([third, C, A], list(reversed(sources)))
        self.assertEqual(len(first), 18)
        self.assertEqual(brlib.canonical(first, "statistical_run"), brlib.canonical(second, "statistical_run"))
        self.assertEqual(len({run["id"] for run in first}), 18)

    def test_a_source_that_does_not_exist_stops_the_program(self):
        with self.assertRaises(SystemExit):
            runs_of([A, row("standard-x-0000", "11.0", "23.0")])


class CompareSubgroups(unittest.TestCase):
    def triple(self, **changes):
        women = row("standard-a-0000", "45", "86")
        men = row("standard-a-0000", "58", "109", id="marker-b.standard-a-0000.ri.men-18-65", sex="male", stratum_id="men-18-65")
        both = row("standard-a-0000", "47", "108", id="marker-b.standard-a-0000.ri.all-18-65", sex="all", stratum_id="all-18-65")
        both.update(changes)
        return [women, men, both]

    def test_bias_ratio_where_one_source_gives_women_men_and_both(self):
        runs = runs_of(self.triple())
        self.assertEqual(len(runs), 1)
        run = runs[0]
        self.assertEqual((run["method_id"], run["status"], run["reasons"]), ("omuse-2020-bias-ratio", "completed", []))
        self.assertEqual(sorted(i["role"] for i in run["inputs"]), ["pooled", "subgroup", "subgroup"])
        self.assertEqual(run["inputs"][0]["evidence_id"], "marker-b.standard-a-0000.ri.all-18-65")
        self.assertEqual((rounded(run["lower"]["value"], 2), rounded(run["upper"]["value"], 2)), ("0.84", "1.48"))
        self.assertEqual(run["upper"]["verdict"], "outside_margin")
        self.assertEqual(compare.problems(runs, REGISTRY), [])

    def test_no_bias_ratio_without_the_unsplit_interval_of_the_same_people(self):
        self.assertEqual(runs_of(self.triple()[:2]), [])
        self.assertEqual(runs_of(self.triple(age=age("18", "80"))), [])
        self.assertEqual(runs_of(self.triple(cohort_id="standard-a-0000:other-people")), [])
        self.assertEqual(runs_of(self.triple(unit="g/L")), [])

    def test_bias_ratio_without_stated_quantiles(self):
        run = runs_of(self.triple(quantile_low=None, quantile_high=None))[0]
        self.assertEqual((run["status"], run["reasons"], run["lower"]), ("not_applicable", ["METHOD_INPUTS_MISSING"], None))


def quiet(arguments):
    """compare.main without its lines on the screen."""
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return compare.main(arguments)


class CompareProgram(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.data = Path(self.folder.name) / "data"
        self.out = Path(self.folder.name) / "build" / "runs.jsonl"
        brlib.write_jsonl(self.data / "sources" / "invented.jsonl", SOURCES, "source")
        brlib.write_jsonl(self.data / "evidence" / "invented" / "marker-b.jsonl", [A, C], "evidence")

    def tearDown(self):
        self.folder.cleanup()

    def run_program(self, *more):
        return quiet(["--data", str(self.data), "--out", str(self.out), *more])

    def test_writes_the_file_and_the_same_bytes_again(self):
        self.assertEqual(self.run_program(), 0)
        first = self.out.read_bytes()
        records = brlib.read_jsonl(self.out)
        self.assertEqual(len(records), 6)
        self.assertEqual([brlib.errors(record, "statistical_run") for record in records], [[]] * 6)
        self.assertEqual(records[0]["code_sha256"], brlib.sha256_file(ROOT / "scripts" / "methods.py"))
        self.assertEqual(self.run_program(), 0)
        self.assertEqual(self.out.read_bytes(), first)

    def test_check_writes_nothing_and_fails_on_an_old_file(self):
        self.assertEqual(self.run_program("--check"), 1)          # rows exist and the file does not
        self.assertFalse(self.out.exists())
        self.assertEqual(self.run_program(), 0)
        self.assertEqual(self.run_program("--check"), 0)
        brlib.write_jsonl(self.data / "evidence" / "invented" / "marker-b.jsonl", [A, {**C, "high": "24.0"}], "evidence")
        before = self.out.read_bytes()
        self.assertEqual(self.run_program("--check"), 1)
        self.assertEqual(self.out.read_bytes(), before)

    def test_no_rows_no_runs(self):
        empty = Path(self.folder.name) / "empty"
        out = Path(self.folder.name) / "none.jsonl"
        self.assertEqual(quiet(["--data", str(empty), "--out", str(out), "--check"]), 0)
        self.assertEqual(quiet(["--data", str(empty), "--out", str(out)]), 0)
        self.assertEqual(out.read_text(encoding="utf-8"), "")


class NoChance(unittest.TestCase):
    FORBIDDEN = ("random", "datetime", "time", "urllib", "socket", "secrets", "uuid")

    def imports(self, text):
        found = set()
        for line in text.splitlines():
            words = line.split()
            if len(words) >= 2 and words[0] in ("import", "from"):
                found.add(words[1].split(".")[0])
        return found

    def test_no_random_number_no_clock_no_network(self):
        for name in ("methods.py", "compare.py"):
            used = self.imports((ROOT / "scripts" / name).read_text(encoding="utf-8"))
            self.assertEqual(used & set(self.FORBIDDEN), set(), name)
        self.assertEqual(self.imports("import random\nfrom datetime import date\n") & set(self.FORBIDDEN), {"random", "datetime"})

    def test_decimal_context_of_the_caller_changes_nothing(self):
        from decimal import localcontext
        plain = methods.haeckel_equivalence({"low": "135", "high": "145", **Q})
        with localcontext() as context:
            context.prec = 5
            coarse = methods.haeckel_equivalence({"low": "135", "high": "145", **Q})
        self.assertEqual(plain, coarse)
        self.assertEqual(plain["lower"]["threshold"], "2.183071")


if __name__ == "__main__":
    unittest.main()
