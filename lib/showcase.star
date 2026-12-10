# Standalone showcase builds for every library component, used by the test
# harness and handy for eyeballing single components in-game:
#   uv run starlark-to-nbt build lib/showcase.star --arg name=GableRoof --output roof.nbt

load("structural.star", "Foundation", "Floor", "SolidWall", "WindowedWall", "TimberFrameWall", "Column", "Balcony", "StraightStaircase", "Footbridge")
load("openings.star", "SingleDoor", "DoubleDoor", "Window", "ShutteredWindow", "Archway")
load("roofs.star", "GableRoof", "ShedRoof", "FlatRoof", "PyramidRoof", "HipRoof", "ConeRoof")
load("shapes.star", "Disc", "Ellipse", "Cylinder", "EllipticCylinder", "Dome", "Sphere", "RoundedCuboid")
load("fixtures.star", "Bench", "Chair", "Table", "Bed", "BookshelfWall", "Fireplace", "LanternPost", "Chest", "Barrel", "Furnace", "Sign", "WallSign", "Carpet", "Ladder", "DiningTable", "KitchenCounter")
load("outdoor.star", "Well", "FenceRing", "Path", "Tree", "RoundTree", "CropPlot", "FlowerBed", "MarketStall", "HayBaleStack", "Pergola", "Horse")
load("fortifications.star", "BattlementWall", "SquareTower", "Portcullis", "Gatehouse", "Drawbridge", "PalisadeWall", "PalisadeGate", "Watchtower", "RampartWall", "RampartTower")
load("dwellings.star", "GuestHouse")
load("terrain.star", "DrapedPath", "ground_level_for")
load("dungeons.star", "BspDungeon")
load("redstone.star", "RedstoneTorch", "RedstoneWallTorch", "RedstoneWire", "RedstoneLamp", "RedstoneBlock", "Lever", "Button", "PressurePlate", "WeightedPressurePlate", "Repeater", "Comparator", "Observer", "Piston", "Dispenser", "Dropper", "Hopper", "NoteBlock", "TargetBlock", "DaylightDetector", "CopperBulb", "RedstoneLine", "VerticalRedstone", "NotGate", "OrGate", "NorGate", "NandGate", "AndGate", "XorGate", "XnorGate", "RedstoneClock", "HopperClock", "TFlipFlop", "PulseExtender", "LampMatrix", "PistonTrapdoor", "PistonDoor", "ItemSorter")


# A small slope for terrain-following components: ground[x][z], one unknown column.
SAMPLE_GROUND = [[0, 1, 1, 2, 3], [0, 0, 1, None, 2], [-1, 0, 1, 1, 2]]


