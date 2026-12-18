import AppKit
import SceneKit

@MainActor final class RainStagePlayer {
    struct State: Equatable {
        let moment: RentalMoment
        let active, inspecting, handset, clay, reducedMotion: Bool
        var flute = false
        var warning = WarningClock()

        var frame: RainShot {
            RainShot.frame(moment, paper: inspecting, throughHandset: handset, flute: flute)
        }

        var liveScreen: RainStageSet? {
            guard frame.set == .rental, moment.inHands, moment != .balance, moment != .home, !inspecting else { return nil }
            return flute ? .flute : .hut
        }

        var stages: [RainStageSet] {
            if let liveScreen { return [frame.set, liveScreen] }
            return [frame.set]
        }

        /// Read one scene ahead while the current line is playing.
        var upcoming: RainStageSet? {
            guard active, !inspecting, !flute else { return nil }
            switch moment {
            case .television, .desk, .balance, .home: return .hut
            case .leak, .repaired, .meal, .reply: return .flute
            case .wolves, .warning, .safe: return .landing
            case .landing, .parcel, .memory: return nil
            }
        }
    }
    private weak var view: StageInputView?
    let assets: RainStageAssets
    private var feed: HandsetFeed?
    private var timer: Timer?
    private var state: State?
    private var shot: RainShot?
    private var yaw: Float = 0
    private var elevation: Float = 0
    private var zoom: Float = 1
    private var closeup: RainCloseup?
    private var renderLCD = false

    init(_ view: StageInputView) {
        self.view = view
        assets = RainStageAssets(view)
    }

