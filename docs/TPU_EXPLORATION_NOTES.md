# TPU exploration — what's actually possible

**Snapshot:** probed on macOS 15, no TPU hardware.

The headline question is whether `ghidra-tpu` can move off "UNVALIDATED
scaffold" toward any oracle-backed catalog. The answer from that probe: **not
much locally**, because Google's TPU toolchain is far less host-portable
than Apple's. The realistic next steps all require a Linux host with TPU
access or hardware we don't have.

## What was probed and ruled out

| Probe | Result |
|-------|--------|
| `import libtpu` | not installable on macOS (linux_x86_64 wheels only) |
| `import jax` | not installed; installable CPU-only via pip, but the TPU-specific lowering lives in `libtpu` which isn't available |
| Edge TPU `edgetpu_compiler` | not in brew; Debian/Ubuntu `.deb` only |
| Local TPU hardware | absent |

So there is **no local oracle path** analogous to what we found for ANE
(`ANECompiler.framework` is locally readable; libtpu equivalent is not).

## What's possible with effort

### 1. JAX-CPU + XLA HLO dump (host-portable, but the wrong layer)
On any host you can install JAX and dump the HLO / StableHLO that JAX
produces from a Python program:

```sh
pip install jax jaxlib
JAX_DUMP_IR_TO=/tmp/jaxir XLA_FLAGS='--xla_dump_to=/tmp/xladump --xla_dump_hlo_pass_re=.*' \
  python3 -c 'import jax; jax.jit(lambda x: x@x + 1)(jax.numpy.ones((4,4)))'
```

This gives the **HLO / StableHLO** intermediate representation — the layer
*above* the TPU-specific lowering. It documents the op set XLA targets at,
but is NOT TPU bytecode. Useful for cross-referencing the ghidra-tpu
catalog's high-level mnemonics; insufficient for byte-level validation.

### 2. Cloud TPU on Colab / GCP (real bytecode, off-host)
On a TPU VM (`gcloud compute tpus tpu-vm ssh ...`) or Colab/Kaggle TPU
runtime, libtpu IS available. `XLA_FLAGS='--xla_dump_to=/tmp/dump
--xla_dump_hlo_as_proto'` plus enabling the post-TPU-lowering passes
(internal-only flags) gets closer to what runs on the hardware. The
absolute lowest level (the TPU sparse-core / MXU microcode) is not
emitted as a stable file format and is consumed by `libtpu` opaquely.
**This is the only path to a real bytecode oracle for cloud TPU.**

### 3. Edge TPU (different ISA, but openly compilable)
`edgetpu_compiler` is a closed-source binary Google publishes for Linux.
It compiles quantised TFLite models to an Edge TPU binary blob with a
documented framing format. The Edge TPU is a DSP-class accelerator
distinct from cloud TPU (no MXU, smaller weights), so making
`ghidra-edgetpu` a separate module would be the right framing — it is
NOT a cloud-TPU oracle. If pursued, it is bounded and tractable.

### 4. Public papers and OpenXLA
- TPU v1 paper (ISCA 2017), TPU v4 paper (ISCA 2023) — architectural
  facts (MXU dims, VPU widths, scalar core ISA family) but no
  per-instruction byte encodings.
- `openxla/xla` (open source) — PJRT plugin interface and HLO/MHLO
  definitions; the TPU plugin implementation is closed.
- `openxla/iree` — alternative TPU lowering path (research; not Google's
  production stack).

These constrain what plausible TPU opcodes can look like; they do not
provide byte-level ground truth.

## Ceiling for `ghidra-tpu`

The repo's current "UNVALIDATED scaffold" framing is the right one and
should stay there pending one of:

- A collaborator with a TPU VM willing to share `XLA_FLAGS` dumps for
  representative programs (cross-references HLO → TPU lowering and lets
  us name the right ops).
- Edge TPU compiler output (different chip; a SEPARATE Ghidra module).
- A Google publication that documents the TPU executable format
  (unlikely; the closest existing public doc is the TPU v1 ISA paper
  which omits encoding).

## What we should NOT do

Don't synthesise more speculative TPU opcodes just to fill rows — there
is no oracle to validate them against, and inflated coverage hides the
real status. The UNVALIDATED scaffold is more useful than
plausible-but-fake catalogs.

## Contrast with ANE (for context)

The same probe of ANE found the opposite: Apple's
`ANECompiler.framework` IS locally readable and exports 50 op names via
`dyld_info`. See `ghidra-ane/docs/ANE_OPS_FROM_FRAMEWORK.md`. TPU has no
equivalent locally; the analogue would be `libtpu.so` symbol export, but
it's not host-portable to macOS.
