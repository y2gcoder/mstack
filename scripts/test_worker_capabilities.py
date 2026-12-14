import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/mstack/skills/mstack/scripts"
sys.path.insert(0, str(SCRIPTS))

import worker_capabilities as capabilities


REX_BLOCK = "block:00000000-0000-7000-8000-000000000001"


def reply(args, payload, code=0):
    return subprocess.CompletedProcess(args, code, json.dumps(payload), "")


def model(alias, canonical, *efforts):
    return {"value": alias, "resolvedModel": canonical, "supportedEffortLevels": list(efforts)}


class DiscoveryTest(unittest.TestCase):
    def test_available_rex_route_does_not_establish_caller_identity(self):
        available = {("codex", "rex"): {"checks": {"execution": {"status": "ready"}}}}
        with patch.dict(capabilities.os.environ, {"REX_BLOCK": REX_BLOCK}, clear=True):
            self.assertEqual(capabilities.current_execution(available)["adapter"], "native")
            self.assertEqual(capabilities.current_execution(available, ("rex", REX_BLOCK))["target"], REX_BLOCK)

    def test_orca_caller_evidence_must_match_current_workspace(self):
        available = {("codex", "orca"): {"checks": {"execution": {"status": "ready"}}}}
        here = Path.cwd()
        handle = "term-caller"
        for path, expected in [(here, "orca"), (here / "other", "native")]:
            terminal = {"connected": True, "executionHostId": "local", "worktreePath": str(path), "handle": handle}
            with (
                patch.dict(capabilities.os.environ, {}, clear=True),
                patch.object(capabilities, "json_command", return_value={"result": {"terminal": terminal}}),
            ):
                self.assertEqual(capabilities.current_execution(available, ("orca", handle))["adapter"], expected)

    def test_orca_terminal_uses_its_injected_handle_without_an_agent_session_id(self):
        available = {("codex", "orca"): {"checks": {"execution": {"status": "ready"}}}}
        caller = "term-caller"
        for reported, expected in [(caller, "orca"), ("term-neighbor", "native")]:
            terminal = {"connected": True, "executionHostId": "local", "worktreePath": str(Path.cwd()), "handle": reported}
            with (
                patch.dict(capabilities.os.environ, {"ORCA_TERMINAL_HANDLE": caller}, clear=True),
                patch.object(capabilities, "orca_executable", return_value="orca"),
                patch.object(capabilities, "json_command", return_value={"result": {"terminal": terminal}}) as probe,
            ):
                self.assertEqual(capabilities.current_execution(available)["adapter"], expected)
                probe.assert_called_once_with("orca", "terminal", "show", "--terminal", caller, "--environment", "local", "--json")

    def test_orca_agent_session_id_alone_cannot_select_another_terminal(self):
        available = {("codex", "orca"): {"checks": {"execution": {"status": "ready"}}}}
        with (
            patch.dict(capabilities.os.environ, {"ORCA_AGENT_SESSION_ID": "agent-without-a-terminal"}, clear=True),
            patch.object(capabilities, "json_command") as probe,
        ):
            self.assertEqual(capabilities.current_execution(available)["adapter"], "native")
            probe.assert_not_called()

    def test_unreachable_explicit_orca_target_blocks_a_ready_local_route(self):
        active_route = (capabilities.Check("ready", "local Orca is ready"), capabilities.FEATURES)
        with (
            patch.object(capabilities, "orca_path", return_value=active_route),
            patch.object(capabilities, "json_command", return_value={}),
        ):
            paths = capabilities.orca_paths("codex", "missing-terminal")
        self.assertEqual(paths["codex"][0].status, "unavailable")
        self.assertEqual(paths["claude"][0].status, "unavailable")

    def test_signed_out_runtime_cannot_use_reachable_rex_path(self):
        def run(*args, **kwargs):
            if args[:3] == ("claude", "auth", "status"):
                return reply(args, {"loggedIn": False}, code=1)
            if "inspect" in args:
                return reply(args, {
                    "session_id": "session:1",
                    "block": {"block_id": REX_BLOCK, "window_id": "window:1"},
                })
            if "program_status" in args:
                return reply(args, {"records": []})
            self.fail(f"Unexpected probe {args}")

        with (
            patch.object(capabilities, "which", side_effect={"claude": "/bin/claude", "rex": "/bin/rex", "bun": "/bin/bun"}.get),
            patch.object(capabilities, "command", side_effect=run),
            patch.dict(capabilities.os.environ, {}, clear=True),
        ):
            result = capabilities.discover("claude", REX_BLOCK)
        self.assertEqual(result["claude", "rex"]["status"], "unavailable")
        self.assertEqual(result["claude", "rex"]["checks"]["execution"]["status"], "ready")
        self.assertEqual(result["claude", "rex"]["models"], [])
        self.assertEqual(result["codex", "rex"]["checks"]["runtime"]["status"], "unavailable")

    def test_native_alias_follows_known_parent_version_only_on_native_path(self):
        def run(*args, input=None, env=None):
            if args[:3] == ("claude", "auth", "status"):
                return reply(args, {"loggedIn": True})
            if args[:2] != ("claude", "-p"):
                self.fail(f"Unexpected probe {args}")
            request_id = json.loads(input)["request_id"]
            return reply(args, {"type": "control_response", "response": {
                "request_id": request_id,
                "response": {"models": [
                    model("opus", "claude-opus-5-5", "high", "xhigh"),
                    model("claude-opus-4-6", "claude-opus-4-6", "high"),
                ]},
            }})

        with (
            patch.object(capabilities, "which", side_effect={"claude": "/bin/claude"}.get),
            patch.object(capabilities, "command", side_effect=run),
        ):
            result = capabilities.discover("claude", parent_model="claude-opus-4-6")
        native = result["claude", "native"]
        self.assertEqual(native["status"], "unconfirmed")
        self.assertEqual(native["models"][0]["canonical"], "claude-opus-4-6")
        self.assertEqual(native["models"][0]["efforts"], ["high"])
        self.assertEqual(result["claude", "rex"]["models"][0]["canonical"], "claude-opus-5-5")

    def test_missing_family_alias_is_verified_with_a_second_catalog_query(self):
        options = {
            "claude-opus-5-5": {
                "opus": {"model": "opus", "canonical": "claude-opus-5-5", "family": "opus", "efforts": ["high"]},
                "claude-fable-5-2[1m]": {
                    "model": "claude-fable-5-2[1m]", "canonical": "claude-fable-5-2", "family": "fable", "efforts": ["high"],
                },
            },
            "fable": {"fable": {
                "model": "fable", "canonical": "claude-fable-5-2", "family": "fable", "efforts": ["high"],
            }},
        }
        with (
            patch.object(capabilities, "command", return_value=reply([], {"loggedIn": True})),
            patch.object(capabilities, "claude_model_options", side_effect=lambda model, env: (options[model].copy(), ())) as probe,
        ):
            check, models = capabilities.claude_catalog("claude-opus-5-5")
        self.assertEqual(check.status, "ready")
        self.assertIn(options["fable"]["fable"], models)
        self.assertEqual([call.args[0] for call in probe.call_args_list], ["claude-opus-5-5", "fable"])

    def test_missing_family_alias_cannot_add_an_unconfirmed_model(self):
        visible = {"model": "claude-fable-5-2", "canonical": "claude-fable-5-2", "family": "fable"}
        unrelated = {"model": "fable", "canonical": "hidden-fable", "family": "fable"}
        with (
            patch.object(capabilities, "command", return_value=reply([], {"loggedIn": True})),
            patch.object(capabilities, "claude_model_options", side_effect=[({visible["model"]: visible}, ()), ({"fable": unrelated}, ())]),
        ):
            _, models = capabilities.claude_catalog(None)
        self.assertEqual(models, [visible])

    def test_claude_aliases_follow_reported_version_and_picker_models(self):
        opus = capabilities.catalog_model("opus", "claude-opus-5-5", "opus", "anthropic", ["high"])
        sonnet = capabilities.catalog_model("sonnet", "claude-sonnet-5-5", "sonnet", "anthropic", ["medium"])
        fable = capabilities.catalog_model("fable", "claude-fable-5-2", "fable", "anthropic", ["high"])
        plan = {**sonnet, "model": "opusplan"}
        default = {**opus, "model": "default"}
        for version, best in [((2, 1, 346), opus), ((2, 1, 320), fable)]:
            baseline = {row["model"]: row for row in (opus, sonnet, fable, default)}
            with (
                self.subTest(version=version),
                patch.dict(capabilities.os.environ, {}, clear=True),
                patch.object(capabilities, "command", return_value=reply([], {"loggedIn": True})),
                patch.object(capabilities, "claude_model_options", side_effect=[
                    (baseline, version), ({"opusplan": plan}, version),
                ]),
            ):
                _, options = capabilities.claude_catalog(None)
                rows = {row["model"]: row for row in options}
                self.assertEqual(rows["best"]["canonical"], best["canonical"])
                self.assertEqual(rows["opusplan"]["canonical"], sonnet["canonical"])
                self.assertEqual(rows["default"]["canonical"], opus["canonical"])
                self.assertEqual(rows["sonnet[1m]"]["efforts"], ["medium"])
                self.assertTrue(rows["opus[1m]"]["explicit_only"])
                self.assertNotIn("haiku[1m]", rows)

    def test_context_alias_requires_advertised_or_native_context_support(self):
        sonnet = capabilities.catalog_model("sonnet", "claude-sonnet-4-6", "sonnet", "anthropic", ["high"])
        rows = {"sonnet": sonnet}
        capabilities.claude_context_alias(rows, "sonnet", {})
        self.assertNotIn("sonnet[1m]", rows)
        extended = {**sonnet, "model": "claude-sonnet-4-6[1m]"}
        rows[extended["model"]] = extended
        capabilities.claude_context_alias(rows, "sonnet", {"CLAUDE_CODE_DISABLE_1M_CONTEXT": "1"})
        self.assertNotIn("sonnet[1m]", rows)
        capabilities.claude_context_alias(rows, "sonnet", {})
        self.assertEqual(rows["sonnet[1m]"]["canonical"], "claude-sonnet-4-6")

    def test_codex_accepts_supported_hidden_ids_for_explicit_use(self):
        catalog = {"models": [
            {"slug": slug, "visibility": visibility, "supported_in_api": supported, "supported_reasoning_levels": [{"effort": "high"}]}
            for slug, visibility, supported in (
                ("gpt-6.2-sol", "list", True), ("gpt-5.6-sol", "hide", True), ("internal", "hide", False)
            )
        ]}
        with (
            patch.object(capabilities, "command", return_value=reply([], {})),
            patch.object(capabilities, "json_command", return_value=catalog),
        ):
            check, rows = capabilities.codex_catalog(None)
        self.assertEqual(check.status, "ready")
        self.assertEqual([row["model"] for row in rows], ["gpt-6.2-sol", "gpt-5.6-sol"])
        self.assertTrue(rows[1]["explicit_only"])

    def test_orca_probe_never_uses_gnome_orca_outside_linux_session(self):
        with (
            patch.object(capabilities.sys, "platform", "linux"),
            patch.dict(capabilities.os.environ, {}, clear=True),
            patch.object(capabilities, "which", return_value=None) as lookup,
        ):
            capabilities.orca_paths("codex", None)
            lookup.assert_called_once_with("orca-ide")

    def test_explicit_rex_target_must_be_local_to_apply_local_catalog(self):
        def run(*args, env=None):
            if "inspect" in args:
                return reply(args, {
                    "session_id": "session:1",
                    "block": {"block_id": REX_BLOCK, "window_id": "window:1", "host_id": "host:1"},
                } if env is None or local else {})
            if "program_status" in args:
                return reply(args, {"records": []})
            self.fail(f"Unexpected probe {args}")

        for local in (True, False):
            with (
                self.subTest(local=local),
                patch.object(capabilities, "which", return_value="/bin/tool"),
                patch.object(capabilities, "command", side_effect=run),
                patch.dict(capabilities.os.environ, {"REX_SERVER": "explicit"}, clear=True),
            ):
                check, _ = capabilities.rex_path(REX_BLOCK)
                self.assertEqual(check.status, "ready" if local else "unconfirmed")


if __name__ == "__main__":
    unittest.main()
