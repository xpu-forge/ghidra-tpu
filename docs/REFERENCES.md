# References

The TPU ISA is closed across every shipping generation, so this module
relies on indirect sources. Every opcode row in `docs/opcodes.csv` is
tagged with one of the `UNVALIDATED-*` citation keys below.

## Academic publications

| Key | Citation |
|-----|----------|
| `UNVALIDATED-ISCA2021` | N. Jouppi et al., "Ten Lessons From Three Generations Shaped Google's TPUv4i: Industrial Product," ISCA 2021. |
| `UNVALIDATED-ISCA2023` | N. Jouppi et al., "TPU v4: An Optically Reconfigurable Supercomputer for Machine Learning with Hardware Support for Embeddings," ISCA 2023. |
| `UNVALIDATED-ISCA2017` | N. Jouppi et al., "In-Datacenter Performance Analysis of a Tensor Processing Unit," ISCA 2017. |
| `UNVALIDATED-MICRO2018` | N. P. Jouppi, C. Young, N. Patil and D. Patterson, "A Domain-Specific Architecture for Deep Neural Networks," *Communications of the ACM* 61(9), 2018 (TPUv2/v3 disclosure context; the key name is historical). |

## Source code (compiler upper-boundary; lowering interface)

| Key | Location |
|-----|----------|
| `UNVALIDATED-OpenXLA` | https://github.com/openxla/xla — `xla/service/gpu`, `xla/pjrt/tpu`, IRs and lowering hooks |
| `UNVALIDATED-JAX` | https://github.com/jax-ml/jax — `jax_tpu_embedding` and `libtpu` consumer code |
| `UNVALIDATED-TFRT` | https://github.com/tensorflow/runtime — TFRT TPU integration (now archival) |

## Binary artifacts (strings, op names, debug info)

| Key | Source |
|-----|--------|
| `UNVALIDATED-libtpu-strings` | `libtpu.so` shipped with `jax[tpu]` / `tensorflow` PyPI wheels. No row uses this key: this repository holds no libtpu strings dump or extraction recipe, so rows that cited libtpu strings are tagged `UNVALIDATED-speculative`. |
| `UNVALIDATED-tpu-profiler` | TensorBoard TPU profiler trace exports (operation names, approximate cycle counts) |

## Guesses and catch-alls

| Key | Meaning |
|-----|---------|
| `UNVALIDATED-speculative` | Mnemonic and encoding are guesses with no source in this repository behind them. |
| `UNVALIDATED-fallback` | Catch-all constructor (`unk_word`, `unk_bundle128`) for bit patterns no other constructor matches. |

Keys of the form `UNVALIDATED-XLA-<topic>` refine `UNVALIDATED-OpenXLA`, and
`UNVALIDATED-ISCA2023-MXU` refines `UNVALIDATED-ISCA2023`.

## Conference talks and disclosures

| Key | Source |
|-----|--------|
| `UNVALIDATED-HotChips2023` | Google "TPU v4" Hot Chips 35 presentation slides |
| `UNVALIDATED-Trillium-blog` | https://cloud.google.com/blog announcements for v5e/v5p/Trillium |

## What is NOT public

- Per-instruction binary encoding (opcode field widths, slot layout)
- VLIW bundle width and slot count per generation
- MXU systolic-array control instructions
- SparseCore (v5e+/Trillium) instruction set
- Inter-chip ICI control instructions

Every disassembled instruction in this module is therefore a *hypothesis*
that must be revisited when a corpus, oracle disassembler, or signed
documentation becomes available.
