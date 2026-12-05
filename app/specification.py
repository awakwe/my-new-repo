import reflex as rx

import json
import re
from pathlib import PurePosixPath
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    ValidationError,
    model_validator,
)

SURFACES = [
    "ActionExtension (Share Sheet)",
    "QuickActions / Home Screen",
    "Action Button / Back Tap / Siri",
    "Personal Automation",
    "WatchKit / Companion",
]
TRIGGERS = ["Time of Day", "Focus Mode", "App Open", "NFC", "Wi-Fi"]
INPUTS = [
    "URLs",
    "Rich Text",
    "Plain Text",
    "Images",
    "PDFs",
    "Files",
    "App Intents",
    "None",
]
FALLBACKS = ["Ask For [Type]", "Get Clipboard", "Continue"]
ASK_TYPES = ["Text", "Number", "URL", "Date", "Time", "Date and Time"]
OUTPUTS = [
    "Copy to Clipboard",
    "Show Result / Quick Look",
    "Save to iCloud Drive",
    "Append to Apple Notes",
    "Webhook POST",
    "Stop and Output",
]
from app.pipeline import (
    normalize_pipeline,
    pipeline_defaults,
    safety_defaults,
    validate_pipeline,
)

MAX_JSON_BYTES = 65536


class MetadataModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Identity(MetadataModel):
    shortcut_name: str
    workflow_bundle_identifier: str
    workflow_version: str
    target_runtime: str
    plist_schema_format: str
    sf_symbol: str
    background_color: str


class Execution(MetadataModel):
    surfaces: list[str]
    automation_triggers: list[str]


class InputContract(MetadataModel):
    accepted_types: list[str]
    fallback: str
    ask_for_type: str


class OutputContract(MetadataModel):
    delivery_target: str


class StateContract(MetadataModel):
    file_path: str
    defaults: dict[str, JsonValue]


class NetworkPolicy(MetadataModel):
    max_execution_window_seconds: int = Field(gt=0, le=86400)
    http_timeout_seconds: int = Field(gt=0, le=3600)
    max_retries: int = Field(ge=0, le=5)


class Pipeline(MetadataModel):
    stages: list[dict[str, str]] = Field(default_factory=pipeline_defaults)
    safety_flags: dict[str, bool] = Field(default_factory=safety_defaults)

    @model_validator(mode="after")
    def check_pipeline(self):
        self.stages, self.safety_flags = normalize_pipeline(
            self.stages, self.safety_flags
        )
        errors = validate_pipeline(self.stages, self.safety_flags)
        if errors:
            raise ValueError("; ".join(errors.values()))
        return self


class Specification(MetadataModel):
    specification_format: Literal["ios-shortcut-os.spec.v1"]
    identity: Identity
    execution: Execution
    input: InputContract
    output: OutputContract
    state: StateContract
    network: NetworkPolicy
    pipeline: Pipeline = Field(default_factory=Pipeline)

    @model_validator(mode="after")
    def check_contracts(self):
        fields, choices = editor_values(self)
        errors = validate_editor(fields, choices)
        if errors:
            raise ValueError("; ".join(errors.values()))
        return self


def initial_fields() -> dict[str, str]:
    return {
        "shortcut_name": "Untitled Shortcut",
        "workflow_bundle_identifier": "com.example.shortcut",
        "workflow_version": "1.0.0",
        "target_runtime": "iOS 18 / macOS 15 Shortcuts",
        "plist_schema_format": "XML property list / WFWorkflow schema",
        "sf_symbol": "square.stack.3d.up",
        "background_color": "#1E3A5F",
        "fallback": "Ask For [Type]",
        "ask_for_type": "Text",
        "delivery_target": "Show Result / Quick Look",
        "file_path": "Shortcuts/config.json",
        "defaults_json": '{\n  "version": 1,\n  "last_run": "",\n  "preferences": {}\n}',
        "max_execution_window_seconds": "30",
        "http_timeout_seconds": "15",
        "max_retries": "2",
    }


def initial_choices() -> dict[str, list[str]]:
    return {
        "surfaces": ["QuickActions / Home Screen"],
        "automation_triggers": [],
        "accepted_types": ["Plain Text"],
    }


