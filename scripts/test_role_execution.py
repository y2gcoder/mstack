import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/mstack/skills/mstack/scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("role_execution", SCRIPTS / "role-execution.py")
roles = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = roles
spec.loader.exec_module(roles)


def model(name, family, provider, *efforts):
    return {"model": name, "canonical": name, "family": family, "provider": provider, "efforts": efforts}


def available(*choices):
    return {"status": "ready", "reason": "confirmed", "models": choices,
            "features": ["isolate", "start", "await", "read"]}


class RoleExecutionTest(unittest.TestCase):
    def setUp(self):
        self.capabilities = {
            ("codex", "native"): available(model("astra", "astra", "openai", "high", "medium", "low")),
            ("claude", "rex"): available(model("opus", "opus", "anthropic", "xhigh", "high")),
        }

    def resolve(self, role, profile="", **options):
        budget, _, saved, issues, _ = roles.read_profile(profile, "codex")
        return roles.resolve_role(role, "codex", budget, saved, issues, self.capabilities, set(), **options)

    def test_models_from_both_runtimes_use_the_same_confirmed_session(self):
        self.capabilities["codex", "rex"] = available(model("gpt-6.2-sol", "sol", "openai", "high"))
        profile = "arena-runners opus high\narena-runners gpt-6.2-sol high"
        seats = self.resolve("arena-runners", profile, execution="rex")
        self.assertEqual(
            [(seat["selected"]["route"]["runtime"], seat["selected"]["route"]["harness"]) for seat in seats],
            [("claude", "rex"), ("codex", "rex")],
        )
        blocked, _ = self.resolve("arena-runners", profile)
        self.assertIsNone(blocked["selected"])
        self.assertEqual(blocked["attempts"][0]["route"]["runtime"], "claude")

    def test_unset_role_uses_confirmed_caller_and_saved_inheritance_can_override_it(self):
        self.capabilities["codex", "rex"] = available(model("astra", "astra", "openai", "high"))
        [default] = self.resolve("pr-verifier", execution="rex")
        self.assertEqual(default["selected"]["route"]["harness"], "rex")
        [inherited] = self.resolve("pr-verifier", "pr-verifier auto inherit", execution="rex")
        self.assertEqual(inherited["selected"]["route"]["harness"], "native")

    def test_model_can_be_saved_without_an_available_current_launch_path(self):
        preference = roles.parse_seat(["opus", "high"], "codex").primary
        route = roles.bind(preference, "codex", "native", self.capabilities)
        self.assertTrue(roles.configured_pair(route, self.capabilities))
        self.assertEqual(roles.check(route, self.capabilities, set())["status"], "unavailable")

    def test_budget_saved_and_explicit_inheritance(self):
        for budget, expected in [("large", "high"), ("medium", "high"), ("small", "medium")]:
            [seat] = self.resolve("feature-refactoring", f"# budget: {budget}")
            self.assertEqual(seat["selected"]["route"]["effort"], expected)
        [seat] = self.resolve("feature-refactoring", "# budget: small\nfeature-refactoring astra high")
        self.assertEqual(seat["selected"]["route"]["effort"], "high")
        for alias in ("inherit-parent", "auto"):
            [seat] = self.resolve("feature-refactoring", f"feature-refactoring {alias} inherit")
            self.assertEqual(seat["selected"]["route"]["model"], alias)

    def test_swarm_and_independent_verifier_have_separate_settings(self):
        [verifier] = self.resolve("pr-verifier", "swarm-workers auto inherit\n")
        self.assertEqual(verifier["selected"]["route"]["model"], "astra")
        [worker] = self.resolve("swarm-workers", "pr-verifier opus high runtime=claude harness=rex\n")
        self.assertEqual(worker["selected"]["route"]["model"], "astra")
        [verifier] = self.resolve("pr-verifier", "pr-verifier opus high runtime=claude harness=rex\n")
        self.assertEqual(verifier["selected"]["route"]["runtime"], "claude")

    def test_seats_preserve_order_and_only_use_saved_fallback(self):
        profiles = (
            "arena-runners opus high runtime=claude harness=missing fallback=claude/rex/high/opus\n"
            "arena-runners astra high\n"
            "arena-runners opus high runtime=claude harness=missing\n"
            "arena-runners astra high\n"
        )
        seats = self.resolve("arena-runners", profiles)
        selected = [seat["selected"]["route"]["model"] if seat["selected"] else None for seat in seats]
        self.assertEqual(selected, ["opus", "astra", None, "astra"])
        self.assertEqual(seats[0]["attempts"][0]["status"], "unavailable")

    def test_cross_judge_requires_established_eligibility(self):
        profile = "arena-cross-judge-pool astra high\narena-cross-judge-pool opus high runtime=claude harness=rex"
        seats = self.resolve(roles.POOL, profile)
        self.assertTrue(all(seat["selected"] is None for seat in seats))
        parent = {"canonical": "astra", "family": "astra", "provider": "openai"}
        same_family, different_provider = self.resolve(roles.POOL, profile, parent_model=parent)
        self.assertIsNone(same_family["selected"])
        self.assertEqual(different_provider["selected"]["route"]["model"], "opus")

    def test_saved_canonical_model_can_use_a_confirmed_native_alias(self):
        alias = {**model("opus", "opus", "anthropic", "high"), "canonical": "claude-opus-5-5"}
        self.capabilities["claude", "native"] = available(alias)
        profile = "pr-verifier claude-opus-5-5 high"
        budget, _, saved, issues, _ = roles.read_profile(profile, "claude")
        [seat] = roles.resolve_role("pr-verifier", "claude", budget, saved, issues, self.capabilities, set())
        self.assertEqual(seat["requested"]["model"], "claude-opus-5-5")
        self.assertEqual(seat["selected"]["route"]["model"], "opus")
        self.assertEqual(seat["selected"]["resolved"]["canonical"], "claude-opus-5-5")

    def test_explicit_models_keep_their_pair_and_never_replace_defaults(self):
        hidden = {**model("gpt-5.6-astra", "astra", "openai", "high"), "explicit_only": True}
        current = model("gpt-6.3-astra", "astra", "openai", "high")
        extended = model("sonnet[1m]", "sonnet", "anthropic", "high")
        self.capabilities["codex", "rex"] = available(hidden, current)
        self.capabilities["claude", "rex"] = available(extended)
        [default] = self.resolve("pr-verifier", execution="rex")
        self.assertEqual(default["selected"]["route"]["model"], current["model"])
        [operator_choice] = self.resolve("pr-verifier", "pr-verifier gpt-5.6-astra high", execution="rex")
        self.assertEqual(operator_choice["selected"]["route"]["model"], hidden["model"])
        seats = self.resolve("arena-runners", "arena-runners sonnet[1m] high\n"
                             "arena-runners gpt-5.6-astra max\narena-runners gpt-6.3-typo high", execution="rex")
        self.assertEqual([seat["requested"]["model"] for seat in seats],
                         ["sonnet[1m]", "gpt-5.6-astra", "gpt-6.3-typo"])
        self.assertEqual([seat["attempts"][0]["status"] for seat in seats], ["ready", "unconfirmed", "unconfirmed"])

    def test_claude_native_alias_uses_only_a_matching_confirmed_agent_model(self):
        native = {**model("opus", "opus", "anthropic", "high"), "canonical": "claude-opus-5-5"}
        best = {**native, "model": "best"}
        different = {**best, "model": "default", "canonical": "claude-opus-4-8"}
        rows = roles.claude_native_aliases([native], [best, different])
        self.capabilities["claude", "native"] = available(*rows)
        matching = roles.check(roles.Route("claude", "native", "best", "high"), self.capabilities, set())
        self.assertEqual(matching["launch_model"], "opus")
        for name, effort in (("best", "medium"), ("default", "high")):
            result = roles.check(roles.Route("claude", "native", name, effort), self.capabilities, set())
            self.assertEqual(result["status"], "unconfirmed")

    def test_registry_extension_has_no_role_specific_branches(self):
        self.capabilities["example", "remote"] = available(model("example-v2", "example", "example", "high"))
        profile = "judgment-prose example-v2 high runtime=example harness=remote"
        [seat] = self.resolve("judgment-prose", profile)
        self.assertEqual(seat["selected"]["resolved"]["canonical"], "example-v2")

    def test_malformed_panel_uses_defaults_at_original_count(self):
        profile = "arena-runners astra high\narena-runners auto high"
        seats = self.resolve("arena-runners", profile)
        self.assertEqual(len(seats), 3)
        self.assertEqual([seat["source"] for seat in seats], ["default"] * 3)

    def test_malformed_explicit_route_blocks_role_instead_of_selecting_native(self):
        profile = "arena-runners astra high\narena-runners opus high harness=\n"
        self.assertEqual(self.resolve("arena-runners", profile), [])

    def test_native_isolation_requires_separate_confirmation(self):
        route = roles.Route("codex", "native", "auto", "inherit")
        for confirmed, expected in [(False, "unavailable"), (True, "ready")]:
            capabilities = {("codex", "native"): roles.native_capability([], confirmed)}
            self.assertEqual(roles.check(route, capabilities, {"isolate"})["status"], expected)

    def test_edit_preserves_unrelated_lines_and_permissions(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp) / "models.conf"
            profile.write_bytes(b"# budget: small\narena-runners astra high\nprivate-node untouched\narena-runners auto inherit")
            profile.chmod(0o640)
            changed = roles.update_rows(profile, "arena-runners",
                                        [["opus", "high", "runtime=claude", "harness=rex"]])
            self.assertTrue(changed)
            contents, mode = roles.file_state(profile)
            self.assertEqual(contents, b"# budget: small\narena-runners opus high runtime=claude harness=rex\nprivate-node untouched\n")
            self.assertEqual(mode, 0o640)


if __name__ == "__main__":
    unittest.main()
