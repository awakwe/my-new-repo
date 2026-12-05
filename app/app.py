import reflex as rx

from app.components.specification_editor import specification_editor


def index() -> rx.Component:
    return specification_editor()


app = rx.App(stylesheets=["/design-system.css"])
app.add_page(
    index,
    route="/",
    title="Specification · iOS Shortcut Operating System",
    description="Session-only iOS Shortcut Operating System specification editor.",
)
