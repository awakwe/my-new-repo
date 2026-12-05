# User-provided pipeline reference

These are the user's reference mappings displayed by Pipeline & validation at `/review`. They are not an executable shortcut or verified API/compiler compatibility. Review checks are specification-only and mitigations are self-declared; no actual shortcut is inspected. No real credentials should be entered.

## Six-stage execution pipeline

1. **Stage 01 — Boot & Input Gate:** Receives `Shortcut Input`, inspects `Count` of items, and triggers fallback (`Get Clipboard` or `Ask for Input`) if empty.
2. **Stage 02 — Type Coercion & Sanitization:** Normalizes incoming payloads into deterministic types (`Get Text from Input`, `Get URLs from Input`, `Get Dictionary from Input`).
3. **Stage 03 — State Hydration:** Reads persistent JSON config/state from iCloud Drive (`Get File from Folder` -> `Get Dictionary from Input`) and merges defaults.
4. **Stage 04 — Intent Routing:** Evaluates command flags, URL patterns, or `Choose from Menu` selections via `If` / `Match Text` blocks to select an execution branch.
5. **Stage 05 — Execution Engines:** 05A Local Native Actions: Apple Notes, Reminders, Calendar, Files, Health, or Device Settings mutations. 05B External API / LLM Engine: `Get Contents of URL` (POST/GET), structured JSON headers and body. 05C Local Script / Shell Bridge: `Run Script Over SSH` or URL-scheme / App Intent handoff (a-Shell, Scriptable, Working Copy).
6. **Stage 06 — State Commit & Output:** Writes updated state back to iCloud JSON (`Save File` with Overwrite enabled) and dispatches final output (`Show Result`, `Copy to Clipboard`, or `Stop and Output`).

## Action framework map

### Input gate & coercion
- Identifier: `is.workflow.actions.detect.text` (Get Text from Input).
- Binding: `ShortcutInput` -> Magic Variable `NormalizedText`.
- Draft Cherri syntax: `const text = getText(ShortcutInput)`.

### State hydration
- Identifiers: `is.workflow.actions.documentpicker.open` (Get File), `is.workflow.actions.detect.dictionary`.
- Parameters: `{"WFGetFilePath": "config.json", "WFFileErrorIfNotFound": false}`.
- Binding: `ConfigFile` -> Magic Variable `StateDict`.
- Draft Cherri syntax: `const config = getDictionary(getFile("Shortcuts/config.json", false))`.

### Intent routing
- Identifiers: `is.workflow.actions.conditional` (If), `is.workflow.actions.choosefrommenu` (Choose from Menu).
- Parameters: `{"WFCondition": 4}` (Equals), `{"WFCondition": 99}` (Contains).
- Draft Cherri syntax: `if text == "sync" { ... } else { ... }`.

### API / network call
- Identifier: `is.workflow.actions.downloadurl` (Get Contents of URL).
- Parameters: `{"WFHTTPMethod": "POST", "WFHTTPBodyType": "JSON", "WFHTTPHeaders": {...}}`.
- Binding: `PayloadDict` -> Magic Variable `APIResponse`.
- Draft Cherri syntax: `const res = downloadURL("https://api.example.com/v1", "POST", headers, body)`.
- Authentication is a separate runtime concern, represented only by a Bearer auth label—not a credential field in this metadata editor.

### State commit & output
- Identifiers: `is.workflow.actions.documentpicker.save` (Save File), `is.workflow.actions.output` (Stop and Output).
- Parameters: `{"WFFileDestinationPath": "config.json", "WFSaveFileOverwrite": true}`.
- Draft Cherri syntax: `saveFile(updatedState, "Shortcuts/config.json", true); output(finalResult)`.

## Specification-only validation guardrails

### IOS-01 | Critical — Silent `If` Type Mismatch
Comparing a Dictionary value or raw `Shortcut Input` directly in an `If` block without coercing to Text or Number causes silent false evaluations. Explicitly pass values through `Get Text from Input` or `Get Dictionary Value` with explicit type casting before conditional checks.

### IOS-02 | Critical — Missing State File Crash
`Get File from Folder` throws a runtime error and halts the shortcut on first run if the JSON state file does not yet exist in iCloud Drive. Set `Error If Not Found` (`WFFileErrorIfNotFound`) to `false`, check `If [File] has any value`, and initialize a default JSON dictionary when missing.

### IOS-03 | High — Magic Variable UUID Orphaned on Edit
Duplicating or reordering actions in the Shortcuts editor can break internal `OutputUUID` references if inputs are not re-bound cleanly. Assign explicit `Set Variable` names for cross-branch state values and verify Magic Variable pills after structural edits.

### IOS-04 | High — iOS Background Memory & Timeout Termination
Processing large images, PDFs, or long-running HTTP requests from the Share Sheet or WatchKit may exceed extension memory (~30–50 MB in the supplied reference) or time limits, killing the process silently. Downscale images (`Resize Image`) prior to base64 encoding, set explicit HTTP timeouts, or hand off heavy jobs via `Continue in Shortcuts App`. Treat these memory/time figures as guidance, not platform guarantees.

### IOS-05 | Medium — Unescaped JSON String Interpolation
Injecting raw user text or multi-line quotes directly into a `Text` block formatted as JSON breaks `Get Contents of URL` payloads with HTTP 400 errors. Construct request bodies using native `Dictionary` actions (`Set Dictionary Value`) rather than manual string concatenation.
