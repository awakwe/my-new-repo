import reflex as rx

from app.components.specification_editor import specification_editor
from app.components.pipeline_review import pipeline_review


def index() -> rx.Component:
    return specification_editor()


app = rx.App(stylesheets=["/design-system.css"])
app.add_page(
    index,
    route="/",
    title="Specification · iOS Shortcut Operating System",
    description="Session-only iOS Shortcut Operating System specification editor.",
)
app.add_page(
    pipeline_review,
    route="/review",
    title="Pipeline & validation · iOS Shortcut Operating System",
    description="Specification-only pipeline review, guardrails, and uncompiled draft exports.",
)
