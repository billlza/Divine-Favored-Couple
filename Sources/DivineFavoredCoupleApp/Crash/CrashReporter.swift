import Foundation

/// 崩溃上报服务
/// 预留接口，支持后续接入 Sentry/Crashlytics/自建服务
@MainActor
public final class CrashReporter: ObservableObject {
    public static let shared = CrashReporter()

    public enum ReporterBackend: String, CaseIterable {
        case none = "None"
        case sentry = "Sentry"
        case crashlytics = "Crashlytics"
        case custom = "Custom"
    }

    @Published public var isEnabled: Bool = false
    @Published public var backend: ReporterBackend = .none
    @Published public var lastCrashDate: Date?
    @Published public var pendingReports: Int = 0

    // Backend configuration (kept minimal + dependency-free)
    private var customEndpoint: URL?
    private var customApiKey: String?
    private var breadcrumbs: [Breadcrumb] = []
    private let maxBreadcrumbs = 64

    private var crashLogPath: URL {
        let appSupport = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first!
        let crashDir = appSupport.appendingPathComponent("DivineFavoredCouple/CrashLogs", isDirectory: true)
        try? FileManager.default.createDirectory(at: crashDir, withIntermediateDirectories: true)
        return crashDir
    }

    private init() {
        setupExceptionHandler()
        setupSignalHandlers()
        loadPendingReports()
    }

    // MARK: - Configuration

    /// 配置崩溃上报后端
    public func configure(backend: ReporterBackend, apiKey: String? = nil, endpoint: URL? = nil) {
        self.backend = backend
        self.isEnabled = backend != .none

        switch backend {
        case .none:
            break
        case .sentry:
            // Dependency-free build: Sentry SDK not linked. Keep logs locally; optional upload via `custom`.
            print("[CrashReporter] Sentry backend selected, but SDK not linked. Use .custom to upload reports.")
        case .crashlytics:
            // Dependency-free build: Crashlytics not linked. Keep logs locally; optional upload via `custom`.
            print("[CrashReporter] Crashlytics backend selected, but SDK not linked. Use .custom to upload reports.")
        case .custom:
            customEndpoint = endpoint
            customApiKey = apiKey
            print("[CrashReporter] Custom backend configured: \(endpoint?.absoluteString ?? "nil")")
        }
    }

    // MARK: - Exception Handling

    private func setupExceptionHandler() {
        NSSetUncaughtExceptionHandler { exception in
            CrashReporter.handleException(exception)
        }
    }

    private static func handleException(_ exception: NSException) {
        let reporter = CrashReporter.shared
        let crashInfo = CrashInfo(
            name: exception.name.rawValue,
            reason: exception.reason ?? "Unknown",
            callStack: exception.callStackSymbols,
            timestamp: Date(),
            appVersion: Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "Unknown",
            osVersion: ProcessInfo.processInfo.operatingSystemVersionString,
            deviceModel: "Mac",
            breadcrumbs: reporter.breadcrumbs
        )

        // 同步写入崩溃日志
        saveCrashLog(crashInfo)
    }

    private func setupSignalHandlers() {
        // 捕获常见信号
        let signals: [Int32] = [SIGABRT, SIGBUS, SIGFPE, SIGILL, SIGSEGV, SIGTRAP]

        for sig in signals {
            signal(sig) { signalNumber in
                let reporter = CrashReporter.shared
                let crashInfo = CrashInfo(
                    name: "Signal \(signalNumber)",
                    reason: CrashReporter.signalName(signalNumber),
                    callStack: Thread.callStackSymbols,
                    timestamp: Date(),
                    appVersion: Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "Unknown",
                    osVersion: ProcessInfo.processInfo.operatingSystemVersionString,
                    deviceModel: "Mac",
                    breadcrumbs: reporter.breadcrumbs
                )

                CrashReporter.saveCrashLog(crashInfo)

                // 恢复默认处理
                signal(signalNumber, SIG_DFL)
                raise(signalNumber)
            }
        }
    }

    private static func signalName(_ signal: Int32) -> String {
        switch signal {
        case SIGABRT: return "SIGABRT (Abort)"
        case SIGBUS: return "SIGBUS (Bus Error)"
        case SIGFPE: return "SIGFPE (Floating Point Exception)"
        case SIGILL: return "SIGILL (Illegal Instruction)"
        case SIGSEGV: return "SIGSEGV (Segmentation Fault)"
        case SIGTRAP: return "SIGTRAP (Trace Trap)"
        default: return "Unknown Signal"
        }
    }

    // MARK: - Crash Log Management

