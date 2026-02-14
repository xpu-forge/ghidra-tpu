# ghidra-tpu implementation plan

## Status

Phase 3 (production roadmap + M2 VPU scaffold) in progress.

- 4 SLEIGH variants compile cleanly (`sleigh -a data/languages` returns
  "4 languages successfully compiled").
- **M1 (scalar control + bundle scaffolding)** — COMPLETE. 13
  constructors live in `tpu_alu.sinc`, `tpu_memory.sinc`,
  `tpu_flow.sinc`, `tpu_misc.sinc`.
- **M2 (VPU vector scaffold)** — COMPLETE as a placeholder family. 8
  instruction-level constructors plus supporting subtables in
  `tpu_vector.sinc`.
- Every constructor is tagged **UNVALIDATED**; the TPU object-code
  format and ISA are proprietary across every shipping generation
  (v4, v5e, v5p, v6 Trillium).

## Production criteria for this module

This module is a closed-ISA, oracle-blocked Ghidra processor module.
"Production-ready" therefore cannot mean "byte-accurate disassembly";
no public artifact exists to define correctness. Instead the production
target is:

1. **Maximum public-source constructor coverage.** Every instruction
   family that public sources (ISCA papers, libtpu strings, XLA op
   names, profiler op names, Trillium / v5p disclosures) attest to
   exists at the *mnemonic* level, with a speculative slot encoding,
   a SLEIGH constructor, an entry in `docs/opcodes.csv`, and a citation
   key.
2. **Every entry tagged `UNVALIDATED-*`.** No constructor or doc may
   claim oracle correctness. `docs/opcodes.csv.source` carries one of:
   `UNVALIDATED-ISCA2017`, `UNVALIDATED-ISCA2021`, `UNVALIDATED-ISCA2023`,
   `UNVALIDATED-HotChips2023`, `UNVALIDATED-Trillium-blog`,
   `UNVALIDATED-OpenXLA`, `UNVALIDATED-libtpu-<topic>`,
   `UNVALIDATED-XLA-<op>`, `UNVALIDATED-JAX`, `UNVALIDATED-fallback`.
3. **Clean SLEIGH compile for all 4 variants** (`tpu_v4`, `tpu_v5e`,
   `tpu_v5p`, `tpu_v6_trillium`) on every commit. CI runs
   `sleigh -a data/languages` and asserts "4 languages successfully
   compiled".
4. **Synthetic-corpus regression.** `tests/conftest.py` builds a
   synthetic blob exercising every M1+M2 placeholder opcode; the blob
   round-trips through `decode_coverage.py` at 100%.
5. **Validation oracle explicitly named per milestone.** Each milestone
   below lists the validation oracle it needs and notes whether that
   oracle is presently blocked. Milestones flagged "validation-oracle
   blocked" cannot be promoted past *scaffold* without the named
   oracle.
6. **No leaked-IP source material.** All citations point to public
   academic papers, vendor blogs, open-source repos, or strings
   extractable from publicly distributed wheels. `docs/SUPPLY_CHAIN.md`
   enumerates the source set.

A milestone is "production-ready (scaffold)" when criteria 1-6 hold.
It becomes "production-ready (validated)" only after the oracle named
in its blocker section is obtained and constructor outputs are
diffed against it.

## Reference oracle (status)

- **Disassembler: NONE PUBLIC.** No vendor or third-party disassembler
  exists for any TPU generation. This is the single hardest blocker
  for the module; without it the *bits* of every constructor are
  speculation regardless of how confident the *mnemonic* is.
- **Encoding sources** (all `UNVALIDATED-*`; see `docs/REFERENCES.md`):
  - Jouppi et al., ISCA 2017 — TPUv1 systolic array
  - Jouppi et al., ISCA 2021 — "Ten Lessons From Three Generations
    Shaped Google's TPUv4i"
  - Jouppi et al., ISCA 2023 — "TPU v4: An Optically Reconfigurable
    Supercomputer for ML"
  - Hot Chips 35 (2023) — TPU v4
  - Google "Introducing Trillium" blog (2024) — Trillium / v6 disclosures
  - OpenXLA (`xla/service/gpu`, `xla/pjrt/tpu`, `xla/translate`)
  - JAX / TF wheel-resident libtpu binary strings (`vpu_*`, `mxu_*`,
    `sc_*`)
  - TPU profiler op naming
