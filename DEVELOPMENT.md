# Development guide — ghidra-tpu

## Prerequisites

- Ghidra 12.0.4+ unpacked locally; set `GHIDRA_INSTALL_DIR` before building.
- JDK 21 (Temurin recommended).
- Gradle 8.5+ (Ghidra's `buildExtension.gradle` brings its own toolchain
  configuration, but a top-level Gradle install is convenient).
- Python 3.12+ for scripts/tests.

## Layout reminders

The Sleigh module follows Ghidra's standard `Ghidra/Processors/<Name>/`
convention, flattened into this repo's `data/languages/`. Per-generation
slaspecs `@include` the shared `tpu_base.sinc`.

When adding a new generation:

1. Add a `<language>` entry to `data/languages/tpu.ldefs`.
2. Add a new `tpu_<gen>.slaspec` that `@include`s `tpu_base.sinc`.
3. Re-run `sleigh -a data/languages` to confirm the spec compiles.
4. Update `README.md` table and `TpuAnalyzer.canAnalyze` if needed.

## Common Gradle tasks

```bash
gradle buildExtension       # produces dist/*.zip for Ghidra install
gradle clean                # remove build/ and dist/
gradle test                 # JUnit tests (none yet)
```

## SLEIGH iteration loop

```bash
# Compile in place to see syntax errors quickly:
$GHIDRA_INSTALL_DIR/support/sleigh data/languages/tpu_v4.slaspec

# Compile all variants:
$GHIDRA_INSTALL_DIR/support/sleigh -a data/languages

# After edits, rebuild the extension and reinstall via Ghidra UI:
gradle buildExtension
```

## VLIW caveat

SLEIGH models one mnemonic per address; TPU instructions are issued as VLIW
bundles. Two viable strategies:

1. **Bundle-as-instruction** (preferred when bundle width is fixed) — treat
   each N-byte bundle as one composite instruction with sub-operations.
2. **Slot-by-slot with bundle-start/end pcodeops** (current scaffold approach)
   — emit `TpuBundleStart` / `TpuBundleEnd` pcodeops at packet boundaries so
   downstream analyzers can reassemble bundles.

See [Hexagon SLEIGH attempts](https://github.com/CUB3D/ghidra-hexagon-sleigh)
and NSA ghidra issue #315 for prior art and known pain points.

## Recovering encodings

Useful artifacts to mine:

- `libtpu.so` shipped with `jax[tpu]` / `tensorflow` wheels — strings,
  XLA op names, embedded debug strings.
- XLA's `xla/service/gpu` and `xla/pjrt/tpu` directories for the
  lowering interface (the upper boundary of what's open).
- `openxla/xla` and `google/jax` issue trackers for occasional disclosures.
- TPU profiler trace exports (Cloud TPU + TensorBoard) — operation names
  and approximate cycle counts.

## CI

`.github/workflows/ci.yml` runs on push/PR:

- Python lint (black/flake8/isort) — currently lenient (`|| true`).
- Java build via `gradle buildExtension`.
- `sleigh -a data/languages` to validate the SLEIGH module.
- Pytest for `tests/`.
- Trivy filesystem scan.

`.github/workflows/release.yml` runs on `v*` tags and creates a GitHub
release with the extension ZIP and SHA256SUMS.
