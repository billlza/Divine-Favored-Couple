import AVFoundation
import GameKernel
#if os(macOS)
import AppKit
#endif

/// 音频服务：SFX/BGM 总线 + 简易 ducking + 资源回退（无音频资产也可用）
@MainActor
final class AudioService: ObservableObject {
    static let shared = AudioService()

    // MARK: - Public Mix Controls
    @Published var isMuted: Bool = false {
        didSet { if isMuted { stopDialogue(); stopSword(); bgmPlayer?.stop(); sfxPools.values.joined().forEach { $0.stop() } } }
    }
    @Published var spokenLinesEnabled = true { didSet { if !spokenLinesEnabled { stopDialogue() } } }
    private let dialogue = SpokenDialogue()
    var hasMandarinDialogue: Bool { dialogue.available }

    func speak(_ line: DialogueLine) {
        guard !isMuted, spokenLinesEnabled else { return }
        dialogue.play(line, inRoom: false, volume: effectiveSFXVolume())
    }

    func stopDialogue() { dialogue.stop() }
    @Published var masterVolume: Float = 0.9 { didSet { bgmPlayer?.volume = effectiveBGMVolume(); swordCue?.volume = effectiveSFXVolume() } }
    @Published var sfxVolume: Float = 0.85 { didSet { swordCue?.volume = effectiveSFXVolume() } }
    @Published var bgmVolume: Float = 0.55 { didSet { bgmPlayer?.volume = effectiveBGMVolume() } }
    @Published var duckingEnabled: Bool = true

    // MARK: - Internal Pools
    private var sfxPools: [URL: [AVAudioPlayer]] = [:]
    private var sfxPoolIndex: [URL: Int] = [:]
    private var bgmPlayer: AVAudioPlayer?
    private var bgmState: BGMState = .none
    private var duckTask: Task<Void, Never>?

    private init() {}

    // MARK: - Public API

    enum SFX: String, CaseIterable, Sendable {
        case uiTap
        case attack
        case hit
        case jump
        case ultimate
        case skill
        case victory
        case storyChoice
        case reset
        case inspect, soilStep, stoneStep, deskBell, talonStrike, summons, knuckles, deckLeft, deckRight
    }

    enum BGMState: String, CaseIterable, Sendable {
        case none
        case scene
        case combat
        case openingRain, rentalWindow, hearth, morningLanding, hutStorm, flutePerformance
    }

    /// Play a UI sound (safe even without bundled assets).
    func playUI(_ type: UISoundType = .buttonClick) {
        playSFX(.uiTap)
    }

    /// Play a gameplay SFX.
    private var swordCue: AVAudioPlayer?
    private var heldSword = false

    func playSword(_ form: SwordForm) {
        stopSword()
        guard !isMuted else { return }
        guard let url = findSoundURL(form.rawValue, "wav") else {
            print("[AudioService] Missing sword cue " + form.rawValue)
            return
        }
        do {
            let player = try AVAudioPlayer(contentsOf: url)
            player.volume = effectiveSFXVolume()
            player.play()
            swordCue = player
        } catch {
            print("[AudioService] Could not play " + form.rawValue + ": " + error.localizedDescription)
        }
    }

    func holdSword(_ hold: Bool) {
        if hold, swordCue?.isPlaying == true {
            swordCue?.pause()
            heldSword = true
        } else if !hold, heldSword {
            heldSword = false
            if !isMuted { swordCue?.play() }
        }
    }

    func stopSword() {
        swordCue?.stop()
        swordCue = nil
        heldSword = false
    }

    func playSFX(_ sfx: SFX) {
        guard !isMuted else { return }

        // Duck BGM on impactful sounds.
        switch sfx {
        case .hit, .ultimate:
            duckBGM(target: 0.35, holdSeconds: 0.18)
        case .storyChoice:
            duckBGM(target: 0.45, holdSeconds: 0.12)
        default:
            break
        }

        // Try bundled audio first; fallback to built-in macOS sounds.
        for (name, ext) in Self.recordings(of: sfx) {
            if playFromPool(soundName: name, fileExtension: ext) { return }
        }

        #if os(macOS)
        guard let name = Self.systemFallback(for: sfx) else {
            print("[AudioService] No recording could play for " + sfx.rawValue)
            return
        }
        if NSSound(named: name)?.play() != true {
            print("[AudioService] Could not play " + sfx.rawValue + " or " + name)
        }
        #endif
    }