- **Test corpus**: `tests/corpus/` — currently empty. Populating it
  requires either (a) recovering TPU code blobs from `libtpu` shipped
  in JAX/TF wheels (legal posture: redistribution of unmodified wheel
  components per their licenses), or (b) commissioning fixtures from a
  real TPU pod (requires GCP TPU access + customer NDA).

## Milestone roadmap

Each milestone below estimates a constructor count, names the
speculation sources, defines an acceptance criterion, and lists what
is and is not blocked on a validation oracle.

---

### M1 — scalar control + bundle scaffolding (COMPLETE)

**Status:** Scaffold complete.

**Estimated constructors:** 13 (achieved: 13). Mnemonics: `nop`,
`halt`, `bundle_start`, `bundle_end`, `scalar_add`, `scalar_sub`,
`scalar_mov`, `scalar_load`, `scalar_store`, `branch_unconditional`,
`branch_conditional`, `sync`, `wait`, plus `unk_word` catch-all.

**Speculation sources:** `UNVALIDATED-ISCA2021`,
`UNVALIDATED-ISCA2023`, `UNVALIDATED-OpenXLA`, `UNVALIDATED-fallback`.

**Acceptance criterion (met):** all 13 mnemonics emit a SLEIGH
constructor that compiles cleanly; synthetic blob in
`tests/conftest.py` round-trips at 100% decode coverage; every entry
tagged `UNVALIDATED-*` in `docs/opcodes.csv`.

**Validation-oracle status:** blocked. No public disassembler can
confirm any of these opcode assignments. Promotion to "validated"
requires the oracle described under *Reference oracle*.

---

### M2 — VPU (vector unit) scaffold (COMPLETE)

**Status:** Scaffold complete (this commit).

**Estimated constructors:** 10-15 (achieved: 8 instruction families;
counting `vpu_reduce` × 6 reduce kinds and `vpu_cmp` × 6 compare
kinds × 8 predicate destinations gives ~13 effective top-level
mnemonic forms and 29 SLEIGH parse paths including subtables).
Mnemonics: `vpu_add`, `vpu_sub`, `vpu_mul`, `vpu_load`, `vpu_store`,
`vpu_bcast`, `vpu_reduce` (add/max/min/and/or/xor), `vpu_cmp`
(eq/ne/lt/le/gt/ge → predicate).

**Speculation sources:** `UNVALIDATED-XLA-vector-ops` (XLA HLO/LLO
vector_add, vector_mul, vector_compare, vector_reduce lowerings),
`UNVALIDATED-XLA-broadcast`, `UNVALIDATED-XLA-reduce`,
`UNVALIDATED-XLA-compare`, `UNVALIDATED-libtpu-vpu-load`,
`UNVALIDATED-libtpu-vpu-store` (libtpu strings), `UNVALIDATED-ISCA2023`
(VPU lane-count disclosures: v4 ≈ 128 lanes × 32 bits).

**Encoding window:** opcodes `0x20..0x2F`. The same 32-bit slot from
M1 is reused, with `rd`/`rs0`/`rs1` field aliases `vd`/`vs0`/`vs1`
attached to `v0..v15`. A predicate destination subfield `pdst`
(bits [26:24]) is added for `vpu_cmp`.

**Acceptance criterion (met):**
- 4 SLEIGH variants compile cleanly with the new constructors.
- `tests/conftest.py` synthetic blob exercises every M2 mnemonic.
- `test_decode_coverage.py` verifies opcodes `0x20..0x26` are in the
  opcode table.
- Every row tagged `UNVALIDATED-*` in `docs/opcodes.csv`.

**Validation-oracle status:** blocked. None of the eight families
have a published bit layout. The `vpu_cmp` → predicate semantics are
particularly speculative (real TPU predicate-mask layout is unknown).

**Known limitation (carries into M3):** the existing 32-bit-slot
token cannot cleanly express:
  - per-lane masking (the 8-bit pred field is too narrow for 128-lane
    masks)
  - data-type modifiers (bf16 vs fp32 vs int32 lanes)
  - lane-count modifiers (whether an op is 128-wide vs 256-wide)
  - bundle multi-slot dependency hints
This limitation is the principal motivation for M3's wider-token
investigation; we did NOT introduce a multi-slot bundle token in M2
on purpose, because that change is high-risk for compilation
breakage.

