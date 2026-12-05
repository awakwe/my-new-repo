import reflex as rx

import json
import unittest

from app.pipeline import pipeline_defaults, safety_defaults
from app.specification import (
    deserialize_specification,
    editor_values,
    initial_choices,
    initial_fields,
    parse_json,
    serialize_specification,
    specification_from_editor,
    validate_editor,
)


class SpecificationTests(unittest.TestCase):
    def test_editable_defaults_are_valid_and_round_trip(self):
        fields, choices = initial_fields(), initial_choices()
        self.assertEqual(validate_editor(fields, choices), {})
        spec = specification_from_editor(fields, choices)
        restored = deserialize_specification(serialize_specification(spec))
        new_fields, new_choices = editor_values(restored)
        self.assertEqual(new_choices, choices)
        self.assertEqual(
            json.loads(new_fields["defaults_json"]),
            json.loads(fields["defaults_json"]),
        )
        self.assertEqual(new_fields["shortcut_name"], fields["shortcut_name"])
        self.assertEqual(restored.pipeline.stages, pipeline_defaults())
        self.assertEqual(restored.pipeline.safety_flags, safety_defaults())

    def test_bad_name_identifier_color_and_path(self):
        cases = {
            "shortcut_name": " ",
            "workflow_bundle_identifier": "not a bundle",
            "background_color": "#123",
            "file_path": "Shortcuts/../config.json",
        }
        for key, value in cases.items():
            with self.subTest(field=key):
                fields = initial_fields()
                fields[key] = value
                self.assertIn(key, validate_editor(fields, initial_choices()))

    def test_state_paths_cannot_escape_shortcuts(self):
        for path in [
            "/Shortcuts/config.json",
            "Shortcuts//config.json",
            "Shortcuts/config.txt",
            "Shortcuts/.json",
            "Shortcuts/./config.json",
            "Other/config.json",
            "Shortcuts/folder\\config.json",
        ]:
            with self.subTest(path=path):
                fields = initial_fields()
                fields["file_path"] = path
                self.assertIn(
                    "file_path", validate_editor(fields, initial_choices())
                )

    def test_limits_and_retry_bounds(self):
        for key, value in [
            ("max_execution_window_seconds", "0"),
            ("http_timeout_seconds", "-1"),
            ("http_timeout_seconds", "1.5"),
            ("max_retries", "6"),
            ("max_retries", "-1"),
            ("max_execution_window_seconds", "NaN"),
        ]:
            with self.subTest(field=key, value=value):
                fields = initial_fields()
                fields[key] = value
                self.assertIn(key, validate_editor(fields, initial_choices()))
        fields = initial_fields()
        fields["http_timeout_seconds"] = "31"
        self.assertIn(
            "http_timeout_seconds", validate_editor(fields, initial_choices())
        )
        fields["http_timeout_seconds"] = "30"
        fields["max_retries"] = "0"
        self.assertEqual(validate_editor(fields, initial_choices()), {})

    def test_none_is_exclusive_and_automation_requires_trigger(self):
        choices = initial_choices()
        choices["accepted_types"] = ["None", "URLs"]
        self.assertIn(
            "accepted_types", validate_editor(initial_fields(), choices)
        )
        choices["accepted_types"] = ["None"]
        choices["surfaces"] = ["Personal Automation"]
        self.assertIn(
            "automation_triggers", validate_editor(initial_fields(), choices)
        )
        choices["automation_triggers"] = ["NFC"]
        self.assertEqual(validate_editor(initial_fields(), choices), {})
        choices["surfaces"] = []
        self.assertIn(
            "automation_triggers", validate_editor(initial_fields(), choices)
        )

    def test_default_state_must_be_a_dictionary(self):
        for text in [
            "[]",
            "null",
            "1",
            "{broken}",
            '{"a": NaN}',
            '{"a": 1, "a": 2}',
        ]:
            with self.subTest(text=text):
                fields = initial_fields()
                fields["defaults_json"] = text
                self.assertIn(
                    "defaults_json", validate_editor(fields, initial_choices())
                )

    def test_credentials_are_rejected_recursively(self):
        for text in [
            '{"password":"placeholder"}',
            '{"settings":[{"api_key":"placeholder"}]}',
            '{"value":"Bearer placeholder"}',
        ]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_json(text)

    def test_strict_import_rejects_extra_fields_and_wrong_types(self):
        data = json.loads(
            serialize_specification(
                specification_from_editor(initial_fields(), initial_choices())
            )
        )
        data["unexpected"] = "metadata"
        with self.assertRaises(ValueError):
            deserialize_specification(json.dumps(data))
        del data["unexpected"]
        data["network"]["max_retries"] = True
        with self.assertRaises(ValueError):
            deserialize_specification(json.dumps(data))
        data["network"]["max_retries"] = 2
        data["input"]["accepted_types"] = ["Unsupported"]
        with self.assertRaises(ValueError):
            deserialize_specification(json.dumps(data))

    def test_invalid_import_cannot_mutate_existing_values(self):
        fields, choices = initial_fields(), initial_choices()
        snapshot = json.dumps(
            {"fields": fields, "choices": choices}, sort_keys=True
        )
        with self.assertRaises(ValueError):
            deserialize_specification(
                '{"specification_format":"ios-shortcut-os.spec.v1"}'
            )
        self.assertEqual(
            json.dumps({"fields": fields, "choices": choices}, sort_keys=True),
            snapshot,
        )

    def test_optional_legacy_pipeline_receives_defaults_and_round_trips(self):
        data = json.loads(
            serialize_specification(
                specification_from_editor(initial_fields(), initial_choices())
            )
        )
        del data["pipeline"]
        self.assertEqual(
            deserialize_specification(json.dumps(data)).pipeline.stages,
            pipeline_defaults(),
        )
        data["pipeline"] = {
            "stages": [{"id": "01", "title": "Boot & Input Gate"}],
            "safety_flags": {"explicit_coercion": False},
        }
        spec = deserialize_specification(json.dumps(data))
        self.assertEqual(spec.pipeline.stages, pipeline_defaults())
        self.assertFalse(spec.pipeline.safety_flags["explicit_coercion"])
        self.assertEqual(
            deserialize_specification(serialize_specification(spec)).pipeline,
            spec.pipeline,
        )

    def test_json_size_limit(self):
        with self.assertRaises(ValueError):
            parse_json(json.dumps({"text": "x" * 65536}))


if __name__ == "__main__":
    unittest.main()
