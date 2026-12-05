import reflex as rx

from app.specification import (
    ASK_TYPES,
    FALLBACKS,
    INPUTS,
    OUTPUTS,
    SURFACES,
    TRIGGERS,
)
from app.states.draft_state import DraftState


INPUT_CLASS = "h-8 w-full min-w-0 rounded-lg bg-muted px-3 text-[13px] text-foreground ring-1 ring-inset ring-border focus:outline-none focus:ring-2 focus:ring-ring"
BUTTON_CLASS = "inline-flex h-8 items-center justify-center gap-2 rounded-md border border-border bg-card px-3 text-[13px] font-medium text-foreground transition-colors hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50"
PRIMARY_CLASS = "inline-flex h-8 items-center justify-center gap-2 rounded-md bg-primary px-3 text-[13px] font-medium text-primary-foreground transition-opacity hover:opacity-85 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50"


def error_message(field: str) -> rx.Component:
    return rx.cond(
        DraftState.field_errors.get(field, "") != "",
        rx.el.p(
            DraftState.field_errors.get(field, ""),
            id=f"{field}-error",
            class_name="mt-1 text-xs text-destructive",
            role="alert",
        ),
        rx.fragment(),
    )


def text_field(
    label: str, field: str, hint: str = "", input_type: str = "text"
) -> rx.Component:
    return rx.el.div(
        rx.el.label(
            label,
            html_for=field,
            class_name="mb-1.5 block text-[13px] font-medium text-foreground",
        ),
        rx.el.input(
            id=field,
            type=input_type,
            value=DraftState.fields[field],
            on_change=lambda value: DraftState.set_field(field, value).debounce(
                300
            ),
            aria_invalid=DraftState.field_errors.get(field, "") != "",
            aria_describedby=f"{field}-hint {field}-error",
            class_name=INPUT_CLASS,
            auto_complete="off",
        ),
        rx.cond(
            hint != "",
            rx.el.p(
                hint,
                id=f"{field}-hint",
                class_name="mt-1 text-xs leading-5 text-muted-foreground",
            ),
            rx.fragment(),
        ),
        error_message(field),
        class_name="min-w-0",
    )


def select_field(label: str, field: str, options: list[str]) -> rx.Component:
    return rx.el.div(
        rx.el.label(
            label,
            html_for=field,
            class_name="mb-1.5 block text-[13px] font-medium text-foreground",
        ),
        rx.el.div(
            rx.el.select(
                rx.foreach(
                    options, lambda option: rx.el.option(option, value=option)
                ),
                id=field,
                value=DraftState.fields[field],
                on_change=lambda value: DraftState.set_field(field, value),
                aria_invalid=DraftState.field_errors.get(field, "") != "",
                aria_describedby=f"{field}-error",
                class_name="h-8 w-full appearance-none rounded-lg bg-muted pl-3 pr-8 text-[13px] text-foreground ring-1 ring-inset ring-border focus:outline-none focus:ring-2 focus:ring-ring",
            ),
            rx.icon(
                "chevron-down",
                class_name="pointer-events-none absolute right-2.5 top-2 h-4 w-4 text-muted-foreground",
            ),
            class_name="relative",
        ),
        error_message(field),
        class_name="min-w-0",
    )


def section(title: str, icon: str, content: rx.Component) -> rx.Component:
    return rx.el.section(
        rx.el.div(
            rx.icon(icon, class_name="h-4 w-4 text-muted-foreground"),
            rx.el.h2(title, class_name="text-sm font-medium text-foreground"),
            class_name="flex items-center gap-2 border-b border-border px-5 py-3.5",
        ),
        rx.el.div(content, class_name="p-5"),
        class_name="w-full min-w-0 rounded-lg border border-border bg-card",
    )