def contains_credentials(value: JsonValue) -> bool:
    if isinstance(value, dict):
        for key, item in value.items():
            normalized = re.sub(r"[^a-z0-9]", "", key.lower())
            if any(
                term in normalized
                for term in (
                    "password",
                    "passwd",
                    "secret",
                    "apikey",
                    "accesstoken",
                    "refreshtoken",
                    "authorization",
                    "credential",
                    "privatekey",
                    "bearertoken",
                )
            ):
                return True
            if contains_credentials(item):
                return True
    elif isinstance(value, list):
        return any(contains_credentials(item) for item in value)
    elif isinstance(value, str):
        return bool(
            re.search(
                r"(?i)\bbearer\s+\S+|\bsk-[a-zA-Z0-9_-]{12,}|-----BEGIN .*PRIVATE KEY-----|https?://[^\s/]+:[^\s/]+@|[\"'](?:password|passwd|secret|api[_-]?key|access[_-]?token|refresh[_-]?token|authorization|credential|private[_-]?key|bearer[_-]?token)[\"']\s*:",
                value,
            )
        )
    return False


def parse_json(text: str) -> JsonValue:
    if len(text.encode("utf-8")) > MAX_JSON_BYTES:
        raise ValueError("JSON must be 64 KB or smaller.")

    def reject_constant(value: str):
        raise ValueError("JSON cannot contain NaN or Infinity.")

    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("JSON contains duplicate keys.")
            result[key] = value
        return result

    try:
        value = json.loads(
            text,
            parse_constant=reject_constant,
            object_pairs_hook=unique_object,
        )
    except (json.JSONDecodeError, RecursionError) as error:
        raise ValueError(
            "Enter valid JSON with double-quoted keys and no trailing commas."
        ) from error
    try:
        sensitive = contains_credentials(value)
    except RecursionError as error:
        raise ValueError("JSON nesting is too deep.") from error
    if sensitive:
        raise ValueError(
            "Credentials are not accepted. Remove secret values and credential fields; use metadata only."
        )
    return value


def validate_editor(
    fields: dict[str, str], choices: dict[str, list[str]]
) -> dict[str, str]:
    errors: dict[str, str] = {}
    for name, label in {
        "shortcut_name": "Shortcut name",
        "workflow_bundle_identifier": "Workflow bundle identifier",
        "workflow_version": "Workflow version",
        "target_runtime": "Target runtime",
        "plist_schema_format": "Plist/schema format",
        "sf_symbol": "SF Symbol glyph",
    }.items():
        if not fields.get(name, "").strip():
            errors[name] = f"{label} is required."
        elif len(fields[name]) > 200:
            errors[name] = "Use 200 characters or fewer."
        elif contains_credentials(fields[name]):
            errors[name] = "Use metadata only, not credentials."
    if not re.fullmatch(
        r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+",
        fields.get("workflow_bundle_identifier", ""),
    ):
        errors["workflow_bundle_identifier"] = (
            "Use a reverse-domain identifier, such as com.example.shortcut."
        )
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", fields.get("background_color", "")):
        errors["background_color"] = (
            "Use a six-digit hex color, such as #1E3A5F."
        )
    if fields.get("sf_symbol") and not re.fullmatch(
        r"[A-Za-z0-9._-]+", fields["sf_symbol"]
    ):
        errors["sf_symbol"] = (
            "Use an SF Symbol name, such as square.stack.3d.up."
        )
    path = fields.get("file_path", "")
    parts = path.split("/")
    if (
        not path.startswith("Shortcuts/")
        or not path.endswith(".json")
        or any(part in ("", ".", "..") for part in parts)
        or any(char in path for char in "\\:?#\x00\n\r")
        or len(path) > 240
        or PurePosixPath(path).is_absolute()
        or parts[-1] == ".json"
    ):
        errors["file_path"] = (
            "Use a relative path under Shortcuts/ ending in .json; no traversal or empty segments."
        )
    try:
        defaults = parse_json(fields.get("defaults_json", ""))
        if not isinstance(defaults, dict):
            errors["defaults_json"] = (
                "Default state must be a JSON object, not an array or scalar."
            )
    except ValueError as error:
        errors["defaults_json"] = str(error)
    limits = {
        "max_execution_window_seconds": (1, 86400),
        "http_timeout_seconds": (1, 3600),
        "max_retries": (0, 5),
    }
    for key, (low, high) in limits.items():
        value = fields.get(key, "")
        if not re.fullmatch(r"\d{1,6}", value) or not low <= int(value) <= high:
            errors[key] = f"Enter a whole number from {low} to {high}."
    if (
        "http_timeout_seconds" not in errors
        and "max_execution_window_seconds" not in errors
    ):
        if int(fields["http_timeout_seconds"]) > int(
            fields["max_execution_window_seconds"]
        ):
            errors["http_timeout_seconds"] = (
                "HTTP timeout must not exceed the execution window."
            )
    for key, allowed in {
        "surfaces": SURFACES,
        "automation_triggers": TRIGGERS,
        "accepted_types": INPUTS,
    }.items():
        values = choices.get(key, [])
        if any(value not in allowed for value in values) or len(
            set(values)
        ) != len(values):
            errors[key] = "Choose only supported, distinct options."
    if not choices.get("accepted_types"):
        errors["accepted_types"] = "Select at least one input type, or None."
    if (
        "None" in choices.get("accepted_types", [])
        and len(choices["accepted_types"]) != 1
    ):
        errors["accepted_types"] = (
            "None cannot be combined with other input types."
        )
    if "Personal Automation" not in choices.get("surfaces", []) and choices.get(
        "automation_triggers"
    ):
        errors["automation_triggers"] = (
            "Automation triggers require the Personal Automation surface."
        )
    if "Personal Automation" in choices.get("surfaces", []) and not choices.get(
        "automation_triggers"
    ):
        errors["automation_triggers"] = (
            "Select at least one automation trigger."
        )
    for key, allowed in {
        "fallback": FALLBACKS,
        "ask_for_type": ASK_TYPES,
        "delivery_target": OUTPUTS,
    }.items():
        if fields.get(key) not in allowed:
            errors[key] = "Choose a supported option."
    return errors