---

### M3 — MXU (matrix unit) scaffold + multi-slot bundle investigation (SPIKE COMPLETE)

**Status:** Spike landed. Approach 1 (separate 128-bit
`bundle128` token alongside existing 32-bit `instr` token) chosen and
shipped — see `tpu_base.sinc` for the token definition and
`tpu_matrix.sinc` for the 14 MXU constructors. M1/M2 constructors are
untouched and continue to use the 32-bit `instr` token. All 4 SLEIGH
variants compile cleanly with the new token + constructors.

**Estimated constructors:** 10-20 instruction families. Mnemonics
under consideration:
  - `mxu_load_lhs_tile`, `mxu_load_rhs_tile` (operand tile loads)
  - `mxu_matmul_bf16`, `mxu_matmul_fp32`, `mxu_matmul_int8`,
    `mxu_matmul_fp8` (v5p+/Trillium)
  - `mxu_store_acc`, `mxu_clear_acc`, `mxu_drain_acc`
  - `mxu_transpose`, `mxu_reduce_acc`
  - per-tile descriptor setup ops

**Speculation sources:** `UNVALIDATED-ISCA2017` (TPUv1 systolic array
description), `UNVALIDATED-ISCA2021`, `UNVALIDATED-ISCA2023` (v4 MXU
128×128 bf16), `UNVALIDATED-HotChips2023`, `UNVALIDATED-OpenXLA`
(`xla/service/gpu/matmul_*`), `UNVALIDATED-libtpu-mxu-*` strings.

**Acceptance criterion:**
- 4 SLEIGH variants still compile cleanly.
- Every MXU mnemonic listed above has a constructor + opcodes.csv
  entry + citation key.
- Decide and document one of:
  1. **Stay in 32-bit single-slot model** with per-tile descriptors
     hidden behind opaque `MxuDescriptor` pcodeops. (Lower-risk,
     lower-fidelity.)
  2. **Introduce a multi-slot bundle token.** Define a 64-bit or
     96-bit bundle token in `tpu_base.sinc` and migrate at least the
     MXU family to it. (Higher-risk, higher-fidelity. Per Phase 3
     guidance: must be feasibility-tested in a branch before landing
     on `main`.)
- `tests/conftest.py` synthetic blob extended to include at least one
  matmul, one tile load, and one tile store.

**Validation-oracle status:** blocked at the bit level; *partially
unblockable* at the structural level. Public ISCA 2017/2021/2023 +
Hot Chips 35 give us enough operand structure (LHS tile, RHS tile,
accumulator, dtype) that the mnemonic shape is defensible even
without an oracle. Bit positions remain speculation.

**M3 blockers (decision items):**
- Multi-slot token feasibility: RESOLVED. A 128-bit `bundle128` token
  coexists with the 32-bit `instr` token in `tpu_base.sinc` and all 4
  variants compile cleanly. The non-overlapping opcode ranges
  (M1: 0x00..0x0F, M2: 0x20..0x2F, M3: 0x30..0x3F) keep the longest-
  match disambiguation tractable. If a real corpus surfaces and shows
  bundles aren't 128 bits, the token width can be revised in place.
- Descriptor encoding: real MXU control almost certainly uses a
  per-tile descriptor referenced by handle, not an inline operand
  field; we model this with 12-bit `tile_lhs` / `tile_rhs` descriptor
  handles plus a 32-bit `tile_imm` descriptor word, all fed through
  opaque `MxuDescriptor` / `MxuLoadTile` / `MxuLoadLhs` / `MxuLoadRhs`
  pcodeops. Bit positions remain speculation.

**M3 constructors landed (14, all UNVALIDATED):**
`mxu_matmul`, `mxu_load_lhs`, `mxu_load_rhs`, `mxu_store_acc`,
`mxu_zero_acc`, `mxu_mul_add`, `mxu_transpose`, `mxu_relu`,
`mxu_activation`, `mxu_drain_acc`, `mxu_load_tile`, `mxu_descriptor`,
`mxu_matmul_fp8`, `unk_bundle128`.

---

### M4 — SparseCore (v5e+ / Trillium) scaffold

**Estimated constructors:** 10-15 instruction families. Mnemonics:
  - `sc_lookup`, `sc_gather`, `sc_scatter` (embedding lookup +
    gather/scatter)
  - `sc_segment_sum`, `sc_segment_max` (segment reductions)
  - `ici_send`, `ici_recv` (Inter-Core Interconnect)
  - `dma_descriptor_setup`, `dma_issue`, `dma_wait`

