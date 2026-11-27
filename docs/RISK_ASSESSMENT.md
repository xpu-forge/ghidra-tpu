# Risk Assessment

## Overview

ghidra-tpu is a Ghidra processor module that adds Google TPU (v4 / v5e /
v5p / Trillium) disassembly support. It processes untrusted binary input
(TPU code blobs extracted from `libtpu`, JAX/TF wheels, or other host
artifacts) within Ghidra's sandboxed JVM environment.

**Important caveat.** The TPU instruction set is proprietary across every
shipping generation. Every encoding shipped in this repository is
explicitly tagged `UNVALIDATED` and is best-effort speculation drawn from
published academic teardowns and OpenXLA sources. Treat decompiled output
accordingly until a reference disassembler or signed Google
documentation becomes available.

## Risk Categories

### Input Processing (Low Risk)
- **Raw binary parsing**: There is no public TPU container format. The
  loader is the Ghidra default raw-binary import; no custom byte parsing
  is performed in Java.
- **Instruction decoding**: SLEIGH-based decoding is sandboxed within
  Ghidra's framework. Unknown opcodes produce `unk_word` placeholders
  rather than UNKNOWN errors.

### Supply Chain (Low Risk)
- **No external dependencies**: Build depends only on the Ghidra SDK.
- **No network access**: The module operates entirely offline.
- **Pinned Ghidra version**: CI and release download a fixed Ghidra
  release and check its SHA-256; build reproducibility has not been verified.
- **SBOM provided**: CycloneDX SBOM and SHA256SUMS in release artifacts.

### Information Disclosure (Low Risk)
- **No telemetry or data collection**: The module does not phone home.
- **Local processing only**: All analysis runs on the local machine.
- **No credential handling**: The module does not manage any secrets.

### Analyst Trust (Medium Risk — ISA-specific)
- **UNVALIDATED disassembly.** Mnemonics and operand layout are
  best-guess. An analyst who treats output as authoritative may draw
  incorrect conclusions about TPU binary behavior. Every constructor
  documents its `UNVALIDATED-*` citation key in `docs/opcodes.csv`.
- **Mitigation**: surface the UNVALIDATED status in README, PLAN.md,
  every .sinc file header, and `docs/ENCODING.md`.

## Mitigations

1. All decode is sandboxed in Ghidra's JVM (memory safety guaranteed)
2. SLEIGH `unk_word` catch-all prevents listing collapse on unknown slots
3. Every opcode row in `docs/opcodes.csv` carries an `UNVALIDATED-*`
   citation key tying it to its public source
4. README, PLAN.md and `.sinc` file headers all carry the
   "STATUS: UNVALIDATED" banner
