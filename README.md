<!-- Copyright 2026 Christopher Wright; SPDX-License-Identifier: AGPL-3.0-or-later -->
# ghidra-tpu

A Ghidra processor module for disassembling Google TPU accelerator
binaries (v4 / v5e / v5p / Trillium / v6).

**STATUS: UNVALIDATED scaffold.** No public reference disassembler
exists for any TPU generation. Every opcode, register layout, and
bundle constructor in this repository is best-effort speculation
synthesized from academic teardowns (ISCA 2021/2023), the OpenXLA
source tree, and TPU profiler op names; where none of those backs a
mnemonic it is a plain guess, tagged `UNVALIDATED-speculative`. (Earlier
revisions cited `libtpu` binary strings for some rows, but this repository
holds no strings dump or extraction recipe, and libtpu could not be run
on the development host; see
[docs/TPU_EXPLORATION_NOTES.md](docs/TPU_EXPLORATION_NOTES.md).) Every
row in `docs/opcodes.csv` carries an `UNVALIDATED-*` citation key. Do
not treat the output of this module as authoritative.

| Generation | Codename       | Variant ID            | Status (all UNVALIDATED)       |
|------------|----------------|-----------------------|--------------------------------|
| v4         | —              | `TPU:LE:64:v4`        | M1 scalar+flow, M2 VPU, M3 MXU |
| v5e        | —              | `TPU:LE:64:v5e`       | M1 scalar+flow, M2 VPU, M3 MXU |
| v5p        | —              | `TPU:LE:64:v5p`       | M1 scalar+flow, M2 VPU, M3 MXU |
| v6         | Trillium       | `TPU:LE:64:Trillium`  | M1 scalar+flow, M2 VPU, M3 MXU |

## What's here

```
ghidra-tpu/
├── data/languages/                  # SLEIGH module
│   ├── tpu.ldefs                    # variant registry
│   ├── tpu.pspec                    # processor spec
│   ├── tpu.cspec                    # compiler spec (placeholder ABI)
│   ├── tpu_base.sinc                # shared address spaces, registers, pcodeops
│   ├── tpu_alu.sinc                 # scalar add/sub/mov (M1)
│   ├── tpu_memory.sinc              # scalar load/store (M1)
│   ├── tpu_flow.sinc                # nop/halt/branch/sync/wait (M1)
│   ├── tpu_matrix.sinc              # MXU placeholder (M3)
│   ├── tpu_vector.sinc              # VPU placeholder (M2)
│   ├── tpu_misc.sinc                # unk_word catch-all + future misc
│   ├── tpu_v4.slaspec               # per-gen entry points
│   ├── tpu_v5e.slaspec
│   ├── tpu_v5p.slaspec
│   └── tpu_v6_trillium.slaspec
├── docs/
│   ├── ENCODING.md                  # speculative bit-layout reference
│   ├── opcodes.csv                  # machine-readable opcode table
│   ├── REFERENCES.md                # public sources cited
│   ├── RISK_ASSESSMENT.md
│   ├── STIG_CHECKLIST.md
│   └── SUPPLY_CHAIN.md
├── scripts/                         # Ghidra + Python helpers
│   ├── AnalyzeTpu.java              # orchestrator
│   ├── DumpUnknown.java
│   ├── DisassembleAll.java          # force-disassemble at 4-byte boundaries
│   ├── DisassembleEntry.java
│   ├── DecompToFile.java
│   ├── DecompileTest.java
│   ├── PrintDisassembly.java
│   ├── decode_coverage.py
│   ├── opcode_frequency.py
│   ├── validate_sleigh.sh
│   ├── ci_test.sh
│   └── generate_sbom.py
├── tests/
│   ├── conftest.py
│   ├── test_sleigh_compile.py
│   └── test_decode_coverage.py
├── src/main/java/tpu/
│   └── TpuAnalyzer.java             # post-disassembly analyzer (skeleton)
├── PLAN.md                          # M1–M5 milestone roadmap
├── PROVENANCE.md                    # validation status
├── DEVELOPMENT.md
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

Public information sources we mine (all `UNVALIDATED-*`):
- ISCA 2021: *Ten Lessons From Three Generations Shaped Google's TPUv4i*
- ISCA 2023: *TPU v4: An Optically Reconfigurable Supercomputer for ML*
- `libtpu` binary blobs distributed with JAX/TF wheels
- The OpenXLA / XLA source tree (HLO/LLO are public; lowering is partially public)
- TPU profiler exports (Cloud TPU + TensorBoard) — operation names

See `docs/REFERENCES.md` for the full citation list.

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

Expected output: `4 languages successfully compiled` (warnings about
"NN NOP constructors found" and unreferenced PredCtl/BFlags tables are
expected — these come from the speculative slot layout and do not
indicate errors).

### Run tests

```bash
python3 -m pytest tests/
```

`test_sleigh_compile.py` invokes `sleigh -a data/languages` and asserts
the compile succeeds; `test_decode_coverage.py` exercises the M1
constructors against a synthetic blob.

## How to contribute a generation

1. Recover encoding evidence (libtpu disassembly, sample binaries,
   academic references).
2. Extend `tpu_base.sinc` with shared opcodes/operands you observe.
3. Add constructors to the appropriate topic file (`tpu_alu.sinc`,
   `tpu_memory.sinc`, ...). Each variant `@include`s the topic files
   already, so a new constructor lights up across all four generations
   automatically.
4. Add the new mnemonic to `docs/opcodes.csv` with an `UNVALIDATED-*`
   source key (or a real citation once available).
5. Update `TpuAnalyzer.java` to add annotation passes (MXU sequences,
   DMA descriptors, sync barriers, etc.).
6. Add a regression binary under `tests/corpus/`.

See `DEVELOPMENT.md` for the per-iteration playbook.

## Related repositories

- [ghidra-cuda](https://github.com/xpu-forge/ghidra-cuda) — NVIDIA SASS
- [ghidra-amdgpu](https://github.com/xpu-forge/ghidra-amdgpu) — AMD RDNA/CDNA
- [ghidra-intelgpu](https://github.com/xpu-forge/ghidra-intelgpu) — Intel Gen9–Xe2
- [ghidra-applegpu](https://github.com/xpu-forge/ghidra-applegpu) — Apple AGX
- [ghidra-ane](https://github.com/xpu-forge/ghidra-ane) — Apple Neural Engine

## Licence

AGPL-3.0-or-later. Copyright (c) 2026 Christopher Wright.

Free for academic, personal, and open-source use: use it, modify it, and
redistribute it, provided you release your changes under the same licence.
This includes running it as a network service — the AGPL's section 13 applies.

If you cannot or do not wish to comply with the AGPL — for example, to use
this module inside a proprietary product — a separate commercial licence is
available. Contact the copyright holder at cwright7101@gmail.com or via
https://github.com/cwright7101.

Contributions are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md). Note that
contributors are asked to grant an additional licensing right so that the
commercial option above can continue to be offered.
