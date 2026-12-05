import reflex as rx

from typing import Any

from app.specification import (
    INPUTS,
    SURFACES,
    TRIGGERS,
    Pipeline,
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
    pipeline_stages: list[dict[str, str]] = []
    safety_flags: dict[str, bool] = {}
    dark_mode: bool = False
    import_message: str = ""
    import_failed: bool = False
    notice: str = ""
    reset_requested: bool = False
    import_revision: int = 0

    @rx.var
    def field_errors(self) -> dict[str, str]:
        return validate_editor(self.fields, self.choices)

    @rx.var
    def is_valid(self) -> bool:
        return not self.field_errors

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
        self.pipeline_stages = []
        self.safety_flags = {}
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
        try:
            spec = specification_from_editor(
                self.fields,
                self.choices,
                Pipeline(
                    stages=self.pipeline_stages, safety_flags=self.safety_flags
                ),
            )
        except ValueError:
            self.notice = (
                "Resolve the marked fields before copying specification JSON."
            )
            return
        return rx.set_clipboard(serialize_specification(spec))
