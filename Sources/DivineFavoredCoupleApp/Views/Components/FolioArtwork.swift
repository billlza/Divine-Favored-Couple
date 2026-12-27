import SwiftUI
import ImageIO

/// Decoding belongs to selection changes, not to the Metal frame loop.
struct FolioArtwork<Detail: View>: View {
    let name: String
    let fileExtension: String
    let alignment: Alignment
    let transparent: Bool
    private let detail: Detail

    init(name: String, fileExtension: String = "png", alignment: Alignment = .center,
         transparent: Bool = false, @ViewBuilder detail: () -> Detail = { EmptyView() }) {
        self.name = name
        self.fileExtension = fileExtension
        self.alignment = alignment
        self.transparent = transparent
        self.detail = detail()
    }

    private struct Artwork {
        let name: String
        let image: NSImage
    }
    @State private var artwork: Artwork?
    @State private var failed = false
    @Environment(\.accessibilityReduceMotion) private var reduced

    var body: some View {
        GeometryReader { geo in
            ZStack {
                if !transparent { Folio.ink }
                if let artwork, artwork.name == name {
                    Image(nsImage: artwork.image)
                        .resizable().aspectRatio(contentMode: .fill)
                        .frame(width: geo.size.width, height: geo.size.height, alignment: alignment)
                        .clipped()
                        .overlay { detail }
                        .id(artwork.name)
                        .transition(.opacity)
                } else if failed {
                    Label("图卷未能载入", systemImage: "photo").foregroundStyle(Folio.mist)
                }
            }
        }
        .accessibilityHidden(!failed)
        .task(id: name) {
            do {
                let image = try await FolioImages.shared.image(name, extension: fileExtension)
                try Task.checkCancellation()
                withAnimation(Folio.motion(reduced)) {
                    artwork = Artwork(name: name, image: NSImage(cgImage: image, size: .zero))
                    failed = false
                }
            } catch {
                guard !Task.isCancelled else { return }
                artwork = nil
                failed = true
            }
        }
        .allowsHitTesting(false)
    }
}

private actor FolioImages {
    static let shared = FolioImages()
    private let cache = NSCache<NSString, CGImage>()

    init() { cache.totalCostLimit = 56 * 1024 * 1024 }

    func image(_ name: String, extension ext: String) throws -> CGImage {
        try Task.checkCancellation()
        let key = "\(name).\(ext)" as NSString
        if let cached = cache.object(forKey: key) { return cached }
        guard let url = AppResources.bundle.url(forResource: name, withExtension: ext),
              let source = CGImageSourceCreateWithURL(url as CFURL, nil),
              let decoded = CGImageSourceCreateThumbnailAtIndex(source, 0, [
                kCGImageSourceCreateThumbnailFromImageAlways: true,
                kCGImageSourceCreateThumbnailWithTransform: true,
                kCGImageSourceShouldCacheImmediately: true,
                kCGImageSourceThumbnailMaxPixelSize: 2240
              ] as CFDictionary) else { throw CocoaError(.fileReadCorruptFile) }
        try Task.checkCancellation()
        cache.setObject(decoded, forKey: key, cost: decoded.bytesPerRow * decoded.height)
        return decoded
    }
}
