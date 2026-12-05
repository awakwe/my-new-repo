# Specification JSON v1

The editor uses `ios-shortcut-os.spec.v1`, our specification format. It is **not an Apple property list**, a signed shortcut, or an executable `.shortcut` bundle. Runtime and plist/schema fields describe a intended target, not tested Apple compatibility.

## Session behavior

One `DraftState` holds the draft for the active browser session and is reusable by future internal pages. It is not linked to other users or stored in a database, cookies, local storage, or session storage. A new session starts with editable defaults. The theme preference is also in-memory. There is no Apple execution, file-system access, or external API integration.

## Shape

The example below is accepted as-is. All listed fields except `pipeline` are required. Extra fields are rejected. Strings remain editable metadata; enum values must match the listed UI choices exactly. The complete current shape is also available in the editor's expandable example.

```json
{
  "specification_format": "ios-shortcut-os.spec.v1",
  "identity": {
    "shortcut_name": "Untitled Shortcut",
    "workflow_bundle_identifier": "com.example.shortcut",
    "workflow_version": "1.0.0",
    "target_runtime": "iOS 18 / macOS 15 Shortcuts",
    "plist_schema_format": "XML property list / WFWorkflow schema",
    "sf_symbol": "square.stack.3d.up",
    "background_color": "#1E3A5F"
  },
  "execution": {
    "surfaces": ["QuickActions / Home Screen"],
    "automation_triggers": []
  },
  "input": {
    "accepted_types": ["Plain Text"],
    "fallback": "Ask For [Type]",
    "ask_for_type": "Text"
  },
  "output": {
    "delivery_target": "Show Result / Quick Look"
  },
  "state": {
    "file_path": "Shortcuts/config.json",
    "defaults": {"version": 1, "last_run": "", "preferences": {}}
  },
  "network": {
    "max_execution_window_seconds": 30,
    "http_timeout_seconds": 15,
    "max_retries": 2
  },
  "pipeline": {"stages": [], "safety_flags": {}}
}
```

## Options

- Surfaces: `ActionExtension (Share Sheet)`, `QuickActions / Home Screen`, `Action Button / Back Tap / Siri`, `Personal Automation`, `WatchKit / Companion`.
- Automation triggers: `Time of Day`, `Focus Mode`, `App Open`, `NFC`, `Wi-Fi`. Triggers require Personal Automation; selecting that surface requires at least one trigger. Deselecting it clears triggers.
- Accepted input: `URLs`, `Rich Text`, `Plain Text`, `Images`, `PDFs`, `Files`, `App Intents`, `None`. At least one is required. None is exclusive.
- Fallback: `Ask For [Type]`, `Get Clipboard`, `Continue`.
- Ask For type: `Text`, `Number`, `URL`, `Date`, `Time`, `Date and Time`. Retained when another fallback is selected, but inactive.
- Output: `Copy to Clipboard`, `Show Result / Quick Look`, `Save to iCloud Drive`, `Append to Apple Notes`, `Webhook POST`, `Stop and Output`.

## Validation and limits

- Required, nonblank identity fields; at most 200 characters. Bundle identifiers use reverse-domain segments with letters, digits, and hyphens.
- SF Symbol is a glyph-name string, not an asset upload. Its availability is not checked against Apple catalogs. Background color is `#` followed by six hexadecimal digits.
- State path is relative, starts with `Shortcuts/`, ends in `.json`, and has no empty segments, traversal, or URL syntax. No state file is created or loaded.
- Default state must be a JSON object. Nested arrays, objects, and JSON scalars are allowed. NaN, Infinity, duplicate keys, malformed JSON, and credential fields are rejected.
- Execution window is an integer 1–86400; HTTP timeout is an integer 1–3600 and cannot exceed the execution window; retries are an integer 0–5. These are builder validation bounds, not platform guarantees. Guidance of ~30 seconds background / ~120 seconds foreground is only a planning estimate.
- Input is limited to 64 KB. Files are read with browser `File.text()` and contents are sent to the same validator used for paste imports. No upload storage or backend file writes are used.
- Imports are validated completely before any draft field changes. Failures preserve the current draft. Success replaces it atomically and clears the paste field.
- Metadata only: credential-like keys and known secret patterns are rejected recursively. This is not a complete secret detector; never paste secrets. There are intentionally no authentication, API key, header, or credential controls.

## Reuse in the next phase

`app.specification` provides `validate_editor`, `specification_from_editor`, `serialize_specification`, `deserialize_specification`, and `editor_values`. `DraftState` retains `pipeline_stages` and `safety_flags` for the next phase. Pipeline data is reserved metadata; no stages or guardrails are executed in this editor. The top navigation reserves `/review`; the review page is intentionally not implemented or registered yet.
