# Development guide — ghidra-tpu

## Prerequisites

- Ghidra 12.0.4+ unpacked locally; set `GHIDRA_INSTALL_DIR` before building.
- JDK 21 (Temurin recommended).
- Gradle 8.5+ (Ghidra's `buildExtension.gradle` brings its own toolchain
  configuration, but a top-level Gradle install is convenient).
- Python 3.12+ for scripts/tests.

## UNVALIDATED warning

There is **no public reference disassembler** for any Google TPU
generation. Every opcode, every operand bit-field, every bundle layout
in this repository is speculation. The iteration playbook below is the
*aspirational* loop used by sister modules (ghidra-intelgpu uses iga64,
ghidra-cuda uses cuobjdump, ghidra-amdgpu uses llvm-objdump) — for TPU
there is no oracle, so step 1 ("run reference disassembler") cannot be
executed. Substitute "compare against the source citation key for the
relevant `UNVALIDATED-*` row in `docs/opcodes.csv`".

## Canonical iteration playbook

```
1. Find unknown bytes: run reference disassembler on the same bytes
   (e.g. iga64 for Intel, cuobjdump for CUDA, llvm-objdump for AMD).
   FOR TPU: oracle does not exist. Use UNVALIDATED-* citation key
   from docs/opcodes.csv instead.
2. Match encoding from docs/opcodes.csv and docs/ENCODING.md
3. Add constructor to the appropriate topic .sinc file
4. Update docs/opcodes.csv with the new entry (and source key)
5. Recompile: $GHIDRA_INSTALL_DIR/support/sleigh -a data/languages
6. Run DumpUnknown.java headless to confirm UNKNOWN/unk_word count dropped
7. Add binary to tests/corpus/ for regression
```

Set `$GHIDRA_INSTALL_DIR` to your Ghidra 12.0.4 (or later) install; the
tests that need Ghidra skip when it is unset.

## Layout reminders

The Sleigh module follows Ghidra's standard `Ghidra/Processors/<Name>/`
convention, flattened into this repo's `data/languages/`. Per-generation
slaspecs `@include` the shared `tpu_base.sinc` and the topic .sinc files:

```
@include "tpu_base.sinc"
@include "tpu_alu.sinc"
@include "tpu_memory.sinc"
@include "tpu_flow.sinc"
@include "tpu_matrix.sinc"
@include "tpu_vector.sinc"
@include "tpu_misc.sinc"
```

When adding a new generation:

1. Add a `<language>` entry to `data/languages/tpu.ldefs`.
2. Add a new `tpu_<gen>.slaspec` that `@include`s the topic files above.
3. If the generation has unique ops, add `tpu_<gen>.sinc` with the
   delta and `@include` it from the slaspec.
4. Re-run `sleigh -a data/languages` to confirm the spec compiles.
5. Update `README.md` table and `TpuAnalyzer.canAnalyze` if needed.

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

Expected clean output:

```
4 languages successfully compiled
```

Warnings about "NN NOP constructors found" and unreferenced PredCtl /
BFlags tables are expected — they come from the placeholder slot layout
and do not indicate errors.

## VLIW caveat

SLEIGH models one mnemonic per address; TPU instructions are issued as
VLIW bundles. Two viable strategies:

1. **Bundle-as-instruction** (preferred when bundle width is fixed) —
   treat each N-byte bundle as one composite instruction with
   sub-operations.
2. **Slot-by-slot with bundle-start/end pcodeops** (current scaffold
   approach) — emit `TpuBundleStart` / `TpuBundleEnd` pcodeops at packet
   boundaries so downstream analyzers can reassemble bundles.

See [Hexagon SLEIGH attempts](https://github.com/CUB3D/ghidra-hexagon-sleigh)
and NSA ghidra issue #315 for prior art and known pain points.

## Recovering encodings

Useful artifacts to mine (all yield `UNVALIDATED-*` evidence):

- `libtpu.so` shipped with `jax[tpu]` / `tensorflow` wheels — strings,
  XLA op names, embedded debug strings.
- XLA's `xla/service/gpu` and `xla/pjrt/tpu` directories for the
  lowering interface (the upper boundary of what's open).
- `openxla/xla` and `google/jax` issue trackers for occasional disclosures.
- TPU profiler trace exports (Cloud TPU + TensorBoard) — operation names
  and approximate cycle counts.

## Running tests locally

```bash
python3 -m pytest tests/ -v
```

`tests/test_sleigh_compile.py` requires `GHIDRA_INSTALL_DIR` to point
to a Ghidra install with `support/sleigh` (otherwise the test skips).

## CI

`.github/workflows/ci.yml` runs on push and pull request: Python lint
(black/flake8/isort), `gradle buildExtension`, `sleigh -a data/languages`
followed by a check that every language in the `.ldefs` has its `.sla`,
pytest, and a Trivy filesystem scan. The lint and test steps are advisory
(`|| true`).

`.github/workflows/release.yml` runs on `v*` tags and publishes the
extension ZIP, a CycloneDX SBOM and SHA256SUMS. See
[docs/SUPPLY_CHAIN.md](docs/SUPPLY_CHAIN.md) for details.
