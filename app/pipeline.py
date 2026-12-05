import reflex as rx

import json
import re

STAGE_TITLES = [
    "Boot & Input Gate",
    "Type Coercion & Sanitization",
    "State Hydration",
    "Intent Routing",
    "Execution Engines",
    "State Commit & Output",
]
ENGINE_OPTIONS = [
    "05A Local Native Actions",
    "05B External API / LLM Engine",
    "05C Local Script / Shell Bridge",
]
NATIVE_OPTIONS = [
    "Apple Notes",
    "Reminders",
    "Calendar",
    "Files",
    "Health",
    "Device Settings",
]
BRIDGE_OPTIONS = [
    "Run Script Over SSH",
    "URL-scheme / App Intent to a-Shell",
    "URL-scheme / App Intent to Scriptable",
    "URL-scheme / App Intent to Working Copy",
]
COERCION_OPTIONS = [
    "Get Text from Input",
    "Get URLs from Input",
    "Get Dictionary from Input",
]
ROUTING_OPTIONS = ["Equals", "Contains", "Match Text", "Choose from Menu"]
FLAG_LABELS = {
    "explicit_coercion": "Explicit coercion before conditions",
    "file_error_if_not_found": "Error If Not Found (leave off for first-run recovery)",
    "initialize_defaults": "Initialize missing state and merge defaults",
    "named_cross_branch_variables": "Set named variables across branches",
    "resize_images": "Resize Image before encoding",
    "continue_in_shortcuts_app": "Continue in Shortcuts App for heavy work",
    "explicit_timeout": "Explicit HTTP timeout and retry budget",
    "native_dictionary_body": "Build body with native Dictionary actions",
    "raw_json_interpolation": "Raw user-text interpolation in JSON (risk)",
}


def pipeline_defaults() -> list[dict[str, str]]:
    bindings = [
        ("ShortcutInput", "GatedInput"),
        ("ShortcutInput", "NormalizedText"),
        ("ConfigFile", "StateDict"),
        ("NormalizedText", "SelectedBranch"),
        ("PayloadDict", "APIResponse"),
        ("updatedState", "finalResult"),
    ]
    return [
        {
            "id": f"{index + 1:02d}",
            "title": title,
            "input_binding": bindings[index][0],
            "output_binding": bindings[index][1],
            "coercion": "Get Text from Input",
            "condition": "Equals",
            "command": "sync",
            "engine": ENGINE_OPTIONS[0],
            "native_action": "Apple Notes",
            "bridge": BRIDGE_OPTIONS[0],
            "http_method": "POST",
            "endpoint": "https://api.example.com/v1",
            "body_json": '{"command": "sync"}',
        }
        for index, title in enumerate(STAGE_TITLES)
    ]


def safety_defaults() -> dict[str, bool]:
    return {key: False for key in FLAG_LABELS}


def normalize_pipeline(
    stages: list[dict[str, str]], flags: dict[str, bool]
) -> tuple[list[dict[str, str]], dict[str, bool]]:
    defaults = pipeline_defaults()
    seen: set[str] = set()
    for stage in stages:
        identifier = stage.get("id", "")
        if (
            identifier not in {item["id"] for item in defaults}
            or identifier in seen
        ):
            raise ValueError(
                "Pipeline stages require distinct IDs 01 through 06."
            )
        seen.add(identifier)
        target = defaults[int(identifier) - 1]
        if set(stage) - set(target):
            raise ValueError("Unknown pipeline stage fields are not accepted.")
        target.update(stage)
    if set(flags) - set(FLAG_LABELS):
        raise ValueError("Unknown safety flags are not accepted.")
    merged_flags = safety_defaults()
    merged_flags.update(flags)
    return defaults, merged_flags