    /// The entire shot, including the live phone feed, has to be ready before
    /// changing the first node of the visible graph.
    func update(_ next: State) throws {
        guard next != state, let view else { return }
        let previous = state
        let frame = next.frame
        let set = try assets.require(frame.set)
        let screen = try next.liveScreen.map(assets.require)
        // Returning to the bank or resuming the chapter starts a new cue.
        // Changing the surface or the viewing camera keeps the current one.
        if next.flute && next.active && (previous?.flute != true || previous?.active != true) {
            guard let recital = (screen ?? set).recital else { throw StageAssetError.missing("溪边演奏") }
            recital.restart()
        }
        if let screen { try stageHandset(screen, next) }

        // A prepared graph already has a presentation tree. Commit the
        // handset, grip and camera together before enabling hit tests.
        SCNTransaction.begin()
        defer { SCNTransaction.commit() }
        SCNTransaction.disableActions = true
        if frame != shot {
            yaw = 0; elevation = 0; zoom = 1
            if view.scene !== set.scene { view.scene = set.scene }
            view.pointOfView = set.camera
        }
        if frame != shot || previous?.moment != next.moment || previous?.flute != next.flute || !next.active {
            closeup = nil
        }
        configure(set, next)
        try set.pose(frame, yaw: yaw, elevation: elevation, zoom: zoom, closeup: closeup)
        if frame.set == .hut { playWarning(next, in: set, at: CACurrentMediaTime()) }
        renderLCD = false
        switch frame.set {
        case .rental:
            guard let desk = set.desk else { throw StageAssetError.missing("出租屋书桌") }
            let lifted = next.moment.inHands && !next.inspecting
            desk.stage(broadcast: next.moment == .television, lifted: lifted, reducedMotion: next.reducedMotion)
            let handset = try set.required("Handset")
            let portrait = next.moment == .balance || next.moment == .home
            try set.required("Grip").isHidden = !lifted || portrait
            try set.required("PortraitGrip").isHidden = !lifted || !portrait
            let mount = lifted ? (portrait ? "PhoneUpright" : "PhoneRaised") : "PhoneRest"
            handset.simdWorldTransform = try set.required(mount).simdWorldTransform
            if let hut = screen {
                if feed?.stage != hut.stage { feed = try HandsetFeed(view: view, hut: hut) }
                guard let feed else { throw StageAssetError.missing("手机实时画面") }
                try feed.draw(at: CACurrentMediaTime())
                desk.screen.show(feed.color)
                renderLCD = true
            } else {
                desk.screen.show(next.moment)
            }
        case .hut, .flute: break
        case .landing:
            guard let delivery = set.delivery else { throw StageAssetError.missing("清晨的信物") }
            delivery.stage(next.moment, after: previous?.moment, reducedMotion: next.reducedMotion)
        }
        state = next
        shot = frame
        for (key, world) in assets.sets {
            world.scene.isPaused = !next.active || (key != frame.set && key != screen?.stage)
        }
        view.isPlaying = next.active
        view.rendersContinuously = next.active
        timer?.invalidate()
        if next.active && (frame.set == .hut || frame.set == .flute || renderLCD) {
            timer = Timer(timeInterval: 1/24, target: self, selector: #selector(tick), userInfo: nil, repeats: true)
            if let timer { RunLoop.main.add(timer, forMode: .common) }
        }
    }

    /// The offscreen renderer draws before the end of this run-loop turn. Commit the new
    /// camera and wardrobe together, even if the scene was paused on the previous chapter.
    private func stageHandset(_ set: RainSet, _ state: State) throws {
        SCNTransaction.begin()
        defer { SCNTransaction.commit() }
        SCNTransaction.disableActions = true
        configure(set, state)
        let shot = RainShot.frame(state.moment, paper: false, throughHandset: false, flute: state.flute)
        try set.pose(shot, yaw: 0, elevation: 0, zoom: 1, aspect: HandsetFeed.aspect)
        playWarning(state, in: set, at: CACurrentMediaTime())
    }

    private func configure(_ set: RainSet, _ state: State) {
        set.performance?.stage(state.flute ? .meal : state.moment, reducedMotion: state.reducedMotion)
        set.river?.stage(reducedMotion: state.reducedMotion)
        set.setClay(state.clay)
    }

    private func playWarning(_ state: State, in set: RainSet, at time: TimeInterval) {
        guard state.moment == .warning, !state.reducedMotion else { return }
        let aspect = state.liveScreen == .hut ? HandsetFeed.aspect : RainShot.compositionAspect
        set.performance?.playWarning(at: state.warning.playhead(at: time), aspect: aspect)
    }

    @objc private func tick() {
        guard let state, state.active else { return }
        let time = CACurrentMediaTime()
        if !state.flute, let hut = assets.sets[.hut] {
            SCNTransaction.begin()
            SCNTransaction.disableActions = true
            hut.articulate(AudioService.shared.rentalArticulation)
            playWarning(state, in: hut, at: time)
            SCNTransaction.commit()
        }
        if renderLCD {
            do {
                guard let feed else { throw StageAssetError.missing("手机实时画面") }
                try feed.draw(at: time)
            } catch {
                timer?.invalidate()
                view?.onError?(error.localizedDescription)
            }
        }
    }

    func toggleCloseup(at point: CGPoint) {
        guard state?.active == true, state?.moment != .warning, let view, let shot, let set = assets.sets[shot.set] else { return }
        if closeup != nil {
            closeup = nil
        } else {
            do {
                closeup = try RainCloseup.picking(at: point, in: view, eye: set.camera.simdWorldPosition)
                guard closeup != nil else { return }
            } catch {
                view.onError?(error.localizedDescription)
                return
            }
        }
        position(set, shot)
    }

    func orbit(dx: CGFloat, dy: CGFloat, scroll: CGFloat) {
        guard state?.active == true, state?.moment != .warning, let shot, let set = assets.sets[shot.set] else { return }
        if closeup != nil, let view, let lens = set.camera.camera {
            closeup?.adjust(dx: dx, dy: dy, scroll: scroll, width: view.bounds.width, fieldOfView: lens.fieldOfView)
        } else {
            let limit: Float = ["Held", "Portrait"].contains(shot.name) ? 0.83 : 1.48
            yaw = max(-limit, min(limit, yaw - Float(dx) * 0.007))
            elevation = max(-0.67, min(0.77, elevation + Float(dy) * 0.005))
            zoom = max(0.55, min(1.7, zoom * exp(Float(scroll) * 0.014)))
        }
        position(set, shot)
    }

    private func position(_ set: RainSet, _ shot: RainShot) {
        do { try set.pose(shot, yaw: yaw, elevation: elevation, zoom: zoom, closeup: closeup) }
        catch { view?.onError?(error.localizedDescription) }
    }

    func resetLook() {
        closeup = nil
        yaw = 0
        elevation = 0
        zoom = 1
        orbit(dx: 0, dy: 0, scroll: 0)
    }

    func toggleBalanceVisibility(at hit: SCNHitTestResult) -> Bool {
        guard state?.moment == .balance, state?.inspecting == false,
              let screen = assets.sets[.rental]?.desk?.screen else { return false }
        return screen.toggleBalance(at: hit)
    }

    func controlHit(at point: CGPoint) -> SCNHitTestResult? {
        guard let view, let shot, state != nil, view.bounds.contains(point) else { return nil }
        if shot.set == .rental && shot.name == "Desk" {
            return RentalDesk.hit(at: point, in: view)
        }
        return view.hitTest(point, options: [.searchMode: SCNHitTestSearchMode.closest.rawValue]).first
    }

    func action(for hit: SCNHitTestResult) -> RentalAction? {
        guard let state, !state.inspecting, !state.flute else { return nil }
        var path = ""; var node: SCNNode? = hit.node
        while let part = node { path += "/" + (part.name ?? "").lowercased(); node = part.parent }
        let choices = state.moment.actions
        switch state.moment {
        case .television: return assets.sets[.rental]?.desk?.controlsBroadcast(hit) == true ? .turnOffTV : nil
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
            if ["displaypixels","leaking","mended","liqingran","table","bowl","washbasin","wolf","quilt","door"].contains(where: path.contains) { return choices.first }
        }
        return nil
    }

    func suspend() {
        timer?.invalidate()
        timer = nil
        view?.isPlaying = false
        view?.rendersContinuously = false
        for set in assets.sets.values { set.scene.isPaused = true }
        state = nil
    }

    func close() {
        suspend()
        feed = nil
        view?.pointOfView = nil
        view?.scene = nil
        assets.close()
    }
}
