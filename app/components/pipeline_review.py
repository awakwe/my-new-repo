import reflex as rx

from app.components.specification_editor import (
    BUTTON_CLASS,
    INPUT_CLASS,
    PRIMARY_CLASS,
    section,
    top_navigation,
)
from app.pipeline import (
    BRIDGE_OPTIONS,
    COERCION_OPTIONS,
    ENGINE_OPTIONS,
    FLAG_LABELS,
    NATIVE_OPTIONS,
    ROUTING_OPTIONS,
)
from app.states.draft_state import DraftState


def stage_input(stage: dict[str, str], field: str, label: str) -> rx.Component:
    return rx.el.div(
        rx.el.label(
            label,
            html_for=f"pipeline-{stage['id']}-{field}",
            class_name="mb-1 block text-xs font-medium text-foreground",
        ),
        rx.el.input(
            id=f"pipeline-{stage['id']}-{field}",
            value=stage[field],
            on_change=lambda value: DraftState.set_stage_field(
                stage["id"], field, value
            ),
            auto_complete="off",
            aria_invalid=DraftState.pipeline_errors.get(
                f"{stage['id']}.{field}", ""
            )
            != "",
            class_name=INPUT_CLASS,
        ),
        rx.el.p(
            DraftState.pipeline_errors.get(f"{stage['id']}.{field}", ""),
            class_name="mt-1 text-xs text-destructive",
            aria_live="polite",
        ),
        class_name="min-w-0",
    )


def stage_select(
    stage: dict[str, str], field: str, label: str, options: list[str]
) -> rx.Component:
    return rx.el.div(
        rx.el.label(
            label,
            html_for=f"pipeline-{stage['id']}-{field}",
            class_name="mb-1 block text-xs font-medium text-foreground",
        ),
        rx.el.div(
            rx.el.select(
                rx.foreach(
                    options, lambda option: rx.el.option(option, value=option)
                ),
                id=f"pipeline-{stage['id']}-{field}",
                value=stage[field],
                on_change=lambda value: DraftState.set_stage_field(
                    stage["id"], field, value
                ),
                class_name="h-8 w-full appearance-none rounded-lg bg-muted pl-3 pr-8 text-[13px] text-foreground ring-1 ring-inset ring-border focus:outline-none focus:ring-2 focus:ring-ring",
            ),
            rx.icon(
                "chevron-down",
                class_name="pointer-events-none absolute right-2 top-2 h-4 w-4 text-muted-foreground",
            ),
            class_name="relative",
        ),
        class_name="min-w-0",
    )


def engine_controls(stage: dict[str, str]) -> rx.Component:
    return rx.el.div(
        stage_select(stage, "engine", "Execution engine", ENGINE_OPTIONS),
        rx.match(
            stage["engine"],
            (
                ENGINE_OPTIONS[0],
                stage_select(
                    stage,
                    "native_action",
                    "Local native action",
                    NATIVE_OPTIONS,
                ),
            ),
            (
                ENGINE_OPTIONS[1],
                rx.el.div(
                    stage_select(
                        stage, "http_method", "HTTP method", ["POST", "GET"]
                    ),
                    stage_input(
                        stage,
                        "endpoint",
                        "Endpoint metadata (HTTPS, no secrets)",
                    ),
                    rx.el.div(
                        rx.el.label(
                            "JSON request-body metadata",
                            html_for="pipeline-05-body_json",
                            class_name="mb-1 block text-xs font-medium text-foreground",
                        ),
                        rx.el.textarea(
                            id="pipeline-05-body_json",
                            value=stage["body_json"],
                            on_change=lambda value: DraftState.set_stage_field(
                                "05", "body_json", value
                            ),
                            spell_check=False,
                            class_name="h-24 w-full resize-y rounded-lg bg-muted p-3 font-mono text-xs leading-5 text-foreground ring-1 ring-inset ring-border focus:ring-2 focus:ring-ring",
                        ),
                        rx.el.p(
                            DraftState.pipeline_errors.get("05.body_json", ""),
                            class_name="text-xs text-destructive",
                            aria_live="polite",
                        ),
                    ),
                    rx.el.p(
                        "Bearer auth: label only. Configure authentication separately at runtime; never enter secrets here. GET body support is not verified.",
                        class_name="text-xs leading-5 text-muted-foreground",
                    ),
                    class_name="flex flex-col gap-3",
                ),
            ),
            (
                ENGINE_OPTIONS[2],
                stage_select(
                    stage,
                    "bridge",
                    "Local script / shell handoff",
                    BRIDGE_OPTIONS,
                ),
            ),
            rx.el.p("Select an engine.", class_name="text-xs text-destructive"),
        ),
        class_name="flex flex-col gap-3",
    )