**Speculation sources:** `UNVALIDATED-Trillium-blog` (Google
"Introducing Trillium" 2024), `UNVALIDATED-JAX` (embedding-lookup
code paths in `jax.experimental.sparse`), `UNVALIDATED-libtpu-sc-*`
strings, `UNVALIDATED-ISCA2023` (ICI fabric description).

**Acceptance criterion:**
- 4 SLEIGH variants still compile cleanly.
- Trillium-specific (`tpu_v6_trillium.slaspec`) variant gates
  SparseCore-only ops behind that variant's include set (others
  treat them as `unk_word`).
- Each SC mnemonic has constructor + opcodes.csv entry + citation.
- Synthetic blob extended with at least one embedding lookup and one
  ICI send.

**Validation-oracle status:** most-blocked of all milestones. SparseCore
is the newest tile and has the least public documentation. Bit
layout and per-tile state model are both speculation. *Promotion
above scaffold is gated on either a Google disclosure or a corpus
leak; neither is on a public roadmap.*

**M4 blockers:**
- Per-generation variation: SparseCore differs between v5e, v5p, and
  Trillium. Without a corpus per generation we cannot tell whether
  one constructor set suffices.
- ICI vs HBM addressing: the address-space encoding for ICI sends is
  closed; we'll model it as a separate `ici` address space behind
  the existing `hbm` for now.

---

### M5 — full validation pass (validation-oracle blocked)

**Status:** *Indefinitely blocked.* Cannot start until a reference
oracle is available.

**Total estimated constructor budget:** 60-100 across M1+M2+M3+M4.

**Acceptance criterion:** at least 95% of slots in a representative
corpus (≥10 distinct `libtpu`-derived kernels per generation) decode
to a non-`unk_word` constructor, *and* the disassembly diffs cleanly
against the oracle (vendor disassembler, leaked tool, or commissioned
internal disclosure).

**M5 blockers (all simultaneously required):**
1. Public or NDA-acquired reference disassembler.
2. Test corpus ≥10 kernels/generation across v4/v5e/v5p/Trillium.
3. Legal posture for fixture redistribution under wheel licenses or
   NDA.

Until M5 unblocks, *every* constructor in this module remains tagged
`UNVALIDATED-*` regardless of how confident its mnemonic is.

---

## Cross-milestone non-goals

- **No claim of byte-accurate disassembly.** Stripped from README,
  and every doc. This is a speculative-scaffold module.
- **No emulation correctness goal.** Pcodeop semantics are intentionally
  opaque (`VpuAdd(vd, vs0, vs1)` etc.) so a decompiler never produces
  output that *looks* validated.
- **No reverse-engineering of Google-internal artifacts.** Everything
  comes from public papers, vendor blogs, open-source code, and
  strings in publicly distributed wheels. See `docs/SUPPLY_CHAIN.md`.

## Risk register (per-milestone)

| Milestone | Top risk | Mitigation |
|-----------|----------|------------|
| M1 | Opcode numbers conflict with eventual real encoding | All entries tagged `UNVALIDATED-*`; consumers warned not to rely on bit values |
| M2 | 32-bit slot cannot model lane width / per-lane mask | Documented as known limitation; M3 will revisit token width |
| M3 | Multi-slot bundle token breaks M1/M2 compilation | Feature-branch spike before merging; rollback to 32-bit-slot model if compile fails |
| M4 | SparseCore varies across generations | Variant-gated includes (`tpu_v6_trillium.sinc`); other variants treat SC ops as `unk_word` |
| M5 | No oracle ever materializes | Module remains "production-ready (scaffold)" indefinitely; documented as a known limitation |

---

## Validation infeasibility (read this before filing a "this looks wrong" issue)

This section exists because the goal that motivated Phase 2-5 was
"validated repos using emulation/simulation tools". For most accelerator
ISAs in the sister repos that goal is achievable: AMDGPU has `llvm-mc`,
Hexagon has `qemu-hexagon`, RVV has `spike`, Tenstorrent has
`tt-llk`, etc. **For TPU it is not achievable**, and this section
documents why so future contributors do not waste cycles re-running the
investigation.

