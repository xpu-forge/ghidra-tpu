"""Pytest fixtures for ghidra-tpu tests."""

import os
import struct
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
_GHIDRA_ENV = os.environ.get("GHIDRA_INSTALL_DIR")
GHIDRA_INSTALL_DIR = Path(_GHIDRA_ENV) if _GHIDRA_ENV else None
CORPUS_DIR = REPO_ROOT / "tests" / "corpus"


@pytest.fixture(scope="session")
def ghidra_install_dir():
    if GHIDRA_INSTALL_DIR is None:
        pytest.skip("GHIDRA_INSTALL_DIR is not set")
    if not (GHIDRA_INSTALL_DIR / "support" / "sleigh").exists():
        pytest.skip(f"Ghidra not at {GHIDRA_INSTALL_DIR}")
    return GHIDRA_INSTALL_DIR


@pytest.fixture(scope="session")
def sleigh_languages_dir():
    return REPO_ROOT / "data" / "languages"


@pytest.fixture
def corpus_dir():
    return CORPUS_DIR


def _slot(op8, subop=0, rd=0, rs0=0, rs1=0, pred=0, bflags=0):
    word = (op8 & 0xFF)
    word |= (subop & 0xF) << 8
    word |= (rd & 0xF) << 12
    word |= (rs0 & 0xF) << 16
    word |= (rs1 & 0xF) << 20
    word |= (pred & 0xF) << 24
    word |= (bflags & 0xF) << 28
    return struct.pack('<I', word)


def _slot_imm16(op8, simm16):
    # simm16 occupies bits 16..31
    word = (op8 & 0xFF) | ((simm16 & 0xFFFF) << 16)
    return struct.pack('<I', word)


def _slot_imm12(op8, rd, rs0, simm12):
    # simm12 occupies bits 20..31
    word = (op8 & 0xFF)
    word |= (rd & 0xF) << 12
    word |= (rs0 & 0xF) << 16
    word |= (simm12 & 0xFFF) << 20
    return struct.pack('<I', word)


def _bundle128(mop8, msub=0, macc=0, mvs0=0, mvs1=0, mflags=0, mbflags=0,
               tile_lhs=0, tile_rhs=0, tile_imm=0):
    """Pack a 128-bit MXU bundle. Layout matches tpu_base.sinc bundle128.

    [  7:  0] mop8
    [ 11:  8] msub
    [ 15: 12] macc
    [ 19: 16] mvs0
    [ 23: 20] mvs1
    [ 27: 24] mflags
    [ 31: 28] mbflags
    [ 43: 32] tile_lhs   (12 bits)
    [ 55: 44] tile_rhs   (12 bits)
    [ 63: 56] reserved
    [ 95: 64] tile_imm   (32 bits)
    [127: 96] reserved
    """
    lo = (mop8 & 0xFF)
    lo |= (msub & 0xF) << 8
    lo |= (macc & 0xF) << 12
    lo |= (mvs0 & 0xF) << 16
    lo |= (mvs1 & 0xF) << 20
    lo |= (mflags & 0xF) << 24
    lo |= (mbflags & 0xF) << 28
    mid = (tile_lhs & 0xFFF)
    mid |= (tile_rhs & 0xFFF) << 12
    # bits 56..63 reserved (left zero)
    hi = (tile_imm & 0xFFFFFFFF)
    # bits 96..127 reserved (left zero)
    return struct.pack('<IIII', lo, mid, hi, 0)