def validate_pipeline(
    stages: list[dict[str, str]], flags: dict[str, bool]
) -> dict[str, str]:
    from app.specification import contains_credentials, parse_json

    errors: dict[str, str] = {}
    try:
        normalized, _ = normalize_pipeline(stages, flags)
    except ValueError as error:
        return {"pipeline": str(error)}
    if len(stages) != 6:
        errors["pipeline"] = "The pipeline must contain all six stages."
    for index, stage in enumerate(normalized):
        prefix = stage["id"]
        if stage["title"] != STAGE_TITLES[index]:
            errors[f"{prefix}.title"] = "Use the canonical stage title."
        for key, value in stage.items():
            if len(value.encode("utf-8")) > (
                4096 if key == "body_json" else 240
            ):
                errors[f"{prefix}.{key}"] = (
                    "Metadata is too long (body: 4 KB; other fields: 240 bytes)."
                )
            if contains_credentials(value):
                errors[f"{prefix}.{key}"] = (
                    "Metadata only; credentials are not accepted."
                )
        for key in ("input_binding", "output_binding"):
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", stage[key]):
                errors[f"{prefix}.{key}"] = (
                    "Use a nonempty named binding: letter/underscore, then letters, numbers or underscores (max 64)."
                )
        for key, options in {
            "coercion": COERCION_OPTIONS,
            "condition": ROUTING_OPTIONS,
            "engine": ENGINE_OPTIONS,
            "native_action": NATIVE_OPTIONS,
            "bridge": BRIDGE_OPTIONS,
            "http_method": ["POST", "GET"],
        }.items():
            if stage[key] not in options:
                errors[f"{prefix}.{key}"] = "Choose a supported option."
        if prefix == "04":
            if not stage["command"].strip():
                errors["04.command"] = "Enter a command or menu label."
            elif stage["condition"] == "Match Text":
                try:
                    re.compile(stage["command"])
                except re.error:
                    errors["04.command"] = "Enter a valid match pattern."
        if prefix == "05":
            if not re.fullmatch(
                r"https://[^\s?#@]+(?:\?[^\s#@]*)?", stage["endpoint"]
            ):
                errors["05.endpoint"] = (
                    "Use an HTTPS endpoint without credentials or fragments."
                )
            try:
                if not isinstance(parse_json(stage["body_json"]), dict):
                    errors["05.body_json"] = (
                        "Request body metadata must be a JSON dictionary."
                    )
            except ValueError as error:
                errors["05.body_json"] = str(error)
    outputs = [stage["output_binding"] for stage in normalized]
    if len(set(outputs)) != len(outputs):
        errors["pipeline.bindings"] = (
            "Output binding names must be distinct across stages."
        )
    return errors


