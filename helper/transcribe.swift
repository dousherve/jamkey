// Writes down what is sung in an audio file, with Apple's transcriber. Nothing leaves this Mac.
// Run as: transcribe LANGUAGE FILE -> one [start, end, "text"] per word or so, in seconds. install.sh compiles it.
import AVFoundation
import Speech

@main struct Transcribe {
    static func main() async {
        do {
            let args = CommandLine.arguments
            guard let language = await SpeechTranscriber.supportedLocale(equivalentTo: Locale(identifier: args[1])) else { throw Problem.language(args[1]) }
            let transcriber = SpeechTranscriber(locale: language, transcriptionOptions: [], reportingOptions: [], attributeOptions: [.audioTimeRange])
            // macOS downloads each language once, the first time an app needs it.
            if let missing = try await AssetInventory.assetInstallationRequest(supporting: [transcriber]) { try await missing.downloadAndInstall() }
            let printing = Task {
                for try await result in transcriber.results {
                    for run in result.text.runs {
                        guard let at = run.audioTimeRange else { continue }
                        let word = String(result.text[run.range].characters)
                        let line = try JSONSerialization.data(withJSONObject: [at.start.seconds, at.end.seconds, word])
                        print(String(decoding: line, as: UTF8.self))
                    }
                }
            }
            let analyzer = SpeechAnalyzer(modules: [transcriber])
            if let end = try await analyzer.analyzeSequence(from: AVAudioFile(forReading: URL(fileURLWithPath: args[2]))) {
                try await analyzer.finalizeAndFinish(through: end)
            } else {
                await analyzer.cancelAndFinishNow()
            }
            try await printing.value
        } catch {
            FileHandle.standardError.write(Data("\(error)\n".utf8))
            exit(1)
        }
    }

    enum Problem: Error { case language(String) }
}
