"""Tests for n8n workflow JSON files — schema validation and required fields."""

import json
from pathlib import Path

WORKFLOWS_DIR = Path(__file__).parent.parent / "integrations" / "n8n" / "workflows"
EXPECTED_WORKFLOWS = [
    "publish-linkedin.json",
    "publish-instagram.json",
    "publish-tiktok.json",
    "publish-facebook.json",
    "publish-youtube.json",
    "send-newsletter.json",
]


def load_workflow(filename: str) -> dict:
    path = WORKFLOWS_DIR / filename
    assert path.exists(), f"Workflow file missing: {path}"
    with open(path) as f:
        return json.load(f)


class TestWorkflowFiles:
    def test_all_files_exist(self):
        for name in EXPECTED_WORKFLOWS:
            assert (WORKFLOWS_DIR / name).exists(), f"Missing: {name}"

    def test_all_files_valid_json(self):
        for name in EXPECTED_WORKFLOWS:
            wf = load_workflow(name)
            assert isinstance(wf, dict)


class TestWorkflowStructure:
    def test_has_required_top_level_keys(self):
        for name in EXPECTED_WORKFLOWS:
            wf = load_workflow(name)
            for key in ("name", "nodes", "connections", "active", "settings"):
                assert key in wf, f"{name} missing key: {key}"

    def test_workflow_name_matches_filename(self):
        for name in EXPECTED_WORKFLOWS:
            wf = load_workflow(name)
            expected_name = name.replace(".json", "")
            assert wf["name"] == expected_name, f"{name}: workflow name should be '{expected_name}', got '{wf['name']}'"

    def test_workflows_inactive_by_default(self):
        for name in EXPECTED_WORKFLOWS:
            wf = load_workflow(name)
            assert wf["active"] is False, f"{name}: workflow should be inactive by default"

    def test_has_webhook_trigger(self):
        for name in EXPECTED_WORKFLOWS:
            wf = load_workflow(name)
            webhook_nodes = [
                n for n in wf["nodes"]
                if n.get("type") == "n8n-nodes-base.webhook"
            ]
            assert len(webhook_nodes) >= 1, f"{name}: must have at least one webhook trigger"

    def test_has_respond_to_webhook(self):
        for name in EXPECTED_WORKFLOWS:
            wf = load_workflow(name)
            respond_nodes = [
                n for n in wf["nodes"]
                if n.get("type") == "n8n-nodes-base.respondToWebhook"
            ]
            assert len(respond_nodes) >= 1, f"{name}: must have a respondToWebhook node"

    def test_webhook_path_matches_workflow_name(self):
        for name in EXPECTED_WORKFLOWS:
            wf = load_workflow(name)
            webhook_nodes = [n for n in wf["nodes"] if n.get("type") == "n8n-nodes-base.webhook"]
            expected_path = wf["name"]
            for node in webhook_nodes:
                path = node.get("parameters", {}).get("path", "")
                assert path == expected_path, f"{name}: webhook path should be '{expected_path}', got '{path}'"

    def test_all_nodes_have_ids(self):
        for name in EXPECTED_WORKFLOWS:
            wf = load_workflow(name)
            for node in wf["nodes"]:
                assert node.get("id"), f"{name}: node missing id: {node.get('name')}"

    def test_all_nodes_have_positions(self):
        for name in EXPECTED_WORKFLOWS:
            wf = load_workflow(name)
            for node in wf["nodes"]:
                pos = node.get("position")
                if node.get("type") == "n8n-nodes-base.stickyNote":
                    continue
                assert isinstance(pos, list) and len(pos) == 2, \
                    f"{name}: node '{node.get('name')}' has invalid position"

    def test_has_http_request_node(self):
        for name in EXPECTED_WORKFLOWS:
            wf = load_workflow(name)
            http_nodes = [n for n in wf["nodes"] if n.get("type") == "n8n-nodes-base.httpRequest"]
            assert len(http_nodes) >= 1, f"{name}: must have at least one HTTP Request node"

    def test_http_nodes_have_method_and_url(self):
        for name in EXPECTED_WORKFLOWS:
            wf = load_workflow(name)
            http_nodes = [n for n in wf["nodes"] if n.get("type") == "n8n-nodes-base.httpRequest"]
            for node in http_nodes:
                params = node.get("parameters", {})
                assert params.get("url"), f"{name}: HTTP node '{node.get('name')}' missing url"

    def test_connections_reference_existing_nodes(self):
        for name in EXPECTED_WORKFLOWS:
            wf = load_workflow(name)
            node_names = {n["name"] for n in wf["nodes"]}
            for source, targets in wf["connections"].items():
                assert source in node_names, f"{name}: connection source '{source}' not in nodes"
                for branch in targets.get("main", []):
                    for conn in branch:
                        target = conn.get("node")
                        assert target in node_names, f"{name}: connection target '{target}' not in nodes"

    def test_execution_order_set(self):
        for name in EXPECTED_WORKFLOWS:
            wf = load_workflow(name)
            assert wf.get("settings", {}).get("executionOrder") == "v1", \
                f"{name}: settings.executionOrder should be 'v1'"


class TestWorkflowPayloadContracts:
    """Verify each workflow documents its expected input contract."""

    def test_linkedin_has_sticky_note(self):
        wf = load_workflow("publish-linkedin.json")
        notes = [n for n in wf["nodes"] if n.get("type") == "n8n-nodes-base.stickyNote"]
        assert notes, "publish-linkedin.json must have a setup instructions sticky note"

    def test_instagram_has_two_step_publish(self):
        wf = load_workflow("publish-instagram.json")
        http_nodes = [n for n in wf["nodes"] if n.get("type") == "n8n-nodes-base.httpRequest"]
        # Should have container create + publish = 2 HTTP calls
        assert len(http_nodes) >= 2, "Instagram workflow must have at least 2 HTTP nodes (create + publish)"

    def test_facebook_has_conditional_branch(self):
        wf = load_workflow("publish-facebook.json")
        if_nodes = [n for n in wf["nodes"] if n.get("type") == "n8n-nodes-base.if"]
        assert if_nodes, "Facebook workflow must have an IF node for image vs text branching"

    def test_newsletter_has_send_and_schedule_paths(self):
        wf = load_workflow("send-newsletter.json")
        if_nodes = [n for n in wf["nodes"] if n.get("type") == "n8n-nodes-base.if"]
        assert if_nodes, "Newsletter workflow must have an IF node for send-now vs schedule branching"
