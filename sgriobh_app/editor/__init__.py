"""The one custom component (plain JS, no build step), with several modes:
write, proofread, correct, device, watch, replay."""
from __future__ import annotations

from pathlib import Path

import streamlit.components.v1 as components

_component = components.declare_component("sgriobh_editor", path=str(Path(__file__).parent / "frontend"))


def editor(mode: str, key: str, **args):
    return _component(mode=mode, key=key, default=None, **args)
