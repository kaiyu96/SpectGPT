# compliance_buttons.py
from pyrevit import script, revit, forms

# simple in-memory set to remember chosen types
_SELECTED_TYPES = set()


def toggle_building_type(bt_name: str):
    """Add/remove a building-type flag and give the user feedback."""
    if bt_name in _SELECTED_TYPES:
        _SELECTED_TYPES.remove(bt_name)
        forms.alert(
            f"❌  {bt_name.replace('_', ' ').title()} removed", exitscript=False
        )
    else:
        _SELECTED_TYPES.add(bt_name)
        forms.alert(
            f"✅  {bt_name.replace('_', ' ').title()} selected", exitscript=False
        )

    # log to pyRevit output panel
    logger = script.get_output().get_logger()
    logger.info("Current building-type set: %s", sorted(_SELECTED_TYPES))