    private static func saveCrashLog(_ info: CrashInfo) {
        let appSupport = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first!
        let crashDir = appSupport.appendingPathComponent("DivineFavoredCouple/CrashLogs", isDirectory: true)
        try? FileManager.default.createDirectory(at: crashDir, withIntermediateDirectories: true)

        let filename = "crash_\(ISO8601DateFormatter().string(from: info.timestamp)).json"
        let fileURL = crashDir.appendingPathComponent(filename)

        if let data = try? JSONEncoder().encode(info) {
            try? data.write(to: fileURL, options: .atomic)
        }
    }

    private func loadPendingReports() {
        let fm = FileManager.default
        guard let files = try? fm.contentsOfDirectory(at: crashLogPath, includingPropertiesForKeys: nil) else {
            return
        }

        pendingReports = files.filter { $0.pathExtension == "json" }.count

        if let latestFile = files.sorted(by: { $0.lastPathComponent > $1.lastPathComponent }).first,
           let data = try? Data(contentsOf: latestFile),
           let info = try? JSONDecoder().decode(CrashInfo.self, from: data) {
            lastCrashDate = info.timestamp
        }
    }

    // MARK: - Report Submission

    /// 上传待处理的崩溃报告
    public func submitPendingReports() async {
        guard isEnabled, backend != .none else { return }

        let fm = FileManager.default
        guard let files = try? fm.contentsOfDirectory(at: crashLogPath, includingPropertiesForKeys: nil) else {
            return
        }

        for file in files where file.pathExtension == "json" {
            guard let data = try? Data(contentsOf: file),
                  let info = try? JSONDecoder().decode(CrashInfo.self, from: data) else {
                continue
            }

            let success = await submitReport(info)
            if success {
                try? fm.removeItem(at: file)
                pendingReports = max(0, pendingReports - 1)
            }
        }
    }

    private func submitReport(_ info: CrashInfo) async -> Bool {
        switch backend {
        case .none:
            return false
        case .sentry:
            // SDK not linked in this build.
            print("[CrashReporter] Sentry upload skipped (SDK not linked): \(info.name)")
            return false
        case .crashlytics:
            // SDK not linked in this build.
            print("[CrashReporter] Crashlytics upload skipped (SDK not linked): \(info.name)")
            return false
        case .custom:
            return await submitToCustomEndpoint(info)
        }
    }

    private func submitToCustomEndpoint(_ info: CrashInfo) async -> Bool {
        guard let endpoint = customEndpoint else {
            print("[CrashReporter] Custom upload skipped: endpoint is nil")
            return false
        }
        var request = URLRequest(url: endpoint)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        if let key = customApiKey, !key.isEmpty {
            request.setValue(key, forHTTPHeaderField: "X-API-Key")
        }
        do {
            let data = try JSONEncoder().encode(info)
            let (respData, resp) = try await URLSession.shared.upload(for: request, from: data)
            let code = (resp as? HTTPURLResponse)?.statusCode ?? -1
            if (200..<300).contains(code) {
                return true
            }
            let body = String(data: respData, encoding: .utf8) ?? ""
            print("[CrashReporter] Custom upload failed status=\(code) body=\(body)")
            return false
        } catch {
            print("[CrashReporter] Custom upload error: \(error)")
            return false
        }
    }

    // MARK: - Manual Reporting

    /// 手动记录非致命错误
    public func recordError(_ error: Error, context: [String: String] = [:]) {
        guard isEnabled else { return }

        let info = CrashInfo(
            name: "Non-Fatal Error",
            reason: error.localizedDescription,
            callStack: Thread.callStackSymbols,
            timestamp: Date(),
            appVersion: Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "Unknown",
            osVersion: ProcessInfo.processInfo.operatingSystemVersionString,
            deviceModel: "Mac",
            context: context,
            breadcrumbs: breadcrumbs
        )

        Task {
            _ = await submitReport(info)
        }
    }

    /// 记录用户操作面包屑
    public func leaveBreadcrumb(_ message: String, category: String = "user") {
        guard isEnabled else { return }

        breadcrumbs.append(Breadcrumb(ts: Date(), category: category, message: message))
        if breadcrumbs.count > maxBreadcrumbs {
            breadcrumbs.removeFirst(breadcrumbs.count - maxBreadcrumbs)
        }
        print("[CrashReporter] Breadcrumb [\(category)]: \(message)")
    }
}

// MARK: - Crash Info Model

struct CrashInfo: Codable {
    let name: String
    let reason: String
    let callStack: [String]
    let timestamp: Date
    let appVersion: String
    let osVersion: String
    let deviceModel: String
    var context: [String: String] = [:]
    var breadcrumbs: [Breadcrumb] = []
}

struct Breadcrumb: Codable {
    let ts: Date
    let category: String
    let message: String
}
