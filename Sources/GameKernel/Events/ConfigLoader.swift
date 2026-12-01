import Foundation
import os.log

/// 事件配置加载器
/// Debug 模式下校验失败会抛出错误
/// Release 模式下跳过坏 event 并记录日志
public actor EventConfigLoader {
    
    public enum Mode: Sendable {
        case debug
        case release
    }
    
    public enum ConfigError: Error, CustomStringConvertible {
        case fileNotFound(String)
        case parseError(String)
        case validationError(String, [String])
        case invalidEventId(String)
        case invalidBaseWeight(String, Int64)
        case invalidThreatLevel(String, Int64)
        case unknownChainNext(String, String)
        
        public var description: String {
            switch self {
            case .fileNotFound(let path):
                return "Config file not found: \(path)"
            case .parseError(let message):
                return "JSON parse error: \(message)"
            case .validationError(let eventId, let errors):
                return "Validation errors for event '\(eventId)': \(errors.joined(separator: ", "))"
            case .invalidEventId(let id):
                return "Invalid event ID: '\(id)' (must be non-empty)"
            case .invalidBaseWeight(let id, let weight):
                return "Invalid baseWeight for '\(id)': \(weight) (must be 0-1000)"
            case .invalidThreatLevel(let id, let level):
                return "Invalid threatLevel for '\(id)': \(level) (must be 0-1000)"
            case .unknownChainNext(let id, let chainNext):
                return "Unknown chainNext '\(chainNext)' for event '\(id)'"
            }
        }
    }
    
    private let mode: Mode
    private var eventConfigs: [String: EventConfig] = [:]
    private var contentVersion: String = ""
    private let logger = Logger(subsystem: "GameKernel", category: "ConfigLoader")
    
    public init(mode: Mode) {
        self.mode = mode
    }
    
    /// 获取当前内容版本
    public func getContentVersion() -> String {
        contentVersion
    }
    
    /// 获取所有已加载的事件配置
    public func getAllConfigs() -> [String: EventConfig] {
        eventConfigs
    }
    
    /// 根据 ID 获取事件配置
    public func getConfig(id: String) -> EventConfig? {
        eventConfigs[id]
    }

    /// Resolve the resource in the target that owns it; missing content is a startup error.
    public func loadBundledEventConfigs() throws -> [EventConfig] {
        guard let url = KernelResources.bundle.url(forResource: "beast_events", withExtension: "json") else {
            throw ConfigError.fileNotFound("beast_events.json")
        }
        return try loadEventConfigs(from: url)
    }
    
    /// 加载事件配置文件
    public func loadEventConfigs(from url: URL) throws -> [EventConfig] {
        let data: Data
        do {
            data = try Data(contentsOf: url)
        } catch {
            throw ConfigError.fileNotFound(url.path)
        }
        
        let configFile: EventConfigFile
        do {
            configFile = try JSONDecoder().decode(EventConfigFile.self, from: data)
        } catch {
            throw ConfigError.parseError(error.localizedDescription)
        }
        
        contentVersion = configFile.contentVersion
        
        var validConfigs: [EventConfig] = []
        let allEventIds = Set(configFile.events.map { $0.id })
        
        for config in configFile.events {
            do {
                try validate(config, knownEventIds: allEventIds)
                validConfigs.append(config)
                eventConfigs[config.id] = config
            } catch {
                if mode == .debug {
                    throw error
                } else {
                    // Release mode: log and skip
                    logger.error("Skipping invalid event config: \(error.localizedDescription)")
                }
            }
        }
        
        return validConfigs
    }
    
    /// 从 Bundle 资源加载
    public func loadFromBundle(named name: String) throws -> [EventConfig] {
        guard let url = KernelResources.bundle.url(forResource: name, withExtension: "json") else {
            throw ConfigError.fileNotFound(name)
        }
        return try loadEventConfigs(from: url)
    }
    
    /// 校验单个事件配置
    public func validate(_ config: EventConfig, knownEventIds: Set<String> = []) throws {
        var errors: [String] = []
        
        // ID 不能为空
        if config.id.isEmpty {
            if mode == .debug {
                throw ConfigError.invalidEventId(config.id)
            }
            errors.append("empty id")
        }
        
        // baseWeight 范围 0-1000
        if config.baseWeight < 0 || config.baseWeight > 1000 {
            if mode == .debug {
                throw ConfigError.invalidBaseWeight(config.id, config.baseWeight)
            }
            errors.append("baseWeight out of range: \(config.baseWeight)")
        }
        
        // threatLevel 范围 0-1000
        if config.threatLevel < 0 || config.threatLevel > 1000 {
            if mode == .debug {
                throw ConfigError.invalidThreatLevel(config.id, config.threatLevel)
            }
            errors.append("threatLevel out of range: \(config.threatLevel)")
        }
        
        // chainNext 必须指向已知事件（如果提供了 knownEventIds）
        if let chainNext = config.chainNext, !knownEventIds.isEmpty {
            if !knownEventIds.contains(chainNext) {
                if mode == .debug {
                    throw ConfigError.unknownChainNext(config.id, chainNext)
                }
                errors.append("unknown chainNext: \(chainNext)")
            }
        }
        
        // realmMin <= realmMax
        if config.realmMin > config.realmMax {
            errors.append("realmMin > realmMax")
        }
        
        // 如果有错误且在 debug 模式，抛出
        if !errors.isEmpty && mode == .debug {
            throw ConfigError.validationError(config.id, errors)
        }
    }
    
    /// 清除所有已加载的配置
    public func clear() {
        eventConfigs.removeAll()
        contentVersion = ""
    }
}
