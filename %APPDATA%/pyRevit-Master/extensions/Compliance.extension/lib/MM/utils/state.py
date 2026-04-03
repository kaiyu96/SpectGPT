# -*- coding: utf-8 -*-
# MM.utils.state  －－ small helper that remembers the selected building types
# stored in Revit’s ExtensibleStorage via pyRevit’s script storage API
# (iron-python 2 safe – no f-strings, no type hints)

from pyrevit import script

_STORED_KEY = "MM_selected_types"


def load():
    """Return a Python set of previously selected building-type strings."""
    try:
        data = script.get_sticky(_STORED_KEY)
        # stored as comma-separated text to keep it very small
        return set(data.split(",")) if data else set()
    except Exception:
        return set()


def save(values):
    """Persist a set of strings so they survive Revit sessions."""
    script.set_sticky(_STORED_KEY, ",".join(sorted(values)))


# simple toggle helper ---------------------------------------------------------
def toggle(building_type):
    """Add / remove one building-type string and return the new set."""
    sel = load()
    if building_type in sel:
        sel.remove(building_type)
    else:
        sel.add(building_type)
    save(sel)
    return sel
