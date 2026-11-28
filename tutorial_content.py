"""Offline build-mode tutorial and tool-aware hints (no GUI imports)."""

TUTORIAL_STEPS = (
    ("Start with a plan", "Choose Plan: Cottage, then tap Build plan. A complete floor outline appears."),
    ("Paint floor materials", "Tap Floor, select Oak or Marble, then drag across tiles to paint."),
    ("Add walls and openings", "Tap Wall and drag near tile borders. Door and Window replace wall edges."),
    ("Furnish the rooms", "Choose Furniture, select Sofa or Bed, then tap or drag onto the floor."),
    ("Landscape the yard", "Tap Yard and choose Grass, Path, Tree or Water; paint outside the house."),
    ("Move, rotate and undo", "Choose Move, drag furniture, tap Rotate, and undo any mistakes."),
    ("Save your design", "Use Save and Load. Roof, Grid and Zoom change the drawing view."),
)

STEP_SECONDS = 3.5


def hint_for(mode, item=None):
    """Return a compact, actionable hint for the currently selected building tool."""
    label = str(item or "")
    hints = {
        "Floor": f"Floor / {label}: drag across grid squares to paint; select another tile below.",
        "Wall": "Wall: draw along square edges; use Door or Window for openings.",
        "Door": "Door: tap the edge of a wall to replace it with a tan doorway.",
        "Window": "Window: tap the edge of a wall to add a blue window.",
        "Furniture": f"Furniture / {label}: tap a square to place it, or drag from the palette.",
        "Yard": f"Yard / {label}: paint outside the house; choose more items with < and >.",
        "Move": "Move: touch an item to select it, then drag. Rotate turns the selected item.",
        "Erase": "Erase: tap furniture, a wall edge, or a floor tile to remove it.",
        "Pan": "Pan: drag the whole view. Tap Center to restore the view.",
    }
    return hints.get(mode, "Tap Video Guide for a short walkthrough, or choose a build tool.")