def checkbox_option(group: str, option: str) -> rx.Component:
    return rx.el.button(
        rx.el.span(
            rx.cond(
                DraftState.choices[group].contains(option),
                rx.icon("check", class_name="h-3 w-3"),
                rx.fragment(),
            ),
            class_name=rx.cond(
                DraftState.choices[group].contains(option),
                "flex h-4 w-4 shrink-0 items-center justify-center rounded-xs border border-primary bg-primary text-primary-foreground",
                "flex h-4 w-4 shrink-0 items-center justify-center rounded-xs border border-border bg-card text-foreground",
            ),
        ),
        rx.el.span(option, class_name="text-left leading-5"),
        type="button",
        role="checkbox",
        aria_checked=DraftState.choices[group].contains(option),
        on_click=lambda: DraftState.toggle_choice(group, option),
        class_name=rx.cond(
            DraftState.choices[group].contains(option),
            "inline-flex min-h-8 items-center gap-2 rounded-md border border-border bg-secondary px-3 py-1.5 text-[13px] text-secondary-foreground hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
            "inline-flex min-h-8 items-center gap-2 rounded-md border border-border bg-card px-3 py-1.5 text-[13px] text-foreground hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
        ),
        key=option,
    )


def choice_group(label: str, group: str, options: list[str]) -> rx.Component:
    return rx.el.fieldset(
        rx.el.legend(
            label, class_name="mb-2 text-[13px] font-medium text-foreground"
        ),
        rx.el.div(
            rx.foreach(options, lambda option: checkbox_option(group, option)),
            class_name="flex flex-wrap gap-2",
        ),
        error_message(group),
        class_name="min-w-0",
    )


def identity_card() -> rx.Component:
    return section(
        "Identity & metadata",
        "fingerprint",
        rx.el.div(
            text_field("Shortcut name", "shortcut_name"),
            text_field(
                "Internal workflow bundle identifier",
                "workflow_bundle_identifier",
            ),
            rx.el.div(
                text_field("Workflow version", "workflow_version"),
                text_field("Target iOS/macOS runtime", "target_runtime"),
                class_name="grid grid-cols-1 gap-4 sm:grid-cols-2",
            ),
            text_field("Plist/schema format", "plist_schema_format"),
            rx.el.div(
                text_field("SF Symbol glyph", "sf_symbol"),
                text_field("Hex background color", "background_color"),
                class_name="grid grid-cols-1 gap-4 sm:grid-cols-2",
            ),
            class_name="flex flex-col gap-4",
        ),
    )


def execution_card() -> rx.Component:
    return section(
        "Execution surfaces",
        "smartphone",
        rx.el.div(
            rx.el.fieldset(
                rx.el.legend(
                    "Launch from",
                    class_name="mb-2 text-[13px] font-medium text-foreground",
                ),
                rx.el.div(
                    rx.foreach(
                        SURFACES,
                        lambda option: checkbox_option("surfaces", option),
                    ),
                    class_name="flex flex-col gap-2",
                ),
                rx.el.p(
                    "QuickActions / Home Screen includes widgets and Spotlight. WatchKit / Companion marks compatibility only.",
                    class_name="mt-2 text-xs leading-5 text-muted-foreground",
                ),
                error_message("surfaces"),
            ),
            rx.cond(
                DraftState.choices["surfaces"].contains("Personal Automation"),
                choice_group(
                    "Automation triggers", "automation_triggers", TRIGGERS
                ),
                rx.el.div(
                    rx.el.p(
                        "Automation triggers",
                        class_name="text-[13px] font-medium text-foreground",
                    ),
                    rx.el.p(
                        "Select Personal Automation to choose its triggers.",
                        class_name="mt-1 text-xs text-muted-foreground",
                    ),
                    class_name="rounded-lg border border-dashed border-border p-3",
                ),
            ),
            class_name="flex flex-col gap-5",
        ),
    )


