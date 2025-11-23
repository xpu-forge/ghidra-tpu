package tpu;

import java.util.ArrayList;
import java.util.Collection;
import java.util.List;

import ghidra.app.util.bin.ByteProvider;
import ghidra.app.util.opinion.LoadSpec;
import ghidra.app.util.opinion.RawBinaryLoader;

/**
 * Placeholder loader for Google TPU binaries.
 *
 * TPU object formats are not publicly documented. libtpu emits opaque blobs
 * inside XLA artifacts, and there is no equivalent of the EM_CUDA / EM_AMDGPU
 * / EM_INTELGT ELF machine codes for TPU. Until a target container format is
 * identified, users should import as a raw binary with the appropriate
 * TPU:LE:64:&lt;variant&gt; language manually.
 *
 * This subclass exists so the extension registers a TPU-aware loader entry
 * point; today it offers no opinions beyond the base raw-binary loader.
 */
public class TpuLoader extends RawBinaryLoader {

    @Override
    public String getName() {
        return "Google TPU (raw)";
    }

    @Override
    public Collection<LoadSpec> findSupportedLoadSpecs(ByteProvider provider) {
        List<LoadSpec> specs = new ArrayList<>();
        return specs;
    }
}
