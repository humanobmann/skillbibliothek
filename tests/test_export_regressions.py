"""Cross-bundle regressions. Offline only, using synthetic inputs."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


def script(skill, name):
    path = ROOT / "skills" / skill / "scripts" / (name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    with patch.object(sys, "path", [str(path.parent), *sys.path]), patch.dict(sys.modules, {name: module}):
        spec.loader.exec_module(module)
    return module


class OutreachTests(unittest.TestCase):
    def setUp(self):
        self.m = script("danke-fuer-nichts-outreach", "audit_outreach_export")

    def read(self, text):
        with tempfile.TemporaryDirectory() as work:
            f = Path(work) / "export.csv"
            f.write_text(text, encoding="utf-8-sig")
            return self.m.load_rows(f, None)

    def test_csv_quoted_comma(self):
        self.assertEqual(self.read('subject,datum\n"a,b",2026-01-01\n')[0]["subject"], "a,b")

    def test_csv_truncated_or_ambiguous_never_silently_counted(self):
        for text in ("email,email\na,b\n", "email, EMail \na,b\n", "email,\na,b\n",
                     "email,datum\na\n", "email\na,b\n", "subject\n\"unterminated"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.read(text)

    def test_empty_export_is_not_an_observation(self):
        with self.assertRaises(ValueError):
            self.read("")

    def test_consistent_utc(self):
        self.assertEqual(self.m.parse_time("2026-02-01T10:00:00+01:00"), self.m.parse_time("2026-02-01T09:00:00Z"))


class ParliamentTests(unittest.TestCase):
    def setUp(self):
        self.m = script("spoe-parlamentsforensik", "parliament_api")
        self.item = dict(id="OD01", required_for_masterprompt=True)

    def test_duplicate_registry_cannot_select_multiple_requests(self):
        with self.assertRaises((ValueError, SystemExit)):
            self.m.select_datasets({"datasets": [self.item, self.item]}, ["OD01"])

    def test_boolean_required_flag(self):
        with self.assertRaises((ValueError, SystemExit)):
            self.m.select_datasets({"datasets": [dict(self.item, required_for_masterprompt="false")]}, required_only=True)

    def test_unknown_selection_refused(self):
        with self.assertRaises((ValueError, SystemExit)):
            self.m.select_datasets({"datasets": [self.item]}, ["OD02"])

    def test_valid_selection(self):
        other = dict(self.item, id="OD02", required_for_masterprompt=False)
        self.assertEqual(self.m.select_datasets({"datasets": [other, self.item]}, required_only=True), [self.item])

    def test_origin(self):
        self.m.check_url("https://www.parlament.gv.at/lookup")
        with self.assertRaises(ValueError):
            self.m.check_url("https://example.invalid/lookup")


class PublishingTests(unittest.TestCase):
    def setUp(self):
        self.analyze = script("document-development", "validate_markdown_structure").analyze_markdown

    def test_heading_examples_are_not_structure(self):
        for fence in ("```", "~~~~"):
            with self.subTest(fence=fence):
                text = "# Titel\n" + fence + "md\n#### Beispiel\n# Titel\n" + fence + "\n## Ende\nOK"
                self.assertFalse(any("jumps" in x or "duplicate" in x for x in self.analyze(text)))

    def test_long_fence_stays_open_and_markers_are_visible(self):
        results = self.analyze("# Start\n````\n```\n#### Beispiel\nTODO")
        self.assertTrue(any("unclosed" in x for x in results))
        self.assertFalse(any("jumps" in x for x in results))
        self.assertTrue(any("TODO" in x for x in results))

    def test_closing_hashes_and_indent(self):
        self.assertTrue(any("duplicate" in x for x in self.analyze("# Alpha\nText\n  ## Alpha ###\nText")))

    def test_real_jump(self):
        self.assertTrue(any("jumps" in x for x in self.analyze("# Intro\n### Ziel\nText")))


class DatasetTests(unittest.TestCase):
    def setUp(self):
        self.v = script("austria-open-data-research", "validate_record").validate_dataset
        self.row = dict(dataset_id="R1", title="Beispiel", publisher="Labor", retrieved_at="2026-01-02T03:04:05Z",
                        primary_source="https://example.org", distributions=[{"url":"https://example.org/file.csv"}],
                        provenance={"method":"manual"})

    def test_valid_record(self):
        self.assertEqual(self.v(self.row), [])

    def test_bad_field_is_not_evidence(self):
        for key in ["dataset_id", "title", "retrieved_at", "publisher", "primary_source", "provenance"]:
            with self.subTest(key=key):
                self.assertTrue(self.v(dict(self.row, **{key:None})))
        self.assertTrue(self.v(dict(self.row, dataset_id=" ")))

    def test_invalid_distribution(self):
        for value in (True, " ", 7, ["a"]):
            with self.subTest(value=value):
                self.assertTrue(self.v(dict(self.row, distributions=[{"url": value}])))


class CostTests(unittest.TestCase):
    def setUp(self):
        self.v = script("finops-cloud-governance", "validate_cost_guardrail").validate
        self.base = dict(cost_center="test", workload_name="synthetic", monthly_budget_usd=1,
                         alert_thresholds_pct=[50,80,100], required_tags=["cost-center","owner","environment"],
                         owner="test", commitment_strategy="on-demand", anomaly_detection=True)

    def test_good(self):
        self.assertEqual(self.v(self.base), [])

    def test_invalid_budgets(self):
        for n in (float("inf"), float("nan"), -1, True):
            with self.subTest(budget=n):
                self.assertTrue(self.v(dict(self.base, monthly_budget_usd=n)))

    def test_malformed_thresholds(self):
        for numbers in ([False,100], [100,100], [100,float("nan")], [30,"high"], [-5,100], [[],100]):
            with self.subTest(numbers=numbers):
                self.assertTrue(self.v(dict(self.base, alert_thresholds_pct=numbers)))

    def test_identity_required(self):
        for data in ({"owner":None}, {"workload_name":" "}, {"cost_center":False}, {"required_tags":[{}]}):
            with self.subTest(data=data):
                self.assertTrue(self.v(dict(self.base, **data)))

    def test_malformed_input(self):
        self.assertTrue(self.v([]))


class SocialTests(unittest.TestCase):
    def setUp(self):
        self.m = script("humanizer-de", "spell_lint")

    def test_normalization_before_tokenization(self):
        from types import SimpleNamespace
        with patch.object(self.m, "run_hunspell", return_value=SimpleNamespace(returncode=0, stdout="")) as run:
            self.m.unknown_words("O\u0308sterreich a\u0308ndert")
            self.assertEqual(run.call_args.args[0], "Österreich\nändert\n")

    def test_canonically_equivalent_words(self):
        self.assertIsNone(self.m.diff_unknowns({"Grüße"}, {"Gru\u0308ße"}))

    def test_unrelated_words_still_detected(self):
        self.assertEqual(self.m.diff_unknowns({"Wort"}, {"Worte"})["words"], ["Worte"])


class DevelopmentTests(unittest.TestCase):
    def setUp(self):
        self.m = script("gh-fix-ci", "inspect_pr_checks")

    def test_bad_cli_shape(self):
        from types import SimpleNamespace
        with patch.object(self.m, "run_gh_command", return_value=SimpleNamespace(returncode=0, stdout="[]")):
            self.assertIsNone(self.m.resolve_pr(None, ROOT))
            self.assertIsNone(self.m.fetch_repo_slug(ROOT))

    def test_remote_url_minimization(self):
        url = "https://example.invalid/detail?a=private-marker#private-fragment"
        with patch.object(self.m, "run_gh_command", side_effect=AssertionError("unexpected CLI")):
            result = self.m.analyze_check({"detailsUrl":url}, ROOT, 4, 1)
        self.assertNotIn("private-", json.dumps(result))
        self.assertEqual(result["status"], "external")

    def test_local_log_redaction(self):
        url = "https://github.com/acme/demo/actions/runs/42/job/15?item=private-query"
        with patch.object(self.m, "fetch_repo_slug", return_value="acme/demo"), \
                patch.object(self.m, "fetch_run_metadata", return_value={}), \
                patch.object(self.m, "fetch_check_log", return_value=("error: synthetic\nAuthorization: Bearer private-marker\n", "", "ok")):
            report = self.m.analyze_check({"detailsUrl":url}, ROOT, 8, 2)
        text = json.dumps(report)
        self.assertNotIn("private-", text)
        self.assertIn("synthetic", text)
        self.assertEqual(report["jobId"], "15")

    def test_environment_and_json_log_lines(self):
        prefix = "integration test complete"
        for field in ("TOOL_ACCESS_TOKEN", "auth-password", "api_key", "SET-cookie", "NVIDIA_API_KEY"):
            with self.subTest(field=field):
                text = prefix + "\n" + json.dumps({field:"private-marker"})
                clean = self.m._redact(text)
                self.assertIn(prefix, clean)
                self.assertNotIn("private-marker", clean)

    def test_credential_url_does_not_contact_cli(self):
        with patch.object(self.m, "run_gh_command", side_effect=AssertionError("unexpected CLI")):
            for url in ["https://user:masked@example.invalid/path", "https://example.invalid:bad/"]:
                result = self.m.analyze_check({"detailsUrl":url}, ROOT, 4, 1)
                self.assertEqual(result["detailsUrl"], "")

    def test_nonstring_link(self):
        result = self.m.analyze_check({"detailsUrl":["x"]}, ROOT, 4, 1)
        self.assertEqual(result["status"], "external")
