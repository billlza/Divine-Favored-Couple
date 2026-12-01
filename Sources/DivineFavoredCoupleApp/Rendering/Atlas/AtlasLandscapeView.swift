import SceneKit
import SwiftUI

/// Serial import bounds the memory used when the reader flips rapidly through several landscapes.
actor AtlasLandscapeLoader {
    static let shared = AtlasLandscapeLoader()

    func load(_ id: String) throws -> sending AtlasLandscape {
        try Task.checkCancellation()
        guard let folder = AppResources.bundle.url(forResource: "CangyunAtlas", withExtension: nil) else {
            throw StageAssetError.missing("山河图志")
        }
        let landscape = try AtlasLandscape(id: id, directory: folder)
        try Task.checkCancellation()
        return landscape
    }
}

struct AtlasLandscapeView: NSViewRepresentable {
    let landscape: AtlasLandscape
    let clay: Bool

    final class Surface: SCNView {
        var landscape: AtlasLandscape?
        override var acceptsFirstResponder: Bool { false }
        override func mouseDragged(with event: NSEvent) {
            landscape?.orbit(horizontal: event.deltaX, vertical: event.deltaY)
        }
        override func scrollWheel(with event: NSEvent) {
            landscape?.orbit(horizontal: 0, vertical: 0, magnification: event.scrollingDeltaY * 0.012)
        }
        override func magnify(with event: NSEvent) {
            landscape?.orbit(horizontal: 0, vertical: 0, magnification: event.magnification)
        }
        override func mouseDown(with event: NSEvent) {
            if event.clickCount == 2 { landscape?.resetView() }
        }
    }

    func makeNSView(context: Context) -> Surface {
        let view = Surface(frame: .zero, options: [SCNView.Option.preferredRenderingAPI.rawValue: SCNRenderingAPI.metal.rawValue])
        view.autoenablesDefaultLighting = false
        view.antialiasingMode = .multisampling2X
        return view
    }

    func updateNSView(_ view: Surface, context: Context) {
        if view.landscape !== landscape {
            view.landscape = landscape
            view.scene = landscape.scene
            view.pointOfView = landscape.camera
        }
        landscape.setClay(clay)
    }

    static func dismantleNSView(_ view: Surface, coordinator: ()) {
        view.pointOfView = nil
        view.scene = nil
        view.landscape = nil
    }
}