def showcase(name):
    if name == "Foundation":
        return Foundation(5, 4)
    elif name == "Floor":
        return Floor(6, 5)
    elif name == "SolidWall":
        return SolidWall(7, 4)
    elif name == "WindowedWall":
        return WindowedWall(9, 5)
    elif name == "TimberFrameWall":
        return TimberFrameWall(7, 4)
    elif name == "Column":
        return Column(5)
    elif name == "Balcony":
        return Balcony(4)
    elif name == "StraightStaircase":
        return StraightStaircase(2, 4)
    elif name == "Footbridge":
        return Footbridge(4, 7)
    elif name == "SingleDoor":
        return SingleDoor()
    elif name == "DoubleDoor":
        return DoubleDoor()
    elif name == "Window":
        return Window(2, 2)
    elif name == "ShutteredWindow":
        return ShutteredWindow()
    elif name == "Archway":
        return Archway(3, 4)
    elif name == "GableRoof":
        return GableRoof(7, 9)
    elif name == "ShedRoof":
        return ShedRoof(4, 6)
    elif name == "FlatRoof":
        return FlatRoof(6, 6)
    elif name == "PyramidRoof":
        return PyramidRoof(7)
    elif name == "HipRoof":
        return HipRoof(7, 11)
    elif name == "ConeRoof":
        return ConeRoof(4)
    elif name == "Disc":
        return Disc(5)
    elif name == "Ellipse":
        return Ellipse(6, 3)
    elif name == "Cylinder":
        return Cylinder(4, 6, floor="minecraft:oak_planks")
    elif name == "EllipticCylinder":
        return EllipticCylinder(5, 3, 4)
    elif name == "Dome":
        return Dome(5)
    elif name == "RoundedCuboid":
        return RoundedCuboid(13, 5, 9)
    elif name == "Sphere":
        return Sphere(4)
    elif name == "Bench":
        return Bench(3)
    elif name == "Chair":
        return Chair()
    elif name == "Table":
        return Table()
    elif name == "Bed":
        return Bed()
    elif name == "BookshelfWall":
        return BookshelfWall(4, 3)
    elif name == "Fireplace":
        return Fireplace()
    elif name == "LanternPost":
        return LanternPost()
    elif name == "Chest":
        return Chest([{"id": "minecraft:bread", "count": 3}, "minecraft:apple"])
    elif name == "Barrel":
        return Barrel(loot="minecraft:chests/simple_dungeon")
    elif name == "Furnace":
        return Furnace([{"slot": 0, "id": "minecraft:raw_iron", "count": 8},
                        {"slot": 1, "id": "minecraft:coal", "count": 4}])
    elif name == "Sign":
        return Sign(["Hello"])
    elif name == "WallSign":
        return WallSign(["Hello"])
    elif name == "Carpet":
        return Carpet(3, 4)
    elif name == "Ladder":
        return Ladder(5)
    elif name == "DiningTable":
        return DiningTable()
    elif name == "KitchenCounter":
        return KitchenCounter()
    elif name == "Well":
        return Well()
    elif name == "Horse":
        return Horse()
    elif name == "FenceRing":
        return FenceRing(6, 8)
    elif name == "Path":
        return Path(8, 2)
    elif name == "Tree":
        return Tree()
    elif name == "RoundTree":
        return RoundTree()
    elif name == "CropPlot":
        return CropPlot(7, 7)
    elif name == "FlowerBed":
        return FlowerBed(5, 4)
    elif name == "MarketStall":
        return MarketStall()
    elif name == "HayBaleStack":
        return HayBaleStack()
    elif name == "Pergola":
        return Pergola()
    elif name == "BattlementWall":
        return BattlementWall(9, 5)
    elif name == "SquareTower":
        return SquareTower(7, 12)
    elif name == "Portcullis":
        return Portcullis()
    elif name == "Gatehouse":
        return Gatehouse()
    elif name == "Drawbridge":
        return Drawbridge()
    elif name == "PalisadeWall":
        return PalisadeWall(9)
    elif name == "PalisadeGate":
        return PalisadeGate()
    elif name == "Watchtower":
        return Watchtower()
    elif name == "RampartWall":
        return RampartWall(12)
    elif name == "RampartTower":
        return RampartTower()
    elif name == "GuestHouse":
        return GuestHouse()
    elif name == "BspDungeon":
        return BspDungeon(width=30, length=30, room_height=3, min_room_size=5,
                          target_leaf_size=13, max_depth=5, seed=17,
                          wide_corridor_chance=0.50,
                          burial_depth=0, surface_entrance=False)
    elif name == "RedstoneTorch":
        return RedstoneTorch()
    elif name == "RedstoneWallTorch":
        return RedstoneWallTorch()
    elif name == "RedstoneWire":
        return RedstoneWire()
    elif name == "RedstoneLamp":
        return RedstoneLamp()
    elif name == "RedstoneBlock":
        return RedstoneBlock()
    elif name == "Lever":
        return Lever()
    elif name == "Button":
        return Button()
    elif name == "PressurePlate":
        return PressurePlate()
    elif name == "WeightedPressurePlate":
        return WeightedPressurePlate(power=7)
    elif name == "Repeater":
        return Repeater(3)
    elif name == "Comparator":
        return Comparator("subtract")
    elif name == "Observer":
        return Observer()
    elif name == "Piston":
        return Piston(sticky=True, extended=True)
    elif name == "Dispenser":
        return Dispenser(["minecraft:arrow"])
    elif name == "Dropper":
        return Dropper(["minecraft:cobblestone"])
    elif name == "Hopper":
        return Hopper(["minecraft:redstone"])
    elif name == "NoteBlock":
        return NoteBlock("bell", 12)
    elif name == "TargetBlock":
        return TargetBlock()
    elif name == "DaylightDetector":
        return DaylightDetector()
    elif name == "CopperBulb":
        return CopperBulb()
    elif name == "RedstoneLine":
        return RedstoneLine(5)
    elif name == "VerticalRedstone":
        return VerticalRedstone(4)
    elif name == "NotGate":
        return NotGate()
    elif name == "OrGate":
        return OrGate()
    elif name == "NorGate":
        return NorGate()
    elif name == "NandGate":
        return NandGate()
    elif name == "AndGate":
        return AndGate()
    elif name == "XorGate":
        return XorGate()
    elif name == "XnorGate":
        return XnorGate()
    elif name == "RedstoneClock":
        return RedstoneClock(3)
    elif name == "HopperClock":
        return HopperClock()
    elif name == "TFlipFlop":
        return TFlipFlop()
    elif name == "PulseExtender":
        return PulseExtender(4)
    elif name == "LampMatrix":
        return LampMatrix(4, 3)
    elif name == "PistonTrapdoor":
        return PistonTrapdoor(2)
    elif name == "PistonDoor":
        return PistonDoor()
    elif name == "ItemSorter":
        return ItemSorter()
    elif name == "DrapedPath":
        return DrapedPath(SAMPLE_GROUND, ground_level_for(SAMPLE_GROUND))
    else:
        fail("unknown component %s" % name)