def stage_card(stage: dict[str, str]) -> rx.Component:
    return rx.el.li(
        rx.el.div(
            rx.el.span(
                stage["id"],
                class_name="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-muted font-mono text-xs text-muted-foreground",
            ),
            rx.el.div(
                rx.el.h3(
                    stage["title"],
                    class_name="text-sm font-medium text-foreground",
                ),
                rx.el.p(
                    stage["description"],
                    class_name="mt-1 text-xs leading-5 text-muted-foreground",
                ),
                class_name="min-w-0 flex-1",
            ),
            class_name="flex gap-3",
        ),
        rx.el.div(
            stage_input(stage, "input_binding", "Input named binding"),
            stage_input(
                stage, "output_binding", "Output / branch named binding"
            ),
            class_name="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2",
        ),
        rx.match(
            stage["id"],
            (
                "02",
                stage_select(
                    stage, "coercion", "Normalization action", COERCION_OPTIONS
                ),
            ),
            (
                "04",
                rx.el.div(
                    stage_select(
                        stage, "condition", "Routing condition", ROUTING_OPTIONS
                    ),
                    stage_input(
                        stage, "command", "Command match / pattern / menu label"
                    ),
                    class_name="grid grid-cols-1 gap-3 sm:grid-cols-2",
                ),
            ),
            ("05", engine_controls(stage)),
            rx.fragment(),
        ),
        rx.el.details(
            rx.el.summary(
                "Action identifiers, bindings & parameter map",
                class_name="cursor-pointer text-xs font-medium text-foreground focus-visible:ring-2 focus-visible:ring-ring",
            ),
            rx.el.p(
                stage["identifiers"],
                class_name="mt-2 break-words font-mono text-[11px] leading-5 text-muted-foreground",
            ),
            rx.el.p(
                stage["binding"],
                class_name="my-2 break-words font-mono text-xs text-foreground",
            ),
            rx.el.pre(
                rx.el.code(stage["parameters"]),
                class_name="max-h-64 overflow-auto rounded-lg bg-muted p-3 font-mono text-[11px] leading-5 text-foreground",
            ),
            open=True,
            class_name="mt-3",
        ),
        key=stage["id"],
        class_name="flex flex-col gap-2 border-b border-border px-5 py-5 last:border-b-0",
    )


def safety_checkbox(flag: str) -> rx.Component:
    return rx.el.button(
        rx.el.span(
            rx.cond(
                DraftState.safety_flags[flag],
                rx.icon("check", class_name="h-3 w-3"),
                rx.fragment(),
            ),
            class_name=rx.cond(
                DraftState.safety_flags[flag],
                "flex h-4 w-4 shrink-0 items-center justify-center rounded-xs border border-primary bg-primary text-primary-foreground",
                "flex h-4 w-4 shrink-0 items-center justify-center rounded-xs border border-border bg-card text-foreground",
            ),
        ),
        rx.el.span(
            rx.Var.create(FLAG_LABELS)[flag],
            class_name="text-left text-xs leading-5",
        ),
        type="button",
        role="checkbox",
        aria_checked=DraftState.safety_flags[flag],
        on_click=lambda: DraftState.toggle_safety_flag(flag),
        class_name="flex w-full items-start gap-2 rounded-md p-1 text-foreground hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring",
        key=flag,
    )


def finding_card(finding: dict[str, str]) -> rx.Component:
    return rx.el.li(
        rx.el.div(
            rx.el.span(
                f"{finding['id']} · {finding['severity']}",
                class_name="font-mono text-[11px] text-muted-foreground",
            ),
            rx.el.span(
                finding["status"],
                class_name=rx.cond(
                    finding["status"] == "Needs attention",
                    "w-fit text-xs font-medium text-destructive",
                    "w-fit text-xs font-medium text-muted-foreground",
                ),
            ),
            class_name="flex flex-wrap items-center justify-between gap-2",
        ),
        rx.el.h3(
            finding["title"],
            class_name="mt-2 text-[13px] font-medium text-foreground",
        ),
        rx.el.p(
            finding["detail"],
            class_name="my-2 text-xs leading-5 text-muted-foreground",
        ),
        rx.match(
            finding["id"],
            ("IOS-01", safety_checkbox("explicit_coercion")),
            (
                "IOS-02",
                rx.el.div(
                    safety_checkbox("file_error_if_not_found"),
                    safety_checkbox("initialize_defaults"),
                ),
            ),
            ("IOS-03", safety_checkbox("named_cross_branch_variables")),
            (
                "IOS-04",
                rx.el.div(
                    safety_checkbox("resize_images"),
                    safety_checkbox("continue_in_shortcuts_app"),
                    safety_checkbox("explicit_timeout"),
                ),
            ),
            (
                "IOS-05",
                rx.el.div(
                    safety_checkbox("native_dictionary_body"),
                    safety_checkbox("raw_json_interpolation"),
                ),
            ),
            rx.fragment(),
        ),
        key=finding["id"],
        class_name="border-b border-border px-5 py-4 last:border-b-0",
    )