def input_card() -> rx.Component:
    return section(
        "Input contract",
        "arrow-down-to-line",
        rx.el.div(
            choice_group("Accepted input types", "accepted_types", INPUTS),
            rx.el.p(
                "None is exclusive and clears other input types.",
                class_name="-mt-2 text-xs text-muted-foreground",
            ),
            select_field("When no input is passed", "fallback", FALLBACKS),
            rx.cond(
                DraftState.fields["fallback"] == "Ask For [Type]",
                select_field("Ask For type", "ask_for_type", ASK_TYPES),
                rx.fragment(),
            ),
            class_name="flex flex-col gap-4",
        ),
    )


def output_card() -> rx.Component:
    return section(
        "Output contract",
        "arrow-up-from-line",
        rx.el.fieldset(
            rx.el.legend(
                "Delivery target",
                class_name="mb-2 text-[13px] font-medium text-foreground",
            ),
            rx.el.div(
                rx.foreach(
                    OUTPUTS,
                    lambda option: rx.el.label(
                        rx.el.input(
                            type="radio",
                            name="delivery_target",
                            value=option,
                            checked=DraftState.fields["delivery_target"]
                            == option,
                            on_change=lambda value: DraftState.set_field(
                                "delivery_target", value
                            ),
                            class_name="h-3.5 w-3.5 shrink-0 accent-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
                        ),
                        rx.el.span(
                            option, class_name="text-[13px] text-foreground"
                        ),
                        class_name=rx.cond(
                            DraftState.fields["delivery_target"] == option,
                            "flex min-h-9 cursor-pointer items-center gap-2.5 rounded-md border border-border bg-secondary px-3 py-1.5 hover:bg-accent",
                            "flex min-h-9 cursor-pointer items-center gap-2.5 rounded-md border border-border bg-card px-3 py-1.5 hover:bg-accent",
                        ),
                        key=option,
                    ),
                ),
                class_name="flex flex-col gap-1.5",
            ),
            error_message("delivery_target"),
        ),
    )


def state_network_card() -> rx.Component:
    return section(
        "Persistent state & network policy",
        "database",
        rx.el.div(
            rx.el.div(
                text_field(
                    "State file path",
                    "file_path",
                    "Relative to iCloud Drive. This editor does not create or read the file.",
                ),
                rx.el.div(
                    rx.el.label(
                        "Default state JSON dictionary",
                        html_for="defaults_json",
                        class_name="mb-1.5 block text-[13px] font-medium text-foreground",
                    ),
                    rx.el.textarea(
                        id="defaults_json",
                        value=DraftState.fields["defaults_json"],
                        on_change=lambda value: DraftState.set_field(
                            "defaults_json", value
                        ).debounce(400),
                        aria_invalid=DraftState.field_errors.get(
                            "defaults_json", ""
                        )
                        != "",
                        aria_describedby="defaults_json-error defaults_json-hint",
                        spell_check=False,
                        class_name="h-40 w-full resize-y rounded-lg bg-muted p-3 font-mono text-xs leading-5 text-foreground ring-1 ring-inset ring-border focus:outline-none focus:ring-2 focus:ring-ring",
                    ),
                    rx.el.p(
                        "Metadata only. Do not include passwords, keys, or tokens.",
                        id="defaults_json-hint",
                        class_name="mt-1 text-xs text-muted-foreground",
                    ),
                    error_message("defaults_json"),
                ),
                class_name="flex min-w-0 flex-col gap-4",
            ),
            rx.el.div(
                text_field(
                    "Max execution window (seconds)",
                    "max_execution_window_seconds",
                    input_type="number",
                ),
                rx.el.div(
                    text_field(
                        "HTTP timeout (seconds)",
                        "http_timeout_seconds",
                        input_type="number",
                    ),
                    text_field(
                        "Max retries", "max_retries", input_type="number"
                    ),
                    class_name="grid grid-cols-1 gap-4 sm:grid-cols-2",
                ),
                rx.el.div(
                    rx.icon(
                        "info",
                        class_name="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground",
                    ),
                    rx.el.div(
                        rx.el.p(
                            "Execution budget guidance",
                            class_name="text-[13px] font-medium text-foreground",
                        ),
                        rx.el.p(
                            "Plan for ~30s in the background and ~120s in the foreground. These are planning estimates, not platform guarantees.",
                            class_name="mt-1 text-xs leading-5 text-muted-foreground",
                        ),
                        rx.el.p(
                            "HTTP timeout must fit within the execution window. Pipeline review also checks timeout × (retries + 1) against the total budget. Retries: 0–5. No requests are sent.",
                            class_name="mt-2 text-xs leading-5 text-muted-foreground",
                        ),
                    ),
                    class_name="flex gap-2.5 rounded-lg border border-border bg-muted/50 p-3",
                ),
                class_name="flex min-w-0 flex-col gap-4",
            ),
            class_name="grid grid-cols-1 gap-6 lg:grid-cols-2 lg:gap-8",
        ),
    )


