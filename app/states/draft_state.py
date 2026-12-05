import reflex as rx

from typing import Any

from app.pipeline import (
    draft_outline,
    guardrail_findings,
    pipeline_defaults,
    safe_export_filename,
    safety_defaults,
    stage_views,
    validate_pipeline,
)

from app.specification import (
    INPUTS,
    SURFACES,
    TRIGGERS,
    Pipeline,
    Specification,
    MAX_JSON_BYTES,
    contains_credentials,
    deserialize_specification,
    editor_values,
    initial_choices,
    initial_fields,
    serialize_specification,
    specification_from_editor,
    validate_editor,
)


class DraftState(rx.State):
    fields: dict[str, str] = initial_fields()
    choices: dict[str, list[str]] = initial_choices()
    pipeline_stages: list[dict[str, str]] = pipeline_defaults()
    safety_flags: dict[str, bool] = safety_defaults()
    dark_mode: bool = False
    import_message: str = ""
    import_failed: bool = False
    notice: str = ""
    reset_requested: bool = False
    import_revision: int = 0

    def _fields_snapshot(self) -> dict[str, str]:
        return dict(self.fields)

    def _choices_snapshot(self) -> dict[str, list[str]]:
        return {key: list(values) for key, values in self.choices.items()}

    def _stages_snapshot(self) -> list[dict[str, str]]:
        return [dict(stage) for stage in self.pipeline_stages]

    def _flags_snapshot(self) -> dict[str, bool]:
        return dict(self.safety_flags)

    @rx.var
    def field_errors(self) -> dict[str, str]:
        return validate_editor(
            self._fields_snapshot(), self._choices_snapshot()
        )

    @rx.var
    def is_valid(self) -> bool:
        return not self.export_errors

    @rx.var
    def pipeline_errors(self) -> dict[str, str]:
        return validate_pipeline(
            self._stages_snapshot(), self._flags_snapshot()
        )

    @rx.var
    def export_errors(self) -> list[str]:
        errors = [
            f"{key}: {value}"
            for key, value in {
                **self.field_errors,
                **self.pipeline_errors,
            }.items()
        ]
        if (
            not errors
            and len(
                serialize_specification(self._specification()).encode("utf-8")
            )
            > MAX_JSON_BYTES
        ):
            errors.append(
                "Specification: complete JSON must fit the 64 KB import limit. Reduce default-state or pipeline body metadata before exporting."
            )
        return errors

    @rx.var
    def review_stages(self) -> list[dict[str, str]]:
        return stage_views(
            self._fields_snapshot(),
            self._stages_snapshot(),
            self._flags_snapshot(),
        )

    @rx.var
    def findings(self) -> list[dict[str, str]]:
        return guardrail_findings(
            self._fields_snapshot(),
            self._choices_snapshot(),
            self._stages_snapshot(),
            self._flags_snapshot(),
        )

    @rx.var
    def specification_json(self) -> str:
        if not self.is_valid:
            return "Resolve the metadata errors below to preview or download the complete specification."
        return serialize_specification(self._specification())

    @rx.var
    def cherri_outline(self) -> str:
        if not self.is_valid:
            return "Resolve the metadata errors below to preview or download the draft outline."
        return draft_outline(
            self._fields_snapshot(),
            self._stages_snapshot(),
            self._flags_snapshot(),
        )

    def _specification(self) -> Specification:
        return specification_from_editor(
            self._fields_snapshot(),
            self._choices_snapshot(),
            Pipeline(
                stages=self._stages_snapshot(),
                safety_flags=self._flags_snapshot(),
            ),
        )

    @rx.event
    def set_stage_field(self, stage_id: str, field: str, value: str):
        editable = {
            "input_binding",
            "output_binding",
            "coercion",
            "condition",
            "command",
            "engine",
            "native_action",
            "bridge",
            "http_method",
            "endpoint",
            "body_json",
        }
        if field not in editable:
            return
        if len(value.encode("utf-8")) > (4096 if field == "body_json" else 240):
            self.notice = "Pipeline metadata is limited to 240 bytes per field; body metadata to 4 KB."
            return
        if contains_credentials(value):
            self.notice = "Credentials are not accepted. Keep pipeline metadata secret-free."
            return
        for stage in self.pipeline_stages:
            if stage["id"] == stage_id:
                stage[field] = value
                self.notice = ""
                self.import_message = ""
                break

    @rx.event
    def toggle_safety_flag(self, flag: str):
        if flag in self.safety_flags:
            self.safety_flags[flag] = not self.safety_flags[flag]

    @rx.event
    def download_json(self):
        if not self.is_valid:
            self.notice = "Export blocked. Resolve specification and pipeline metadata errors listed below."
            return
        return rx.download(
            data=self.specification_json,
            filename=safe_export_filename(self.fields["shortcut_name"]),
        )

    @rx.event
    def download_cherri_outline(self):
        if not self.is_valid:
            self.notice = "Export blocked. Resolve specification and pipeline metadata errors listed below."
            return
        return rx.download(
            data=self.cherri_outline,
            filename=safe_export_filename(
                self.fields["shortcut_name"], outline=True
            ),
        )

    @rx.var
    def example_json(self) -> str:
        return serialize_specification(
            specification_from_editor(initial_fields(), initial_choices())
        )

    @rx.event
    def set_field(self, field: str, value: str):
        if field not in self.fields:
            return
        if len(value.encode("utf-8")) > (
            65536 if field == "defaults_json" else 240
        ):
            self.notice = "This field is too long. Default JSON is limited to 64 KB; metadata fields to 240 characters."
            return
        if contains_credentials(value):
            self.notice = (
                "Credentials are not accepted. Keep this draft metadata-only."
            )
            return
        self.fields[field] = value
        self.notice = ""
        self.import_message = ""

    @rx.event
    def toggle_choice(self, group: str, value: str):
        options = {
            "surfaces": SURFACES,
            "automation_triggers": TRIGGERS,
            "accepted_types": INPUTS,
        }
        if group not in options or value not in options[group]:
            return
        if (
            group == "automation_triggers"
            and "Personal Automation" not in self.choices["surfaces"]
        ):
            return
        selected = list(self.choices[group])
        if value in selected:
            selected.remove(value)
        elif group == "accepted_types" and value == "None":
            selected = ["None"]
        else:
            if group == "accepted_types" and "None" in selected:
                selected.remove("None")
            selected.append(value)
        self.choices[group] = selected
        if group == "surfaces" and "Personal Automation" not in selected:
            self.choices["automation_triggers"] = []
        self.import_message = ""

    @rx.event
    def toggle_theme(self):
        self.dark_mode = not self.dark_mode

    @rx.event
    def request_reset(self):
        self.reset_requested = True

    @rx.event
    def cancel_reset(self):
        self.reset_requested = False

    @rx.event
    def reset_draft(self):
        self.fields = initial_fields()
        self.choices = initial_choices()
        self.pipeline_stages = pipeline_defaults()
        self.safety_flags = safety_defaults()
        self.import_message = ""
        self.import_failed = False
        self.notice = "Draft reset to editable defaults."
        self.reset_requested = False
        self.import_revision += 1

    def _apply_import(self, text: str):
        try:
            spec = deserialize_specification(text)
        except ValueError as error:
            self.import_failed = True
            self.import_message = str(error)
            return
        fields, choices = editor_values(spec)
        self.fields = fields
        self.choices = choices
        self.pipeline_stages = spec.pipeline.stages
        self.safety_flags = spec.pipeline.safety_flags
        self.import_failed = False
        self.import_message = (
            "Specification imported. Your session draft has been replaced."
        )
        self.notice = ""
        self.import_revision += 1

    @rx.event
    def import_pasted(self, form_data: dict[str, Any]):
        self._apply_import(str(form_data.get("specification_json", "")))

    @rx.event
    def import_file_text(self, text: str):
        if text.startswith("__IMPORT_ERROR__:"):
            self.import_failed = True
            self.import_message = text.removeprefix("__IMPORT_ERROR__:")
            return
        self._apply_import(text)

    @rx.event
    def read_selected_file(self, value: str):
        return rx.call_script(
            """(async () => {
                const input = document.getElementById('specification-file');
                const file = input?.files?.[0];
                if (!file) return '__IMPORT_ERROR__:Choose a JSON file.';
                if (file.size > 65536) {
                    input.value = '';
                    return '__IMPORT_ERROR__:JSON must be 64 KB or smaller.';
                }
                try {
                    const text = await file.text();
                    input.value = '';
                    return text;
                } catch {
                    input.value = '';
                    return '__IMPORT_ERROR__:Could not read this file. Paste its JSON instead.';
                }
            })()""",
            callback=DraftState.import_file_text,
        )

    @rx.event
    def copy_specification(self):
        if not self.is_valid:
            self.notice = "Resolve specification and pipeline metadata errors before copying specification JSON."
            return
        try:
            spec = specification_from_editor(
                self._fields_snapshot(),
                self._choices_snapshot(),
                Pipeline(
                    stages=self._stages_snapshot(),
                    safety_flags=self._flags_snapshot(),
                ),
            )
        except ValueError:
            self.notice = "Resolve specification and pipeline metadata errors before copying specification JSON."
            return
        return rx.set_clipboard(serialize_specification(spec))
