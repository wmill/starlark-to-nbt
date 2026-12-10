Declarative Minecraft Java structure generation with Starlark components.

A Rust core evaluates Starlark into a validated component IR, resolves spatial
layout, lowers components into phased block operations, executes them into a
sparse voxel map, and writes a Minecraft 1.21.7 structure NBT file. It ships as
a Python package (`starlark_to_nbt`, built with maturin) and as a native binary.
Building needs Rust 1.99.1 (pinned in `rust-toolchain.toml`).

```sh
uv sync --dev
uv run starlark-to-nbt build examples/church.star \
  --arg width=11 --arg length=19 --arg height=4 \
  --output church.nbt --debug-dir build/church

# Compose from the component library (lib/*.star) via load():
uv run starlark-to-nbt build examples/cottage.star --output cottage.nbt
uv run starlark-to-nbt build examples/keep.star --output keep.nbt
uv run starlark-to-nbt build examples/riverside_farmstead.star --output riverside_farmstead.nbt
uv run starlark-to-nbt build examples/market_square.star --output market_square.nbt
uv run starlark-to-nbt build examples/frontier_outpost.star --output frontier_outpost.nbt
uv run starlark-to-nbt build examples/stone_pass_fortress.star \
  --arg mossy_percent=0.15 --arg cracked_percent=0.07 \
  --output stone_pass_fortress.nbt
uv run starlark-to-nbt build examples/medieval_manor.star --output medieval_manor.nbt
uv run starlark-to-nbt build examples/moonspire_magical_city.star --output moonspire_magical_city.nbt

# Rebuild every example into build/<example-name>.nbt:
./scripts/rebuild_examples.sh

# The same, with the native binary:
cargo run --release -p stnbt-cli -- build examples/church.star --output church.nbt
./scripts/rebuild_examples_native.sh

# Build a single library component by name:
uv run starlark-to-nbt build lib/showcase.star --arg name=GableRoof --output roof.nbt
```

`--arg name=value` passes a keyword prop to the entry function; ints, floats,
and `true`/`false` are auto-coerced. Every build also writes a deterministic
`<stem>.meta.json` beside the structure with the root's `ground_level` and
`y_offset`. Builds that use install stages (`stage=`) additionally write
`<stem>.stage<N>.nbt` per stage, and their `.meta.json` gains `stages` and
`stage_delay_ticks`.

Coordinates use `+X` east, `+Y` up, and `+Z` south. Boxes are half-open. The
executor runs `STRUCTURE`, `CARVE`, then `FIXTURE` operations; identical
structural rewrites are permitted, conflicting solid overlaps fail with
component-aware diagnostics, and assemblies such as doors are placed
atomically. Output NBT is sparse: untouched cells are omitted so pasting
preserves terrain.

`docs/component-catalog.md` documents the DSL and every library component in a
form suitable for LLM prompting.

Run the tests with `uv run pytest` and `cargo test --workspace`.

The Python `build_source` and `build_file` APIs accept the optional keyword-only
`max_root_volume=None`. A supplied limit is checked immediately after selecting
the root size, before layout or lowering, with a `resource_limit` diagnostic.
Existing Rust `pipeline::build` remains unlimited; use `build_with_options` and
`BuildOptions { max_root_volume: Some(limit) }` to impose a limit.
Fill/carve world bounds are validated before cell expansion, reporting
`root_overflow` or `component_overflow` with offending bounds and provenance.
Unrepresentable coordinates are rejected. Invalid builds can report fewer
diagnostics because lowering stops before execution.

Python root dimensions must fit signed 32-bit integers (-2147483648 through
2147483647); integers recursively inside props must fit signed 64-bit integers
(-9223372036854775808 through 9223372036854775807). Violations raise `BuildError`
with `invalid_root_size` or `invalid_props` and a field path. Booleans retain their
existing behavior. The same props check applies to `evaluate_source`.

`BuildResult.summary()` returns `block_count`, `entity_count`, and `palette`
without materializing lazy Python voxels or entities. Explicit air is counted;
untouched cells are omitted. The palette aggregates states and NBT by block name,
orders by descending count then ascending name, and returns at most 20 entries.
Existing lazy views and deterministic NBT outputs remain available and unchanged.
No cumulative write limit is imposed; callers must still bound time and memory.
