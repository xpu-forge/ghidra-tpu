"""End-to-end test: sleigh -a data/languages must compile cleanly."""

import subprocess


def test_sleigh_compiles_cleanly(ghidra_install_dir, sleigh_languages_dir):
    """Every .slaspec under data/languages compiles with zero errors.

    Warnings (e.g. "NN NOP constructors found") are tolerated; what we
    enforce here is that returncode is 0 and the final line of stdout
    confirms 4 languages successfully compiled.
    """
    result = subprocess.run(
        [str(ghidra_install_dir / "support" / "sleigh"),
         "-a", str(sleigh_languages_dir)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, (
        f"sleigh -a failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )
    assert "4 languages successfully compiled" in result.stdout, (
        f"Expected '4 languages successfully compiled' in stdout, got:\n"
        f"{result.stdout}"
    )