def import_card() -> rx.Component:
    return section(
        "Import specification JSON",
        "braces",
        rx.el.div(
            rx.el.p(
                "Our specification JSON, not an Apple plist or an executable .shortcut bundle. A valid import replaces the entire draft; an invalid import changes nothing.",
                class_name="text-xs leading-5 text-muted-foreground",
            ),
            rx.el.div(
                rx.el.form(
                    rx.el.label(
                        "Paste specification JSON",
                        html_for="specification-json",
                        class_name="mb-1.5 block text-[13px] font-medium text-foreground",
                    ),
                    rx.el.textarea(
                        id="specification-json",
                        name="specification_json",
                        placeholder='{"specification_format": "ios-shortcut-os.spec.v1", ...}',
                        spell_check=False,
                        max_length=65536,
                        key=DraftState.import_revision,
                        class_name="h-48 w-full resize-y rounded-lg bg-muted p-3 font-mono text-xs leading-5 text-foreground ring-1 ring-inset ring-border focus:outline-none focus:ring-2 focus:ring-ring",
                        aria_describedby="import-policy",
                    ),
                    rx.el.div(
                        rx.el.button(
                            rx.icon(
                                "arrow-down-to-line", class_name="h-3.5 w-3.5"
                            ),
                            "Import JSON",
                            type="submit",
                            class_name=PRIMARY_CLASS,
                        ),
                        rx.el.button(
                            "Copy current JSON",
                            type="button",
                            on_click=DraftState.copy_specification,
                            disabled=~DraftState.is_valid,
                            class_name=BUTTON_CLASS,
                        ),
                        class_name="mt-3 flex flex-wrap gap-2",
                    ),
                    on_submit=DraftState.import_pasted,
                    class_name="min-w-0",
                ),
                rx.el.div(
                    rx.el.label(
                        "Or choose a JSON file",
                        html_for="specification-file",
                        class_name="mb-1.5 block text-[13px] font-medium text-foreground",
                    ),
                    rx.el.input(
                        id="specification-file",
                        type="file",
                        accept=".json,application/json",
                        on_change=DraftState.read_selected_file,
                        aria_describedby="import-policy",
                        class_name="block w-full min-w-0 rounded-lg border border-border bg-card p-2 text-xs text-muted-foreground file:mr-3 file:rounded-md file:border-0 file:bg-secondary file:px-3 file:py-1 file:text-xs file:font-medium file:text-secondary-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
                    ),
                    rx.el.p(
                        "64 KB maximum. File contents are read in memory; no files are saved.",
                        class_name="mt-2 text-xs leading-5 text-muted-foreground",
                    ),
                    rx.el.p(
                        "Credentials are not accepted. Unknown fields, unsupported options, and invalid contracts are rejected.",
                        id="import-policy",
                        class_name="mt-2 text-xs leading-5 text-muted-foreground",
                    ),
                    rx.el.details(
                        rx.el.summary(
                            "Specification shape & editable example",
                            class_name="cursor-pointer text-[13px] font-medium text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
                        ),
                        rx.el.p(
                            "Format v1 requires identity, execution, input, output, state, and network. Pipeline metadata and safety flags are editable on Pipeline & validation. Older imports receive six-stage defaults.",
                            class_name="mt-2 text-xs leading-5 text-muted-foreground",
                        ),
                        rx.el.button(
                            "Copy example JSON",
                            type="button",
                            on_click=rx.set_clipboard(DraftState.example_json),
                            class_name="my-2 inline-flex h-7 items-center rounded-md border border-border bg-card px-2 text-xs text-foreground hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring",
                        ),
                        rx.el.pre(
                            rx.el.code(DraftState.example_json),
                            class_name="max-h-64 overflow-auto rounded-lg bg-muted p-3 font-mono text-[11px] leading-5 text-foreground",
                        ),
                        class_name="mt-4 border-t border-border pt-3",
                    ),
                    class_name="min-w-0",
                ),
                class_name="grid grid-cols-1 gap-6 lg:grid-cols-2 lg:gap-8",
            ),
            rx.cond(
                DraftState.import_message != "",
                rx.el.div(
                    rx.cond(
                        DraftState.import_failed,
                        rx.icon(
                            "circle-alert", class_name="mt-0.5 h-4 w-4 shrink-0"
                        ),
                        rx.icon(
                            "circle-check", class_name="mt-0.5 h-4 w-4 shrink-0"
                        ),
                    ),
                    rx.el.p(
                        DraftState.import_message,
                        class_name="whitespace-pre-wrap break-words text-xs leading-5",
                    ),
                    role="status",
                    aria_live="polite",
                    class_name=rx.cond(
                        DraftState.import_failed,
                        "flex gap-2 rounded-lg border border-border bg-card p-3 text-destructive",
                        "flex gap-2 rounded-lg border border-border bg-secondary p-3 text-foreground",
                    ),
                ),
                rx.fragment(),
            ),
            class_name="flex flex-col gap-4",
        ),
    )


