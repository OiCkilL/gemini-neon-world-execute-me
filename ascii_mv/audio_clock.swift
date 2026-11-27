// ============================================================================
// audio_clock.swift — macOS 原生 AVAudioPlayer 精确音频时钟与播控程序
// 协议：
//   stdin  -> PLAY | PAUSE | SEEK <sec> | VOL <0..1> | QUIT
//   stdout -> READY <duration> | T <currentTime> <isPlaying> | END | ERR <msg>
// ============================================================================

import Foundation
import AVFoundation

final class ClockController: NSObject, AVAudioPlayerDelegate {
    let player: AVAudioPlayer
    var finished = false

    init(url: URL) throws {
        self.player = try AVAudioPlayer(contentsOf: url)
        super.init()
        self.player.delegate = self
        self.player.prepareToPlay()
    }

    func audioPlayerDidFinishPlaying(_ player: AVAudioPlayer, successfully flag: Bool) {
        finished = true
        print("END")
        fflush(stdout)
    }
}

let args = CommandLine.arguments
guard args.count >= 2 else {
    fputs("Usage: audio_clock <audio_file_path>\n", stderr)
    exit(2)
}

let audioURL = URL(fileURLWithPath: args[1])
let controller: ClockController
do {
    controller = try ClockController(url: audioURL)
} catch {
    print("ERR \(error.localizedDescription)")
    fflush(stdout)
    exit(1)
}

print(String(format: "READY %.4f", controller.player.duration))
fflush(stdout)

// 后台线程读取 stdin 控制指令，投递到主队列执行（AVAudioPlayer 需线程一致）
DispatchQueue.global(qos: .userInteractive).async {
    while let line = readLine() {
        let trimmed = line.trimmingCharacters(in: .whitespacesAndNewlines)
        if trimmed.isEmpty { continue }
        let parts = trimmed.split(separator: " ", maxSplits: 1)
        let cmd = String(parts[0]).uppercased()
        let arg = parts.count > 1 ? String(parts[1]) : ""

        DispatchQueue.main.async {
            switch cmd {
            case "PLAY":
                controller.finished = false
                controller.player.play()
            case "PAUSE":
                controller.player.pause()
            case "SEEK":
                if let target = Double(arg) {
                    let clamped = max(0.0, min(controller.player.duration - 0.05, target))
                    controller.player.currentTime = clamped
                    controller.finished = false
                    print(String(format: "T %.4f %d", controller.player.currentTime, controller.player.isPlaying ? 1 : 0))
                    fflush(stdout)
                }
            case "VOL":
                if let v = Float(arg) {
                    controller.player.volume = max(0.0, min(1.0, v))
                }
            case "QUIT":
                controller.player.stop()
                exit(0)
            default:
                break
            }
        }
    }
    DispatchQueue.main.async {
        controller.player.stop()
        exit(0)
    }
}

// 40Hz 周期汇报精准音频时钟给 Python 终端渲染器
let timer = Timer(timeInterval: 0.025, repeats: true) { _ in
    if !controller.finished {
        let playingFlag = controller.player.isPlaying ? 1 : 0
        print(String(format: "T %.4f %d", controller.player.currentTime, playingFlag))
        fflush(stdout)
    }
}
RunLoop.main.add(timer, forMode: .common)
RunLoop.main.run()
