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
                    guard let walkURL = findResourceURL(bundle: bundle, name: "WalkLighting", ext: "metal"),
                          let headerURL = findResourceURL(bundle: bundle, name: "SwordLighting", ext: "metalh")
                    else { throw CocoaError(.fileReadNoSuchFile) }
                    let source = try shaderSource([url, walkURL], header: headerURL)
                    let options = MTLCompileOptions()
                    return try device.makeLibrary(source: source, options: options)
                } catch {
                    print("[MetalLibraryLoader] Failed to compile Shaders.metal from bundle, error: \(error.localizedDescription)")
                }
            }
        }

        return nil
    }

    /// Runtime source compilation has no filesystem include path. Use the same header as the offline compiler.
    static func shaderSource(_ units: [URL], header: URL) throws -> String {
        let lighting = try String(contentsOf: header, encoding: .utf8)
        return try units.map { unit in
            try String(contentsOf: unit, encoding: .utf8)
                .replacingOccurrences(of: "#include \"SwordLighting.metalh\"", with: lighting)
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