def top_navigation(active_route: str = "/") -> rx.Component:
    return rx.el.header(
        rx.el.div(
            rx.link(
                rx.icon("layers-2", class_name="h-5 w-5 text-foreground"),
                rx.el.span(
                    "iOS Shortcut Operating System",
                    class_name="text-[13px] font-medium text-foreground",
                ),
                href="/",
                class_name="flex items-center gap-2.5 rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
            ),
            rx.el.div(
                rx.el.nav(
                    rx.link(
                        "Specification",
                        href="/",
                        aria_current=rx.cond(
                            active_route == "/", "page", "false"
                        ),
                        class_name=rx.cond(
                            active_route == "/",
                            "inline-flex h-8 items-center rounded-md border border-border bg-card px-3 text-[13px] font-medium text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
                            "inline-flex h-8 items-center rounded-md px-3 text-[13px] text-muted-foreground hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring",
                        ),
                    ),
                    rx.link(
                        "Pipeline & validation",
                        href="/review",
                        aria_current=rx.cond(
                            active_route == "/review", "page", "false"
                        ),
                        class_name=rx.cond(
                            active_route == "/review",
                            "inline-flex h-8 items-center rounded-md border border-border bg-card px-3 text-[13px] font-medium text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
                            "inline-flex h-8 items-center rounded-md px-3 text-[13px] text-muted-foreground hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring",
                        ),
                    ),
                    aria_label="Main navigation",
                    class_name="flex items-center gap-1",
                ),
                rx.el.button(
                    rx.cond(
                        DraftState.dark_mode,
                        rx.icon("sun", class_name="h-4 w-4"),
                        rx.icon("moon", class_name="h-4 w-4"),
                    ),
                    type="button",
                    on_click=DraftState.toggle_theme,
                    aria_label=rx.cond(
                        DraftState.dark_mode,
                        "Switch to light theme",
                        "Switch to dark theme",
                    ),
                    class_name="flex h-8 w-8 shrink-0 items-center justify-center rounded-md text-muted-foreground hover:bg-accent hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
                ),
                class_name="flex items-center gap-2",
            ),
            class_name="mx-auto flex w-full max-w-[1156px] flex-wrap items-center justify-between gap-3 px-5 py-3 sm:px-7",
        ),
        class_name="shrink-0 border-b border-border bg-background",
    )


