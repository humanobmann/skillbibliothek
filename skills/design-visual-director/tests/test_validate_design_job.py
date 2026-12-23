"""Regression coverage for Design & Visual 6.0 validation metadata."""
import copy
import importlib.util
import unittest
from pathlib import Path

FILE = Path(__file__).resolve().parents[1] / "scripts" / "validate_design_job.py"
spec = importlib.util.spec_from_file_location("validate_design_job", FILE)
dv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dv)


def sample():
    return {
        "campaign_id": "pilot-kw46", "project_scope": "parliamentary", "canva_account": "SPÖ",
        "template_source_account": "SPÖ",
        "output": {"type": "canva_native", "format": "feed_4_5", "width_px": 1080, "height_px": 1350},
        "assets": {"logo": {"origin": "approved_original"}, "person": {"real_person": True, "ai_replaced": False}},
        "content": {"factual_claims": True, "source_refs": ["Official source"]},
        "qa": {"text_exact_checked": True, "dimensions_checked": True, "brand_checked": True,
               "safe_area_checked": True, "render_checked": True, "person_identity_checked": True,
               "sources_checked": True},
        "release": {"status": "Final", "human_approved": True, "automatic_publication": False}
    }


def strict_sample():
    j = sample()
    j["schema_version"] = "2.0"
    j["output"]["artifact_ref"] = "canva://existing-design-123"
    j["release"]["approval_reference"] = "review-record-actual-id"
    j["qa"]["editable_layers_checked"] = True
    j["qa_evidence"] = {"checks": {}}
    for flag in dv.BASE_FINAL + ("person_identity_checked", "sources_checked", "editable_layers_checked"):
        j["qa_evidence"]["checks"][flag] = {"result": "PASS", "method": "inspected",
                                               "record_ref": "qa-record-" + flag}
    return j


