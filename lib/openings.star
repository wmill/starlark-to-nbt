# Openings: doors, windows, archways. Each component carves its own hole,
# so placing one over an existing wall region "just works" — carve runs after
# structure fills, and the fixture blocks land in the cleared cells.
# Default orientation faces +Z (south); rotate with transform().
#
# Door panels and open trapdoors are 3/16 of a block thick and hug one face of
# their cell: the face *opposite* the block's `facing`. `side` picks which wall
# face they sit flush with: "outside" (+Z, the face the component looks out
# of) or "inside" (-Z, recessed 13/16 of a block when seen from outside).


# side -> (facing, hinge of a door whose hinge is on the -X side when seen from +Z)
_PANEL_SIDES = {"outside": ("north", "left"), "inside": ("south", "right")}
_OTHER_HINGE = {"left": "right", "right": "left"}


def _panel_side(component_name, side):
    if side not in _PANEL_SIDES:
        fail("{}: side must be \"outside\" or \"inside\", got {}".format(component_name, repr(side)))
    return _PANEL_SIDES[side]


def SingleDoor(material="minecraft:oak_door", side="outside"):
    """1x2x1 doorway: carves the opening and places both door halves atomically.

    The panel sits flush with the `side` face of the wall; its hinge is on the +X side.
    """
    facing, west_hinge = _panel_side("SingleDoor", side)
    state = {"facing": facing, "hinge": _OTHER_HINGE[west_hinge], "open": "false", "powered": "false"}
    return component(
        name="SingleDoor",
        props={"material": material, "side": side},
        min_size=[1, 2, 1],
        body=group([
            carve_region([0, 0, 0], [1, 2, 1]),
            place_assembly(
                pos=[0, 0, 0],
                name="single_door",
                size=[1, 2, 1],
                blocks=[
                    {"pos": [0, 0, 0], "block": block(material, dict(state, half="lower"))},
                    {"pos": [0, 1, 0], "block": block(material, dict(state, half="upper"))},
                ],
            ),
        ]),
    )


def DoubleDoor(material="minecraft:oak_door", side="outside"):
    """2x2x1 double doorway with mirrored hinges on the outer jambs, flush with the `side` face."""
    facing, west_hinge = _panel_side("DoubleDoor", side)
    left = {"facing": facing, "hinge": west_hinge, "open": "false", "powered": "false"}
    right = {"facing": facing, "hinge": _OTHER_HINGE[west_hinge], "open": "false", "powered": "false"}
    return component(
        name="DoubleDoor",
        props={"material": material, "side": side},
        min_size=[2, 2, 1],
        body=group([
            carve_region([0, 0, 0], [2, 2, 1]),
            place_assembly(
                pos=[0, 0, 0],
                name="double_door",
                size=[2, 2, 1],
                blocks=[
                    {"pos": [0, 0, 0], "block": block(material, dict(left, half="lower"))},
                    {"pos": [0, 1, 0], "block": block(material, dict(left, half="upper"))},
                    {"pos": [1, 0, 0], "block": block(material, dict(right, half="lower"))},
                    {"pos": [1, 1, 0], "block": block(material, dict(right, half="upper"))},
                ],
            ),
        ]),
    )


def Window(width=1, height=2, pane="minecraft:glass_pane"):
    """Glass-pane window; panes connect east-west along the wall run."""
    return component(
        name="Window",
        props={"width": width, "height": height, "pane": pane},
        min_size=[width, height, 1],
        body=group([
            carve_region([0, 0, 0], [width, height, 1]),
            fill_region([0, 0, 0], [width, height, 1],
                        block(pane, {"east": "true", "west": "true"}), phase="fixture"),
        ]),
    )


def ShutteredWindow(width=1, height=2, glazing="minecraft:glass", shutter="minecraft:oak_trapdoor", side="outside"):
    """Full-block window flanked by open-trapdoor shutters; total footprint is width+2.

    The shutters sit flush with the `side` face of the wall.
    """
    facing, _ = _panel_side("ShutteredWindow", side)
    shutter_state = {"facing": facing, "open": "true", "half": "bottom", "powered": "false", "waterlogged": "false"}
    parts = [
        carve_region([0, 0, 0], [width + 2, height, 1]),
        fill_region([1, 0, 0], [1 + width, height, 1],
                    block(glazing), phase="fixture"),
    ]
    for y in range(height):
        parts.append(place_block([0, y, 0], block(shutter, shutter_state), phase="fixture"))
        parts.append(place_block([width + 1, y, 0], block(shutter, shutter_state), phase="fixture"))
    return component(
        name="ShutteredWindow",
        props={"width": width, "height": height, "glazing": glazing, "shutter": shutter, "side": side},
        min_size=[width + 2, height, 1],
        body=group(parts),
    )


def Archway(width, height, stair="minecraft:stone_brick_stairs"):
    """Carved opening with upside-down stair corners suggesting an arch."""
    return component(
        name="Archway",
        props={"width": width, "height": height, "stair": stair},
        min_size=[width, height, 1],
        body=group([
            carve_region([0, 0, 0], [width, height, 1]),
            place_block([0, height - 1, 0],
                        block(stair, {"facing": "west", "half": "top", "shape": "straight"}), phase="fixture"),
            place_block([width - 1, height - 1, 0],
                        block(stair, {"facing": "east", "half": "top", "shape": "straight"}), phase="fixture"),
        ]),
    )
