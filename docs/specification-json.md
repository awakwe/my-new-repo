# Specification JSON v1

The editor uses `ios-shortcut-os.spec.v1`, our specification format. It is **not an Apple property list**, a signed shortcut, or an executable `.shortcut` bundle. Runtime and plist/schema fields describe a intended target, not tested Apple compatibility.

## Session behavior

One `DraftState` holds the draft for the active browser session and is shared by Specification (`/`) and Pipeline & validation (`/review`) via client navigation. It is not linked to other users or stored in a database, cookies, local storage, or session storage. A new session starts with editable defaults. The theme preference is also in-memory. There is no Apple execution, file-system access, or external API integration.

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

## Pipeline review and exports

`/review` edits six ordered stages in the same session-only `DraftState`. Optional or legacy partial pipeline imports are completed with canonical defaults before validation. Complete exports contain all six stages and all safety flags; importing them preserves every edited value. Stage IDs are 01–06 and titles are canonical. Named bindings must match `[A-Za-z_][A-Za-z0-9_]{0,63}`; outputs must be distinct. Unsupported options, invalid request-body JSON, credential-like metadata, and unknown pipeline fields are rejected.

Stage metadata includes `input_binding`, `output_binding`, `coercion`, `condition`, `command`, `engine`, `native_action`, `bridge`, `http_method`, `endpoint`, and `body_json`. Engine choices are 05A Local Native Actions, 05B External API / LLM Engine, and 05C Local Script / Shell Bridge. Bearer authentication is a label only, with no secret or header entry controls.

Safety flags: `explicit_coercion`, `file_error_if_not_found`, `initialize_defaults`, `named_cross_branch_variables`, `resize_images`, `continue_in_shortcuts_app`, `explicit_timeout`, `native_dictionary_body`, `raw_json_interpolation`. Defaults are false; mitigations must be self-declared. IOS-01..IOS-05 findings are Configured, Needs attention, or Not applicable. Configured does not mean a real shortcut passed. Actual OutputUUIDs, action compatibility, memory consumption and platform execution limits are not inspected. HTTP timeout × (retries + 1) must fit the declared window, with additional headroom recommended for other actions.

`download_json` and `download_cherri_outline` return in-memory `rx.download` events, never write files. Invalid specification or pipeline metadata blocks previews and exports with an error list. Needs attention findings remain exportable draft guidance. Filenames are sanitized from the shortcut name. Draft Cherri exports use `.cherri.txt`, contain only comments, include all six stages, and JSON-escape user values. They are uncompiled, unverified outlines—not executable `.shortcut` bundles or verified Cherri functions.