def specification_from_editor(
    fields: dict[str, str],
    choices: dict[str, list[str]],
    pipeline: Pipeline | None = None,
) -> Specification:
    errors = validate_editor(fields, choices)
    if errors:
        raise ValueError("; ".join(errors.values()))
    return Specification(
        specification_format="ios-shortcut-os.spec.v1",
        identity=Identity(
            **{key: fields[key] for key in Identity.model_fields}
        ),
        execution=Execution(
            surfaces=choices["surfaces"],
            automation_triggers=choices["automation_triggers"],
        ),
        input=InputContract(
            accepted_types=choices["accepted_types"],
            fallback=fields["fallback"],
            ask_for_type=fields["ask_for_type"],
        ),
        output=OutputContract(delivery_target=fields["delivery_target"]),
        state=StateContract(
            file_path=fields["file_path"],
            defaults=parse_json(fields["defaults_json"]),
        ),
        network=NetworkPolicy(
            **{key: int(fields[key]) for key in NetworkPolicy.model_fields}
        ),
        pipeline=pipeline or Pipeline(),
    )


def editor_values(
    spec: Specification,
) -> tuple[dict[str, str], dict[str, list[str]]]:
    fields = spec.identity.model_dump()
    fields.update(
        {
            "fallback": spec.input.fallback,
            "ask_for_type": spec.input.ask_for_type,
            "delivery_target": spec.output.delivery_target,
            "file_path": spec.state.file_path,
            "defaults_json": json.dumps(
                spec.state.defaults,
                indent=2,
                ensure_ascii=False,
                allow_nan=False,
            ),
        }
    )
    fields.update(
        {key: str(value) for key, value in spec.network.model_dump().items()}
    )
    choices = {
        "surfaces": list(spec.execution.surfaces),
        "automation_triggers": list(spec.execution.automation_triggers),
        "accepted_types": list(spec.input.accepted_types),
    }
    return fields, choices


def serialize_specification(spec: Specification) -> str:
    return json.dumps(
        spec.model_dump(), indent=2, ensure_ascii=False, allow_nan=False
    )


def deserialize_specification(text: str) -> Specification:
    value = parse_json(text)
    if not isinstance(value, dict):
        raise ValueError("Specification JSON must be an object.")
    try:
        return Specification.model_validate(value)
    except ValidationError as error:
        issues = []
        for issue in error.errors(include_input=False, include_url=False):
            location = ".".join(str(part) for part in issue["loc"])
            message = issue["msg"]
            if issue["type"] == "extra_forbidden":
                location = "Specification"
                message = "Unknown fields are not accepted; use the documented specification shape."
            issues.append(f"{location or 'Specification'}: {message}")
        raise ValueError("\n".join(issues[:8])) from error
