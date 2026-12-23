#include "PluginProcessor.h"
#include <juce_audio_formats/juce_audio_formats.h>
#include <iostream>
#include <string>

static void setParam(juce::AudioProcessor& proc, const juce::String& nameOrId, float plainVal) {
    for (auto* p : proc.getParameters()) {
        if (auto* ranged = dynamic_cast<juce::RangedAudioParameter*>(p)) {
            if (ranged->paramID == nameOrId || ranged->getName(64) == nameOrId) {
                ranged->setValueNotifyingHost(ranged->convertTo0to1(plainVal));
                return;
            }
        }
    }
}

int main(int argc, char* argv[]) {
    if (argc < 3) {
        std::cerr << "Usage: render_dsp <in.wav> <out.wav>\n";
        return 1;
    }
    juce::ScopedJuceInitialiser_GUI juceInit;

    juce::File inFile(argv[1]);
    juce::File outFile(argv[2]);
    if (outFile.existsAsFile()) outFile.deleteFile();

    juce::AudioFormatManager fm;
    fm.registerBasicFormats();
    std::unique_ptr<juce::AudioFormatReader> reader(fm.createReaderFor(inFile));
    if (!reader) {
        std::cerr << "Failed to read " << argv[1] << "\n";
        return 1;
    }

    const double sr = reader->sampleRate;
    const int blockSize = 512;
    const int totalSamples = (int)reader->lengthInSamples;
    const int tailSamples = (int)(sr * 3.0);

    juce::AudioBuffer<float> inputBuf(2, totalSamples);
    reader->read(&inputBuf, 0, totalSamples, 0, true, true);

#if defined(PLUGIN_TAPE_ECHO)
    TapeEchoAudioProcessor proc;
#elif defined(PLUGIN_PHOSPHOR_DRIFT)
    PhosphorDriftProcessor proc;
#elif defined(PLUGIN_COSMIC_RAYS)
    CosmicRaysAudioProcessor proc;
#endif

    proc.setPlayConfigDetails(2, 2, sr, blockSize);
    proc.prepareToPlay(sr, blockSize);

    juce::AudioBuffer<float> outBuf(2, totalSamples + tailSamples);
    outBuf.clear();

    juce::MidiBuffer midi;
    juce::AudioBuffer<float> block(2, blockSize);

    for (int pos = 0; pos < totalSamples + tailSamples; pos += blockSize) {
        const int n = std::min(blockSize, (totalSamples + tailSamples) - pos);
        block.setSize(2, n, false, false, true);
        block.clear();
        if (pos < totalSamples) {
            const int copyN = std::min(n, totalSamples - pos);
            for (int ch = 0; ch < 2; ++ch)
                block.copyFrom(ch, 0, inputBuf, ch, pos, copyN);
        }

        const float progress = (float)pos / (float)std::max(1, totalSamples);
#if defined(PLUGIN_TAPE_ECHO)
        // Musical Tape Echo showcase: clean intro -> warm multi-head echo + chorus + reverb -> speed & age swell
        setParam(proc, "LINE_VOL", 1.0f);
        setParam(proc, "ECHO_VOL", progress < 0.12f ? 0.15f : 0.62f);
        setParam(proc, "FEEDBACK", 0.35f + 0.25f * std::sin(progress * 3.14159f));
        setParam(proc, "HEAD_COUNT", progress > 0.45f ? 5.0f : 3.0f);
        setParam(proc, "CHORUS_ON", progress > 0.2f ? 1.0f : 0.0f);
        setParam(proc, "CHORUS_DEPTH", 0.38f);
        setParam(proc, "REVERB_VOL", 0.35f);
        setParam(proc, "MOTOR_SPEED", 1.0f + 0.18f * std::sin(progress * 6.28318f));
        setParam(proc, "SOUND_AGE", 0.35f + 0.35f * progress);
#elif defined(PLUGIN_PHOSPHOR_DRIFT)
        // Musical Phosphor Drift showcase: harmonic audio modulation & drift
        setParam(proc, "modDepth", 0.30f + 0.35f * progress);
        setParam(proc, "flowDrift", 0.45f + 0.35f * std::sin(progress * 4.5f));
        setParam(proc, "morphSpeed", 0.42f);
        setParam(proc, "stereoBlend", 0.22f + 0.25f * progress);
        setParam(proc, "tapeDrift", 1.0f);
#elif defined(PLUGIN_COSMIC_RAYS)
        // Musical Cosmic Rays showcase: shimmering octave-up & fifth granular cloud + reverb
        setParam(proc, "MIX", 0.25f + 0.45f * std::sin(progress * 2.5f));
        setParam(proc, "PITCH", progress > 0.5f ? 12.0f : 7.0f);
        setParam(proc, "SPRAY", 0.35f);
        setParam(proc, "SPREAD", 0.72f);
        setParam(proc, "MASTER_WET_VOL", 1.05f);
#endif

        proc.processBlock(block, midi);
        for (int ch = 0; ch < 2; ++ch)
            outBuf.copyFrom(ch, pos, block, ch, 0, n);
    }

    // Soft-limit peak to -0.8 dBFS for clean broadcast master
    float peak = outBuf.getMagnitude(0, outBuf.getNumSamples());
    if (peak > 0.91f)
        outBuf.applyGain(0.91f / peak);

    juce::WavAudioFormat wav;
    std::unique_ptr<juce::FileOutputStream> fos(outFile.createOutputStream());
    if (!fos) return 1;
    std::unique_ptr<juce::AudioFormatWriter> writer(wav.createWriterFor(fos.get(), sr, 2, 24, {}, 0));
    if (!writer) return 1;
    fos.release();
    writer->writeFromAudioSampleBuffer(outBuf, 0, outBuf.getNumSamples());
    std::cout << "Rendered " << argv[2] << " (" << (double)outBuf.getNumSamples() / sr << "s)\n";
    return 0;
}