    /// A notification chime would misrepresent a timed strike in the scene.
    static func systemFallback(for sfx: SFX) -> String? {
        switch sfx {
        case .deskBell, .talonStrike, .summons, .knuckles, .deckLeft, .deckRight: nil
        case .hit: "Funk"
        case .ultimate: "Submarine"
        case .victory: "Glass"
        default: "Tink"
        }
    }

    /// The bundled recordings that may play `sfx`, in the order they are tried.
    static func recordings(of sfx: SFX) -> [(name: String, ext: String)] {
        switch sfx {
        case .uiTap: [("ui_click", "wav"), ("ui_click", "mp3")]
        case .attack: [("sfx_attack", "wav"), ("attack", "wav")]
        case .hit: [("sfx_hit", "wav"), ("hit", "wav")]
        case .jump: [("sfx_jump", "wav"), ("jump", "wav")]
        case .ultimate: [("sfx_ultimate", "wav"), ("ultimate", "wav")]
        case .skill: [("sfx_skill", "wav"), ("skill", "wav")]
        case .victory: [("sfx_victory", "wav"), ("victory", "wav")]
        case .storyChoice: [("ui_choice", "wav"), ("choice", "wav")]
        case .reset: [("ui_reset", "wav"), ("reset", "wav")]
        case .inspect: [("folio_inspect", "wav")]
        case .soilStep: [("walk_earth", "wav")]
        case .stoneStep: [("walk_stone", "wav")]
        case .deskBell: [("ascension_bell", "wav")]
        case .talonStrike: [("talon_strike", "wav")]
        case .summons: [("yaochi_clap", "wav")]
        case .knuckles: [("knuckles", "wav")]
        case .deckLeft: [("deck_left", "wav")]
        case .deckRight: [("deck_right", "wav")]
        }
    }

    /// Set BGM state (no-op if no asset exists).
    func setBGM(_ state: BGMState) {
        if state == bgmState, bgmPlayer?.isPlaying == true { return }
        bgmPlayer?.stop()
        bgmPlayer = nil
        bgmState = state
        guard !isMuted else { stopBGM(); return }

        let track: (String, String)? = {
            switch state {
            case .none: return nil
            case .scene: return ("bgm_scene", "mp3")
            case .combat: return ("bgm_combat", "mp3")
            case .openingRain: return ("wanqing_rain_bed", "wav")
            case .rentalWindow: return ("rental_window_bed", "wav")
            case .hearth: return ("hut_hearth_bed", "wav")
            case .morningLanding: return ("landing_air_bed", "wav")
            case .flutePerformance: return ("hut_flute_phrase", "wav")
            case .hutStorm: return ("hut_storm_bed", "wav")
            }
        }()

        guard let track else { stopBGM(); return }
        guard let url = findSoundURL(track.0, track.1) else {
            // No bundled BGM yet; keep silent.
            return
        }

        do {
            let p = try AVAudioPlayer(contentsOf: url)
            p.numberOfLoops = -1
            p.volume = effectiveBGMVolume()
            p.prepareToPlay()
            p.play()
            bgmPlayer = p
        } catch {
            print("[AudioService] Failed to start BGM: \(error)")
        }
    }

    func stopBGM() {
        bgmPlayer?.stop()
        bgmPlayer = nil
        bgmState = .none
    }

    var rentalArticulation: Double { dialogue.roomArticulation }
    var rentalLineInFlight: Bool { dialogue.roomLineInFlight }

    func speakRentalLine(_ line: DialogueLine, handsetAmplified: Bool) {
        guard !isMuted, spokenLinesEnabled else { return }
        let speakerGain: Float = line.voice == .li && !handsetAmplified ? 0.70 : 1
        dialogue.play(line, inRoom: true, volume: effectiveSFXVolume() * speakerGain)
    }

    func playRentalEffect(_ effect: RentalEffect) {
        guard !isMuted else { return }
        if !playFromPool(soundName: effect.rawValue, fileExtension: "wav") {
            print("[AudioService] Missing room sound " + effect.rawValue)
        }
    }

    func endRentalScene() {
        stopDialogue()
        switch bgmState {
        case .openingRain, .rentalWindow, .hearth, .morningLanding, .hutStorm, .flutePerformance: stopBGM()
        default: break
        }
    }

    /// 播放抽卡音效
    func playGachaSound(rarity: String) {
        switch rarity {
        case "legendary":
            playSFX(.skill)
        case "epic":
            playSFX(.skill)
        case "rare":
            playSFX(.uiTap)
        default:
            playSFX(.uiTap)
        }
    }

