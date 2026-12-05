import reflex as rx

import json

import pytest

from app.pipeline import (
    ENGINE_OPTIONS,
    draft_outline,
    guardrail_findings,
    normalize_pipeline,
    pipeline_defaults,
    safe_export_filename,
    safety_defaults,
    stage_views,
    validate_pipeline,
)
from app.specification import (
    Pipeline,
    deserialize_specification,
    initial_choices,
    initial_fields,
    serialize_specification,
    specification_from_editor,
)


def safe_configuration():
    fields, choices = initial_fields(), initial_choices()
    stages, flags = pipeline_defaults(), safety_defaults()
    stages[4]["engine"] = ENGINE_OPTIONS[1]
    fields["http_timeout_seconds"] = "8"
    fields["max_retries"] = "2"
    choices["surfaces"] = ["ActionExtension (Share Sheet)"]
    choices["accepted_types"] = ["Images"]
    for key in (
        "explicit_coercion",
        "initialize_defaults",
        "named_cross_branch_variables",
        "resize_images",
        "explicit_timeout",
        "native_dictionary_body",
    ):
        flags[key] = True
    return fields, choices, stages, flags


def statuses(fields, choices, stages, flags):
    return {
        finding["id"]: finding["status"]
        for finding in guardrail_findings(fields, choices, stages, flags)
    }


def test_six_stages_and_exact_reference_parameters():
    stages, flags = pipeline_defaults(), safety_defaults()
    views = stage_views(initial_fields(), stages, flags)
    assert [stage["id"] for stage in views] == [
        "01",
        "02",
        "03",
        "04",
        "05",
        "06",
    ]
    assert views[1]["identifiers"] == "is.workflow.actions.detect.text"
    assert views[1]["binding"] == "ShortcutInput → NormalizedText"
    assert views[2]["binding"] == "ConfigFile → StateDict"
    assert json.loads(views[2]["parameters"])["WFFileErrorIfNotFound"] is False
    assert json.loads(views[2]["parameters"])["WFGetFilePath"] == "config.json"
    assert json.loads(views[3]["parameters"])["WFCondition"] == 4
    stages[3]["condition"] = "Contains"
    stages[4]["engine"] = ENGINE_OPTIONS[1]
    views = stage_views(initial_fields(), stages, flags)
    assert json.loads(views[3]["parameters"])["WFCondition"] == 99
    assert views[4]["identifiers"] == "is.workflow.actions.downloadurl"
    assert views[4]["binding"] == "PayloadDict → APIResponse"
    params = json.loads(views[4]["parameters"])
    assert params["WFHTTPMethod"] == "POST"
    assert params["WFHTTPBodyType"] == "JSON"
    assert params["WFHTTPHeaders"] == {"Content-Type": "application/json"}
    assert json.loads(views[5]["parameters"])["WFSaveFileOverwrite"] is True


def test_derived_path_fallback_and_delivery():
    fields = initial_fields()
    fields.update(
        file_path="Shortcuts/team/state.json",
        fallback="Get Clipboard",
        delivery_target="Stop and Output",
    )
    views = stage_views(fields, pipeline_defaults(), safety_defaults())
    assert "Get Clipboard" in views[0]["description"]
    assert (
        json.loads(views[2]["parameters"])["WFGetFilePath"] == "team/state.json"
    )
    assert (
        json.loads(views[5]["parameters"])["WFFileDestinationPath"]
        == "team/state.json"
    )
    assert "Stop and Output" in views[5]["description"]
    fields["fallback"] = "Continue"
    assert (
        "Continue"
        in stage_views(fields, pipeline_defaults(), safety_defaults())[0][
            "description"
        ]
    )


def test_risky_and_safe_self_declared_configuration():
    fields, choices, stages, flags = safe_configuration()
    assert set(statuses(fields, choices, stages, flags).values()) == {
        "Configured"
    }
    risky = safety_defaults()
    risky["file_error_if_not_found"] = True
    risky["raw_json_interpolation"] = True
    assert set(statuses(fields, choices, stages, risky).values()) == {
        "Needs attention"
    }


def test_raw_input_cannot_claim_coercion_and_dictionary_needs_casting():
    fields, choices, stages, flags = safe_configuration()
    stages[3]["input_binding"] = "ShortcutInput"
    assert (
        statuses(fields, choices, stages, flags)["IOS-01"] == "Needs attention"
    )
    stages[3]["input_binding"] = "NormalizedText"
    stages[1]["coercion"] = "Get Dictionary from Input"
    assert (
        statuses(fields, choices, stages, flags)["IOS-01"] == "Needs attention"
    )
    stages[3]["condition"] = "Choose from Menu"
    assert (
        statuses(fields, choices, stages, flags)["IOS-01"] == "Not applicable"
    )


