"""The public Python API over the Rust core.

minecraft-mcp-api's starlark-service (runner.py) depends on build_source
with loader options, BuildResult.volume (bounds, voxels, entities),
.metadata, serialize.write_structure_nbt, and BuildError/Diagnostic.
"""
from __future__ import annotations

import gzip
from collections import Counter
from pathlib import Path

import nbtlib
import pytest

import starlark_to_nbt
from starlark_to_nbt.model import AIR, BlockSpec, Box, BuildError, Point
from starlark_to_nbt.pipeline import build_file, build_source, evaluate_source, write_build_outputs
from starlark_to_nbt.serialize import write_structure_nbt

ROOT = Path(__file__).resolve().parents[1]


def test_fingerprint_names_the_compiled_core():
    fingerprint = starlark_to_nbt.build_fingerprint()
    engine, version, digest = fingerprint.split("-")
    assert (engine, len(digest)) == ("rust", 16)
    assert version == starlark_to_nbt._core.version()


def test_result_views_agree_with_each_other():
    result = build_file(ROOT / "examples" / "cottage.star")
    volume = result.volume
    assert isinstance(volume.bounds, Box)
    assert volume.voxels, "cottage writes blocks"
    assert all(volume.block_at(point) == voxel.block for point, voxel in volume.voxels.items())
    assert volume.block_at(Point(-5, -5, -5)) == AIR
    assert list(volume.voxels) == sorted(volume.voxels, key=lambda p: (p.y, p.z, p.x))
    # Every voxel's block was written by some operation, at that cell.
    written = {write.pos: write.block for op in result.operations for write in op.writes}
    assert all(written[point] == voxel.block for point, voxel in volume.voxels.items())
    assert [op.sequence for op in result.operations] == list(range(len(result.operations)))
    assert volume.entities is result.entities
    assert result.root_props == {"width": 13, "length": 11, "wall_height": 5}


def test_runner_usage_end_to_end(tmp_path):
    """What starlark_service/runner.py does with a build."""
    library = tmp_path / "library" / "hut"
    library.mkdir(parents=True)
    (library / "v1.star").write_text(
        'load("../lib/structural.star", "Floor")\n\ndef Hut():\n    return Floor(3, 3)\n', encoding="utf-8")
    source = 'load("../library/hut/v1.star", "Hut")\n\ndef build():\n    return Hut()\n'
    result = build_source(source, props={}, root_size=None, base_dir=ROOT / "scripts",
                          loader_root=ROOT, mounts={"library": tmp_path / "library"})
    output = tmp_path / "out.nbt"
    write_structure_nbt(result.volume, output)
    counts = Counter(voxel.block.block_type for voxel in result.volume.voxels.values())
    assert sum(counts.values()) == len(result.volume.voxels) == len(nbtlib.load(output)["blocks"])
    assert (result.metadata.ground_level, result.metadata.y_offset) == (0, 0)
    assert result.volume.bounds.size.to_list() == list(map(int, nbtlib.load(output)["size"]))


