# Google TPU Instruction Encoding Reference

**STATUS: UNVALIDATED — every bit position below is speculation. See
`docs/opcodes.csv` for citation keys.** No public reference disassembler
exists for any TPU generation. The encoding sketched in this document
is a best-effort guess synthesized from ISCA 2021/2023 disclosures,
OpenXLA source, and TPU profiler op naming. Mnemonics once attributed to
`libtpu` binary strings are tagged `UNVALIDATED-speculative` (unverified: this repository holds no libtpu strings dump or extraction recipe). It
must be revisited when a reference oracle becomes available.

## Instruction width

The architecturally visible instruction is presumed to be a **32-bit
slot**. The real TPU is almost certainly VLIW with several slots issued
together per packet, but the slot count and packet width vary by
generation and are not public. This module models a single 32-bit slot
per address with explicit `bundle_start` / `bundle_end` markers; a
future revision should switch to multi-slot tokens once packet width
is recovered.

All slots are little-endian and 4-byte aligned.

## Token layout

```
 31 30 29 28 27 26 25 24 23 22 21 20 19 18 17 16 15 14 13 12 11 10  9  8  7  6  5  4  3  2  1  0
├──────────────┬──────────────┬──────────────┬──────────────┬──────────────┬──────────────┬──────────────────────┤
│   bflags     │    pred      │    rs1       │    rs0       │     rd       │   subop      │       op8            │
│  [31:28]     │  [27:24]     │  [23:20]     │  [19:16]     │  [15:12]     │  [11:8]      │      [7:0]           │
└──────────────┴──────────────┴──────────────┴──────────────┴──────────────┴──────────────┴──────────────────────┘
```

### Token fields

| Bits | Field | Purpose |
|------|-------|---------|
| [7:0] | `op8` | Primary opcode (see `docs/opcodes.csv`) |
| [11:8] | `subop` | Sub-opcode / function code, varies per family |
| [15:12] | `rd` | Destination register index (4-bit window into s0..s15) |
| [19:16] | `rs0` | Source 0 register index |
| [23:20] | `rs1` | Source 1 register index |
| [27:24] | `pred` | Predicate / lane-mask selector |
| [31:28] | `bflags` | Bundle / flow control bits (bundle-stop is in here) |

### Wider immediate forms

When an instruction needs a larger immediate, register-index fields are
repurposed:

| Mnemonic | Width | Bits | Replaces |
|----------|-------|------|----------|
| `imm16` / `simm16` | 16 | [31:16] | rs0 + rs1 + pred + bflags |
| `imm12` / `simm12` | 12 | [31:20] | rs1 + pred + bflags |

A load/store with a 12-bit displacement therefore cannot also express
predication or a bundle-end flag in this placeholder layout — revisit
when real encodings appear.

### M3 bundle128 token (MXU only)

**Status: UNVALIDATED SPECULATION.** A wider 128-bit token is defined
alongside the 32-bit `instr` token to accommodate the natural operand
set of MXU instructions (LHS tile handle, RHS tile handle, accumulator
selector, dtype, descriptor word). This token is used **exclusively**
by MXU constructors in `tpu_matrix.sinc`; scalar / flow / memory / VPU
constructors continue to use the 32-bit slot. Coexistence is achievable
because MXU opcodes live in the non-overlapping range `0x30..0x3F`.

```
[  7:  0] mop8       primary MXU opcode (0x30..0x3F)
[ 11:  8] msub       sub-opcode / dtype selector
[ 15: 12] macc       accumulator index (mxu_acc0..3, 12 reserved)
[ 19: 16] mvs0       LHS tile operand (vector register window)
[ 23: 20] mvs1       RHS tile operand (vector register window)
[ 27: 24] mflags     per-op flags (transpose A/B, fused-relu, drain)
[ 31: 28] mbflags    bundle-end / bundle-stop flags
[ 43: 32] tile_lhs   12-bit LHS tile / descriptor handle
[ 55: 44] tile_rhs   12-bit RHS tile / descriptor handle
[ 63: 56] reserved
[ 95: 64] tile_imm   32-bit immediate / descriptor word
[127: 96] reserved
```

Every bit position above is invented. If a real corpus surfaces and
shows bundles aren't 128 bits, the token width can be revised in
place; the M1/M2 32-bit slot model will not be disturbed.

## Register file

### Scalar / control registers

