"""Offline checks of the MCP tool surface (no FreeCAD needed)."""

import asyncio
import json
from pathlib import Path

import pytest

from wavesim_agent_mcp import server
from wavesim_agent_mcp.paths import Project


def _tools():
    return {t.name: t for t in asyncio.run(server.server.list_tools())}


def test_catalog_tools_registered():
    tools = _tools()
    for name in ("create_box", "fillet", "add_modal_port", "add_probe", "set_mesh",
                 "validate_setup", "screenshot", "start_run", "get_progress",
                 "export_results", "read_output", "run_sweep", "write_params",
                 "check_environment", "modify_object", "get_object",
                 "add_current_loop", "add_current_port", "capture_window"):
        assert name in tools, name


def test_no_code_execution_or_raw_document_tools():
    tools = _tools()
    forbidden = {"exec", "eval", "execute", "run_python", "write_file", "new_document",
                 "open_document", "save_document", "close_document", "export_job",
                 "sync_params_to_spreadsheet", "model_fingerprint", "get_object_props",
                 "set_object_props", "new_simulation"}
    assert not forbidden & set(tools)


def test_generated_schemas_hide_doc_and_sim():
    for tool in _tools().values():
        props = tool.input_schema.get("properties", {})
        assert "doc" not in props and "sim" not in props and "progress" not in props, \
            tool.name


def test_magnetostatic_arguments_exposed():
    tools = _tools()
    for name, args in (("set_solver_mode", {"extract_inductance"}),
                       ("set_domain", {"ms_boundaries"}),
                       ("create_material", {"carries_current"}),
                       ("set_material", {"carries_current"}),
                       ("add_current_loop", {"curve", "path", "circle", "current",
                                             "reverse", "label"}),
                       ("add_current_port", {"terminal_a", "terminal_b", "current",
                                             "voltage", "label"})):
        assert args <= set(tools[name].input_schema["properties"]), name
    assert "magnetostatic" in tools["set_solver_mode"].description


def test_capture_window_takes_no_path():
    """The output path is the server's to choose (previews/), never the agent's."""
    props = _tools()["capture_window"].input_schema["properties"]
    assert set(props) == {"object", "options", "width", "height"}


class _FakeCtx:
    """Stands in for AgentContext: a project and the recorded bridge calls."""

    def __init__(self, project):
        self._project, self.calls = project, []

    def require_project(self):
        return self._project

    def guard_modify(self):
        pass

    def call(self, name, **kwargs):
        self.calls.append((name, kwargs))
        Path(kwargs["path"]).write_bytes(b"\x89PNG\r\n\x1a\n")
        return {"path": kwargs["path"], "kind": "result", "width": 10, "height": 10}


def test_capture_window_saves_into_previews(tmp_path, monkeypatch):
    project = Project(tmp_path / "demo")
    project.ensure_layout()
    fake = _FakeCtx(project)
    monkeypatch.setattr(server, "ctx", fake)
    out = server.capture_window(object="Inductance matrix", options={"combo": ["Bz"]})
    (name, kwargs), = fake.calls
    assert name == "capture_window" and kwargs["obj"] == "Inductance matrix"
    assert kwargs["options"] == {"combo": ["Bz"]} and "width" not in kwargs
    assert json.loads(out[0])["path"] == "previews/01_window_inductance_matrix.png"
    for bad in ({"width": 100}, {"width": 10, "height": 100}):
        with pytest.raises(server.ToolError):
            server.capture_window(object="x", **bad)


def test_create_project_rejects_unknown_mode(tmp_path, monkeypatch):
    fake = _FakeCtx(None)
    fake.projects_root = lambda: tmp_path
    monkeypatch.setattr(server, "ctx", fake)
    with pytest.raises(server.ToolError, match="magnetostatic"):
        server.create_project("x", solver_mode="nonsense")
    assert not (tmp_path / "x").exists()


def test_param_docs_parsing():
    doc = ("Make it.\n\n:param label: unique label.\n:param width, height: pixels\n"
           "    continued.\n:returns: x")
    out = server._param_docs(doc)
    assert out["label"] == "unique label."
    assert out["width"] == out["height"] == "pixels continued."


def test_expected_dimensions():
    assert server._expected_dim("radius") == "length"
    assert server._expected_dim("max_frequency") == "frequency"
    assert server._expected_dim("angle") == "angle"
    assert server._expected_dim("volts") == "voltage"
    assert server._expected_dim("current") == "current"
    assert server._expected_dim("carries_current") is None
    assert server._expected_dim("label") is None


def test_catalog_matches_expected_api_version():
    from wavesim_agent_mcp.rpc_client import EXPECTED_API_VERSION
    catalog = json.loads(server._CATALOG_PATH.read_text(encoding="utf-8"))
    assert catalog["api_version"] == EXPECTED_API_VERSION
    names = {f["name"] for f in catalog["functions"]}
    assert set(server._PROXIES) <= names