    /// 播放UI音效
    func playUISound(_ type: UISoundType) {
        playUI(type)
    }

    /// 停止所有音效
    func stopAll() {
        stopSword()
        stopDialogue()
        sfxPools.values.flatMap { $0 }.forEach { $0.stop() }
        stopBGM()
    }

    // MARK: - Internals

    private func effectiveSFXVolume() -> Float {
        max(0, min(1, masterVolume)) * max(0, min(1, sfxVolume))
    }

    private func effectiveBGMVolume() -> Float {
        max(0, min(1, masterVolume)) * max(0, min(1, bgmVolume))
    }

    private func duckBGM(target: Float, holdSeconds: Double) {
        guard duckingEnabled else { return }
        guard let bgmPlayer else { return }

        duckTask?.cancel()
        let original = effectiveBGMVolume()
        bgmPlayer.volume = original * target
        duckTask = Task { [weak self] in
            try? await Task.sleep(for: .seconds(max(0.05, holdSeconds)))
            guard !Task.isCancelled, let self else { return }
            self.bgmPlayer?.volume = self.effectiveBGMVolume()
        }
    }

    private func playFromPool(soundName: String, fileExtension: String) -> Bool {
        guard let url = findSoundURL(soundName, fileExtension) else { return false }

        // Build pool lazily (up to 6 concurrent players per sound).
        if sfxPools[url] == nil {
            sfxPools[url] = []
            sfxPoolIndex[url] = 0
        }
        var pool = sfxPools[url] ?? []
        let maxPool = 6
        if pool.isEmpty {
            // Create 2 by default for overlap.
            for _ in 0..<2 {
                if let p = makePlayer(url: url) { pool.append(p) }
            }
        }

        if pool.isEmpty { return false }

        var idx = sfxPoolIndex[url] ?? 0
        idx = idx % max(1, pool.count)
        var player = pool[idx]
        if player.isPlaying, pool.count < maxPool, let extra = makePlayer(url: url) {
            pool.append(extra)
            player = extra
            idx = pool.count - 1
        }

        player.volume = effectiveSFXVolume()
        player.currentTime = 0
        guard player.play() else {
            print("[AudioService] Playback refused for " + url.lastPathComponent)
            return false
        }

        sfxPoolIndex[url] = (idx + 1) % max(1, pool.count)
        sfxPools[url] = pool
        return true
    }

    private func makePlayer(url: URL) -> AVAudioPlayer? {
        do {
            let p = try AVAudioPlayer(contentsOf: url)
            guard p.prepareToPlay() else {
                print("[AudioService] Could not prepare " + url.lastPathComponent)
                return nil
            }
            p.volume = effectiveSFXVolume()
            return p
        } catch {
            print("[AudioService] Failed to load audio: \(error)")
            return nil
        }
    }

    private func findSoundURL(_ name: String, _ ext: String) -> URL? {
        // Prefer SwiftPM resources when available; fallback to main bundle.
        if let u = AppResources.bundle.url(forResource: name, withExtension: ext) { return u }
        if let u = Bundle.main.url(forResource: name, withExtension: ext) { return u }
        return nil
    }
}

extension AudioService: WalkSoundSink {
    func sound(_ effect: ChapterPerformance.Sound) {
        switch effect {
        case .deskBell: playSFX(.deskBell)
        case .talonStrike: playSFX(.talonStrike)
        case .summons: playSFX(.summons)
        case .knuckles: playSFX(.knuckles)
        case .deckLeft: playSFX(.deckLeft)
        case .deckRight: playSFX(.deckRight)
        case .landing: playSFX(.stoneStep)
        case .whiteStag: playSword(.whiteStag)
        }
    }

    /// The effect of a step on `ground`, whichever foot lands and however fast.
    static func step(on ground: Ground) -> SFX {
        switch ground {
        case .soil: .soilStep
        case .stone: .stoneStep
        }
    }

    /// Plays the recording of a step on `ground`.
    func sound(_ footstep: Footstep, on ground: Ground) {
        playSFX(Self.step(on: ground))
    }
}

/// UI 音效类型
enum UISoundType: String {
    case buttonClick = "ui_click"
    case tabSwitch = "ui_tab"
    case purchase = "ui_purchase"
    case dailyClaim = "ui_daily"
    case eventAlert = "ui_alert"
    case success = "ui_success"
    case failure = "ui_failure"
}
