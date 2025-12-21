"""Pytest fixtures for ghidra-tpu tests."""

import os
import struct
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
GHIDRA_INSTALL_DIR = Path(os.environ.get(
    "GHIDRA_INSTALL_DIR",
    "/opt/ghidra_12.0.4_PUBLIC",
))
CORPUS_DIR = REPO_ROOT / "tests" / "corpus"


@pytest.fixture(scope="session")
def ghidra_install_dir():
    if not (GHIDRA_INSTALL_DIR / "support" / "sleigh").exists():
        pytest.skip(f"Ghidra not at {GHIDRA_INSTALL_DIR}")
    return GHIDRA_INSTALL_DIR


@pytest.fixture(scope="session")
def sleigh_languages_dir():
    return REPO_ROOT / "data" / "languages"


@pytest.fixture
def corpus_dir():
    return CORPUS_DIR


@pytest.fixture
def synthetic_tpu_blob(tmp_path):
    """Generate a tiny synthetic TPU code blob using the M1 placeholder
    opcodes.

    The blob exercises every M1 constructor at least once:
      nop, halt, bundle_start, bundle_end, scalar_add, scalar_sub,
      scalar_mov, branch_unconditional, sync, wait, scalar_load,
      scalar_store, branch_conditional.

    Every slot is 4 bytes little-endian; field layout matches
    docs/ENCODING.md.
    """
    def slot(op8, subop=0, rd=0, rs0=0, rs1=0, pred=0, bflags=0):
        word = (op8 & 0xFF)
        word |= (subop & 0xF) << 8
        word |= (rd & 0xF) << 12
        word |= (rs0 & 0xF) << 16
        word |= (rs1 & 0xF) << 20
        word |= (pred & 0xF) << 24
        word |= (bflags & 0xF) << 28
        return struct.pack('<I', word)

    def slot_imm16(op8, simm16):
        # simm16 occupies bits 16..31
        word = (op8 & 0xFF) | ((simm16 & 0xFFFF) << 16)
        return struct.pack('<I', word)

    def slot_imm12(op8, rd, rs0, simm12):
        # simm12 occupies bits 20..31
        word = (op8 & 0xFF)
        word |= (rd & 0xF) << 12
        word |= (rs0 & 0xF) << 16
        word |= (simm12 & 0xFFF) << 20
        return struct.pack('<I', word)

    blob = b''
    blob += slot(0x00)                                # nop
    blob += slot(0x02)                                # bundle_start
    blob += slot(0x04, subop=0, rd=3, rs0=1, rs1=2)   # scalar_add s3, s1, s2
    blob += slot(0x04, subop=1, rd=3, rs0=1, rs1=2)   # scalar_sub
    blob += slot(0x06, rd=2, rs0=1)                   # scalar_mov s2, s1
    blob += slot(0x03)                                # bundle_end
    blob += slot_imm12(0x07, rd=4, rs0=1, simm12=8)   # scalar_load s4, [s1, 8]
    blob += slot_imm12(0x08, rd=4, rs0=1, simm12=8)   # scalar_store s4, [s1, 8]
    blob += slot_imm16(0x09, simm16=4)                # branch_unconditional pc+16
    blob += slot(0x0A, subop=0)                       # branch_conditional p0, ...
    blob += slot(0x0B)                                # sync
    blob += slot(0x0C, subop=3)                       # wait 3
    blob += slot(0x01)                                # halt

    blob_path = tmp_path / "synthetic_m1.bin"
    with open(blob_path, 'wb') as f:
        f.write(blob)
    return str(blob_path)
