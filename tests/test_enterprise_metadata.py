import re
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


class EnterpriseMetadataTests(unittest.TestCase):
    def test_apm_manifest_matches_skill_front_matter(self):
        manifest = (ROOT / "apm.yml").read_text(encoding="utf-8")
        self.assertNotIn("gen_apm_manifests", manifest)
        self.assertIn("name: fabric-plan-skill\n", manifest)
        self.assertIn("version: 1.0.0\n", manifest)
        self.assertIn("author: Lumel Technologies Inc.\n", manifest)
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        front = skill.split("---")[1]
        metadata = yaml.safe_load(front)
        manifest_metadata = yaml.safe_load(manifest)
        self.assertEqual(manifest_metadata["name"], metadata["name"])
        self.assertTrue(
            metadata["description"].startswith(manifest_metadata["description"]),
            "the manifest description must not drift from the SKILL.md trigger text",
        )

    def test_apm_manifest_is_lf_only(self):
        self.assertNotIn(b"\r\n", (ROOT / "apm.yml").read_bytes())

    def test_public_changeset_describes_user_visible_addition(self):
        changeset = (ROOT / ".changeset/PR-DRAFT-fabric-plan-skill.md").read_text(
            encoding="utf-8"
        )
        self.assertTrue(changeset.startswith("audience: public\n"))
        self.assertIn("### Added\n", changeset)
        self.assertIn("**`fabric-plan-skill`**", changeset)
        self.assertNotRegex(changeset, re.compile(r"Vally|eval|grader|tests?|CI", re.I))

    def test_skill_has_guidance_and_examples_sections(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        for heading in ("## Must/Prefer/Avoid", "### MUST DO", "### PREFER", "### AVOID", "## Examples"):
            self.assertIn(heading, skill)
        self.assertIn("x-ms-fabric-skill: fabric-plan-skill", skill)
        self.assertIn("public Fabric APIs", skill)
        self.assertIn("explicit write authorization", skill)
        self.assertIn("belong to plan-cli", skill)
        self.assertIn("python scripts/plan.py build", skill)

    def test_fulleval_tags_cover_suite_and_every_stimulus(self):
        spec = (ROOT / "tests/evals/fabric-plan-skill-fulleval/eval.yaml").read_text(
            encoding="utf-8"
        )
        self.assertEqual(
            spec.count("\ntags:\n"),
            1,
            "the suite must have exactly one top-level tags mapping",
        )
        self.assertIn(
            "type: capability\n"
            "tags:\n"
            "  type: fulleval\n"
            "  plan: fabric-plan-skill\n"
            "scoring:",
            spec,
        )
        stimuli = re.split(r"(?m)^  - name: ", spec)[1:]
        self.assertEqual(len(stimuli), 5)
        for stimulus in stimuli:
            name = stimulus.splitlines()[0]
            with self.subTest(stimulus=name):
                self.assertEqual(stimulus.count("\n    tags:\n"), 1)
                self.assertIn(
                    "    tags:\n"
                    "      type: fulleval\n"
                    "      plan: fabric-plan-skill\n"
                    "    prompt: |",
                    stimulus,
                )
                self.assertNotIn("      tier:", stimulus)
                self.assertNotIn("      skill:", stimulus)


if __name__ == "__main__":
    unittest.main()
