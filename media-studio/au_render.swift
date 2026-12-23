import AVFoundation
import AudioToolbox
import Foundation

func fourCC(_ s: String) -> OSType {
    var res: OSType = 0
    for b in s.utf8.prefix(4) {
        res = (res << 8) | OSType(b)
    }
    return res
}

func renderAU(typeStr: String, subStr: String, mfgStr: String, inPath: String, outPath: String, paramTweaks: [(String, Float)]) throws {
    let desc = AudioComponentDescription(
        componentType: fourCC(typeStr),
        componentSubType: fourCC(subStr),
        componentManufacturer: fourCC(mfgStr),
        componentFlags: 0,
        componentFlagsMask: 0
    )

    let inURL = URL(fileURLWithPath: inPath)
    let inFile = try AVAudioFile(forReading: inURL)
    let format = inFile.processingFormat
    let totalFrames = AVAudioFrameCount(inFile.length)

    let engine = AVAudioEngine()
    let player = AVAudioPlayerNode()
    engine.attach(player)

    let sema = DispatchSemaphore(value: 0)
    var loadedUnit: AVAudioUnit?
    var loadErr: Error?

    AVAudioUnit.instantiate(with: desc, options: []) { unit, err in
        loadedUnit = unit
        loadErr = err
        sema.signal()
    }
    sema.wait()

    if let err = loadErr { throw err }
    guard let au = loadedUnit else {
        throw NSError(domain: "AURender", code: 1, userInfo: [NSLocalizedDescriptionKey: "Failed to instantiate AU \(subStr)"])
    }

    engine.attach(au)
    engine.connect(player, to: au, format: format)
    engine.connect(au, to: engine.mainMixerNode, format: format)

    if let tree = au.auAudioUnit.parameterTree {
        for (ident, val) in paramTweaks {
            if let p = tree.allParameters.first(where: { $0.identifier == ident || $0.displayName == ident }) {
                p.value = val
            }
        }
    }

    try engine.enableManualRenderingMode(.offline, format: format, maximumFrameCount: 4096)
    try engine.start()

    player.scheduleFile(inFile, at: nil, completionHandler: nil)
    player.play()

    let outURL = URL(fileURLWithPath: outPath)
    if FileManager.default.fileExists(atPath: outURL.path) {
        try FileManager.default.removeItem(at: outURL)
    }
    let outFile = try AVAudioFile(forWriting: outURL, settings: inFile.fileFormat.settings)

    let buf = AVAudioPCMBuffer(pcmFormat: engine.manualRenderingFormat, frameCapacity: 4096)!
    var rendered: AVAudioFrameCount = 0
    // Add 3s tail for echo/reverb decay
    let targetFrames = totalFrames + AVAudioFrameCount(format.sampleRate * 3.0)

    while rendered < targetFrames {
        let framesToRender = min(4096, targetFrames - rendered)
        let status = try engine.renderOffline(framesToRender, to: buf)
        switch status {
        case .success:
            try outFile.write(from: buf)
            rendered += buf.frameLength
        case .insufficientDataFromInputNode:
            rendered = targetFrames
        case .cannotDoInCurrentContext:
            Thread.sleep(forTimeInterval: 0.005)
        case .error:
            throw NSError(domain: "AURender", code: 2, userInfo: [NSLocalizedDescriptionKey: "Offline render error"])
        @unknown default:
            break
        }
    }
    engine.stop()
    print("Rendered \(outPath) (\(Double(rendered) / format.sampleRate)s)")
}

let musicDir = "/Users/evanbeechem/Projects/9_Very-Good/media-studio/music"
do {
    try renderAU(
        typeStr: "aufx", subStr: "TECO", mfgStr: "VGYI",
        inPath: "\(musicDir)/tape_echo_dry.wav",
        outPath: "\(musicDir)/tape_echo_wet.wav",
        paramTweaks: [
            ("ECHO_VOL", 0.58),
            ("FEEDBACK", 0.45),
            ("CHORUS_ON", 1.0),
            ("CHORUS_DEPTH", 0.35),
            ("REVERB_VOL", 0.36),
            ("HEAD_COUNT", 4.0)
        ]
    )
    try renderAU(
        typeStr: "aufx", subStr: "PhDr", mfgStr: "VGYI",
        inPath: "\(musicDir)/phosphor_drift_dry.wav",
        outPath: "\(musicDir)/phosphor_drift_wet.wav",
        paramTweaks: [
            ("modDepth", 0.42),
            ("flowDrift", 0.55),
            ("morphSpeed", 0.45),
            ("stereoBlend", 0.28)
        ]
    )
    try renderAU(
        typeStr: "aumf", subStr: "COSR", mfgStr: "VGYI",
        inPath: "\(musicDir)/cosmic_rays_dry.wav",
        outPath: "\(musicDir)/cosmic_rays_wet.wav",
        paramTweaks: [
            ("MIX", 0.52),
            ("MASTER_WET_VOL", 1.0),
            ("PITCH", 12.0),
            ("SPRAY", 0.35),
            ("SPREAD", 0.65)
        ]
    )
} catch {
    fputs("Error: \(error)\n", stderr)
    exit(1)
}