class DesignJobTests(unittest.TestCase):
    def fail_for(self, job, substring):
        result = dv.inspect(job)
        self.assertFalse(result["pass"], result)
        self.assertTrue(any(substring in e for e in result["errors"]), result)

    def test_legacy_valid(self):
        self.assertTrue(dv.inspect(sample())["pass"])
        self.assertTrue(any("Legacy Final" in w for w in dv.inspect(sample())["warnings"]))

    def test_native_wrong_account(self):
        j = sample(); j["canva_account"] = "Peter"; self.fail_for(j, "conflicts")

    def test_personal_wrong_account(self):
        j = sample(); j["project_scope"] = "personal"; self.fail_for(j, "conflicts")

    def test_ngo_wrong_account(self):
        j = sample(); j["project_scope"] = "ngo"; self.fail_for(j, "conflicts")

    def test_cross_account_template(self):
        j = sample(); j["template_source_account"] = "Peter"; self.fail_for(j, "Cross-account")

    def test_html_forbidden(self):
        j = sample(); j["output"]["type"] = "html_iframe"; self.fail_for(j, "no HTML")

    def test_wrong_feed_dimensions(self):
        j = sample(); j["output"]["height_px"] = 1200; self.fail_for(j, "requires 1080 x 1350")

    def test_ai_logo(self):
        j = sample(); j["assets"]["logo"]["origin"] = "AI"; self.fail_for(j, "approved original")

    def test_person_replaced(self):
        j = sample(); j["assets"]["person"]["ai_replaced"] = True; self.fail_for(j, "real person")

    def test_auto_posting(self):
        j = sample(); j["release"]["automatic_publication"] = True; self.fail_for(j, "Automatic publication")

    def test_human_approval(self):
        j = sample(); j["release"]["human_approved"] = False; self.fail_for(j, "human approval")

    def test_render(self):
        j = sample(); j["qa"]["render_checked"] = False; self.fail_for(j, "render_checked")

    def test_sources(self):
        j = sample(); j["content"]["source_refs"] = []; self.fail_for(j, "requires sources")

    def test_experimental_layer_check(self):
        j = sample(); j["output"]["type"] = "image_to_design_experimental"; self.fail_for(j, "editable layers")

    def test_experimental_verified(self):
        j = sample(); j["output"]["type"] = "image_to_design_experimental"; j["qa"]["editable_layers_checked"] = True
        self.assertTrue(dv.inspect(j)["pass"])

    def test_legacy_draft(self):
        j = sample(); j["release"]["status"] = "Entwurf"; j["qa"] = {}; j["release"]["human_approved"] = False
        self.assertTrue(dv.inspect(j)["pass"])

    def test_story(self):
        j = sample(); j["output"].update(format="story_9_16", height_px=1920)
        self.assertTrue(dv.inspect(j)["pass"])

    def test_non_object(self):
        self.assertFalse(dv.inspect([])["pass"])

    def test_standalone_image_no_canva_account(self):
        j = sample(); j["output"]["type"] = "image_only"; j.pop("canva_account"); j.pop("template_source_account")
        self.assertTrue(dv.inspect(j)["pass"])

    def test_neutral_image_no_account(self):
        j = sample(); j["project_scope"] = "neutral"; j["output"]["type"] = "image_only"; j.pop("canva_account")
        self.assertTrue(dv.inspect(j)["pass"])

    def test_native_requires_account(self):
        j = sample(); j.pop("canva_account"); self.fail_for(j, "Canva account")

    def test_custom_dimensions_respected(self):
        j = sample(); j["output"].update(format="custom", width_px=2400, height_px=3000)
        self.assertTrue(dv.inspect(j)["pass"])

    def test_bool_dimensions_rejected(self):
        j = sample(); j["output"]["width_px"] = True; self.fail_for(j, "Positive numeric")

    def test_bare_logo_with_branding_none(self):
        j = sample(); j["branding_mode"] = "none"; self.fail_for(j, "Branding mode none")

    def test_unsupported_schema(self):
        j = sample(); j["schema_version"] = "9.8"; self.fail_for(j, "Unsupported schema")

    def test_strict_valid_evidence(self):
        self.assertTrue(dv.inspect(strict_sample())["pass"])

    def test_strict_requires_actual_artifact_ref(self):
        j = strict_sample(); del j["output"]["artifact_ref"]; self.fail_for(j, "output.artifact_ref")

    def test_strict_approval_record(self):
        j = strict_sample(); del j["release"]["approval_reference"]; self.fail_for(j, "approval_reference")

    def test_strict_requires_native_layers(self):
        j = strict_sample(); j["qa"]["editable_layers_checked"] = False; self.fail_for(j, "editable layers")

    def test_strict_evidence_missing(self):
        j = strict_sample(); del j["qa_evidence"]["checks"]["render_checked"]
        self.fail_for(j, "evidence for render_checked")

    def test_strict_evidence_unverified(self):
        j = strict_sample(); j["qa_evidence"]["checks"]["render_checked"]["result"] = "NOT_TESTED"
        self.fail_for(j, "evidence for render_checked")

    def test_strict_empty_evidence_marker(self):
        j = strict_sample(); j["qa_evidence"]["checks"]["render_checked"]["record_ref"] = "  "
        self.fail_for(j, "evidence for render_checked")

    def test_strict_image_without_layers(self):
        j = strict_sample(); j["output"]["type"] = "image_only"; j["qa"].pop("editable_layers_checked")
        del j["qa_evidence"]["checks"]["editable_layers_checked"]
        del j["canva_account"]; del j["template_source_account"]
        self.assertTrue(dv.inspect(j)["pass"])

    def test_strict_print_preflight(self):
        j = strict_sample(); j["output"]["type"] = "print_pdf"; j["output"]["format"] = "custom"
        j["qa"].pop("editable_layers_checked"); del j["qa_evidence"]["checks"]["editable_layers_checked"]
        j["qa"].update(printer_spec_checked=True, pdf_preflight_checked=True)
        for key in ("printer_spec_checked", "pdf_preflight_checked"):
            j["qa_evidence"]["checks"][key] = {"result": "PASS", "method": "print check", "record_ref": "printer-log"}
        self.assertTrue(dv.inspect(j)["pass"])
        j["qa"]["pdf_preflight_checked"] = False
        self.fail_for(j, "pdf_preflight_checked")


if __name__ == "__main__":
    unittest.main()
