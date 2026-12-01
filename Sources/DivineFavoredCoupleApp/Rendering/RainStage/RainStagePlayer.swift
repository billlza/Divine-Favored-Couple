import AppKit
import SceneKit

@MainActor final class RainStagePlayer {
    struct State: Equatable {
        let moment: RentalMoment
        let active, inspecting, handset, clay, reducedMotion: Bool
        var flute = false
    }
    private weak var view: StageInputView?
    private var sets: [RainStageSet: RainSet] = [:]
    private var feed: HandsetFeed?
    private var timer: Timer?
    private var state: State?
    private var shot: RainShot?
    private var yaw: Float = 0
    private var elevation: Float = 0
    private var zoom: Float = 1
    private var lastSignal: RentalMoment?
    private var renderLCD = false
    private var balanceMasked = false

    init(_ view: StageInputView) { self.view = view }

    private func load(_ stage: RainStageSet) throws -> RainSet {
        if let old = sets[stage] { return old }
        let set = try RainSet(stage)
        sets[stage] = set
        return set
    }

    func update(_ next: State) throws {
        guard next != state, let view else { return }
        let previous = state
        let frame = RainShot.frame(next.moment, paper: next.inspecting, throughHandset: next.handset, flute: next.flute)
        let set = try load(frame.set)
        if frame != shot {
            yaw = 0; elevation = 0; zoom = 1
            if view.scene !== set.scene { view.scene = set.scene }
            view.pointOfView = set.camera
        }
        configure(set, next)
        try set.pose(frame, yaw: yaw, elevation: elevation, zoom: zoom)
        renderLCD = false
        switch frame.set {
        case .rental:
            let glass = try set.material("TVGlass", below: set.required("SignalGlass"))
            if previous?.moment != next.moment || shot?.set != .rental {
                glass.lightingModel = .constant
                guard let television = AppResources.bundle.url(forResource: "rental_telecast", withExtension: "jpg") else {
                    throw StageAssetError.missing("电视节目")
                }
                glass.diffuse.contents = next.moment == .television ? NSImage(contentsOf: television) : NSColor(white: 0.025, alpha: 1)
            }
            let lifted = next.moment.inHands && !next.inspecting
            let handset = try set.required("Handset")
            let portrait = next.moment == .balance || next.moment == .home
            try set.required("Grip").isHidden = !lifted || portrait
            try set.required("PortraitGrip").isHidden = !lifted || !portrait
            let mount = lifted ? (portrait ? "PhoneUpright" : "PhoneRaised") : "PhoneRest"
            handset.simdWorldTransform = try set.required(mount).simdWorldTransform
            let pixels = try set.material("ScreenPixels", below: set.required("DisplayPixels"))
            pixels.lightingModel = .constant
            if next.moment.inHands && next.moment != .balance && next.moment != .home && !next.inspecting {
                let hut = try load(next.flute ? .flute : .hut)
                configure(hut, next)
                try hut.pose(.frame(next.moment, paper: false, throughHandset: false, flute: next.flute), yaw: 0, elevation: 0, zoom: 1)
                if feed?.stage != hut.stage { feed = try HandsetFeed(view: view, hut: hut) }
                pixels.diffuse.contents = feed?.color
                pixels.diffuse.contentsTransform = SCNMatrix4Identity
                pixels.isDoubleSided = true
                renderLCD = true
                feed?.draw(at: CACurrentMediaTime())
                lastSignal = nil
            } else if lastSignal != next.moment || previous?.inspecting != next.inspecting || shot?.set != .rental {
                pixels.diffuse.contentsTransform = SCNMatrix4Identity
                pixels.diffuse.contents = next.moment == .television ? NSColor.black : HandsetInterface.draw(next.moment, masked: balanceMasked)
                lastSignal = next.moment
            }
        case .hut, .flute: break
        case .landing:
            try set.required("Wrapped").isHidden = next.moment != .landing
            try set.required("Opened").isHidden = next.moment == .landing
        }
        state = next
        shot = frame
        for (key, world) in sets {
            world.scene.isPaused = !next.active || (key != frame.set && !(key == (next.flute ? .flute : .hut) && renderLCD))
        }
        view.isPlaying = next.active
        view.rendersContinuously = next.active
        timer?.invalidate()
        if next.active && (frame.set == .hut || frame.set == .flute || renderLCD) {
            timer = Timer(timeInterval: 1/24, target: self, selector: #selector(tick), userInfo: nil, repeats: true)
            if let timer { RunLoop.main.add(timer, forMode: .common) }
        }
    }

    private func configure(_ set: RainSet, _ state: State) {
        set.performance?.stage(state.flute ? .meal : state.moment, reducedMotion: state.reducedMotion)
        set.setClay(state.clay)
    }

    @objc private func tick() {
        guard state?.active == true else { return }
        if state?.flute != true {
            sets[.hut]?.articulate(AudioService.shared.rentalArticulation)
            sets[.hut]?.performance?.tick()
        }
        if renderLCD { feed?.draw(at: CACurrentMediaTime()) }
    }

    func orbit(dx: CGFloat, dy: CGFloat, scroll: CGFloat) {
        guard state?.active == true, let shot, let set = sets[shot.set] else { return }
        let limit: Float = ["Held", "Portrait"].contains(shot.name) ? 0.83 : 1.48
        yaw = max(-limit, min(limit, yaw - Float(dx) * 0.007))
        elevation = max(-0.67, min(0.77, elevation + Float(dy) * 0.005))
        zoom = max(0.55, min(1.7, zoom * exp(Float(scroll) * 0.014)))
        // This shot's anchors were verified on activation.
        do { try set.pose(shot, yaw: yaw, elevation: elevation, zoom: zoom) }
        catch { view?.onError?(error.localizedDescription) }
    }

    func resetLook() { yaw = 0; elevation = 0; zoom = 1; orbit(dx: 0, dy: 0, scroll: 0) }

    func toggleBalanceVisibility(at hit: SCNHitTestResult) -> Bool {
        guard state?.moment == .balance, state?.inspecting == false,
              hit.node.name == "DisplayPixels", let surface = hit.node.geometry?.firstMaterial else { return false }
        let uv = hit.textureCoordinates(withMappingChannel: 0)
        guard uv.y > 0.75, (0.215...0.30).contains(1-uv.x) else { return false }
        balanceMasked.toggle()
        surface.diffuse.contents = HandsetInterface.draw(.balance, masked: balanceMasked)
        return true
    }

    func action(for hit: SCNHitTestResult) -> RentalAction? {
        guard let state, !state.inspecting, !state.flute else { return nil }
        var path = ""; var node: SCNNode? = hit.node
        while let part = node { path += "/" + (part.name ?? "").lowercased(); node = part.parent }
        let choices = state.moment.actions
        switch state.moment {
        case .television: return path.contains("remote") || path.contains("receiver") ? .turnOffTV : nil
        case .desk: return path.contains("handset") ? .liftPhone : nil
        case .balance:
            guard path.contains("displaypixels") else { return nil }
            let uv = hit.textureCoordinates(withMappingChannel: 0)
            return 1-uv.x > 0.91 ? .showHome : nil
        case .home: return path.contains("displaypixels") ? .openGame : nil
        case .meal:
            if path.contains("volume") { return .turnUpVolume }
            if path.contains("chopstick") || path.contains("bowl") { return .watchChopsticks }
            if path.contains("liqingran") { return .turnUpVolume }
            if path.contains("displaypixels") { return hit.textureCoordinates(withMappingChannel: 0).x < 0.5 ? .turnUpVolume : .watchChopsticks }
        case .landing, .parcel, .memory: return path.contains("wrapped") || path.contains("opened") ? choices.first : nil
        default:
            if ["displaypixels","leaking","mended","liqingran","table","bowl","wolf","quilt","door"].contains(where: path.contains) { return choices.first }
        }
        return nil
    }

    func close() {
        timer?.invalidate(); timer = nil; feed = nil
        view?.isPlaying = false; view?.rendersContinuously = false
        view?.scene = nil; sets.removeAll()
    }
}