### What we tried (or would try) and why it does not yield an oracle

1. **JAX/TensorFlow `libtpu.so` blob.** Public Python wheels for JAX and
   TF on TPU ship a `libtpu.so` (or `_pywrap_tpu_client.so`) that
   contains the final XLA → TPU lowering. The blob *does* contain TPU
   machine code, but its container format is undocumented: there is no
   public ELF section name, no published symbol table for the TPU side
   of the bridge, and no separator between host-callable shims and TPU
   instruction text. We can extract strings (`vpu_*`, `mxu_*`, `sc_*`,
   `ici_*`) and use them as mnemonic hints — and we do, that is the
   `UNVALIDATED-libtpu-*` source tag — but we cannot reliably isolate
   even one byte-exact instruction word from this blob.

2. **XLA HLO → LLO → libtpu chain.** HLO (high-level operations) and LLO
   (low-level operations, a.k.a. "Lattice") are public in the OpenXLA
   repo. The lowering from LLO to actual TPU bytes lives inside libtpu
   and is closed. There is no public round-trip from libtpu bytes back
   to an authoritative disassembly — only the forward direction
   (HLO → LLO → bytes), which gives us mnemonic and operand-shape hints
   but never bit positions.

3. **Cloud TPU profiler exports.** Google's public TPU profiler emits op
   names, approximate cycle counts, HBM bandwidth, and ICI traffic, but
   it does **not** emit a byte-level disassembly of the executed
   program. It tells us *what* ran, not *how it was encoded*.

4. **Academic papers (ISCA 2017/2021/2023, Hot Chips 35).** These
   describe TPU architecture at the VLIW-bundle, MXU-tile, and VPU-lane
   level. They state systolic-array dimensions, dtype support, lane
   counts, and (occasionally) bundle slot counts — but they
   deliberately stop short of bit-exact instruction encodings. None of
   the ISCA papers reproduces a single instruction word in hex.

5. **Trillium / v6 marketing disclosures.** Useful at the feature level
   (SparseCore second-gen, fp8 MXU, etc.) but never at the encoding
   level.

### What would unblock validation

In ascending order of plausibility, descending order of completeness:

- **Tier 1 — Google internal disclosure.** A public release of the TPU
  ISA reference and a `tpu-objdump` (or equivalent) disassembler. This
  is what AMDGPU got with the GCN/RDNA ISA manuals and is precisely
  what TPU lacks. There is no public signal that Google intends to ship
  this.
- **Tier 2 — academic paper with bit-exact encoding tables.** A
  libtpu-aware RE paper, ISCA or MICRO grade, that reverses one or more
  generations to the byte level. Nothing of this form has been
  published.
- **Tier 3 — statistical RE on a large captured corpus.** Analogous to
  the Da-Yan-style work on NVIDIA SASS: collect enough (XLA op →
  libtpu bytes) pairs that repeated patterns yield high-confidence
  encoding assignments. This is the only tier within reach of an
  independent contributor, and even it requires (a) the ability to
  drive a real TPU pod across many distinct kernels and (b) a way to
  isolate per-kernel bytes inside the libtpu blob (see item 1 above).

### Current acceptance criteria (in lieu of validation)

Until at least one of the three tiers materializes, this module is
"production-ready (scaffold)" only and accepts the following as a
contract:

1. Every row in `docs/opcodes.csv` carries an `UNVALIDATED-<source>`
   tag pointing at a public artifact. A row without a tag fails CI.
2. `tests/test_sleigh_compile.py` (and the per-milestone decode-
   coverage tests) assert that the `source` column never flips from
   `UNVALIDATED-*` to anything else without an accompanying oracle
   reference in `docs/REFERENCES.md`. This guards against a future
   contributor silently re-tagging a row.
3. `README.md` carries a bold **UNVALIDATED** warning at the top
   stating that no constructor in this module has been diffed against
   a reference disassembler.
4. All `*_pcodeop` semantics remain opaque (`VpuAdd`, `MxuMatmul`,
   `MxuDescriptor`, etc.) so a downstream decompiler cannot produce
   output that looks validated.

If you arrived here intending to "validate the TPU module against a
real oracle", please first confirm that one of the tiers above has
materialized. If not, the right contribution shape is to add public-
source mnemonic coverage with a fresh `UNVALIDATED-*` tag — not to
remove tags from existing rows.
