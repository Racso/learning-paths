"""Both spike candidates in one server for a temporary preview: HTMX at /, NiceGUI at /nicegui."""

from nicegui import ui

import spikes.nicegui_app.app  # noqa: F401  (registers the NiceGUI page)
from spikes.htmx_app.app import app

ui.run_with(app, mount_path="/nicegui", dark=True, title="Learning paths: NiceGUI")
