import AVFoundation
import SwiftUI
import Accelerate

@MainActor
final class LevelMeter: ObservableObject {
    @Published private(set) var level: CGFloat = 0
    @Published private(set) var unavailable = false
    private var engine: AVAudioEngine?
    private var token = UUID()

    func start() {
        stop()
        unavailable = false
        let current = token
        Task {
            let allowed = await AVAudioApplication.requestRecordPermission()
            guard token == current else { return }
            guard allowed else { unavailable = true; return }
            let audio = AVAudioSession.sharedInstance()
            do {
                try audio.setCategory(.playAndRecord, mode: .default, options: [.defaultToSpeaker])
                try audio.setAllowHapticsAndSystemSoundsDuringRecording(true)
                try audio.setActive(true)
                let graph = AVAudioEngine()
                let node = graph.inputNode
                let format = node.outputFormat(forBus: 0)
                guard format.channelCount > 0, format.sampleRate > 0 else {
                    unavailable = true
                    try? audio.setActive(false, options: .notifyOthersOnDeactivation)
                    return
                }
                engine = graph
                node.installTap(onBus: 0, bufferSize: 1024, format: format,
                                block: Self.tap { [weak self] value in
                    Task { @MainActor in
                        guard let self, self.token == current else { return }
                        self.level += (value - self.level) * (value > self.level ? 0.6 : 0.18)
                    }
                })
                try graph.start()
            } catch {
                stop()
                try? audio.setActive(false, options: .notifyOthersOnDeactivation)
                unavailable = true
            }
        }
    }

    nonisolated private static func tap(_ receive: @escaping @Sendable (CGFloat) -> Void) -> AVAudioNodeTapBlock {
        { buffer, _ in
            guard let data = buffer.floatChannelData?[0], buffer.frameLength > 0 else { return }
            var rms: Float = 0
            vDSP_rmsqv(data, 1, &rms, vDSP_Length(buffer.frameLength))
            let db = 20 * log10f(max(rms, 0.00001))
            receive(CGFloat(min(1, max(0, (db + 52) / 42))))
        }
    }

    func stop() {
        token = UUID()
        level = 0
        guard let graph = engine else { return }
        graph.inputNode.removeTap(onBus: 0)
        graph.stop()
        engine = nil
        try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
    }
}

struct WaveGlyph: View {
    @ObservedObject var meter: LevelMeter
    var active: Bool
    @Environment(\.accessibilityReduceMotion) private var reduced
    let sizes: [CGFloat] = [9,20,35,23,44,29,15,24,9]
    var body: some View {
        TimelineView(.animation(minimumInterval: active ? 1.0/30 : 1.0/12, paused: reduced)) { clock in
            let t = clock.date.timeIntervalSinceReferenceDate
            HStack(spacing: 4) {
                ForEach(sizes.indices, id: \.self) { i in
                    let drift = reduced ? 1 : 0.94 + 0.1 * sin(t * 0.85 + Double(i) * 0.8)
                    let energy = reduced ? 1 : 0.83 + 0.28 * sin(t * 8 + Double(i))
                    let gain = active ? 0.37 + meter.level * CGFloat(energy * 1.18) : CGFloat(drift)
                    Capsule().frame(width: 4, height: max(4, sizes[i] * gain))
                }
            }.frame(height: 68)
        }
        .foregroundStyle(.primary.opacity(0.78))
    }
}