def stage_views(
    fields: dict[str, str], stages: list[dict[str, str]], flags: dict[str, bool]
) -> list[dict[str, str]]:
    path = fields["file_path"]
    relative = path.removeprefix("Shortcuts/")
    fallback = fields["fallback"]
    if fallback == "Ask For [Type]":
        fallback = f"Ask for Input ({fields['ask_for_type']})"
    descriptions = [
        f"Shortcut Input → Count → if empty: {fallback}",
        f"{stages[1]['coercion']} → {stages[1]['output_binding']}; normalize before routing.",
        f"Get File from Folder → Get Dictionary from Input at {path}. If file has no value: initialize default dictionary; merge defaults.",
        f"{stages[3]['condition']}: match {json.dumps(stages[3]['command'])} → named branch {stages[3]['output_binding']}",
        f"{stages[4]['engine']}: {stages[4]['native_action'] if stages[4]['engine'] == ENGINE_OPTIONS[0] else stages[4]['bridge'] if stages[4]['engine'] == ENGINE_OPTIONS[2] else 'Get Contents of URL; POST/GET; JSON Dictionary body; Bearer auth label only (no secrets)'}",
        f"Save File (overwrite) at {path} → {fields['delivery_target']}",
    ]
    identifiers = [
        "Shortcut Input / Count / fallback — descriptive actions; no verified IDs supplied",
        {
            COERCION_OPTIONS[0]: "is.workflow.actions.detect.text",
            COERCION_OPTIONS[
                1
            ]: "Get URLs from Input — no verified identifier supplied",
            COERCION_OPTIONS[2]: "is.workflow.actions.detect.dictionary",
        }.get(stages[1]["coercion"], ""),
        "is.workflow.actions.documentpicker.open + is.workflow.actions.detect.dictionary",
        {
            "Equals": "is.workflow.actions.conditional",
            "Contains": "is.workflow.actions.conditional",
            "Match Text": "Match Text — no verified identifier supplied",
            "Choose from Menu": "is.workflow.actions.choosefrommenu",
        }.get(stages[3]["condition"], ""),
        "is.workflow.actions.downloadurl"
        if stages[4]["engine"] == ENGINE_OPTIONS[1]
        else "Native / bridge actions — no verified identifiers supplied",
        "is.workflow.actions.documentpicker.save + is.workflow.actions.output (reference Stop and Output; chosen delivery may differ)",
    ]
    params = [
        {
            "Input": stages[0]["input_binding"],
            "Count": "items",
            "Fallback": fallback,
        },
        {
            "Input": stages[1]["input_binding"],
            "Output": stages[1]["output_binding"],
            "ExplicitCoercion": flags["explicit_coercion"],
        },
        {
            "WFGetFilePath": relative,
            "WFFileErrorIfNotFound": flags["file_error_if_not_found"],
            "InitializeAndMergeDefaults": flags["initialize_defaults"],
            "DefaultState": fields["defaults_json"],
        },
        {
            "WFCondition": {"Equals": 4, "Contains": 99}.get(
                stages[3]["condition"], stages[3]["condition"]
            ),
            "Command": stages[3]["command"],
            "Input": stages[3]["input_binding"],
            "Branch": stages[3]["output_binding"],
        },
        {
            "WFHTTPMethod": stages[4]["http_method"],
            "WFHTTPBodyType": "JSON",
            "WFHTTPHeaders": {"Content-Type": "application/json"},
            "AuthenticationLabel": "Bearer auth (runtime configuration only; no secrets)",
            "URL": stages[4]["endpoint"],
            "BodyMetadata": stages[4]["body_json"],
            "TimeoutSeconds": fields["http_timeout_seconds"],
            "MaxRetries": fields["max_retries"],
        }
        if stages[4]["engine"] == ENGINE_OPTIONS[1]
        else {
            "Engine": stages[4]["engine"],
            "Action": stages[4]["native_action"]
            if stages[4]["engine"] == ENGINE_OPTIONS[0]
            else stages[4]["bridge"],
        },
        {
            "WFFileDestinationPath": relative,
            "WFSaveFileOverwrite": True,
            "DeliveryTarget": fields["delivery_target"],
        },
    ]
    return [
        {
            **stage,
            "description": descriptions[index],
            "identifiers": identifiers[index],
            "parameters": json.dumps(
                params[index], indent=2, ensure_ascii=True
            ),
            "binding": f"{stage['input_binding']} → {stage['output_binding']}",
        }
        for index, stage in enumerate(stages)
    ]


def guardrail_findings(
    fields: dict[str, str],
    choices: dict[str, list[str]],
    stages: list[dict[str, str]],
    flags: dict[str, bool],
) -> list[dict[str, str]]:
    errors = validate_pipeline(stages, flags)
    routing = stages[3]
    conditional = routing["condition"] != "Choose from Menu"
    coercion_ok = (
        flags["explicit_coercion"]
        and routing["input_binding"] == stages[1]["output_binding"]
        and routing["input_binding"]
        not in {"ShortcutInput", stages[0]["input_binding"]}
        and stages[1]["coercion"] in COERCION_OPTIONS[:2]
    )
    constrained = bool(
        set(choices["surfaces"])
        & {"ActionExtension (Share Sheet)", "WatchKit / Companion"}
    )
    large = bool(set(choices["accepted_types"]) & {"Images", "PDFs"})
    network = (
        stages[4]["engine"] == ENGINE_OPTIONS[1]
        or fields["delivery_target"] == "Webhook POST"
    )
    try:
        window = int(fields["max_execution_window_seconds"])
        timeout = int(fields["http_timeout_seconds"])
        retries = int(fields["max_retries"])
        budget_ok = (
            timeout > 0
            and 0 <= retries <= 5
            and timeout * (retries + 1) <= window
            and (
                not constrained
                or window <= 30
                or flags["continue_in_shortcuts_app"]
            )
        )
    except ValueError:
        budget_ok = False
    memory_ok = (
        not large
        or flags["continue_in_shortcuts_app"]
        or ("PDFs" not in choices["accepted_types"] and flags["resize_images"])
    )
    bindings_ok = not any("binding" in key for key in errors)
    configs = [
        (
            "IOS-01",
            "Critical",
            "Silent If Type Mismatch",
            conditional,
            coercion_ok,
            "Declare explicit text/URL coercion and route through its output, not raw Shortcut Input. Dictionary input needs explicit value/type casting; this outline does not inspect it.",
        ),
        (
            "IOS-02",
            "Critical",
            "Missing State File Crash",
            True,
            not flags["file_error_if_not_found"]
            and flags["initialize_defaults"],
            "WFFileErrorIfNotFound must be false. Check If [File] has any value; initialize a default dictionary when missing and merge defaults.",
        ),
        (
            "IOS-03",
            "High",
            "Magic Variable UUID Orphaned on Edit",
            True,
            flags["named_cross_branch_variables"] and bindings_ok,
            "Use valid, distinct named outputs across branches. Verify Magic Variable pills after edits; actual OutputUUID references cannot be checked here.",
        ),
        (
            "IOS-04",
            "High",
            "Background Memory & Timeout Termination",
            constrained or network,
            (not constrained or memory_ok)
            and (not network or flags["explicit_timeout"] and budget_ok)
            and (not constrained or budget_ok),
            f"Request budget: timeout × (retries + 1) must fit the total window; allow extra time for other actions. Share Sheet/Watch guidance ~30s; foreground ~2m; memory ~30–50MB. Estimates only, not enforcement. Resize images or hand off heavy/PDF work.",
        ),
        (
            "IOS-05",
            "Medium",
            "Unescaped JSON String Interpolation",
            network,
            flags["native_dictionary_body"]
            and not flags["raw_json_interpolation"],
            "For 05B or Webhook POST, construct request bodies with native Dictionary / Set Dictionary Value actions, not raw user-text JSON interpolation.",
        ),
    ]
    return [
        {
            "id": identifier,
            "severity": severity,
            "title": title,
            "status": "Not applicable"
            if not applicable
            else "Configured"
            if configured
            else "Needs attention",
            "detail": detail,
        }
        for identifier, severity, title, applicable, configured, detail in configs
    ]