COMPONENT_NAMES = [
    "Foundation", "Floor", "SolidWall", "WindowedWall", "TimberFrameWall", "Column", "Balcony", "StraightStaircase", "Footbridge",
    "SingleDoor", "DoubleDoor", "Window", "ShutteredWindow", "Archway",
    "GableRoof", "ShedRoof", "FlatRoof", "PyramidRoof", "HipRoof", "ConeRoof",
    "Disc", "Ellipse", "Cylinder", "EllipticCylinder", "Dome", "Sphere", "RoundedCuboid",
    "Bench", "Chair", "Table", "Bed", "BookshelfWall", "Fireplace", "LanternPost", "Chest", "Barrel", "Furnace", "Sign", "WallSign", "Carpet", "Ladder", "DiningTable", "KitchenCounter",
    "Well", "FenceRing", "Path", "Tree", "RoundTree", "CropPlot", "FlowerBed", "MarketStall", "HayBaleStack", "Pergola", "Horse",
    "BattlementWall", "SquareTower", "Portcullis", "Gatehouse", "Drawbridge", "PalisadeWall", "PalisadeGate", "Watchtower", "RampartWall", "RampartTower",
    "GuestHouse", "BspDungeon", "DrapedPath",
    "RedstoneTorch", "RedstoneWallTorch", "RedstoneWire", "RedstoneLamp", "RedstoneBlock", "Lever", "Button", "PressurePlate", "WeightedPressurePlate", "Repeater", "Comparator", "Observer", "Piston", "Dispenser", "Dropper", "Hopper", "NoteBlock", "TargetBlock", "DaylightDetector", "CopperBulb",
    "RedstoneLine", "VerticalRedstone",
    "NotGate", "OrGate", "NorGate", "NandGate", "AndGate", "XorGate", "XnorGate",
    "RedstoneClock", "HopperClock", "TFlipFlop", "PulseExtender",
    "LampMatrix", "PistonTrapdoor", "PistonDoor", "ItemSorter",
]


def build(name):
    return showcase(name)


def rotated(name, rotation):
    """The named component rotated by `rotation` around Y, in a snug region."""
    inner = showcase(name)
    size = inner["min_size"]
    if rotation == 90 or rotation == 270:
        footprint = [size[2], size[1], size[0]]
    else:
        footprint = [size[0], size[1], size[2]]
    return component(
        name="Rotated" + name,
        props={"rotation": rotation},
        min_size=footprint,
        body=transform([0, 0, 0], rotation, size, inner),
    )