@pytest.fixture
def synthetic_tpu_blob(tmp_path):
    """Generate a tiny synthetic TPU code blob exercising every M1 + M2
    placeholder opcode at least once.

    M1 mnemonics: nop, halt, bundle_start, bundle_end, scalar_add,
    scalar_sub, scalar_mov, branch_unconditional, branch_conditional,
    sync, wait, scalar_load, scalar_store.

    M2 mnemonics: vpu_add, vpu_sub, vpu_mul, vpu_load, vpu_store,
    vpu_bcast, vpu_reduce, vpu_cmp.

    Every slot is 4 bytes little-endian; field layout matches
    docs/ENCODING.md.
    """
    blob = b''
    # M1
    blob += _slot(0x00)                                # nop
    blob += _slot(0x02)                                # bundle_start
    blob += _slot(0x04, subop=0, rd=3, rs0=1, rs1=2)   # scalar_add s3, s1, s2
    blob += _slot(0x04, subop=1, rd=3, rs0=1, rs1=2)   # scalar_sub
    blob += _slot(0x06, rd=2, rs0=1)                   # scalar_mov s2, s1
    blob += _slot(0x03)                                # bundle_end
    blob += _slot_imm12(0x07, rd=4, rs0=1, simm12=8)   # scalar_load s4, [s1, 8]
    blob += _slot_imm12(0x08, rd=4, rs0=1, simm12=8)   # scalar_store s4, [s1, 8]
    blob += _slot_imm16(0x09, simm16=4)                # branch_unconditional pc+16
    blob += _slot(0x0A, subop=0)                       # branch_conditional p0, ...
    blob += _slot(0x0B)                                # sync
    blob += _slot(0x0C, subop=3)                       # wait 3
    # M2 (VPU)
    blob += _slot(0x20, subop=0, rd=4, rs0=1, rs1=2)   # vpu_add  v4, v1, v2
    blob += _slot(0x20, subop=1, rd=4, rs0=1, rs1=2)   # vpu_sub  v4, v1, v2
    blob += _slot(0x21, subop=0, rd=5, rs0=1, rs1=2)   # vpu_mul  v5, v1, v2
    blob += _slot_imm12(0x22, rd=6, rs0=3, simm12=16)  # vpu_load v6, [s3, 16]
    blob += _slot_imm12(0x23, rd=6, rs0=3, simm12=16)  # vpu_store v6, [s3, 16]
    blob += _slot(0x24, subop=0, rd=7, rs0=2)          # vpu_bcast v7, s2
    blob += _slot(0x25, subop=0, rd=1, rs0=4)          # vpu_reduce.add s1, v4
    blob += _slot(0x26, subop=2, rs0=1, rs1=2, pred=0) # vpu_cmp.lt p0, v1, v2
    blob += _slot(0x01)                                # halt

    blob_path = tmp_path / "synthetic_m1m2.bin"
    with open(blob_path, 'wb') as f:
        f.write(blob)
    return str(blob_path)


@pytest.fixture
def synthetic_mxu_blob(tmp_path):
    """Generate a synthetic 128-bit-bundle TPU code blob exercising the M3
    MXU opcodes 0x30..0x3F.

    Note: this blob is decoded by `walk_slots` in `decode_coverage.py`,
    which walks 32 bits at a time. The leading 32 bits of each 128-bit
    bundle carry the `mop8` field at bits [7:0], so coverage will see
    each bundle's opcode in the first slot and then three "filler"
    slots of zero / descriptor bits behind it. That's fine for the
    coverage check; precise bundle-level decode requires the SLEIGH
    disassembler, not the Python walker.
    """
    blob = b''
    blob += _bundle128(0x30, msub=0x0, macc=0, mvs0=1, mvs1=2)        # mxu_matmul.bf16
    blob += _bundle128(0x31, mvs0=3, tile_lhs=0x12, tile_imm=0x40)    # mxu_load_lhs
    blob += _bundle128(0x32, mvs1=4, tile_rhs=0x34, tile_imm=0x80)    # mxu_load_rhs
    blob += _bundle128(0x33, macc=1, mvs0=5, tile_imm=0x100)          # mxu_store_acc
    blob += _bundle128(0x34, macc=2)                                  # mxu_zero_acc
    blob += _bundle128(0x35, msub=0x0, macc=0, mvs0=1, mvs1=2)        # mxu_mul_add.bf16
    blob += _bundle128(0x36, mvs0=1, mvs1=2)                          # mxu_transpose
    blob += _bundle128(0x37, msub=0x0, macc=0)                        # mxu_relu
    blob += _bundle128(0x38, msub=0x1, macc=0)                        # mxu_activation.gelu
    blob += _bundle128(0x39, macc=3)                                  # mxu_drain_acc
    blob += _bundle128(0x3A, macc=0, tile_lhs=1, tile_rhs=2, tile_imm=0x200)  # mxu_load_tile
    blob += _bundle128(0x3B, tile_lhs=7, tile_imm=0xDEADBEEF)         # mxu_descriptor
    blob += _bundle128(0x3C, msub=0x0, macc=0, mvs0=1, mvs1=2)        # mxu_matmul_fp8

    blob_path = tmp_path / "synthetic_mxu.bin"
    with open(blob_path, 'wb') as f:
        f.write(blob)
    return str(blob_path)
