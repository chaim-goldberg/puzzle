// Runs use() from Use.swift on the two cases in job.json and reports through the exit code (see run_one.py).
import Foundation

struct Case: Decodable {
    let input: String
    let expected: String
    let tolerance: Double?

    func matches(_ got: String) -> Bool {
        guard let tolerance else { return got == expected.trimmingCharacters(in: .whitespacesAndNewlines) }
        guard let a = Double(got), let b = Double(expected), a.isFinite else { return false }
        return abs(a - b) <= tolerance
    }
}

struct Job: Decodable {
    let cases: [Case]
}

func finish(_ code: Int32, _ line: String) -> Never {
    print("prove: " + line.replacingOccurrences(of: "\n", with: " "))
    fflush(stdout)
    _exit(code)
}

let job = try JSONDecoder().decode(Job.self, from: Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])))
for (number, one) in job.cases.enumerated() {
    let got: String
    do {
        got = try await use(one.input).trimmingCharacters(in: .whitespacesAndNewlines)
    } catch {
        finish(44, "case \(number + 1): \(type(of: error)): \(error)")
    }
    if !one.matches(got) {
        finish(43, "case \(number + 1): expected '\(one.expected.prefix(100))', got '\(got.prefix(100))'")
    }
}
finish(42, "both cases match")
