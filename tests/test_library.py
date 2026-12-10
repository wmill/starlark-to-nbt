"""Stress harness: every library component must build standalone (at its
showcase size, via the min_size root fallback) and under all four rotations,
with every write landing inside the root bounds."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from starlark_to_nbt.pipeline import build_file, build_source, evaluate_source
from starlark_to_nbt.model import BuildError, Point

SHOWCASE = Path(__file__).parents[1] / "lib" / "showcase.star"


def _component_names() -> list[str]:
    listing = re.search(r"COMPONENT_NAMES = \[(.*?)\]", SHOWCASE.read_text(encoding="utf-8"), re.S)
    return re.findall(r'"(\w+)"', listing.group(1))


COMPONENT_NAMES = _component_names()


def test_showcase_names_cover_all_library_constructors():
    lib_dir = SHOWCASE.parent
    exported = set()
    for star in lib_dir.glob("*.star"):
        if star.name == "showcase.star":
            continue
        exported |= set(re.findall(r"^def ([A-Z]\w*)\(", star.read_text(encoding="utf-8"), re.M))
    assert exported == set(COMPONENT_NAMES)


@pytest.mark.parametrize("name", COMPONENT_NAMES)
def test_component_builds_standalone(name):
    result = build_file(SHOWCASE, props={"name": name})
    assert len(result.volume.voxels) > 0 or len(result.entities) > 0
    assert all(result.volume.bounds.contains_point(write.pos)
               for op in result.operations for write in op.writes)


@pytest.mark.parametrize("name", COMPONENT_NAMES)
@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_component_builds_under_rotation(name, rotation):
    result = build_file(SHOWCASE, entry="rotated", props={"name": name, "rotation": rotation})
    assert len(result.volume.voxels) > 0 or len(result.entities) > 0
    assert all(result.volume.bounds.contains_point(write.pos)
               for op in result.operations for write in op.writes)


@pytest.mark.parametrize("name", COMPONENT_NAMES)
def test_rotations_preserve_voxel_count(name):
    counts = {
        rotation: len(build_file(SHOWCASE, entry="rotated",
                                 props={"name": name, "rotation": rotation}).volume.voxels)
        for rotation in (0, 90, 180, 270)
    }
    assert len(set(counts.values())) == 1, counts


def test_horse_rotations_preserve_entity_and_yaw():
    for rotation in (0, 90, 180, 270):
        result = build_file(SHOWCASE, entry="rotated", props={"name": "Horse", "rotation": rotation})
        assert len(result.entities) == 1
        assert result.entities[0].entity.yaw == rotation
        assert result.volume.bounds.contains_point(result.entities[0].pos)


def test_straight_staircase_ascends_south_one_level_per_row():
    result = build_file(SHOWCASE, props={"name": "StraightStaircase"})
    for z in range(4):
        assert result.volume.block_at(Point(0, z, z)).block_state["facing"] == "south"
        assert Point(0, z + 1, z) not in result.volume.voxels


def test_ladder_and_counter_face_south_and_rotate():
    ladder = build_file(SHOWCASE, entry="rotated", props={"name": "Ladder", "rotation": 90})
    assert {v.block.block_state["facing"] for v in ladder.volume.voxels.values()} == {"west"}
    counter = build_file(SHOWCASE, props={"name": "KitchenCounter"})
    barrels = [v.block for v in counter.volume.voxels.values() if v.block.block_type == "minecraft:barrel"]
    assert barrels and {b.block_state["facing"] for b in barrels} == {"south"}


def test_shuttered_window_uses_full_block_glazing_between_trapdoors():
    window = build_file(SHOWCASE, props={"name": "ShutteredWindow"})

    for y in range(2):
        glazing = window.volume.block_at(Point(1, y, 0))
        assert glazing.block_type == "minecraft:glass"
        assert glazing.block_state == {}
        assert window.volume.block_at(Point(0, y, 0)).block_type == "minecraft:oak_trapdoor"
        assert window.volume.block_at(Point(2, y, 0)).block_type == "minecraft:oak_trapdoor"


def _opening(call: str, size: tuple[int, int, int]):
    source = (
        'load("../lib/openings.star", "SingleDoor", "DoubleDoor", "ShutteredWindow")\n'
        "def build():\n"
        f"    return {call}\n"
    )
    root = SHOWCASE.parents[1]
    return build_source(source, root_size=Point(*size), base_dir=root / "examples", loader_root=root)


def _states(result, block_type: str) -> dict[Point, dict[str, str]]:
    return {p: v.block.block_state for p, v in result.volume.voxels.items() if v.block.block_type == block_type}


# A door panel or open trapdoor hugs the face opposite its `facing`: north-facing
# panels sit on the +Z (outside) face of their cell, south-facing on the -Z face.
@pytest.mark.parametrize(("side", "facing"), [("outside", "north"), ("inside", "south")])
def test_door_panels_sit_flush_with_chosen_side_hinged_on_plus_x(side, facing):
    single = _states(_opening(f'SingleDoor(side="{side}")', (1, 2, 1)), "minecraft:oak_door")
    assert {s["facing"] for s in single.values()} == {facing}
    # Looking along `facing`, "left" is east for south and west for north.
    assert {s["hinge"] for s in single.values()} == {"left" if facing == "south" else "right"}

    double = _states(_opening(f'DoubleDoor(side="{side}")', (2, 2, 1)), "minecraft:oak_door")
    assert {s["facing"] for s in double.values()} == {facing}
    west, east = ("right", "left") if facing == "south" else ("left", "right")
    assert {double[Point(0, y, 0)]["hinge"] for y in range(2)} == {west}
    assert {double[Point(1, y, 0)]["hinge"] for y in range(2)} == {east}

    shutters = _states(_opening(f'ShutteredWindow(side="{side}")', (3, 2, 1)), "minecraft:oak_trapdoor")
    assert len(shutters) == 4 and {s["facing"] for s in shutters.values()} == {facing}


def test_door_defaults_flush_with_outside_and_rejects_unknown_side():
    door = build_file(SHOWCASE, props={"name": "SingleDoor"})
    assert {v.block.block_state["facing"] for v in door.volume.voxels.values() if v.block.block_type.endswith("_door")} == {"north"}
    with pytest.raises(BuildError, match="side must be"):
        _opening('SingleDoor(side="middle")', (1, 2, 1))


def test_footbridge_rails_connect_along_run_and_to_deck():
    result = build_file(SHOWCASE, props={"name": "Footbridge"})
    left = result.volume.block_at(Point(0, 1, 3))
    right = result.volume.block_at(Point(3, 1, 3))
    assert left.block_state == {"north": "true", "south": "true", "east": "true"}
    assert right.block_state == {"north": "true", "south": "true", "west": "true"}


def test_gable_roof_closes_triangular_ends():
    result = build_file(SHOWCASE, props={"name": "GableRoof"})
    # Showcase size is GableRoof(7, 9): the base of the triangle, between the
    # two eave stairs, must be solid at both gable ends, not open air.
    assert result.volume.block_at(Point(3, 0, 0)).block_type == "minecraft:oak_planks"
    assert result.volume.block_at(Point(3, 0, 8)).block_type == "minecraft:oak_planks"
    assert result.volume.block_at(Point(2, 1, 0)).block_type == "minecraft:oak_planks"


def test_crop_plot_has_irrigated_farmland_and_mature_crops():
    result = build_file(SHOWCASE, props={"name": "CropPlot"})
    assert result.volume.block_at(Point(3, 0, 3)).block_type == "minecraft:water"
    assert result.volume.block_at(Point(2, 0, 3)).block_state["moisture"] == "7"
    assert result.volume.block_at(Point(2, 1, 3)).block_state["age"] == "7"


def test_flower_canopy_and_hay_patterns_are_alternating():
    flowers = build_file(SHOWCASE, props={"name": "FlowerBed"})
    assert flowers.volume.block_at(Point(1, 1, 1)).block_type == "minecraft:poppy"
    assert flowers.volume.block_at(Point(2, 1, 1)).block_type == "minecraft:dandelion"
    stall = build_file(SHOWCASE, props={"name": "MarketStall"})
    assert stall.volume.block_at(Point(0, 3, 1)).block_type == "minecraft:red_wool"
    assert stall.volume.block_at(Point(1, 3, 1)).block_type == "minecraft:white_wool"
    hay = build_file(SHOWCASE, props={"name": "HayBaleStack"})
    axes = {v.block.block_state["axis"] for v in hay.volume.voxels.values()}
    assert axes == {"x", "z"}


def test_stone_fortifications_have_openings_battlements_and_rotating_hardware():
    wall = build_file(SHOWCASE, props={"name": "BattlementWall"})
    assert wall.volume.block_at(Point(0, 5, 0)).block_type == "minecraft:stone_bricks"
    assert Point(1, 5, 0) not in wall.volume.voxels

    tower = build_file(SHOWCASE, props={"name": "SquareTower"})
    assert tower.volume.block_at(Point(3, 2, 0)).block_type == "minecraft:air"

    gatehouse = build_file(SHOWCASE, props={"name": "Gatehouse"})
    assert gatehouse.volume.block_at(Point(4, 0, 2)).block_type == "minecraft:air"
    assert gatehouse.volume.block_at(Point(4, 0, 4)).block_type == "minecraft:iron_bars"

    bridge = build_file(SHOWCASE, entry="rotated", props={"name": "Drawbridge", "rotation": 90})
    chains = [v.block for v in bridge.volume.voxels.values() if v.block.block_type == "minecraft:chain"]
    assert chains and {chain.block_state["axis"] for chain in chains} == {"x"}


def test_rampart_tower_has_foundation_and_ladder_accessible_roof_deck():
    tower = build_file(SHOWCASE, props={"name": "RampartTower"})

    assert tower.volume.block_at(Point(1, 0, 1)).block_type == "minecraft:stone_bricks"
    assert tower.volume.block_at(Point(2, 0, 1)).block_type == "minecraft:stone_bricks"
    assert tower.volume.block_at(Point(1, 8, 1)).block_type == "minecraft:stone_bricks"
    assert tower.volume.block_at(Point(2, 8, 2)).block_type == "minecraft:stone_bricks"
    assert tower.volume.block_at(Point(2, 8, 1)).block_type == "minecraft:ladder"
    assert Point(2, 9, 1) not in tower.volume.voxels
    assert tower.volume.block_at(Point(2, 0, 4)).block_type == "minecraft:stone_bricks"
    assert tower.volume.block_at(Point(2, 1, 4)).block_type == "minecraft:oak_door"


def test_timber_fortifications_have_tips_atomic_gate_and_rotating_ladder():
    wall = build_file(SHOWCASE, props={"name": "PalisadeWall"})
    assert wall.volume.block_at(Point(0, 5, 0)).block_type == "minecraft:spruce_log"
    assert Point(1, 5, 0) not in wall.volume.voxels

    gate = build_file(SHOWCASE, props={"name": "PalisadeGate"})
    doors = [op for op in gate.operations if op.assembly_name == "double_door"]
    assert len(doors) == 1 and len(doors[0].writes) == 4

    tower = build_file(SHOWCASE, entry="rotated", props={"name": "Watchtower", "rotation": 90})
    ladders = [v.block for v in tower.volume.voxels.values() if v.block.block_type == "minecraft:ladder"]
    assert ladders and {ladder.block_state["facing"] for ladder in ladders} == {"west"}
    assert len(ladders) == 7
    assert tower.volume.block_at(Point(3, 6, 2)).block_type == "minecraft:ladder"


def test_repeater_carries_delay_and_rotates_facing():
    rep = build_file(SHOWCASE, props={"name": "Repeater"})   # output faces south
    south = rep.volume.block_at(Point(0, 0, 0))
    assert south.block_type == "minecraft:repeater"
    assert south.block_state["delay"] == "3"
    # Java's stored diode facing points from output toward input.
    assert south.block_state["facing"] == "north"
    turned = build_file(SHOWCASE, entry="rotated", props={"name": "Repeater", "rotation": 90})
    assert turned.volume.block_at(Point(0, 0, 0)).block_state["facing"] == "east"


def test_gate_has_solid_base_with_dust_on_top_and_inverting_torch():
    gate = build_file(SHOWCASE, props={"name": "NotGate"})   # base smooth_stone at y=0
    assert gate.volume.block_at(Point(0, 0, 0)).block_type == "minecraft:smooth_stone"
    assert gate.volume.block_at(Point(0, 1, 0)).block_type == "minecraft:redstone_wire"   # input dust
    torch = gate.volume.block_at(Point(0, 1, 2))
    assert torch.block_type == "minecraft:redstone_wall_torch"
    assert torch.block_state["facing"] == "south"
    assert gate.volume.block_at(Point(0, 1, 3)).block_type == "minecraft:redstone_wire"   # output dust
    # The inverting torch's facing rotates with the component.
    turned = build_file(SHOWCASE, entry="rotated", props={"name": "NotGate", "rotation": 90})
    torches = [v.block for v in turned.volume.voxels.values()
               if v.block.block_type == "minecraft:redstone_wall_torch"]
    assert torches and {t.block_state["facing"] for t in torches} == {"west"}


def test_dispenser_carries_container_nbt_and_extended_piston_is_atomic():
    disp = build_file(SHOWCASE, props={"name": "Dispenser"})   # Dispenser(["minecraft:arrow"])
    block = disp.volume.block_at(Point(0, 0, 0))
    assert block.block_type == "minecraft:dispenser"
    assert block.block_nbt is not None
    assert block.block_nbt["Items"][0]["id"] == "minecraft:arrow"

    piston = build_file(SHOWCASE, props={"name": "Piston"})     # Piston(sticky=True, extended=True)
    assemblies = [op for op in piston.operations if op.assembly_name == "piston"]
    assert len(assemblies) == 1 and len(assemblies[0].writes) == 2
    head = piston.volume.block_at(Point(0, 0, 1))
    assert head.block_type == "minecraft:piston_head" and head.block_state["type"] == "sticky"


def test_redstone_analog_primitives_and_copper_memory_have_valid_states():
    plate = build_file(SHOWCASE, props={"name": "WeightedPressurePlate"})
    assert plate.volume.block_at(Point(0, 0, 0)).block_state == {"power": "7"}

    wire = build_file(SHOWCASE, props={"name": "RedstoneWire"})
    assert wire.volume.block_at(Point(0, 0, 0)).block_state == {"power": "0"}

    bulb = build_file(SHOWCASE, props={"name": "CopperBulb"})
    assert bulb.volume.block_at(Point(0, 0, 0)).block_state == {
        "lit": "false", "powered": "false",
    }


def test_xor_has_isolated_inputs_product_torches_and_centered_output():
    xor = build_file(SHOWCASE, props={"name": "XorGate"})
    assert xor.volume.bounds.size == Point(5, 2, 7)
    assert xor.volume.block_at(Point(0, 1, 2)).block_state["facing"] == "north"
    assert xor.volume.block_at(Point(4, 1, 2)).block_state["facing"] == "north"
    assert xor.volume.block_at(Point(2, 1, 3)).block_type == "minecraft:redstone_wall_torch"
    assert xor.volume.block_at(Point(1, 1, 3)).block_state["facing"] == "east"
    assert xor.volume.block_at(Point(3, 1, 3)).block_state["facing"] == "west"
    assert xor.volume.block_at(Point(0, 1, 4)).block_type == "minecraft:redstone_wall_torch"
    assert xor.volume.block_at(Point(4, 1, 4)).block_type == "minecraft:redstone_wall_torch"
    output = xor.volume.block_at(Point(2, 1, 6))
    assert output.block_type == "minecraft:repeater"
    assert output.block_state["facing"] == "north"


def test_pulse_extender_delayed_branch_reaches_bulb_side_input():
    extender = build_file(SHOWCASE, props={"name": "PulseExtender"})
    assert extender.volume.block_at(Point(3, 1, 3)).block_type == "minecraft:redstone_wire"
    delayed_output = extender.volume.block_at(Point(2, 1, 3))
    assert delayed_output.block_type == "minecraft:repeater"
    assert delayed_output.block_state["facing"] == "east"
    assert extender.volume.block_at(Point(1, 1, 3)).block_type == "minecraft:copper_bulb"


def test_redstone_clock_has_diode_input_lock_and_explicit_output():
    clock = build_file(SHOWCASE, props={"name": "RedstoneClock"})
    assert clock.volume.bounds.size == Point(5, 2, 8)
    assert clock.volume.block_at(Point(1, 1, 1)).block_state["facing"] == "north"
    assert clock.volume.block_at(Point(2, 1, 3)).block_state["facing"] == "south"
    assert clock.volume.block_at(Point(2, 1, 4)).block_type == "minecraft:lever"
    assert clock.volume.block_at(Point(4, 1, 7)).block_state["facing"] == "north"


def test_item_sorter_has_overflow_safe_filter_inventory_and_locked_extractor():
    sorter = build_file(SHOWCASE, props={"name": "ItemSorter"})
    filter_hopper = sorter.volume.block_at(Point(1, 3, 1))
    assert filter_hopper.block_type == "minecraft:hopper"
    assert [item["count"] for item in filter_hopper.block_nbt["Items"]] == [41, 1, 1, 1, 1]
    assert filter_hopper.block_nbt["Items"][0]["id"] == "minecraft:redstone"
    assert {item["id"] for item in filter_hopper.block_nbt["Items"][1:]} == {
        "minecraft:light_gray_stained_glass_pane",
    }
    extractor = sorter.volume.block_at(Point(1, 2, 1))
    assert extractor.block_state == {"facing": "down", "enabled": "false"}
    assert sorter.volume.block_at(Point(1, 1, 1)).block_type == "minecraft:barrel"
    # Lock chain: the torch hangs on the repeater's target block and strongly
    # powers the block above it, which sits beside the extraction hopper.
    torch = sorter.volume.block_at(Point(1, 1, 2))
    assert torch.block_type == "minecraft:redstone_wall_torch"
    assert torch.block_state["facing"] == "north"
    assert sorter.volume.block_at(Point(1, 2, 2)).block_type == "minecraft:smooth_stone"
    comparator = sorter.volume.block_at(Point(1, 3, 2))
    assert comparator.block_type == "minecraft:comparator"
    assert comparator.block_state["facing"] == "north"


ATTACHABLE_PARTS = [
    "RedstoneWire", "RedstoneTorch", "RedstoneWallTorch", "Lever", "Button",
    "PressurePlate", "WeightedPressurePlate", "Repeater", "Comparator",
]


@pytest.mark.parametrize("name", ATTACHABLE_PARTS)
def test_attachable_parts_build_self_supporting_with_base(tmp_path, name):
    redstone = SHOWCASE.parent / "redstone.star"
    source = tmp_path / "based.star"
    source.write_text(
        f'load("{redstone}", "{name}")\n'
        'def build():\n'
        f'    return {name}(base="minecraft:smooth_stone")\n',
        encoding="utf-8",
    )
    result = build_file(source)  # build_file runs the support validator
    part_pos = Point(0, 0, 1) if name == "RedstoneWallTorch" else Point(0, 1, 0)
    assert result.volume.block_at(Point(0, 0, 0)).block_type == "minecraft:smooth_stone"
    assert result.volume.block_at(part_pos).block_type != "minecraft:air"


def test_extended_pistons_cover_all_six_facings_atomically(tmp_path):
    redstone = SHOWCASE.parent / "redstone.star"
    source = tmp_path / "pistons.star"
    source.write_text(
        f'load("{redstone}", "Piston")\n'
        'def build(facing="up"):\n'
        '    return Piston(sticky=True, facing=facing, extended=True)\n',
        encoding="utf-8",
    )
    expected = {
        "down": (Point(1, 2, 1), Point(0, 0, 0)),
        "up": (Point(1, 2, 1), Point(0, 1, 0)),
        "north": (Point(1, 1, 2), Point(0, 0, 0)),
        "south": (Point(1, 1, 2), Point(0, 0, 1)),
        "west": (Point(2, 1, 1), Point(0, 0, 0)),
        "east": (Point(2, 1, 1), Point(1, 0, 0)),
    }
    for facing, (size, head_pos) in expected.items():
        result = build_file(source, props={"facing": facing})
        assert result.volume.bounds.size == size
        assert result.volume.block_at(head_pos).block_type == "minecraft:piston_head"
        assemblies = [op for op in result.operations if op.assembly_name == "piston"]
        assert len(assemblies) == 1 and len(assemblies[0].writes) == 2


def test_redstone_argument_ranges_fail_in_starlark(tmp_path):
    redstone = SHOWCASE.parent / "redstone.star"
    source = tmp_path / "invalid.star"
    source.write_text(
        f'load("{redstone}", "Repeater")\n'
        'def build():\n'
        '    return Repeater(delay=5)\n',
        encoding="utf-8",
    )
    with pytest.raises(BuildError, match="delay must be between 1 and 4"):
        build_file(source)


def test_rampart_wall_has_recessed_arcade_and_clear_wall_walk():
    wall = build_file(SHOWCASE, props={"name": "RampartWall"})
    for x in range(12):
        assert wall.volume.block_at(Point(x, 5, 1)).block_type == "minecraft:chiseled_stone_bricks"
        assert Point(x, 6, 1) not in wall.volume.voxels
        assert Point(x, 7, 1) not in wall.volume.voxels
        assert wall.volume.block_at(Point(x, 6, 0)).block_type == "minecraft:oak_fence"
    assert Point(2, 2, 0) not in wall.volume.voxels
    assert wall.volume.block_at(Point(2, 2, 1)).block_type == "minecraft:stone"
    assert wall.volume.block_at(Point(4, 2, 0)).block_type == "minecraft:stone_bricks"
    assert wall.volume.block_at(Point(11, 2, 0)).block_type == "minecraft:stone_bricks"
    assert wall.volume.block_at(Point(1, 4, 0)).block_state["facing"] == "west"
    assert wall.volume.block_at(Point(2, 4, 0)).block_state["type"] == "top"
    assert wall.volume.block_at(Point(3, 4, 0)).block_state["facing"] == "east"


def test_hopper_clock_boosts_both_branches_and_reserves_piston_travel():
    clock = build_file(SHOWCASE, props={"name": "HopperClock"}).volume
    assert clock.bounds.size == Point(10, 2, 4)
    for comparator_x, repeater_x, edge_x, drive_x, facing in [
        (3, 2, 1, 2, "east"), (6, 7, 8, 7, "west"),
    ]:
        comparator = clock.block_at(Point(comparator_x, 1, 2))
        assert comparator.block_type == "minecraft:comparator"
        assert comparator.block_state["facing"] == facing
        repeater = clock.block_at(Point(repeater_x, 1, 2))
        assert repeater.block_type == "minecraft:repeater"
        assert repeater.block_state["facing"] == facing
        # Each boosted signal reaches its piston through two corners, and
        # branches to a south-edge output without touching the opposite side.
        for x, z in [(edge_x, 2), (edge_x, 1), (drive_x, 1), (edge_x, 3)]:
            assert clock.block_at(Point(x, 1, z)).block_type == "minecraft:redstone_wire"
            assert clock.block_at(Point(x, 0, z)).block_type == "minecraft:smooth_stone"
    assert clock.block_at(Point(3, 1, 1)).block_state == {"facing": "east", "extended": "true"}
    assert clock.block_at(Point(4, 1, 1)).block_type == "minecraft:piston_head"
    assert clock.block_at(Point(5, 1, 1)).block_type == "minecraft:redstone_block"
    assert clock.block_at(Point(6, 1, 1)).block_state == {"facing": "west", "extended": "false"}
    assert clock.block_at(Point(4, 1, 2)).block_nbt["Items"][0]["count"] == 16
    assert clock.block_at(Point(5, 1, 2)).block_state["enabled"] == "false"


def test_piston_door_bus_clears_passage_and_powers_upper_piston_pads():
    door = build_file(SHOWCASE, props={"name": "PistonDoor"}).volume
    assert door.bounds.size == Point(6, 5, 4)
    for x in (2, 3):
        for y in (1, 2):
            for z in range(4):
                assert Point(x, y, z) not in door.voxels
    for x in (0, 5):
        assert door.block_at(Point(x, 2, 1)).block_type == "minecraft:smooth_stone"
        assert door.block_at(Point(x, 3, 1)).block_type == "minecraft:redstone_wire"
        for y in (1, 2):
            assert door.block_at(Point(x, y, 2)).block_type == "minecraft:sticky_piston"
    for x in range(1, 5):
        assert door.block_at(Point(x, 3, 1)).block_type == "minecraft:smooth_stone"
        assert door.block_at(Point(x, 4, 1)).block_type == "minecraft:redstone_wire"
    assert door.block_at(Point(0, 3, 0)).block_type == "minecraft:lever"


def test_rounded_cuboid_scoop_and_platform(tmp_path):
    source = tmp_path / "terrain.star"
    source.write_text(
        f'load("{SHOWCASE.parent / "shapes.star"}", "RoundedCuboid")\n'
        'def build(material="minecraft:air", rounding="bottom", terrain=False):\n'
        '    shape = RoundedCuboid(13, 5, 9, radius=3, material=material, rounding=rounding)\n'
        '    if not terrain:\n'
        '        return shape\n'
        '    return component(name="Terrain", props={}, min_size=[13, 5, 9], body=group([\n'
        '        fill_region([0, 0, 0], [13, 5, 9], block("minecraft:stone")), shape]))\n',
        encoding="utf-8",
    )
    scoop = build_file(source).volume
    platform = build_file(source, props={"material": "minecraft:dirt", "rounding": "top"}).volume
    assert {Point(p.x, 4 - p.y, p.z) for p in scoop.voxels} == set(platform.voxels)
    assert all(v.block.block_type == "minecraft:air" for v in scoop.voxels.values())
    assert all(v.block.block_type == "minecraft:dirt" for v in platform.voxels.values())
    for x in range(3, 10):
        for z in range(3, 6):
            assert Point(x, 0, z) in scoop.voxels
            assert Point(x, 4, z) in platform.voxels
    layers = [{(p.x, p.z) for p in scoop.voxels if p.y == y} for y in range(5)]
    assert layers[0] < layers[-1]
    assert all(a <= b for a, b in zip(layers, layers[1:]))
    assert Point(0, 0, 0) not in scoop.voxels
    terrain = build_file(source, props={"terrain": True}).volume
    assert terrain.block_at(Point(6, 0, 4)).block_type == "minecraft:air"
    assert terrain.block_at(Point(0, 0, 0)).block_type == "minecraft:stone"


@pytest.mark.parametrize("args", [
    "0, 5, 9", "13, 5, 9, radius=-1", "4, 5, 9", "13, 2, 9",
    '13, 4, 9, rounding="all"', '13, 5, 9, rounding="side"',
    "13, 5, 9, radius=1.5",
])
def test_rounded_cuboid_rejects_invalid_geometry(tmp_path, args):
    source = tmp_path / "invalid.star"
    source.write_text(
        f'load("{SHOWCASE.parent / "shapes.star"}", "RoundedCuboid")\n'
        f'def build():\n    return RoundedCuboid({args})\n', encoding="utf-8",
    )
    with pytest.raises(BuildError, match="RoundedCuboid"):
        build_file(source)


@pytest.mark.parametrize("rounding", ["bottom", "top", "all"])
def test_rounded_cuboid_zero_radius_is_box(tmp_path, rounding):
    source = tmp_path / "box.star"
    source.write_text(
        f'load("{SHOWCASE.parent / "shapes.star"}", "RoundedCuboid")\n'
        f'def build():\n    return RoundedCuboid(4, 1, 2, radius=0, rounding="{rounding}")\n',
        encoding="utf-8",
    )
    assert len(build_file(source).volume.voxels) == 8


TERRAIN_LOAD = ('load("../lib/terrain.star", "DrapedPath", "fill_to_ground", "ground_at", "ground_level_for", '
                '"ground_range", "ground_window", "posts_to_ground")\n')


def _terrain(body: str, props: dict | None = None):
    root = SHOWCASE.parents[1]
    return build_source(TERRAIN_LOAD + body, props=props, base_dir=root / "examples", loader_root=root)


def test_draped_path_replaces_each_columns_top_ground_block():
    result = build_file(SHOWCASE, props={"name": "DrapedPath"})
    # SAMPLE_GROUND's lowest height is -1, so ground_level is 2 and column heights map to y = 1 + height.
    ground = [[0, 1, 1, 2, 3], [0, 0, 1, None, 2], [-1, 0, 1, 1, 2]]
    paths = {p for p, v in result.volume.voxels.items() if v.block.block_type == "minecraft:dirt_path"}
    expected = {Point(x, 1 + h, z) for x, column in enumerate(ground) for z, h in enumerate(column) if h is not None}
    assert paths == expected
    assert result.volume.bounds.size == Point(3, 5, 5)


def test_ground_helpers_handle_flat_unknown_and_windows():
    script = """