| Name | Offset (Ghidra) | Size | Role |
|------|-----------------|------|------|
| `pc` | 0x0000 | 8 | Program counter |
| `lr` | 0x0008 | 8 | Link register (return address) |
| `sp` | 0x0010 | 8 | Scalar stack pointer |
| `sr` | 0x0018 | 8 | Status / flags register |

### Scalar GPRs

`s0..s31` at offset 0x0040, 4 bytes each. Only the first 16 are
addressable from the 4-bit register-index fields in the placeholder
slot — real TPU GPR width is unknown.

### Vector registers

`v0..v31` at offset 0x0200, 32 bytes each. Lane count varies per
generation (v4: 128 lanes of 32-bit; v5p / Trillium: wider). The
architecturally visible register width is a guess.

### MXU accumulators

`mxu_acc0..mxu_acc3` at offset 0x0600, 32 bytes each. Real MXU state
is per-systolic-tile and likely not directly addressable; these are
modeled as named accumulators for now.

### Predicate / mask registers

`p0..p7` at offset 0x0100, 1 byte each. Used for per-lane predication
and conditional branches.

## Operand encoding

### Source registers

Two 4-bit register-index fields (`rs0`, `rs1`) select from the first
16 scalar GPRs. There is no public information on how operand width
modifiers (data type, lane mask, vector vs scalar) are encoded; this
module attaches `rs0` / `rs1` only to scalar GPRs at M1.

### Destination

`rd` is a 4-bit field selecting from the first 16 scalar GPRs. Vector
and MXU destinations are not modeled at M1 — they remain `unk_word` or
unmapped.

### Immediate forms

See "Wider immediate forms" above. PC-relative branch targets are
computed as `pc + (simm16 * 4)`.

## Data type encoding

**Unknown.** Public TPU disclosures describe support for bf16, fp32,
int8, and (in v5p+) fp8 inside the MXU, but how the type is encoded in
the instruction slot is not public. The module currently emits
type-agnostic mnemonics.

## Address space encoding

`tpu_base.sinc` defines five address spaces:

| Space | Size | Purpose |
|-------|------|---------|
| `global` | 64-bit, default | Code + general data view |
| `vmem` | 32-bit | Per-core Vector Memory (feeds VPU/MXU) |
| `cmem` | 32-bit | Common Memory (chip-shared) |
| `smem` | 32-bit | Scalar core scratchpad |
| `hbm` | 64-bit | Off-chip HBM, modeled separately for clarity |

The mapping from `op8` / `subop` to the target address space is a
guess. Load/store constructors at M1 default to `smem`.

## Compaction / variable-width forms

Not modeled. The real TPU encoding may have compacted forms (similar
to Hexagon / Itanium); this layout assumes a uniform 32-bit slot.

## Bundle / packet structure (VLIW)

The bundle layout is not public. Two viable strategies:

1. **Bundle-as-instruction** (preferred when bundle width is fixed):
   treat each N-byte bundle as one composite instruction.
2. **Slot-by-slot with bundle-start/end pcodeops** (current approach):
   emit `TpuBundleStart` / `TpuBundleEnd` pcodeops at packet boundaries
   so downstream analyzers can reassemble bundles.

See [Hexagon SLEIGH attempts](https://github.com/CUB3D/ghidra-hexagon-sleigh)
and NSA ghidra issue #315 for prior art.

## Example encodings

These hex bytes are constructed to match the placeholder constructors
in `tpu_alu.sinc` / `tpu_flow.sinc` / `tpu_memory.sinc`. They are NOT
recovered from real binaries.

| Bytes (LE) | Mnemonic | Decoded fields |
|------------|----------|----------------|
| `00 00 00 00` | `nop` | op8=0x00, all fields zero |
| `01 00 00 00` | `halt` | op8=0x01 |
| `02 00 00 00` | `bundle_start` | op8=0x02 |
| `03 00 00 00` | `bundle_end` | op8=0x03 |
| `04 02 31 00` | `scalar_add s3, s1, s2` | op8=0x04, subop=0 (add), rd=3, rs0=1, rs1=2 |
| `04 12 31 00` | `scalar_sub s3, s1, s2` | op8=0x04, subop=1 (sub), rd=3, rs0=1, rs1=2 |
| `06 00 21 00` | `scalar_mov s2, s1` | op8=0x06, rd=2, rs0=1 |
| `09 00 04 00` | `branch_unconditional pc+0x10` | op8=0x09, simm16=4 (target = pc + 4*4) |
| `0B 00 00 00` | `sync` | op8=0x0B |
| `0C 03 00 00` | `wait 3` | op8=0x0C, subop=3 |

## References

See `docs/REFERENCES.md`.
