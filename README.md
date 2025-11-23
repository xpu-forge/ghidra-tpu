# ghidra-tpu

A Ghidra processor module for disassembling Google TPU accelerator binaries
(v4, v5e, v5p, Trillium / v6).

**Status: scaffold.** The TPU ISA is proprietary across every shipping
generation. This repository sets up the language module structure
(`.ldefs` / `.pspec` / `.cspec` / per-generation `.slaspec` skeletons) and
build pipeline so instruction tables can be filled in incrementally as
encodings are recovered. It does not yet produce useful disassembly.

| Generation | Codename       | Variant ID            | Status   |
|------------|----------------|-----------------------|----------|
| v4         | —              | `TPU:LE:64:v4`        | Skeleton |
| v5e        | —              | `TPU:LE:64:v5e`       | Skeleton |
| v5p        | —              | `TPU:LE:64:v5p`       | Skeleton |
| v6         | Trillium       | `TPU:LE:64:Trillium`  | Skeleton |

## What's here

```
ghidra-tpu/
├── data/languages/          # SLEIGH module
│   ├── tpu.ldefs            # variant registry
│   ├── tpu.pspec            # processor spec
│   ├── tpu.cspec            # compiler spec (placeholder ABI)
│   ├── tpu_base.sinc        # shared address spaces, registers, pcodeops
│   ├── tpu_v4.slaspec       # per-gen entry points (currently stubs)
│   ├── tpu_v5e.slaspec
│   ├── tpu_v5p.slaspec
│   └── tpu_v6_trillium.slaspec
├── src/main/java/tpu/
│   ├── TpuAnalyzer.java     # post-disassembly analyzer (skeleton)
│   └── TpuLoader.java       # binary loader (placeholder — raw import)
├── docs/                    # research notes, encoding tables (TBD)
├── scripts/                 # helper scripts (TBD)
├── tests/                   # SLEIGH compile tests (TBD)
└── build.gradle, ghidra.gradle, settings.gradle, extension.properties
```

## Why this is hard

TPU is a VLIW, statically-scheduled accelerator with:

- A scalar core, vector unit (VPU), and one or more systolic Matrix Units (MXU)
- A segmented on-chip memory hierarchy (VMEM, CMEM, SMEM, HBM)
- A bundle-oriented instruction stream (SLEIGH's one-instruction-per-address
  model fights this; see NSA ghidra issue #315 and the lessons from the
  Hexagon SLEIGH attempts)
- A compiler stack (XLA HLO → LLO → libtpu) where the lowest layer is closed

Public information sources we can mine:
- ISCA 2021: *Ten Lessons From Three Generations Shaped Google's TPUv4i*
- ISCA 2023: *TPU v4: An Optically Reconfigurable Supercomputer for ML*
- `libtpu` binary blobs distributed with JAX/TF wheels
- The OpenXLA / XLA source tree (HLO/LLO are public; lowering is partially
  public)
- Academic teardown papers and PhD theses targeting TPU microarchitecture

## Building

Requires Java 21+ and Gradle 8.5+.

```bash
export GHIDRA_INSTALL_DIR=/path/to/ghidra_12.0.4_PUBLIC
gradle buildExtension
```

This produces `dist/ghidra_<version>_ghidra-tpu.zip`. Install via
**File → Install Extensions** in Ghidra.

### Verify SLEIGH compilation

```bash
$GHIDRA_INSTALL_DIR/support/sleigh -a data/languages
```

The current skeletons compile to a valid `.sla` but only emit
`unk_bundle` placeholder constructors.

## How to contribute a generation

1. Recover encoding evidence (libtpu disassembly, sample binaries,
   academic references).
2. Extend `tpu_base.sinc` with shared opcodes/operands you observe.
3. Replace the `unk_bundle` placeholder in the relevant per-generation
   `tpu_v*.slaspec` with real instruction constructors.
4. Update `TpuAnalyzer.java` to add annotation passes (MXU sequences,
   DMA descriptors, sync barriers, etc.).
5. Add SLEIGH-compile tests under `tests/`.

## Related repositories

- [ghidra-cuda](https://github.com/cwright7101/ghidra-cuda) — NVIDIA SASS
- [ghidra-amdgpu](https://github.com/cwright7101/ghidra-amdgpu) — AMD RDNA/CDNA
- [ghidra-intelgpu](https://github.com/cwright7101/ghidra-intelgpu) — Intel Gen9–Xe2
- [ghidra-applegpu](https://github.com/cwright7101/ghidra-applegpu) — Apple AGX

## License

AGPL-3.0-or-later. Copyright (c) 2026 Christopher Wright.