def specification_editor() -> rx.Component:
    return rx.el.div(
        top_navigation(),
        rx.el.main(
            rx.el.div(
                rx.el.div(
                    rx.el.div(
                        rx.el.div(
                            rx.el.h1(
                                "Specification",
                                class_name="text-[22px] font-medium tracking-[-0.02em] text-foreground",
                            ),
                            rx.el.span(
                                rx.icon("circle-dashed", class_name="h-3 w-3"),
                                "Session only",
                                class_name="inline-flex w-fit items-center gap-1.5 rounded-md border border-border bg-background px-2 py-1 text-[11px] text-muted-foreground",
                            ),
                            class_name="flex flex-wrap items-center gap-3",
                        ),
                        rx.el.p(
                            "Define identity, launch surfaces, and input/output contracts for your draft.",
                            class_name="mt-1.5 text-[13px] text-muted-foreground",
                        ),
                    ),
                    rx.el.button(
                        rx.icon("rotate-ccw", class_name="h-3.5 w-3.5"),
                        "Reset draft",
                        type="button",
                        on_click=DraftState.request_reset,
                        class_name=BUTTON_CLASS,
                    ),
                    class_name="flex flex-wrap items-start justify-between gap-4",
                ),
                rx.cond(
                    DraftState.reset_requested,
                    rx.el.div(
                        rx.el.div(
                            rx.el.p(
                                "Reset this draft?",
                                class_name="text-[13px] font-medium text-foreground",
                            ),
                            rx.el.p(
                                "All edits will be replaced with the initial defaults.",
                                class_name="mt-1 text-xs text-muted-foreground",
                            ),
                        ),
                        rx.el.div(
                            rx.el.button(
                                "Cancel",
                                on_click=DraftState.cancel_reset,
                                class_name=BUTTON_CLASS,
                            ),
                            rx.el.button(
                                "Reset draft",
                                on_click=DraftState.reset_draft,
                                class_name=PRIMARY_CLASS,
                            ),
                            class_name="flex gap-2",
                        ),
                        role="alert",
                        class_name="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border bg-muted p-4",
                    ),
                    rx.fragment(),
                ),
                rx.cond(
                    DraftState.notice != "",
                    rx.el.p(
                        DraftState.notice,
                        role="status",
                        aria_live="polite",
                        class_name="rounded-lg border border-border bg-muted px-4 py-3 text-xs text-foreground",
                    ),
                    rx.fragment(),
                ),
                rx.el.div(
                    identity_card(),
                    execution_card(),
                    input_card(),
                    output_card(),
                    class_name="grid grid-cols-1 items-stretch gap-5 lg:grid-cols-2",
                ),
                state_network_card(),
                import_card(),
                rx.el.footer(
                    rx.el.span(
                        "Editable draft · no shortcut is created or executed",
                        class_name="text-xs text-muted-foreground",
                    ),
                    rx.el.span(
                        rx.cond(
                            DraftState.is_valid,
                            "Specification fields valid",
                            "Resolve the marked fields",
                        ),
                        class_name=rx.cond(
                            DraftState.is_valid,
                            "text-xs text-muted-foreground",
                            "text-xs text-destructive",
                        ),
                    ),
                    class_name="flex flex-wrap items-center justify-between gap-2 pb-2",
                ),
                class_name="mx-auto flex w-full max-w-[1156px] flex-col gap-5 px-5 py-7 sm:px-7",
            ),
            class_name="w-full min-w-0 flex-1 overflow-y-auto bg-card",
        ),
        class_name=rx.cond(
            DraftState.dark_mode,
            "dark flex h-dvh w-full flex-col overflow-hidden bg-background font-sans text-foreground",
            "flex h-dvh w-full flex-col overflow-hidden bg-background font-sans text-foreground",
        ),
    )
