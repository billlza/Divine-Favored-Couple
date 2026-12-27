// MetalLibraryLoader.swift
// Shared helper for loading Metal shader libraries across SPM/Xcode builds.

import Foundation
import Metal

enum MetalLibraryLoader {
    static func loadLibrary(device: MTLDevice) -> MTLLibrary? {
        if let library = device.makeDefaultLibrary() {
            return library
        }

        let bundles: [Bundle] = [Bundle.main, AppResources.bundle]
        for bundle in bundles {
            if let url = findResourceURL(bundle: bundle, name: "default", ext: "metallib")
                ?? findResourceURL(bundle: bundle, name: "Shaders", ext: "metallib") {
                do {
                    return try device.makeLibrary(URL: url)
                } catch {
                    print("[MetalLibraryLoader] Failed to load metallib: \(url.lastPathComponent), error: \(error.localizedDescription)")
                }
            }

            if let url = findResourceURL(bundle: bundle, name: "Shaders", ext: "metal") {
                do {
                    guard let walkURL = findResourceURL(bundle: bundle, name: "WalkLighting", ext: "metal") else {
                        throw CocoaError(.fileReadNoSuchFile, userInfo: [NSFilePathErrorKey: "WalkLighting.metal"])
                    }
                    let source = try shaderSource([url, walkURL], in: bundle)
                    let options = MTLCompileOptions()
                    // Positions marked invariant come out alike from every pipeline that shares their vertex function,
                    // which the White Stag's pass relies on when it tests its own depth.
                    options.preserveInvariance = true
                    return try device.makeLibrary(source: source, options: options)
                } catch {
                    print("[MetalLibraryLoader] Failed to compile Shaders.metal from bundle, error: \(error.localizedDescription)")
                }
            }
        }

        return nil
    }

    /// Runtime source compilation has no filesystem include path. Resolve the same headers
    /// in packaged builds and for standalone Metal probes in the source tree.
    static func shaderSource(_ units: [URL], in bundle: Bundle? = nil) throws -> String {
        guard let directory = units.first?.deletingLastPathComponent() else { throw CocoaError(.fileReadInvalidFileName) }
        let headers = try ["SwordLighting", "Daylight", "JourneyLighting", "JourneyWeather"].map { name in
            let url: URL
            if let bundle {
                guard let resource = findResourceURL(bundle: bundle, name: name, ext: "metalh") else {
                    throw CocoaError(.fileReadNoSuchFile, userInfo: [NSFilePathErrorKey: "\(name).metalh"])
                }
                url = resource
            } else {
                url = directory.appendingPathComponent("\(name).metalh")
            }
            return ("#include \"\(name).metalh\"", try String(contentsOf: url, encoding: .utf8))
        }
        return try units.map { unit in
            var source = try String(contentsOf: unit, encoding: .utf8)
            for (directive, body) in headers {
                source = source.replacingOccurrences(of: directive, with: body)
            }
            return source
        }.joined(separator: "\n")
    }

    private static func findResourceURL(bundle: Bundle, name: String, ext: String) -> URL? {
        if let url = bundle.url(forResource: name, withExtension: ext) {
            return url
        }
        if let url = bundle.url(forResource: name, withExtension: ext, subdirectory: "Rendering") {
            return url
        }
        if let resourceURL = bundle.resourceURL {
            let target = "\(name).\(ext)"
            if let match = findFile(named: target, in: resourceURL) {
                return match
            }
        }
        return nil
    }

    private static func findFile(named filename: String, in directory: URL) -> URL? {
        let fm = FileManager.default
        let enumerator = fm.enumerator(at: directory, includingPropertiesForKeys: nil)
        while let fileURL = enumerator?.nextObject() as? URL {
            if fileURL.lastPathComponent == filename {
                return fileURL
            }
        }
        return nil
    }
}
