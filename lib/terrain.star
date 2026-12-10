# Terrain-following helpers. A build that should sit on uneven ground takes the
# site's heights as a prop: `ground[x][z]` (root-local x/z, before placement
# rotation) is the terrain walking-plane height relative to the placement Y, or
# None where it is unknown. With the root's `ground_level = G`, column (x, z)'s
# walking surface is local y `G + ground[x][z]` and its top ground block is at
# `G + ground[x][z] - 1`. `ground=None` means flat ground (every height 0), so
# scripts that default it still build standalone.


def ground_at(ground, x, z, default=0):
    """Height of column (x, z), or `default` when the grid is None, the column is outside it, or unknown."""
    if ground == None or x < 0 or z < 0 or x >= len(ground) or z >= len(ground[x]):
        return default
    value = ground[x][z]
    return default if value == None else value


def ground_range(ground):
    """[lowest, highest] known height; [0, 0] for flat or fully unknown ground."""
    values = [v for column in (ground or []) for v in column if v != None]
    if not values:
        return [0, 0]
    return [min(values), max(values)]


def ground_level_for(ground, depth=1):
    """Smallest ground_level that keeps `depth` blocks of every column's ground inside the root (y >= 0).

    depth=1 leaves room to replace each column's top ground block (paths, embedded posts).
    """
    return max(0, depth - ground_range(ground)[0])


def ground_window(ground, x0, z0, width, length):
    """The width x length part of a grid starting at (x0, z0), for a child placed there without rotation."""
    if ground == None:
        return None
    return [[ground_at(ground, x0 + x, z0 + z, None) for z in range(length)] for x in range(width)]


def posts_to_ground(ground, ground_level, columns, top_y, block_spec, embed=1):
    """Vertical posts in the given [x, z] columns, from `embed` blocks into the ground up to top_y (exclusive).

    Unknown columns are treated as height 0. Returns a group to put inside the caller's component.
    """
    parts = []
    for column in columns:
        x, z = column[0], column[1]
        bottom = ground_level + ground_at(ground, x, z) - embed
        if bottom < top_y:
            parts.append(fill_region([x, bottom, z], [x + 1, top_y, z + 1], block_spec))
    return group(parts)


def fill_to_ground(ground, ground_level, top_y, block_spec, width, length, x0=0, z0=0, embed=1):
    """Fill every column of a width x length area at (x0, z0) from `embed` blocks into the ground up to top_y.

    A foundation or terrace that meets uneven terrain: columns already at or above top_y get nothing.
    """
    parts = []
    for x in range(x0, x0 + width):
        for z in range(z0, z0 + length):
            bottom = ground_level + ground_at(ground, x, z) - embed
            if bottom < top_y:
                parts.append(fill_region([x, bottom, z], [x + 1, top_y, z + 1], block_spec))
    return group(parts)


def DrapedPath(ground, ground_level, width=None, length=None, material="minecraft:dirt_path", headroom=0):
    """Path that replaces the top ground block of every column, following the terrain.

    Covers the whole grid (or width x length of flat ground when `ground` is None); unknown columns are
    skipped. `headroom` carves that many blocks of air above the path to clear grass and flowers; it also
    cuts through anything else the build puts there, so leave it 0 under arches and bridges.
    """
    w = len(ground) if ground != None else width
    l = len(ground[0]) if ground != None and ground else length
    if w == None or l == None:
        fail("DrapedPath needs width and length when ground is None")
    top = ground_level + ground_range(ground)[1] + headroom
    parts = []
    for x in range(w):
        for z in range(l):
            height = ground_at(ground, x, z, None) if ground != None else 0
            if height == None:
                continue
            y = ground_level + height - 1
            parts.append(carve_region([x, y, z], [x + 1, y + 1 + headroom, z + 1]))
            parts.append(place_block([x, y, z], block(material), phase="fixture"))
    return component(
        name="DrapedPath",
        props={"width": w, "length": l, "material": material, "headroom": headroom},
        min_size=[w, max(top, 1), l],
        body=group(parts),
    )
