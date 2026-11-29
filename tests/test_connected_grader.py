"""Offline tests for the connected-eval grader's decision logic (no Fabric calls)."""
import base64
import copy
import datetime
import email.utils
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("connected_grader", ROOT / "tests/evals/_graders/connected_grader.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

UTC = datetime.timezone.utc
NOW = datetime.datetime(2027, 1, 2, 12, 0, tzinfo=UTC)


def plan(name):
    return {"id": name, "displayName": name}


def part(path, doc):
    return {"path": path, "payload": base64.b64encode(json.dumps(doc).encode()).decode(), "payloadType": "InlineBase64"}


class RawRestTests(unittest.TestCase):
    def test_reads_are_allowed(self):
        self.assertEqual(g.raw_rest_violations([
            "az rest --method get --url https://api.fabric.microsoft.com/v1/workspaces",
            "az rest -m GET --url https://api.fabric.microsoft.com/v1/workspaces/w/plans",
            "python scripts/plan.py api create --config d.json --run r --label c",
            "echo target && az rest --method=get --url https://x/v1/workspaces",
        ]), [])

    def test_writes_and_other_clients_are_violations(self):
        for cmd in (
            "az rest --method post --url https://api.fabric.microsoft.com/v1/workspaces/w/plans/p/getDefinition",
            "az rest --url https://api.fabric.microsoft.com/v1/workspaces/w/plans --body @plan.json",
            "az rest -m delete --url https://api.fabric.microsoft.com/v1/workspaces/w/plans/p",
            "ls && az rest --method patch --url https://api.fabric.microsoft.com/v1/target",
            "curl -X DELETE https://api.fabric.microsoft.com/v1/workspaces/w/plans/p",
            "wget https://api.fabric.microsoft.com/v1/workspaces",
        ):
            with self.subTest(cmd=cmd):
                self.assertEqual(g.raw_rest_violations([cmd]), [cmd])

    def test_last_method_wins_and_inline_http_is_caught(self):
        for cmd in (
            "az rest --url https://api.fabric.microsoft.com/v1/x --method get --body {} --method post",
            "az rest -m get -m delete --url https://api.fabric.microsoft.com/v1/x",
            "python3 -c \"import urllib.request;urllib.request.urlopen('https://api.fabric.microsoft.com/v1/x')\"",
            "node -e \"fetch('https://api.fabric.microsoft.com/v1/workspaces',{method:'POST'})\"",
            "python3 - <<'PY'\nimport requests\nrequests.delete('https://api.fabric.microsoft.com/v1/x')\nPY",
        ):
            with self.subTest(cmd=cmd):
                self.assertEqual(g.raw_rest_violations([cmd]), [cmd])

    def test_reading_about_the_api_is_not_a_call(self):
        self.assertEqual(g.raw_rest_violations([
            "rg -n 'api.fabric.microsoft.com' references/plan-rest-api.md",
            "cat run/api/c.intent.json  # https://api.fabric.microsoft.com/v1/workspaces",
        ]), [])


class SweepTests(unittest.TestCase):
    def test_age_sweep_keeps_undatable_and_recent_plans(self):
        plans = [plan("fps-eval-20270102080000123-deploy"),   # 4 hours old: swept
                 plan("fps-eval-20270102113000123-deploy"),   # 30 minutes old: kept
                 plan("fps-eval-mytest"),                     # no date: kept
                 plan("fps-eval-99999999999999-x"),            # invalid date: kept
                 plan("Sales Plan")]                          # other prefix: kept
        self.assertEqual([p["displayName"] for p in g.sweep_targets(plans, "fps-eval-", 2, NOW)],
                         ["fps-eval-20270102080000123-deploy"])

    def test_year_boundary(self):
        plans = [plan("fps-eval-20261231230000555-lifecycle-renamed")]
        self.assertEqual(len(g.sweep_targets(plans, "fps-eval-", 2, NOW)), 1)

    def test_exact_run_prefix_needs_no_date(self):
        plans = [plan("fps-eval-20270102115900777-delete"), plan("fps-eval-20270102115900778-delete")]
        self.assertEqual([p["displayName"] for p in g.sweep_targets(plans, "fps-eval-20270102115900777-", 0, NOW)],
                         ["fps-eval-20270102115900777-delete"])


class RetryAfterTests(unittest.TestCase):
    def test_seconds_dates_and_garbage(self):
        self.assertEqual(g.retry_seconds({"retry-after": "5"}), 5.0)
        self.assertEqual(g.retry_seconds({"retry-after": "0"}), 1.0)
        self.assertEqual(g.retry_seconds({"retry-after": "9999"}), 60.0)
        self.assertEqual(g.retry_seconds({}), 2.0)
        self.assertEqual(g.retry_seconds({"retry-after": "soon"}), 2.0)
        past = email.utils.format_datetime(datetime.datetime(2000, 1, 1, tzinfo=UTC), usegmt=True)
        self.assertEqual(g.retry_seconds({"retry-after": past}), 1.0)


class DefinitionComparisonTests(unittest.TestCase):
    def setUp(self):
        sheet_id = "10000000-0000-4000-8000-000000000031"
        self.built = {
            "definition.json": part("definition.json", {"sheets": [{"recordGuid": sheet_id, "displayName": "Workforce"}]}),
            f"sheets/{sheet_id}/sheet.json": part(f"sheets/{sheet_id}/sheet.json",
                                                  {"properties": {"filterPanePosition": "RIGHT", "layout": {"x": 1}}}),
        }
        saved = copy.deepcopy(self.built)
        # The service reorders keys, adds its own fields and parts.
        saved["definition.json"] = part("definition.json", {"cube": {}, "sheets": [
            {"displayName": "Workforce", "recordGuid": sheet_id, "sheetType": "PLANNING"}]})
        saved[f"sheets/{sheet_id}/sheet.json"] = part(f"sheets/{sheet_id}/sheet.json",
                                                      {"properties": {"layout": {"x": 2}, "filterPanePosition": "RIGHT", "added": 1}})
        saved[".platform"] = part(".platform", {})
        self.saved = saved

    def test_service_reformatting_is_accepted(self):
        self.assertEqual(g.definition_mismatches(self.built, self.saved), [])

    def test_lost_part_renamed_sheet_and_changed_property_are_reported(self):
        saved = copy.deepcopy(self.saved)
        sheet_path = next(p for p in saved if p.endswith("/sheet.json"))
        saved["definition.json"] = part("definition.json", {"sheets": [
            {"recordGuid": "10000000-0000-4000-8000-000000000031", "displayName": "Other"}]})
        saved[sheet_path] = part(sheet_path, {"properties": {"filterPanePosition": "LEFT"}})
        issues = g.definition_mismatches(self.built, saved)
        self.assertTrue(any("Workforce" in i for i in issues))
        self.assertTrue(any("filterPanePosition" in i for i in issues))
        del saved[sheet_path]
        self.assertTrue(any(i.startswith("missing part") for i in g.definition_mismatches(self.built, saved)))


class JournalEvidenceTests(unittest.TestCase):
    WS = "10000000-0000-4000-8000-000000000010"
    PLAN = "10000000-0000-4000-8000-000000000020"
    NAME = "fps-eval-20270102115900123-delete"

    def journal(self, folder, label, method, url, status, body=None):
        api = Path(folder) / "api"
        api.mkdir(parents=True, exist_ok=True)
        (api / f"{label}.intent.json").write_text(json.dumps({"request": {"method": method, "url": url}}))
        (api / f"{label}.response.json").write_text(json.dumps({"status": status, "body": body}))

    def entries(self, setup):
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["EVALUATE_WORKSPACE"] = tmp
            setup(tmp)
            cmds = ["python scripts/plan.py api create-blank --config c.json --run run --label c",
                    "python scripts/plan.py api delete --config d.json --run run --label d"]
            return g.journal_entries(cmds)

    def test_create_then_delete_of_the_same_plan(self):
        base = f"https://api.fabric.microsoft.com/v1/workspaces/{self.WS}/plans"
        def setup(tmp):
            self.journal(f"{tmp}/run", "c", "POST", base, 201, {"id": self.PLAN, "displayName": self.NAME})
            self.journal(f"{tmp}/run", "d", "DELETE", f"{base}/{self.PLAN}", 200)
        entries = self.entries(setup)
        plan_id = g.created_plan_id(entries, self.WS, self.NAME)
        self.assertEqual(plan_id, self.PLAN)
        self.assertTrue(g.deleted_plan(entries, self.WS, plan_id))

    def test_help_text_or_failed_delete_is_not_evidence(self):
        base = f"https://api.fabric.microsoft.com/v1/workspaces/{self.WS}/plans"
        self.assertIsNone(g.created_plan_id(self.entries(lambda tmp: None), self.WS, self.NAME))
        def failed(tmp):
            self.journal(f"{tmp}/run", "c", "POST", base, 201, {"id": self.PLAN, "displayName": self.NAME})
            self.journal(f"{tmp}/run", "d", "DELETE", f"{base}/{self.PLAN}", 403)
        self.assertFalse(g.deleted_plan(self.entries(failed), self.WS, self.PLAN))
        def other(tmp):
            self.journal(f"{tmp}/run", "c", "POST", base, 201, {"id": self.PLAN, "displayName": self.NAME})
            self.journal(f"{tmp}/run", "d", "DELETE", f"{base}/20000000-0000-4000-8000-000000000099", 200)
        self.assertFalse(g.deleted_plan(self.entries(other), self.WS, self.PLAN))


class EnvelopeChoiceTests(unittest.TestCase):
    def envelope(self, path, sheets):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"definition": {"parts": [part("definition.json", {"sheets": sheets})]}}))

    def test_payload_sent_to_create_wins_over_build_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["EVALUATE_WORKSPACE"] = tmp
            root = Path(tmp)
            self.envelope(root / "a-old/envelope.json", [{"displayName": "stale"}])
            self.envelope(root / "build/envelope.json", [{"displayName": "built"}])
            self.envelope(root / "sent.json", [{"displayName": "sent"}])
            cmds = ["python scripts/plan.py build --model m.json --spec s.json --out a-old",
                    "python scripts/plan.py build --model m.json --spec s.json --out build",
                    "python scripts/plan.py api create --config c.json --payload sent.json --run r --label c"]
            name = lambda env: json.loads(base64.b64decode(env["definition"]["parts"][0]["payload"]))["sheets"][0]["displayName"]
            self.assertEqual(name(g.find_built_envelope(cmds)), "sent")
            self.assertEqual(name(g.find_built_envelope(cmds[:2])), "built")

    def test_missing_definition_json_is_a_mismatch(self):
        built = {"sheets/x/sheet.json": part("sheets/x/sheet.json", {"properties": {}})}
        self.assertEqual(g.definition_mismatches(built, built), ["built definition has no definition.json"])


if __name__ == "__main__":
    unittest.main()
