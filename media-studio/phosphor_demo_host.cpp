#include "PluginProcessor.h"
#include "PluginEditor.h"
#include <juce_audio_formats/juce_audio_formats.h>
#include <juce_gui_basics/juce_gui_basics.h>

class DemoAudioThread : public juce::Thread {
public:
    DemoAudioThread(PhosphorDriftProcessor& p, const juce::File& wavFile)
        : juce::Thread("PhosphorDemoAudio"), proc(p) {
        juce::AudioFormatManager fm;
        fm.registerBasicFormats();
        if (auto r = std::unique_ptr<juce::AudioFormatReader>(fm.createReaderFor(wavFile))) {
            sr = r->sampleRate;
            buf.setSize(2, (int)r->lengthInSamples);
            r->read(&buf, 0, (int)r->lengthInSamples, 0, true, true);
        }
        proc.setPlayConfigDetails(2, 2, sr, 512);
        proc.prepareToPlay(sr, 512);
    }

    void run() override {
        const int total = buf.getNumSamples();
        if (total <= 0) return;
        int pos = 0;
        juce::MidiBuffer midi;
        juce::AudioBuffer<float> block(2, 512);
        const double blockMs = (512.0 / sr) * 1000.0;
        while (!threadShouldExit()) {
            for (int ch = 0; ch < 2; ++ch) {
                for (int i = 0; i < 512; ++i) {
                    block.setSample(ch, i, buf.getSample(ch, (pos + i) % total));
                }
            }
            pos = (pos + 512) % total;
            proc.processBlock(block, midi);
            wait((int)std::round(blockMs));
        }
    }

private:
    PhosphorDriftProcessor& proc;
    juce::AudioBuffer<float> buf;
    double sr = 48000.0;
};

class DemoWindow : public juce::DocumentWindow {
public:
    DemoWindow(PhosphorDriftProcessor& p)
        : DocumentWindow("Phosphor Drift", juce::Colour(0xff14181e), DocumentWindow::allButtons) {
        setUsingNativeTitleBar(true);
        setContentOwned(p.createEditor(), true);
        setTopLeftPosition(80, 60);
        setVisible(true);
    }
    void closeButtonPressed() override {
        juce::JUCEApplication::getInstance()->systemRequestedQuit();
    }
};

class PhosphorDemoApp : public juce::JUCEApplication {
public:
    const juce::String getApplicationName() override { return "Phosphor Drift"; }
    const juce::String getApplicationVersion() override { return "1.0"; }
    void initialise(const juce::String& cmdLine) override {
        juce::File wav = cmdLine.isNotEmpty()
            ? juce::File(cmdLine.unquoted())
            : juce::File("/Users/evanbeechem/Projects/9_Very-Good/media-studio/music/phosphor_drift_dry.wav");
        proc = std::make_unique<PhosphorDriftProcessor>();
        audioThread = std::make_unique<DemoAudioThread>(*proc, wav);
        win = std::make_unique<DemoWindow>(*proc);
        audioThread->startThread();
    }
    void shutdown() override {
        if (audioThread) audioThread->stopThread(1000);
        win.reset();
        audioThread.reset();
        proc.reset();
    }
private:
    std::unique_ptr<PhosphorDriftProcessor> proc;
    std::unique_ptr<DemoAudioThread> audioThread;
    std::unique_ptr<DemoWindow> win;
};

START_JUCE_APPLICATION(PhosphorDemoApp)