def export_section() -> rx.Component:
    return section(
        "Specification exports",
        "download",
        rx.el.div(
            rx.el.p(
                "Downloads contain metadata only. Needs attention findings do not block export; invalid metadata does. Nothing is compiled, executed, or saved on the server.",
                class_name="text-xs leading-5 text-muted-foreground",
            ),
            rx.cond(
                ~DraftState.is_valid,
                rx.el.div(
                    rx.el.p(
                        "Export blocked — resolve these metadata errors",
                        class_name="text-[13px] font-medium text-destructive",
                    ),
                    rx.el.ul(
                        rx.foreach(
                            DraftState.export_errors,
                            lambda error: rx.el.li(
                                error,
                                class_name="break-words text-xs leading-5 text-destructive",
                            ),
                        ),
                        class_name="mt-2 list-inside list-disc",
                    ),
                    role="alert",
                    class_name="rounded-lg border border-border bg-card p-3",
                ),
                rx.fragment(),
            ),
            rx.el.div(
                rx.el.div(
                    rx.el.h3(
                        "Complete specification JSON",
                        class_name="text-[13px] font-medium text-foreground",
                    ),
                    rx.el.button(
                        "Download JSON",
                        on_click=DraftState.download_json,
                        disabled=~DraftState.is_valid,
                        class_name=PRIMARY_CLASS,
                    ),
                    rx.el.pre(
                        rx.el.code(DraftState.specification_json),
                        class_name="h-80 overflow-auto rounded-lg bg-muted p-3 font-mono text-xs leading-5 text-foreground",
                    ),
                    class_name="flex min-w-0 flex-col items-start gap-3 [&>pre]:w-full",
                ),
                rx.el.div(
                    rx.el.h3(
                        "Draft Cherri outline — uncompiled / unverified",
                        class_name="text-[13px] font-medium text-foreground",
                    ),
                    rx.el.button(
                        "Download draft outline (.cherri.txt)",
                        on_click=DraftState.download_cherri_outline,
                        disabled=~DraftState.is_valid,
                        class_name=BUTTON_CLASS,
                    ),
                    rx.el.pre(
                        rx.el.code(DraftState.cherri_outline),
                        class_name="h-80 overflow-auto rounded-lg bg-muted p-3 font-mono text-xs leading-5 text-foreground",
                    ),
                    class_name="flex min-w-0 flex-col items-start gap-3 [&>pre]:w-full",
                ),
                class_name="grid grid-cols-1 gap-5 lg:grid-cols-2",
            ),
            rx.el.p(
                "Provided action mappings and commented syntax are references, not runtime-verified functions or an executable .shortcut bundle.",
                class_name="text-xs leading-5 text-muted-foreground",
            ),
            class_name="flex flex-col gap-4",
        ),
    )


def pipeline_review() -> rx.Component:
    return rx.el.div(
        top_navigation("/review"),
        rx.el.main(
            rx.el.div(
                rx.el.div(
                    rx.el.h1(
                        "Pipeline & validation",
                        class_name="text-[22px] font-medium tracking-[-0.02em] text-foreground",
                    ),
                    rx.el.p(
                        "Review six execution stages and self-declared mitigations for your session-only draft.",
                        class_name="mt-1.5 text-[13px] text-muted-foreground",
                    ),
                    rx.el.p(
                        "Specification-only checks: Configured is not a passed shortcut test. No actual actions, UUIDs, platform limits, or Cherri compilation are inspected.",
                        class_name="mt-3 text-xs leading-5 text-muted-foreground",
                    ),
                ),
                rx.cond(
                    DraftState.notice != "",
                    rx.el.p(
                        DraftState.notice,
                        role="status",
                        class_name="rounded-lg border border-border bg-muted p-3 text-xs text-foreground",
                    ),
                    rx.fragment(),
                ),
                rx.el.div(
                    rx.el.section(
                        rx.el.h2(
                            "Execution pipeline · 6 stages",
                            class_name="border-b border-border px-5 py-3.5 text-sm font-medium text-foreground",
                        ),
                        rx.el.ol(
                            rx.foreach(DraftState.review_stages, stage_card),
                            class_name="flex flex-col",
                        ),
                        class_name="min-w-0 rounded-lg border border-border bg-card lg:col-span-8",
                    ),
                    rx.el.section(
                        rx.el.h2(
                            "Guardrails · IOS-01..IOS-05",
                            class_name="border-b border-border px-5 py-3.5 text-sm font-medium text-foreground",
                        ),
                        rx.el.ul(
                            rx.foreach(DraftState.findings, finding_card),
                            class_name="flex flex-col",
                            aria_live="polite",
                        ),
                        class_name="min-w-0 self-start rounded-lg border border-border bg-card lg:col-span-4",
                    ),
                    class_name="grid grid-cols-1 items-start gap-5 lg:grid-cols-12",
                ),
                export_section(),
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