def test_missing_file_named_binding_and_raw_json_risks():
    fields, choices, stages, flags = safe_configuration()
    flags["file_error_if_not_found"] = True
    assert (
        statuses(fields, choices, stages, flags)["IOS-02"] == "Needs attention"
    )
    stages[2]["output_binding"] = "bad binding"
    assert (
        statuses(fields, choices, stages, flags)["IOS-03"] == "Needs attention"
    )
    flags["raw_json_interpolation"] = True
    assert (
        statuses(fields, choices, stages, flags)["IOS-05"] == "Needs attention"
    )


def test_retry_budget_and_pdf_handoff():
    fields, choices, stages, flags = safe_configuration()
    fields["http_timeout_seconds"] = "15"
    assert (
        statuses(fields, choices, stages, flags)["IOS-04"] == "Needs attention"
    )
    fields["http_timeout_seconds"] = "8"
    choices["accepted_types"] = ["PDFs"]
    assert (
        statuses(fields, choices, stages, flags)["IOS-04"] == "Needs attention"
    )
    flags["continue_in_shortcuts_app"] = True
    assert statuses(fields, choices, stages, flags)["IOS-04"] == "Configured"
    fields["http_timeout_seconds"] = "bad"
    assert (
        statuses(fields, choices, stages, flags)["IOS-04"] == "Needs attention"
    )


def test_network_not_applicable_except_webhook():
    fields, choices = initial_fields(), initial_choices()
    stages, flags = pipeline_defaults(), safety_defaults()
    found = statuses(fields, choices, stages, flags)
    assert found["IOS-04"] == "Not applicable"
    assert found["IOS-05"] == "Not applicable"
    fields["delivery_target"] = "Webhook POST"
    assert (
        statuses(fields, choices, stages, flags)["IOS-05"] == "Needs attention"
    )


@pytest.mark.parametrize(
    "binding", ["", "bad binding", "2result", "result-name", "x" * 65]
)
def test_invalid_binding_blocks_metadata(binding):
    stages = pipeline_defaults()
    stages[1]["output_binding"] = binding
    assert "02.output_binding" in validate_pipeline(stages, safety_defaults())
    with pytest.raises(ValueError):
        Pipeline(stages=stages, safety_flags=safety_defaults())


def test_duplicate_outputs_and_unknown_metadata_rejected():
    stages = pipeline_defaults()
    stages[1]["output_binding"] = stages[0]["output_binding"]
    assert "pipeline.bindings" in validate_pipeline(stages, safety_defaults())
    with pytest.raises(ValueError):
        normalize_pipeline([{"id": "07"}], {})
    with pytest.raises(ValueError):
        normalize_pipeline([], {"unknown": True})


def test_complete_pipeline_and_flags_round_trip():
    fields, choices, stages, flags = safe_configuration()
    stages[3]["command"] = 'sync "quoted"\nsecond line'
    stages[3]["condition"] = "Contains"
    stages[4]["body_json"] = json.dumps({"text": 'a "quote"\nand a newline'})
    stages[5]["input_binding"] = "UpdatedConfig"
    spec = specification_from_editor(
        fields, choices, Pipeline(stages=stages, safety_flags=flags)
    )
    imported = deserialize_specification(serialize_specification(spec))
    assert imported.pipeline.stages == stages
    assert imported.pipeline.safety_flags == flags
    assert imported.model_dump() == spec.model_dump()


def test_legacy_pipeline_normalizes_without_losing_flags():
    stages, flags = normalize_pipeline(
        [{"id": "04", "command": "custom"}], {"explicit_coercion": True}
    )
    assert len(stages) == 6
    assert stages[3]["command"] == "custom"
    assert flags["explicit_coercion"] is True
    assert set(flags) == set(safety_defaults())


def test_outline_escapes_text_and_paths_and_comments_every_line():
    fields, choices, stages, flags = safe_configuration()
    fields["shortcut_name"] = 'My "Shortcut"\n// injected'
    fields["file_path"] = 'Shortcuts/quoted"file.json'
    stages[3]["command"] = 'sync"\noutput(danger)'
    outline = draft_outline(fields, stages, flags)
    assert all(line.startswith("//") for line in outline.splitlines())
    assert "UNCOMPILED / UNVERIFIED / NOT EXECUTABLE" in outline
    assert json.dumps(fields["shortcut_name"]) in outline
    assert json.dumps(fields["file_path"]) in outline
    assert json.dumps(stages[3]["command"]) in outline
    assert "\noutput(danger)" not in outline
    assert (
        sum(line.startswith("// Stage ") for line in outline.splitlines()) == 6
    )
    assert "// const text = getText(ShortcutInput)" in outline
    assert (
        '// const res = downloadURL("https://api.example.com/v1", "POST", headers, body)'
        in outline
    )


@pytest.mark.parametrize(
    "name", ["../../Shortcut", "", "🧩", "a\n/b\\c", "x" * 200]
)
def test_safe_export_filenames(name):
    for outline in (False, True):
        filename = safe_export_filename(name, outline)
        assert (
            "/" not in filename
            and "\\" not in filename
            and "\n" not in filename
        )
        assert ".." not in filename
        assert filename.endswith(".cherri.txt" if outline else ".json")
        assert len(filename) <= 91
