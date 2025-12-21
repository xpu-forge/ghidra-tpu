#!/usr/bin/env python3
"""Analyze opcode-low-byte frequency across raw TPU blobs.

TPU has no public container format. This script walks every input file
as a raw 32-bit little-endian slot stream, extracts the low 8 bits
(`op8` in our speculative encoding), and reports frequency tables.

Output is purely informational — placeholder opcodes are all
UNVALIDATED.

Usage:
    python3 opcode_frequency.py [tests/corpus/]
    python3 opcode_frequency.py --csv
    python3 opcode_frequency.py --top 30
"""

import argparse
import csv
import os
import struct
import sys
from collections import Counter


def load_opcode_names(project_dir):
    """Load opcode mnemonic names from docs/opcodes.csv."""
    names = {}
    csv_path = os.path.join(project_dir, 'docs', 'opcodes.csv')
    if not os.path.exists(csv_path):
        return names
    with open(csv_path, newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                opc = int(row['opcode_hex'], 16)
                names[opc] = row['mnemonic']
            except (ValueError, KeyError):
                continue
    return names


def extract_opcodes(data):
    """Walk the file as 32-bit slots and return list of low-byte opcodes."""
    opcodes = []
    for pos in range(0, len(data) - 3, 4):
        word = struct.unpack_from('<I', data, pos)[0]
        opcodes.append(word & 0xFF)
    return opcodes


def main():
    parser = argparse.ArgumentParser(
        description='Analyze opcode-low-byte frequency in TPU blobs.')
    parser.add_argument('directory', nargs='?', default='tests/corpus',
                        help='Directory containing .bin files (default: tests/corpus)')
    parser.add_argument('--csv', action='store_true', help='Output as CSV')
    parser.add_argument('--top', type=int, default=20,
                        help='Show top N most common opcodes (default: 20)')
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)

    opcode_names = load_opcode_names(project_dir)

    search_dir = args.directory
    if not os.path.isabs(search_dir):
        search_dir = os.path.join(project_dir, search_dir)

    if not os.path.isdir(search_dir):
        print(f"Note: directory not found: {search_dir} (no corpus yet)", file=sys.stderr)
        sys.exit(0)

    bin_files = sorted(f for f in os.listdir(search_dir) if f.endswith('.bin'))
    if not bin_files:
        print(f"No .bin files in {search_dir} (no corpus yet)", file=sys.stderr)
        sys.exit(0)

    overall = Counter()
    file_count = 0

    for fname in bin_files:
        filepath = os.path.join(search_dir, fname)
        try:
            with open(filepath, 'rb') as f:
                data = f.read()
        except OSError:
            continue
        opcodes = extract_opcodes(data)
        if not opcodes:
            continue
        file_count += 1
        overall.update(opcodes)

    if args.csv:
        writer = csv.writer(sys.stdout)
        writer.writerow(['opcode_hex', 'mnemonic', 'count', 'percentage'])
        total = sum(overall.values())
        for opc, count in overall.most_common():
            name = opcode_names.get(opc, '???')
            pct = 100.0 * count / total if total else 0
            writer.writerow([f'0x{opc:02X}', name, count, f'{pct:.2f}'])
        return

    total = sum(overall.values())
    print(f"Opcode Frequency Report (UNVALIDATED placeholder opcodes)")
    print(f"  Files analyzed: {file_count}")
    print(f"  Total slots: {total}")
    print(f"  Unique opcode bytes: {len(overall)}")
    print()

    print(f"Top {args.top} opcodes (overall):")
    print(f"  {'Opcode':<8s} {'Mnemonic':<22s} {'Count':>8s} {'Pct':>7s}")
    print(f"  {'-' * 48}")
    for opc, count in overall.most_common(args.top):
        name = opcode_names.get(opc, '???')
        pct = 100.0 * count / total if total else 0
        print(f"  0x{opc:02X}     {name:<22s} {count:>8d} {pct:>6.1f}%")


if __name__ == '__main__':
    main()
