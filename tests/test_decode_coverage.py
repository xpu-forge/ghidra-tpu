"""Tests for the decode coverage analysis tool."""

import csv
import os
import struct
import sys
from pathlib import Path

import pytest

TEST_DIR = Path(__file__).resolve().parent
PROJECT_DIR = TEST_DIR.parent
SCRIPTS_DIR = PROJECT_DIR / "scripts"

# Add scripts dir to path so we can import modules
sys.path.insert(0, str(SCRIPTS_DIR))
from decode_coverage import load_opcode_table, walk_slots, analyze_file  # noqa: E402


class TestOpcodeTable:
    """Verify opcode table loading from docs/opcodes.csv."""

    def test_opcode_table_loads(self):
        csv_path = PROJECT_DIR / "docs" / "opcodes.csv"
        table = load_opcode_table(str(csv_path))
        assert len(table) > 0, "Opcode table should not be empty"

    def test_opcode_table_has_m1_ops(self):
        csv_path = PROJECT_DIR / "docs" / "opcodes.csv"
        table = load_opcode_table(str(csv_path))
        # M1 placeholder opcodes
        assert 0x00 in table, "nop should be in table"
        assert 0x01 in table, "halt should be in table"
        assert 0x04 in table, "scalar_add should be in table"
        assert 0x09 in table, "branch_unconditional should be in table"
        assert 0x0B in table, "sync should be in table"

    def test_opcode_table_has_m2_vpu_ops(self):
        csv_path = PROJECT_DIR / "docs" / "opcodes.csv"
        table = load_opcode_table(str(csv_path))
        # M2 placeholder VPU opcodes
        assert 0x20 in table, "vpu_add should be in table"
        assert 0x21 in table, "vpu_mul should be in table"
        assert 0x22 in table, "vpu_load should be in table"
        assert 0x23 in table, "vpu_store should be in table"
        assert 0x24 in table, "vpu_bcast should be in table"
        assert 0x25 in table, "vpu_reduce should be in table"
        assert 0x26 in table, "vpu_cmp should be in table"

    def test_opcode_table_has_m3_mxu_ops(self):
        csv_path = PROJECT_DIR / "docs" / "opcodes.csv"
        table = load_opcode_table(str(csv_path))
        # M3 placeholder MXU opcodes (128-bit bundle token)
        assert 0x30 in table, "mxu_matmul should be in table"
        assert 0x31 in table, "mxu_load_lhs should be in table"
        assert 0x32 in table, "mxu_load_rhs should be in table"
        assert 0x33 in table, "mxu_store_acc should be in table"
        assert 0x34 in table, "mxu_zero_acc should be in table"
        assert 0x35 in table, "mxu_mul_add should be in table"
        assert 0x36 in table, "mxu_transpose should be in table"
        assert 0x37 in table, "mxu_relu should be in table"
        assert 0x38 in table, "mxu_activation should be in table"
        assert 0x39 in table, "mxu_drain_acc should be in table"
        assert 0x3A in table, "mxu_load_tile should be in table"
        assert 0x3B in table, "mxu_descriptor should be in table"
        assert 0x3C in table, "mxu_matmul_fp8 should be in table"
        assert 0x3F in table, "unk_bundle128 should be in table"

    def test_nonexistent_csv_returns_empty(self):
        table = load_opcode_table('/nonexistent/path.csv')
        assert table == {}


class TestSlotWalking:
    """Test 32-bit slot walking logic."""

    def test_single_slot(self):
        data = struct.pack('<I', 0x12345678)
        slots = list(walk_slots(data))
        assert len(slots) == 1
        pos, word, op8 = slots[0]
        assert pos == 0
        assert word == 0x12345678
        assert op8 == 0x78

    def test_multiple_slots(self):
        data = struct.pack('<III', 0x00, 0x01, 0x04)
        slots = list(walk_slots(data))
        assert len(slots) == 3
        assert [op8 for _, _, op8 in slots] == [0x00, 0x01, 0x04]

    def test_partial_trailing_bytes_ignored(self):
        # 5 bytes is one full slot + 1 stray byte; the stray byte is dropped
        data = struct.pack('<I', 0x00) + b'\x99'
        slots = list(walk_slots(data))
        assert len(slots) == 1


class TestSyntheticBlobCoverage:
    """Test decode coverage on the synthetic M1 blob."""

    def test_synthetic_blob_full_coverage(self, synthetic_tpu_blob):
        csv_path = PROJECT_DIR / "docs" / "opcodes.csv"
        table = load_opcode_table(str(csv_path))
        result = analyze_file(synthetic_tpu_blob, table)
        assert result is not None
        name, total, decoded, unknown = result
        assert total > 0
        # Every slot in the synthetic blob uses an M1 opcode from
        # docs/opcodes.csv, so coverage should be 100%.
        rate = 100.0 * decoded / total
        assert rate == pytest.approx(100.0), (
            f"synthetic blob decode rate {rate:.1f}% (unknown bytes: "
            f"{[hex(b) for b in sorted(unknown)]})"
        )


class TestMxuBundleCoverage:
    """Smoke-test the M3 128-bit MXU bundle blob.

    The Python `walk_slots` reader walks 32 bits at a time and so sees
    each 128-bit bundle as four 32-bit slots: one carrying the opcode
    (`mop8` in [7:0]) plus three carrying descriptor / immediate /
    reserved bits. We only assert the opcode-bearing slots decode; the
    descriptor slots contain arbitrary tile / immediate bits and are
    expected to fall through to the unknown bucket. Real bundle-level
    coverage comes from the SLEIGH disassembler downstream.
    """

    def test_mxu_blob_opcode_slots_decode(self, synthetic_mxu_blob):
        csv_path = PROJECT_DIR / "docs" / "opcodes.csv"
        table = load_opcode_table(str(csv_path))
        with open(synthetic_mxu_blob, 'rb') as f:
            data = f.read()
        # Every 16-byte bundle starts with a slot whose op8 is the MXU
        # opcode. Pull just those leading slots out and check they all
        # appear in the table.
        leading_op8 = []
        for offset in range(0, len(data), 16):
            slot = data[offset:offset + 4]
            if len(slot) == 4:
                leading_op8.append(slot[0])
        assert len(leading_op8) > 0
        for op in leading_op8:
            assert op in table, (
                f"MXU opcode 0x{op:02x} missing from opcode table"
            )
