package tpu;

import ghidra.app.services.AbstractAnalyzer;
import ghidra.app.services.AnalysisPriority;
import ghidra.app.services.AnalyzerType;
import ghidra.app.util.importer.MessageLog;
import ghidra.program.model.address.AddressSetView;
import ghidra.program.model.listing.Program;
import ghidra.util.Msg;
import ghidra.util.task.TaskMonitor;

/**
 * Skeleton analyzer for Google TPU binaries.
 *
 * Intentionally minimal at this stage — the TPU ISA is proprietary across all
 * shipping generations (v4, v5e, v5p, Trillium/v6) and the SLEIGH specs in
 * data/languages/ are scaffolds. As encoding tables get filled in, this
 * analyzer should grow to cover:
 *
 *   - VLIW bundle reconstruction (TPU is statically scheduled VLIW)
 *   - MXU matmul sequence detection
 *   - Sparse-core (v5e+) recognition
 *   - DMA descriptor parsing
 *   - XLA HLO-level intrinsic annotation
 */
public class TpuAnalyzer extends AbstractAnalyzer {

    private static final String NAME = "TPU Analysis";
    private static final String DESCRIPTION =
        "Google TPU analyzer scaffold. Currently a no-op placeholder; will " +
        "grow to handle VLIW bundle layout, MXU matmul detection, and " +
        "DMA/sync annotation as the ISA is recovered.";

    public TpuAnalyzer() {
        super(NAME, DESCRIPTION, AnalyzerType.BYTE_ANALYZER);
        setDefaultEnablement(true);
        setPriority(AnalysisPriority.DISASSEMBLY.after());
        setSupportsOneTimeAnalysis();
    }

    @Override
    public boolean canAnalyze(Program program) {
        String processorName = program.getLanguage().getProcessor().toString();
        return processorName.equalsIgnoreCase("TPU");
    }

    @Override
    public boolean added(Program program, AddressSetView set,
                        TaskMonitor monitor, MessageLog log) {
        String variant = program.getLanguage().getLanguageDescription().getVariant();
        String msg = "TPU analyzer: variant=" + variant + " (scaffold — no analysis performed yet)";
        log.appendMsg(msg);
        Msg.info(this, msg);
        return true;
    }
}