def build(ground=None):
    checks = [
        ground_at(ground, 0, 0), ground_at(ground, 9, 9, -7), ground_at(None, 0, 0),
        ground_range(ground), ground_range(None), ground_level_for(ground), ground_level_for(ground, depth=3),
        ground_window(ground, 1, 1, 2, 2),
    ]
    return component(name="Probe", props={"checks": checks}, min_size=[1, 1, 1], body=group([]))
"""
    # The checks travel in the root component's props; read them back from the evaluated tree.
    root = SHOWCASE.parents[1]
    tree = evaluate_source(TERRAIN_LOAD + script, props={"ground": [[2, None, 4], [-3, 5, 6]]},
                           base_dir=root / "examples", loader_root=root)
    assert tree["props"]["checks"] == [2, -7, 0, [-3, 6], [0, 0], 4, 6, [[5, 6], [None, None]]]


def test_posts_and_fill_reach_down_into_the_ground():
    script = """
def build(ground=None):
    g = ground_level_for(ground, depth=2)
    return component(name="Deck", props={}, min_size=[2, 8, 2], body=group([
        posts_to_ground(ground, g, [[0, 0], [1, 1]], 6, block("minecraft:oak_log")),
        fill_to_ground(ground, g, 3, block("minecraft:cobblestone"), 1, 1, x0=1, z0=0),
    ]))
"""
    result = _terrain(script, {"ground": [[0, 0], [-1, 2]]})
    voxels = result.volume.voxels
    # ground_level = 2 - (-1) = 3; posts start one block into the ground (y = 3 + height - 1).
    assert {p.y for p in voxels if (p.x, p.z) == (0, 0)} == set(range(2, 6))
    assert {p.y for p in voxels if (p.x, p.z) == (1, 1)} == set(range(4, 6))
    assert {p.y for p in voxels if (p.x, p.z) == (1, 0)} == {1, 2}


def test_draped_path_flat_needs_a_size_and_too_low_ground_level_is_an_error():
    flat = _terrain('def build():\n    return DrapedPath(None, 1, width=2, length=3)\n')
    assert {p.y for p in flat.volume.voxels} == {0} and len(flat.volume.voxels) == 6
    with pytest.raises(BuildError, match="width and length"):
        _terrain('def build():\n    return DrapedPath(None, 1)\n')
    with pytest.raises(BuildError):
        _terrain('def build(ground=None):\n    return DrapedPath(ground, 0)\n', {"ground": [[-2]]})
