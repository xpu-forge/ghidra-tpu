# ghidra-tpu implementation plan

## Status

Phase 2 (template upgrade + M1) complete.

Current state: 4 SLEIGH variants compile cleanly (`sleigh -a
data/languages` returns "4 languages successfully compiled"). 13 M1
constructors live in topic .sinc files (`tpu_alu.sinc`,
`tpu_memory.sinc`, `tpu_flow.sinc`, `tpu_misc.sinc`). All output is
**UNVALIDATED** — TPU has no public reference disassembler.

## Reference oracle

- **Disassembler: NONE PUBLIC.** TPU object-code format and ISA are
  proprietary across every shipping generation (v4, v5e, v5p, v6 Trillium).
- **Encoding sources** (all `UNVALIDATED-*`, see `docs/REFERENCES.md`):
  ISCA 2021 ("Ten Lessons From Three Generations Shaped Google's
  TPUv4i"), ISCA 2023 ("TPU v4: An Optically Reconfigurable
  Supercomputer for ML"), OpenXLA (`xla/service/gpu`,
  `xla/pjrt/tpu`), libtpu binary strings, TPU profiler op naming,
  Hot Chips 35 (TPU v4).
- **Test corpus**: `tests/corpus/` — currently empty. Populating it
  requires either (a) recovering TPU code blobs from `libtpu` shipped
  in JAX/TF wheels, or (b) commissioning fixtures from a real TPU pod.

## Milestones

### M1 — scalar control + bundle scaffolding  COMPLETE

- 13 constructors across `tpu_alu.sinc` (3), `tpu_memory.sinc` (2),
  `tpu_flow.sinc` (7), `tpu_misc.sinc` (1, `unk_word` catch-all).
- Mnemonics: `nop`, `halt`, `bundle_start`, `bundle_end`,
  `scalar_add`, `scalar_sub`, `scalar_mov`, `scalar_load`,
  `scalar_store`, `branch_unconditional`, `branch_conditional`,
  `sync`, `wait`, plus `unk_word`.
- Validated against: **NONE.** No public reference disassembler exists.
  All entries tagged `UNVALIDATED-*` in `docs/opcodes.csv`.

### M2 — VPU placeholder family

- Estimated constructors: 15-25
- Mnemonics to target: `vpu_load`, `vpu_store`, `vpu_add`, `vpu_mul`,
  `vpu_fma`, `vpu_reduce`, vector-register / vmem addressing.
- Sources: `UNVALIDATED-OpenXLA` (XLA's StableHLO `dot_general` /
  `reduce` lowering), `UNVALIDATED-ISCA2023` (VPU lane-count by
  generation).
- Test corpus needed: 5-10 hand-crafted blobs exercising vector
  load/store and a representative reduce.
- Blockers: no oracle, encoding remains speculative.

### M3 — MXU (matrix unit) family

- Estimated constructors: 10-20
- Mnemonics: `mxu_load_tile`, `mxu_matmul_bf16`, `mxu_matmul_int8`,
  `mxu_store_tile`, accumulator clear / drain.
- Sources: `UNVALIDATED-ISCA2017` (TPUv1 systolic array description),
  `UNVALIDATED-ISCA2023` (v4 MXU dimensions),
  `UNVALIDATED-HotChips2023`.
- Test corpus needed: matmul kernels of multiple shapes.
- Blockers: real MXU control instructions almost certainly involve
  per-tile descriptors not visible at the slot level — may require a
  multi-slot bundle token model.

### M4 — SparseCore (v5e+/Trillium) family

- Estimated constructors: 10-15
- Mnemonics: SparseCore embedding lookup, gather / scatter, ICI
  send/receive.
- Sources: `UNVALIDATED-Trillium-blog`, `UNVALIDATED-JAX` embedding
  code paths.
- Test corpus needed: embedding lookup blobs.
- Blockers: SparseCore is the most recent and most opaque tile.

### M5 — 100% disasm + decompile-correct (stretch)

- Stretch goal. Total estimated constructors: 60-100.
- Requires a public reference disassembler (does not exist) OR an
  inside source. Without one, "correct" cannot be defined.
- Blockers: oracle disassembler availability.