def test_outputs_are_deterministic(tmp_path):
    for attempt in ("a", "b"):
        write_build_outputs(build_file(ROOT / "examples" / "church.star"), tmp_path / f"{attempt}.nbt", tmp_path / attempt)
    assert (tmp_path / "a.nbt").read_bytes() == (tmp_path / "b.nbt").read_bytes()
    for name in ("component-ir.json", "resolved.json", "operations.json", "entities.json", "dense.json"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes(), name
    assert gzip.decompress((tmp_path / "a.nbt").read_bytes())[:3] == b"\x0a\x00\x00"


def test_diagnostics_become_build_errors():
    source = ('def build():\n    return component("C", {}, group([place_block([0, 0, 0], block("minecraft:stone")),'
              ' place_block([0, 0, 0], block("minecraft:dirt"))]), min_size=[1, 1, 1])\n')
    with pytest.raises(BuildError) as info:
        build_source(source)
    diagnostic = info.value.diagnostics[0]
    assert (diagnostic.code, diagnostic.component_path, diagnostic.coordinates) == ("block_conflict", "C", Point(0, 0, 0))
    assert diagnostic.details == {"existingComponent": "C"}
    assert str(info.value) == "block_conflict: C: cannot overwrite minecraft:stone from C"


def test_evaluate_source_returns_the_raw_tree():
    tree = evaluate_source('def build(n):\n    return block("minecraft:stone", {"n": str(n)})\n', props={"n": 3})
    assert tree == {"block_type": "minecraft:stone", "block_state": {"n": "3"}}
    with pytest.raises(BuildError) as info:
        evaluate_source("def build(:\n", "bad.star")
    assert info.value.diagnostics[0].code == "starlark_error"
    assert BlockSpec("minecraft:stone") != AIR


STAGED = """
def build():
    glass = block("minecraft:white_stained_glass")
    observer = block("minecraft:observer", {"facing": "down", "powered": "false"})
    return component(
        name = "Staged",
        props = {},
        min_size = [3, 2, 1],
        metadata = {"stage_delay_ticks": 4},
        body = group([
            fill_region([0, 0, 0], [3, 1, 1], block("minecraft:stone")),
            place_block([0, 1, 0], glass),
            place_block([1, 1, 0], glass),
            place_block([0, 1, 0], observer, stage = 1),
            place_block([1, 1, 0], observer, stage = 2),
            carve_region([2, 1, 0], [3, 2, 1], stage = 2),
        ]),
    )
"""


def test_staged_builds_write_one_nbt_per_stage(tmp_path):
    result = build_source(STAGED)
    assert [(s.stage, s.block_count) for s in result.stages] == [(0, 5), (1, 1), (2, 2)]
    assert result.metadata.stage_delay_ticks == 4
    # The main volume is the state after every stage.
    assert result.volume.block_at(Point(0, 1, 0)).block_type == "minecraft:observer"
    assert result.volume.block_at(Point(2, 1, 0)) == AIR

    def decoded(path):
        nbt = nbtlib.load(path)
        palette = [entry["Name"] for entry in nbt["palette"]]
        return list(nbt["size"]), {tuple(b["pos"]): palette[b["state"]] for b in nbt["blocks"]}

    for stage in result.stages:
        result.write_stage_nbt(stage.stage, tmp_path / f"s{stage.stage}.nbt")
    size0, stage0 = decoded(tmp_path / "s0.nbt")
    size2, stage2 = decoded(tmp_path / "s2.nbt")
    assert size0 == size2 == [3, 2, 1]
    assert stage0[(0, 1, 0)] == stage0[(1, 1, 0)] == "minecraft:white_stained_glass"
    assert stage2 == {(1, 1, 0): "minecraft:observer", (2, 1, 0): "minecraft:air"}
    with pytest.raises(ValueError):
        result.write_stage_nbt(9, tmp_path / "missing.nbt")

    write_build_outputs(result, tmp_path / "out.nbt")
    meta = (tmp_path / "out.meta.json").read_text(encoding="utf-8")
    assert '"stages": [\n    0,\n    1,\n    2\n  ]' in meta and '"stage_delay_ticks": 4' in meta
    assert sorted(p.name for p in tmp_path.glob("out.stage*.nbt")) == ["out.stage0.nbt", "out.stage1.nbt", "out.stage2.nbt"]


def test_unstaged_builds_have_no_stages(tmp_path):
    result = build_file(ROOT / "examples" / "cottage.star")
    assert result.stages == [] and result.metadata.stage_delay_ticks is None
    write_build_outputs(result, tmp_path / "out.nbt")
    assert not list(tmp_path.glob("out.stage*.nbt"))


@pytest.mark.parametrize("value", [-(2**63)-1, 2**63])
@pytest.mark.parametrize("api", [build_source, evaluate_source])
def test_nested_integer_range(value, api):
    with pytest.raises(BuildError) as info:
        api("def build(value): return value", props={"value": [True, {"n": value}]})
    assert info.value.diagnostics[0].code == "invalid_props"
    assert "props['value'][1]['n']" in info.value.diagnostics[0].message


@pytest.mark.parametrize("value", [-(2**31)-1, 2**31])
def test_root_integer_range(value):
    with pytest.raises(BuildError) as info:
        build_source("def build(): return group([])", root_size=Point(value, 1, 1))
    assert info.value.diagnostics[0].code == "invalid_root_size"
    assert "root_size.x" in info.value.diagnostics[0].message


def test_integer_and_volume_boundaries():
    values = [-(2**63), 2**63-1, True]
    assert evaluate_source("def build(value): return value", props={"value": values}) == values
    empty = "def build(): return group([])"
    assert build_source(empty, root_size=Point(2**31-1, 1, 1)).summary()["block_count"] == 0
    build_source(empty, root_size=Point(2, 2, 2), max_root_volume=8)
    with pytest.raises(BuildError) as info:
        build_source(empty, root_size=Point(2, 2, 2), max_root_volume=7)
    assert info.value.diagnostics[0].code == "resource_limit"


@pytest.mark.parametrize("source", [STAGED,
    "def build(): return component('Empty', {}, group([]), min_size=[1,1,1])",
    "def build(): return component('Entity', {}, place_entity([0,0,0], entity('minecraft:pig')), min_size=[1,1,1])",
    "def build(): return component('Mixed', {}, group([place_block([0,0,0], block('minecraft:stone', {'a':'b'})), place_block([1,0,0], block('minecraft:stone', {}, {'test':1})), carve_region([2,0,0], [3,1,1])]), min_size=[4,1,1])",
])
def test_summary_keeps_python_views_lazy(source):
    result = build_source(source)
    summary = result.summary()
    assert "voxels" not in result.volume.__dict__
    assert "entities" not in result.__dict__
    assert "_blocks" not in result.__dict__
    counts = Counter(v.block.block_type for v in result.volume.voxels.values())
    assert summary == {
        "block_count": len(result.volume.voxels), "entity_count": len(result.entities),
        "palette": [{"block": b, "count": c} for b, c in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:20]],
    }
