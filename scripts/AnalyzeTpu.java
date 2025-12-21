// Google TPU Master Analysis Script
// Runs all TPU analysis scripts in sequence for kernel analysis.
//
// Usage: Run from Ghidra Script Manager after loading a TPU code blob.
//
// NOTE: TPU has no public reference disassembler. Output is UNVALIDATED.
//
// @category TPU
// @keybinding
// @menupath Analysis.TPU.Analyze All

import ghidra.app.script.GhidraScript;

public class AnalyzeTpu extends GhidraScript {

    @Override
    protected void run() throws Exception {
        println("=== Google TPU Analysis (UNVALIDATED scaffold) ===");
        println("Program: " + currentProgram.getName());
        println("Processor: " + currentProgram.getLanguage().getProcessor());
        println("Variant: " + currentProgram.getLanguage().getLanguageDescription().getVariant());
        println("");

        // 1. Force-disassemble at 4-byte boundaries (TPU slot is presumed 32-bit).
        println("--- Phase 1: Force Disassembly ---");
        runScript("DisassembleAll");

        // 2. Dump unknown slots so an analyst can iterate on the .sinc files.
        println("");
        println("--- Phase 2: Unknown Slot Dump ---");
        runScript("DumpUnknown");

        println("");
        println("=== TPU Analysis Complete (treat as UNVALIDATED) ===");
    }
}