def safe_export_filename(name: str, outline: bool = False) -> str:
    stem = (
        re.sub(r"[^A-Za-z0-9_-]+", "-", name).strip("-_")[:80]
        or "shortcut-draft"
    )
    if stem.upper() in {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{number}" for number in range(1, 10)),
        *(f"LPT{number}" for number in range(1, 10)),
    }:
        stem = f"draft-{stem}"
    return f"{stem}{'.cherri.txt' if outline else '.json'}"


def draft_outline(
    fields: dict[str, str], stages: list[dict[str, str]], flags: dict[str, bool]
) -> str:
    lines = [
        "// DRAFT CHERRI OUTLINE — UNCOMPILED / UNVERIFIED / NOT EXECUTABLE",
        "// Specification-only reference. Not a .shortcut bundle; no compiler or Apple runtime inspection.",
        f"// Shortcut name: {json.dumps(fields['shortcut_name'], ensure_ascii=True)}",
        "// All syntax below is commented user-provided reference, not verified compiler functions.",
    ]
    for stage in stage_views(fields, stages, flags):
        lines.extend(
            [
                f"// Stage {stage['id']} — {stage['title']}",
                f"// Description: {json.dumps(stage['description'], ensure_ascii=True)}",
                f"// Actions: {json.dumps(stage['identifiers'], ensure_ascii=True)}",
                f"// Binding: {json.dumps(stage['binding'], ensure_ascii=True)}",
            ]
        )
        lines.extend(f"// {line}" for line in stage["parameters"].splitlines())
    path = json.dumps(fields["file_path"], ensure_ascii=True)
    command = json.dumps(stages[3]["command"], ensure_ascii=True)
    endpoint = json.dumps(stages[4]["endpoint"], ensure_ascii=True)
    lines.extend(
        [
            "// User reference examples (not generated executable code; names may differ from edited bindings):",
            "// const text = getText(ShortcutInput)",
            f"// const config = getDictionary(getFile({path}, false))",
            f"// if text == {command} {{ ... }} else {{ ... }}",
            f"// const res = downloadURL({endpoint}, {json.dumps(stages[4]['http_method'])}, headers, body)",
            f"// saveFile(updatedState, {path}, true); output(finalResult)",
            f"// Self-declared safety flags: {json.dumps(flags, sort_keys=True)}",
            "// Choose the actual engine, conditions, missing-file branch, defaults merge and delivery in Shortcuts; verify manually.",
        ]
    )
    return "\n".join(lines)
