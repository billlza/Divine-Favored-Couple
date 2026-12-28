// RenderState.swift
// 渲染状态桥接类
// Requirements: 7.3

import Foundation
import Combine
import Metal
import simd
import GameKernel

// MARK: - Parallax Layer State

/// 视差层渲染状态
public struct ParallaxLayerState {
    /// 层 ID
    public var id: String
    /// 纹理（可选，nil 时使用 placeholder）
    public var texture: MTLTexture?
    /// 深度（permille: 0=最远, 1000=最近）
    public var depthPermille: Int32
    /// 滚动速度
    public var scrollSpeed: Int32
    /// 滚动偏移
    public var scrollOffset: Vec2
    /// 风动偏移
    public var windOffset: Vec2
    /// 透明度
    public var opacity: Float
    /// 是否响应风
    public var windEnabled: Bool
    /// 风动振幅
    public var windAmplitude: Float
    /// 风动频率
    public var windFrequency: Float
    /// 混合模式
    public var blendMode: ParallaxBlendMode
    /// 雾效乘数
    public var fogMultiplier: Float
    /// UV 滚动启用
    public var uvScrollEnabled: Bool
    /// UV 滚动速度
    public var uvScrollSpeed: Float
    /// UV 滚动偏移
    public var uvScrollOffset: Float
    /// 是否为粒子层
    public var isParticleLayer: Bool

    public init(
        id: String = "",
        texture: MTLTexture? = nil,
        depthPermille: Int32 = 500,
        scrollSpeed: Int32 = 100,
        scrollOffset: Vec2 = .zero,
        windOffset: Vec2 = .zero,
        opacity: Float = 1.0,
        windEnabled: Bool = false,
        windAmplitude: Float = 0.5,
        windFrequency: Float = 0.5,
        blendMode: ParallaxBlendMode = .normal,
        fogMultiplier: Float = 1.0,
        uvScrollEnabled: Bool = false,
        uvScrollSpeed: Float = 0.0,
        uvScrollOffset: Float = 0.0,
        isParticleLayer: Bool = false
    ) {
        self.id = id
        self.texture = texture
        self.depthPermille = depthPermille
        self.scrollSpeed = scrollSpeed
        self.scrollOffset = scrollOffset
        self.windOffset = windOffset
        self.opacity = opacity
        self.windEnabled = windEnabled
        self.windAmplitude = windAmplitude
        self.windFrequency = windFrequency
        self.blendMode = blendMode
        self.fogMultiplier = fogMultiplier
        self.uvScrollEnabled = uvScrollEnabled
        self.uvScrollSpeed = uvScrollSpeed
        self.uvScrollOffset = uvScrollOffset
        self.isParticleLayer = isParticleLayer
    }

    /// 从 ParallaxLayerConfig 创建
    public init(from config: ParallaxLayerConfig) {
        self.id = config.id
        self.texture = nil
        self.depthPermille = config.depthPermille
        self.scrollSpeed = config.scrollSpeed
        self.scrollOffset = .zero
        self.windOffset = .zero
        self.opacity = 1.0
        self.windEnabled = config.windEnabled
        self.windAmplitude = config.windAmplitude
        self.windFrequency = config.windFrequency
        self.blendMode = config.blendMode
        self.fogMultiplier = config.fogMultiplier
        self.uvScrollEnabled = config.uvScrollEnabled
        self.uvScrollSpeed = config.uvScrollSpeed
        self.uvScrollOffset = 0.0
        self.isParticleLayer = config.isParticleLayer
    }
}

// MARK: - Character Render State

/// 角色渲染状态
public struct CharacterRenderState {
    /// 纹理
    public var texture: MTLTexture?
    /// 位置
    public var position: Vec2
    /// 呼吸偏移（-1 到 1）
    public var breathingOffset: Float
    /// 眨眼帧（0=睁眼, 1=半闭, 2=闭眼）
    public var blinkFrame: Int32
    /// 风动偏移
    public var windOffset: Vec2
    /// 光晕强度（0-1）
    public var haloIntensity: Float

    public init(
        texture: MTLTexture? = nil,
        position: Vec2 = .zero,
        breathingOffset: Float = 0,
        blinkFrame: Int32 = 0,
        windOffset: Vec2 = .zero,
        haloIntensity: Float = 0
    ) {
        self.texture = texture
        self.position = position
        self.breathingOffset = breathingOffset
        self.blinkFrame = blinkFrame
        self.windOffset = windOffset
        self.haloIntensity = haloIntensity
    }
}

public enum Character3DRuntimeAssetStatus: Equatable {
    case unchecked
    case blocked(String)
    case ready(Character3DRuntimePackageDescriptor)

    public var isReady: Bool {
        if case .ready = self {
            return true
        }
        return false
    }

    public var message: String {
        switch self {
        case .unchecked:
            return "李清然 3D runtime package not checked"
        case .blocked(let reason):
            return reason
        case .ready(let descriptor):
            return "李清然 3D runtime package ready: \(descriptor.requiredRuntimeFileCount) files"
        }
    }
}

// MARK: - Fog Render State

/// 雾效渲染状态
public struct FogRenderState {
    /// 密度（permille）
    public var densityPermille: Int32
    /// 颜色 RGB（permille）
    public var colorR: Int32
    public var colorG: Int32
    public var colorB: Int32
    /// 深度开始
    public var depthStart: Float
    /// 深度结束
    public var depthEnd: Float

    public init(
        densityPermille: Int32 = 0,
        colorR: Int32 = 500,
        colorG: Int32 = 500,
        colorB: Int32 = 600,
        depthStart: Float = 0.3,
        depthEnd: Float = 1.0
    ) {
        self.densityPermille = densityPermille
        self.colorR = colorR
        self.colorG = colorG
        self.colorB = colorB
        self.depthStart = depthStart
        self.depthEnd = depthEnd
    }
}

// MARK: - VFX Render State

/// VFX 渲染状态
public struct VFXRenderState {
    /// 技能 ID
    public var skillId: String
    /// 当前阶段
    public var currentPhase: String
    /// 阶段进度（0-1）
    public var phaseProgress: Float
    /// 是否激活
    public var isActive: Bool

    public init(
        skillId: String = "",
        currentPhase: String = "",
        phaseProgress: Float = 0,
        isActive: Bool = false
    ) {
        self.skillId = skillId
        self.currentPhase = currentPhase
        self.phaseProgress = phaseProgress
        self.isActive = isActive
    }
}

// MARK: - VFX Element Render State (data-driven)

/// 来自 `SkillVFXConfig/SkillVFXController` 的“元素级”渲染状态
/// - 说明：`activeVFX` 仍用于 legacy/战斗占位 VFX；`activeVFXElements` 用于真正的数据驱动技能 VFX。
public struct VFXElementRenderState: Identifiable, Sendable, Equatable {
    public let id: String
    public var skillId: String
    public var phaseId: String
    public var element: VFXElement
    public var isActive: Bool
    public var progress: Float // 0..1（已应用 easing）

    public init(
        id: String,
        skillId: String,
        phaseId: String,
        element: VFXElement,
        isActive: Bool,
        progress: Float
    ) {
        self.id = id
        self.skillId = skillId
        self.phaseId = phaseId
        self.element = element
        self.isActive = isActive
        self.progress = progress
    }
}

// MARK: - Render State

/// 渲染状态
/// 桥接 Presentation 层和 Metal 层
@MainActor
public class RenderState: ObservableObject {

    // MARK: - Published Properties

    /// 视差层. They move with the wind every frame, so they are not published; the renderer reads them as it draws.
    public var parallaxLayers: [ParallaxLayerState] = []

    /// 雾效状态, published when the fog's settings change.
    @Published public var fogState: FogRenderState = FogRenderState()

    /// How far the fog's noise has drifted with the wind, in thousandths of the noise texture: it changes every frame,
    /// so it is not published.
    public var fogNoiseOffset: Vec2 = .zero

    /// 风相位（0-2π）. It turns every frame, so it is not published.
    public var windPhase: Float = 0

    /// 角色状态. It breathes and blinks every frame, so it is not published.
    public var characterState: CharacterRenderState = CharacterRenderState()

    /// VFX 状态
    @Published public var activeVFX: [VFXRenderState] = []

    /// 元素级 VFX（来自 `SkillVFXController`）
    @Published public var activeVFXElements: [VFXElementRenderState] = []

    /// 镜头状态. A hit's effect fades it every frame, so it is not published.
    public var cameraState: CameraState = .default

    /// 3D 角色渲染器 (可选，需要 Metal device 初始化)
    public var character3DRenderer: Character3DRenderer?

    /// 是否使用 3D 角色渲染
    @Published public var use3DCharacter: Bool = false

    /// 生产 3D 数字人资产闸门状态。只有真实 runtimePackage 通过校验后才允许开启。
    @Published public private(set) var character3DRuntimeAssetStatus: Character3DRuntimeAssetStatus = .unchecked

    /// 主角移动输入（屏幕平面：x=左右，y=上下；用于 2D/3D 共用）
    /// - 约定：上为 -1，下为 +1（与本项目 2D 正交投影 y 向下的坐标一致）
    @Published public var moveInput: SIMD2<Float> = .zero

    /// 3D 主角世界坐标（用于模型矩阵）
    @Published public var character3DPosition: SIMD3<Float> = SIMD3<Float>(0, 0, 0)

    /// 3D 主角朝向（绕 Y 轴，弧度）
    @Published public var character3DYawRadians: Float = 0

    // MARK: - 3D Character Controller (velocity-based)
    @Published public var character3DMaxSpeed: Float = 2.4         // world units / sec
    @Published public var character3DAcceleration: Float = 14.0    // higher = snappier start
    @Published public var character3DDeceleration: Float = 18.0    // higher = quicker stop
    @Published public var character3DGravity: Float = -9.8         // y-up gravity
    @Published public var character3DGroundY: Float = 0.0
    @Published public var character3DTurnResponsiveness: Float = 14.0 // 1/sec
    @Published public var character3DIsGrounded: Bool = true
    @Published public var character3DJumpImpulse: Float = 5.6        // initial jump velocity (y)

    // Internal controller state
    private var character3DVelocity: SIMD3<Float> = .zero

    /// What the arena does while the player is elsewhere or something else is in front of it.
    enum ArenaPhase: Equatable, Sendable {
        /// The road is shown instead: nothing of the arena moves, and its scene pack may not change what it shows.
        case hidden
        /// The arena is in view but not played: combat and the traveller wait while the weather goes on.
        case held
        /// The arena is played.
        case live
    }

    /// Changed only through `enterArenaPhase(_:)`.
    @Published private(set) var arenaPhase = ArenaPhase.live
    /// Where the arena's camera stands, as the angle the traveller's steering is read against:
    /// 0 at her +z side, growing towards +x, so π looks at her from the front.
    var arenaViewAzimuth: Float = .pi

    // MARK: - Combat (minimal loop)
    public struct CombatDummyState: Sendable, Equatable {
        public var name: String
        public var position: SIMD3<Float>
        public var hp: Int
        public var maxHP: Int
        public var isAlive: Bool
        public var lastMessage: String

        public init(
            name: String = "木人桩",
            position: SIMD3<Float> = SIMD3<Float>(-3.2, 0, 1.8),
            hp: Int = 600,
            maxHP: Int = 600,
            isAlive: Bool = true,
            lastMessage: String = "遭遇战待命：J 普攻 / Space 无双开战，R 重置"
        ) {
            self.name = name
            self.position = position
            self.hp = hp
            self.maxHP = maxHP
            self.isAlive = isAlive
            self.lastMessage = lastMessage
        }
    }

    @Published public var combatDummy: CombatDummyState = CombatDummyState()

    private var combatClock: Float = 0
    var arenaCombatSeconds: Float { combatClock }
    var secondsSinceWolfStrike: Float { combatEnemy.aiState == .attackCooldown ? combatClock - combatEnemy.lastAttackTime : -1 }
    private(set) var wolfStrideWeight: Float = 0
    private(set) var wolfStridePhase: Float = 0
    private(set) var defeatStarted: Float?
    var defeatSeconds: Float? { defeatStarted.map { max(0, combatClock-$0) } }
    private var lastAttackClock: Float = -999

    public struct CombatEnemyState: Sendable, Equatable {
        public enum AIState: Int, Sendable, Equatable {
            case idle = 0
            case chase = 1
            case attackCooldown = 2
            case dead = 3
        }

        public var name: String
        public var position: SIMD3<Float>
        public var hp: Int
        public var maxHP: Int
        public var isAlive: Bool
        public var aiState: AIState
        public var lastAttackTime: Float

        public init(
            name: String = "山中狂兽",
            position: SIMD3<Float> = SIMD3<Float>(2.2, 0, -4.2),
            hp: Int = 520,
            maxHP: Int = 520,
            isAlive: Bool = true,
            aiState: AIState = .chase,
            lastAttackTime: Float = -999
        ) {
            self.name = name
            self.position = position
            self.hp = hp
            self.maxHP = maxHP
            self.isAlive = isAlive
            self.aiState = aiState
            self.lastAttackTime = lastAttackTime
        }
    }

    @Published public var combatEnemy: CombatEnemyState = CombatEnemyState()
    @Published public var playerCombatHP: Int32 = 1000 // 0..1000 (local combat bar)
    @Published public var playerCombatShield: Int32 = 0 // temporary shield from combat skills
    @Published public var isCombatEngaged: Bool = false

    /// Resolve the committed loadout on contact. Opening a menu or quoting a forge cost
    /// must never grant the bonus of an item that has not actually been equipped.
    var combatProfile: (() -> SaveState?)?
    var onWolfVictory: ((StoryChoice) -> Void)?

    private func hitPower(_ base: Int, technique: String? = nil) -> Int {
        guard let profile = combatProfile?() else { return base }
        let equipped = profile.gear.bonuses.outgoing(base, skill: technique != nil)
        guard let technique else { return equipped }
        return (equipped * profile.progression.potencyPermille(for: technique) + 500) / 1000
    }

    private func potency(of skill: String) -> Int {
        combatProfile?()?.progression.potencyPermille(for: skill) ?? 1000
    }

    private var hitFxTimer: Float = 0
    private var cameraFxDuration: Float = 0.18
    private var cameraFxPeak: CameraState = .default
    private var didPresentVictoryChoice: Bool = false
    private var didEnterDefeatState: Bool = false

    // MARK: - Protagonist Combat Feel (MVP)
    private var hitStunTimer: Float = 0
    private var dodgeInvulnTimer: Float = 0
    private var dodgeLockTimer: Float = 0
    private var dodgeDashDirXZ: SIMD2<Float> = .zero
    private var lastDodgeClock: Float = -999
    private let dodgeCooldown: Float = 0.85
    private let dodgeDashSpeed: Float = 6.5
    private var combatShieldTimer: Float = 0

    // MARK: - Character Animation FSM (minimal, gameplay-driven)
    private var animationLockTimer: Float = 0
    private var animationLockedState: BoneAnimationSystem.AnimationState? = nil
    private var lastAppliedAnimationState: BoneAnimationSystem.AnimationState = .idle
    /// The arena traveller's gait, kept in step with the ground the arena moves her over, so that her walking clip
    /// plays at her pace there as it does on the road. It is made with the 3D character, which is all it serves. The
    /// arena moves her as it always has, and does not lean her into turns.
    private(set) var arenaGait: LocomotionAnimator?
    /// The arena traveller's gait is kept by the simulation's steps, as the road's is, whatever the arena's frame rate.
    private var arenaGaitClock = FixedStepClock()
    /// Ground the arena has moved her over since her gait's last step.
    private var arenaGround: Float = 0

    // MARK: - Skill Casting Pipeline (MVP)

    public struct SkillCastTimings: Sendable, Equatable {
        public var windup: Float
        public var active: Float
        public var recovery: Float
        /// VFX 触发时间点（相对 windup 起点，秒）
        /// - 说明：当前实现会把“主要 VFX/结算”对齐到 active 起点；该参数为后续加入前摇特效预留。
        public var vfxAt: Float
        /// 取消窗口（相对 windup 起点，秒；<=0 表示不可取消）
        public var cancelWindow: Float

        public init(windup: Float, active: Float, recovery: Float, vfxAt: Float, cancelWindow: Float) {
            self.windup = windup
            self.active = active
            self.recovery = recovery
            self.vfxAt = vfxAt
            self.cancelWindow = cancelWindow
        }

        public var total: Float { max(0, windup) + max(0, active) + max(0, recovery) }
    }

    public struct SkillCastHUDState: Sendable, Equatable {
        public var skillId: String
        public var displayName: String
        public var phaseLabel: String
        public var progress: Float
        public var hasBufferedSkill: Bool

        public init(
            skillId: String,
            displayName: String,
            phaseLabel: String,
            progress: Float,
            hasBufferedSkill: Bool
        ) {
            self.skillId = skillId
            self.displayName = displayName
            self.phaseLabel = phaseLabel
            self.progress = progress
            self.hasBufferedSkill = hasBufferedSkill
        }
    }

    private struct SkillCastCallbacks {
        var onCommitAtActive: (() -> Bool)?
        var onCancelled: ((String) -> Void)?
        var onFinished: (() -> Void)?
    }

    private struct SkillCastRuntime {
        enum Phase: Int, Sendable, Equatable { case windup = 0, active = 1, recovery = 2 }
        var skillId: String
        var displayName: String
        var phase: Phase
        var elapsedInPhase: Float
        var timings: SkillCastTimings
        var didCommitAtActive: Bool
        var didStrike = false
        /// Seconds since the strike connected, counted through the hit-stop; nil until then and for a miss.
        var sinceContact: Float? = nil
        /// What is left of the connected strike's hit-stop, in seconds.
        var hitStop: Float = 0
        var callbacks: SkillCastCallbacks
    }

    private var currentCast: SkillCastRuntime? = nil
    private var bufferedCast: SkillCastRuntime? = nil
    private var swordOrigin = SIMD3<Float>.zero
    private var swordTarget = SIMD3<Float>.zero
    private var swordHeading: Float = 0

    /// A cast cut short or just ended as the picture last showed it, `since` seconds of arena play ago.
    struct SwordEcho: Equatable {
        let moment: SwordMoment
        var since: Float

        /// The cast as the picture shows it now: its own time stands where it was cut while the picture lets go of it,
        /// but a blow it had landed plays out on contact time, as it does through a hit-stop, so its flash, bloom and
        /// jolt die away as quickly as they would have.
        var shown: SwordMoment {
            var shown = moment
            shown.fade = 1 - SwordMoment.ease(0, RenderState.swordEchoLife, since)
            shown.sinceContact = moment.sinceContact.map { $0 + since }
            return shown
        }
    }

    /// The cast's moment as the picture last showed it, and what the picture still holds of casts cut short, oldest
    /// first, while it lets go of each over `swordEchoLife` seconds of arena play.
    private var shownMoment: SwordMoment? = nil
    private var castEchoes: [SwordEcho] = []
    /// Seconds over which the picture lets go of a cast cut short.
    nonisolated static let swordEchoLife: Float = 0.25
    /// The most casts cut short the picture holds at once. A cast is cut short at most once an update, by a dodge, a
    /// blow or a cast started over it in its wind-up. Only casts cut short again and again, every frame or two, as when
    /// a dodge and the casts are pressed together over and over, come to more inside one echo's life.
    static let swordEchoCapacity = 8

    /// `echoes` and a cast `cut` short just now, no more of them than `swordEchoCapacity`: with one too many, the one
    /// the picture holds least of, as a cast cut short in its first frames is, is let go of at once, oldest or newest.
    static func holding(_ echoes: [SwordEcho], adding cut: SwordMoment) -> [SwordEcho] {
        var held = echoes + [SwordEcho(moment: cut, since: 0)]
        if held.count > swordEchoCapacity,
           let least = held.indices.min(by: { held[$0].shown.hold < held[$1].shown.hold }) {
            held.remove(at: least)
        }
        return held
    }

    /// What the picture still holds of casts cut short or just ended, oldest first, each fading out; none while the road
    /// is shown. Only the picture reads them: for the fight those casts are over.
    var swordEchoes: [SwordMoment] { castEchoes.map(\.shown) }

    /// Every cast moment the picture shows: what it still holds of casts cut short, oldest first, then the cast under
    /// way. Each poses her, frames the lens and draws over the ones before it. Her steel goes into cloud with her
    /// whichever cast took her there, so each moment carries how far the others hold her in cloud.
    var swordMomentsShown: [SwordMoment] {
        var moments = swordEchoes + (swordMoment.map { [$0] } ?? [])
        let clouds = moments.map(\.bodyDissolve)
        for index in moments.indices {
            moments[index].cloudAround = clouds.indices.lazy.filter { $0 != index }.map { clouds[$0] }.max() ?? 0
        }
        return moments
    }

    /// The lens the sword casts the picture shows frame from the player's `base` framing. A cast cut short lets go of
    /// the lens gradually, and a cast started over it frames from wherever that leaves the lens.
    func castCamera(_ base: CameraPose, reduceMotion: Bool, aspect: Float = 1) -> CameraPose {
        swordMomentsShown.reduce(base) { lens, moment in
            moment.camera(lens, reduceMotion: reduceMotion, aspect: aspect)
        }
    }

    /// Notes the cast's moment as the picture shows it now. When the moment the picture last showed does not carry on
    /// into this one, because its cast was cut short, replaced or has ended, the picture lets go of that moment
    /// gradually. While the road is shown no moment is, and entering it let go of those shown before.
    private func noteSwordMoment() {
        let now = swordMoment
        // A moment that had already closed, as one does in a cast's last frames, leaves nothing to let go of.
        if let last = shownMoment, last.closing > 0, now?.form != last.form || (now?.seconds ?? 0) < last.seconds {
            castEchoes = Self.holding(castEchoes, adding: last)
        }
        shownMoment = now
    }

    var swordMoment: SwordMoment? {
        guard arenaPhase != .hidden, let cast = currentCast, let form = SwordForm(rawValue: cast.skillId) else { return nil }
        let before: Float
        switch cast.phase {
        case .windup: before = 0
        case .active: before = cast.timings.windup
        case .recovery: before = cast.timings.windup + cast.timings.active
        }
        return SwordMoment(form: form, seconds: before + cast.elapsedInPhase, origin: swordOrigin, target: swordTarget,
                           heading: swordHeading, sinceContact: cast.sinceContact,
                           mount: SwordMount(loadout: combatProfile?()?.gear))
    }

    /// Moves the current cast's contact time on by `dt` and spends its hit-stop. Returns the part of `dt` the fight
    /// stands still: all of it while the hit-stop lasts, none once it has passed or before anything was struck.
    private func advanceContact(_ dt: Float) -> Float {
        guard var cast = currentCast else { return 0 }
        cast.sinceContact? += dt
        let held = min(dt, cast.hitStop)
        cast.hitStop -= held
        currentCast = cast
        return held
    }

    private func aimSword(_ form: SwordForm) {
        swordOrigin = character3DPosition
        swordHeading = character3DYawRadians
        let forward = SIMD3(sin(swordHeading), Float(0), -cos(swordHeading))
        if form == .cloudWithoutForm {
            swordTarget = swordOrigin + SIMD3(cos(swordHeading), 0, sin(swordHeading)) * form.reach
            return
        }
        let position = nearestSwordTarget(in: form.reach)
        swordTarget = position ?? (swordOrigin + forward * form.reach)
        let delta = swordTarget - swordOrigin
        if hypot(delta.x, delta.z) > 0.04 { swordHeading = atan2(delta.x, -delta.z) }
        character3DYawRadians = swordHeading
    }

    private func nearestSwordTarget(in reach: Float) -> SIMD3<Float>? {
        let options = [(combatEnemy.isAlive, combatEnemy.position), (combatDummy.isAlive, combatDummy.position)]
        return options.filter { $0.0 && distanceXZ(character3DPosition, $0.1) <= reach }
            .min { distanceXZ(character3DPosition, $0.1) < distanceXZ(character3DPosition, $1.1) }?.1
    }

    /// Lands `form` on its authored beat. Returns whether the stroke connected with anyone in reach.
    private func strike(_ form: SwordForm) -> Bool {
        if form == .cloudWithoutForm {
            character3DPosition.x = swordTarget.x
            character3DPosition.z = swordTarget.z
            character3DVelocity.x = 0
            character3DVelocity.z = 0
            dodgeInvulnTimer = max(dodgeInvulnTimer, 0.52 * Float(potency(of: form.rawValue)) / 1000)
            setCombatMessage("云霓无相 · 化云脱身")
            return false
        }
        let contact = nearestSwordTarget(in: form.reach)
        if let contact { swordTarget = contact }
        let damage: Int
        switch form {
        case .startledBough: damage = 95
        case .drivingRain: damage = 175
        case .dappledCanopy: damage = 160
        case .breakingWaves: damage = 155
        case .whiteStag: damage = 205
        case .overCangzhou: damage = 185
        case .daoOne: damage = 330
        case .cloudWithoutForm: return false
        }
        _ = damageNearestCombatTarget(damage: hitPower(damage, technique: form.rawValue), range: form.reach,
                                      hitVerb: form.title, defeatVerb: form.title)
        return contact != nil
    }

    @Published public private(set) var skillCastHUD: SkillCastHUDState? = nil

    /// 苍云界场景渲染器
    public var cangyunSceneRenderer: CangyunSceneRenderer?

    /// 是否使用程序化苍云界场景
    @Published public var useCangyunScene: Bool = false

    // MARK: - Scene Pack Textures (Fog/Particles)

    /// 场景包提供的雾噪声纹理（优先用 pack；缺失时可为 nil 由渲染端回退程序化）
    @Published public var scenePackFogNoiseTexture: MTLTexture?

    /// 场景包提供的深度遮罩纹理（depth mask）
    @Published public var scenePackFogDepthMaskTexture: MTLTexture?

    /// 雾噪声缩放（用于 shader）
    @Published public var scenePackFogNoiseScale: Float = 2.5

    /// 场景包提供的粒子 sprite 纹理（为性能考虑，2D path 使用单一 sprite atlas/texture）
    @Published public var scenePackParticleSpriteTexture: MTLTexture?

    /// 场景包按粒子类型提供的贴图（dust/lightPoint/spiritualEnergy）
    @Published public var scenePackParticleTexturesByType: [ParticleType: MTLTexture] = [:]

    /// 2D 粒子系统配置（pack 驱动；缺失时使用 CangyunSceneConfig 默认）
    @Published public var parallaxParticleConfig: ParticleConfig = CangyunSceneConfig.particles

    /// 粒子模拟参数（由 pack emitter lifetime 等推导）
    public struct ParticleSimParams: Sendable, Equatable {
        public var minLife: Float
        public var maxLife: Float
        public var size: Float
        public var baseAlpha: Float
        public var baseColor: SIMD3<Float>
    }

    @Published public var particleSimParamsByType: [ParticleType: ParticleSimParams] = [
        .dust: ParticleSimParams(minLife: 4, maxLife: 8, size: 3.0, baseAlpha: 0.35, baseColor: SIMD3<Float>(0.8, 0.8, 0.85)),
        .lightPoint: ParticleSimParams(minLife: 3, maxLife: 6, size: 4.0, baseAlpha: 0.55, baseColor: SIMD3<Float>(1.0, 0.95, 0.8)),
        .spiritualEnergy: ParticleSimParams(minLife: 5, maxLife: 10, size: 5.0, baseAlpha: 0.6, baseColor: SIMD3<Float>(0.7, 0.8, 1.0))
    ]

    // MARK: - PostProcess Tuning (Fog/Occlusion/Bloom)

    public struct FogPostProcessState: Sendable, Equatable {
        public var multiplier: Float
        public var noiseScale: Float
        public var noiseSpeed: Float

        public init(multiplier: Float = 1.0, noiseScale: Float = 2.5, noiseSpeed: Float = 1.0) {
            self.multiplier = multiplier
            self.noiseScale = noiseScale
            self.noiseSpeed = noiseSpeed
        }
    }

    public struct OcclusionPostProcessState: Sendable, Equatable {
        public var enabled: Bool
        public var threshold: Float
        public var knee: Float
        public var intensity: Float

        public init(enabled: Bool = true, threshold: Float = 0.55, knee: Float = 0.25, intensity: Float = 1.4) {
            self.enabled = enabled
            self.threshold = threshold
            self.knee = knee
            self.intensity = intensity
        }
    }

    public struct BloomPostProcessState: Sendable, Equatable {
        public var enabled: Bool
        public var threshold: Float
        public var knee: Float
        public var intensity: Float

        public init(enabled: Bool = true, threshold: Float = 0.8, knee: Float = 0.2, intensity: Float = 0.6) {
            self.enabled = enabled
            self.threshold = threshold
            self.knee = knee
            self.intensity = intensity
        }
    }

    public enum TonemapMode: Int32, CaseIterable, Identifiable, Sendable {
        case none = 0
        case aces = 1
        case hable = 2

        public var id: Int32 { rawValue }

        public var title: String {
            switch self {
            case .none: return "None"
            case .aces: return "ACES"
            case .hable: return "Hable"
            }
        }
    }

    public enum ColorLUTMode: Int32, CaseIterable, Identifiable, Sendable {
        case none = 0
        case warm = 1
        case cool = 2
        case tealOrange = 3
        case purpleMist = 4

        public var id: Int32 { rawValue }

        public var title: String {
            switch self {
            case .none: return "None"
            case .warm: return "Warm"
            case .cool: return "Cool"
            case .tealOrange: return "Teal/Orange"
            case .purpleMist: return "Purple"
            }
        }
    }

    public struct ColorGradingPostProcessState: Sendable, Equatable {
        public var enabled: Bool
        public var tonemapMode: TonemapMode
        /// White balance temperature. -1 = cooler, +1 = warmer.
        public var temperature: Float
        /// White balance tint. -1 = magenta, +1 = green.
        public var tint: Float
        /// 3D LUT mode (look preset). `.none` means bypass.
        public var lutMode: ColorLUTMode
        /// LUT strength (0..1). Only applies when `lutMode != .none`.
        public var lutStrength: Float
        /// 曝光（乘数），1.0 = 不变
        public var exposure: Float
        /// 对比（围绕 0.5 拉伸），1.0 = 不变
        public var contrast: Float
        /// 饱和度，1.0 = 不变
        public var saturation: Float

        public init(
            enabled: Bool = false,
            tonemapMode: TonemapMode = .aces,
            temperature: Float = 0.0,
            tint: Float = 0.0,
            lutMode: ColorLUTMode = .none,
            lutStrength: Float = 1.0,
            exposure: Float = 1.0,
            contrast: Float = 1.0,
            saturation: Float = 1.0
        ) {
            self.enabled = enabled
            self.tonemapMode = tonemapMode
            self.temperature = temperature
            self.tint = tint
            self.lutMode = lutMode
            self.lutStrength = lutStrength
            self.exposure = exposure
            self.contrast = contrast
            self.saturation = saturation
        }
    }

    @Published public var fogPP: FogPostProcessState = FogPostProcessState()
    @Published public var occlusionPP: OcclusionPostProcessState = OcclusionPostProcessState()
    @Published public var bloomPP: BloomPostProcessState = BloomPostProcessState()
    @Published public var colorGradingPP: ColorGradingPostProcessState = ColorGradingPostProcessState()

    // MARK: - AAA Visual Quality (Resolution / TAA)

    /// Enable dynamic resolution: the scale frames are drawn at follows the GPU's times (see `ResolutionGovernor`).
    @Published public var dynamicResolutionEnabled: Bool = true

    /// Static internal render scale (permille). Used when dynamic resolution is disabled.
    /// 1000 = 1.0x (native), 700 = 0.7x, etc.
    @Published public var renderScalePermille: Int32 = 1000

    /// The scale frames are drawn at while dynamic resolution is off: `renderScalePermille`, kept within the 0.60 to
    /// 1.00 frames are drawn at, as the settings offer it.
    var fixedRenderScale: Float {
        min(1, max(ResolutionGovernor.Step.coarsest.scale, Float(renderScalePermille) / 1000))
    }

    /// Enable TAA-lite resolve (history accumulation) before final upscaling/FXAA.
    /// Disabled by default because the current renderer does not output motion
    /// vectors; accumulating history on moving 3D silhouettes creates obvious
    /// robe/hair ghost trails.
    @Published public var taaEnabled: Bool = false

    /// TAA history feedback (permille). 900 = keep 90% history.
    @Published public var taaFeedbackPermille: Int32 = 900

    /// TAA depth rejection threshold (permille). Larger = more aggressive reset on depth changes.
    @Published public var taaDepthRejectPermille: Int32 = 15

    public enum VisualQualityTier: Int, CaseIterable, Identifiable, Sendable {
        case low = 0
        case medium = 1
        case high = 2
        case ultra = 3

        public var id: Int { rawValue }
        public var title: String {
            switch self {
            case .low: return "Low"
            case .medium: return "Medium"
            case .high: return "High"
            case .ultra: return "Ultra"
            }
        }
    }

    /// Unified quality preset that drives post-process tiers and stability knobs.
    @Published public var visualQualityTier: VisualQualityTier = .high {
        didSet { applyVisualQualityTier() }
    }

    /// SSAO controls (PP).
    @Published public var ssaoEnabled: Bool = true
    @Published public var ssaoStrength: Float = 0.85
    @Published public var ssaoRadiusPx: Float = 2.0
    @Published public var ssaoBias: Float = 0.0015

    /// Shadow controls.
    @Published public var shadowStrength: Float = 0.65
    @Published public var shadowBias: Float = 0.002

    // MARK: - Scene Pack Reload State
    @Published public var hotReloadEnabled: Bool = false
    @Published public var lastPackReloadTime: Date?
    @Published public var lastPackWarnings: [String] = []
    private var hotReloadTask: Task<Void, Never>?
    private var lastSceneJsonMTime: Date?
    private var lastLoadedPackId: String?
    private var lastLoadedPackVersion: String?
    private(set) var usesBundledTrainingCourt = false
    private var lastLoadedPackPath: URL?
    private weak var textureManagerRef: TextureManager?

    // MARK: - God Rays Render State (for PostProcess)

    public struct GodRayRenderState: Sendable, Equatable {
        public var enabled: Bool
        public var lightPosition01: SIMD2<Float>   // 0..1
        public var intensityPermille: Int32
        public var samples: Int32
        public var decay: Float
        public var density: Float
        public var weight: Float
        public var exposure: Float

        public init(
            enabled: Bool = true,
            lightPosition01: SIMD2<Float> = SIMD2<Float>(0.7, 0.2),
            intensityPermille: Int32 = 300,
            samples: Int32 = 48,
            decay: Float = 0.95,
            density: Float = 0.95,
            weight: Float = 0.35,
            exposure: Float = 0.9
        ) {
            self.enabled = enabled
            self.lightPosition01 = lightPosition01
            self.intensityPermille = intensityPermille
            self.samples = samples
            self.decay = decay
            self.density = density
            self.weight = weight
            self.exposure = exposure
        }
    }

    @Published public var godRayState: GodRayRenderState = GodRayRenderState()

    /// 场景资产包加载器
    private let scenePackLoader = SceneAssetLoader()
    private var didAttemptScenePackLoad = false

    // MARK: - Skill VFX (data-driven)

    private let skillVFXController: SkillVFXController = SkillVFXController()
    private var vfxElementsById: [String: VFXElementRenderState] = [:]

    // Environment-driven fog multiplier (permille -> float)
    private var baseFogPPMultiplier: Float = 1.0
    private var environmentFogMultiplier: Float = 1.0

    // MARK: - Private Properties

    /// 呼吸相位
    private var breathingPhase: Float = 0

    /// 眨眼计时器
    private var blinkTimer: Float = 0
    private var nextBlinkTime: Float = 2.0
    private var isBlinking: Bool = false
    private var blinkProgress: Float = 0

    /// 风配置
    private var windStrength: Float = 0.5
    private var windSpeed: Float = 1.0
    private var windDirection: Float = Float.pi * 0.75  // 右→左上

    /// 相机位置（用于视差滚动）
    private var cameraPosition: Vec2 = .zero

    // MARK: - Initialization

    public init() {
        // SwiftPM resources for the executable target are usually in AppResources.bundle (not Bundle.main).
        // Register it so GameKernel's AssetPackPathFinder can locate `Packs/<packId>/<version>/...` at runtime.
        if let url = AppResources.bundle.resourceURL {
            AssetPackPathFinder.registerAdditionalBundleResourceRoot(url)
        }
        setupDefaultLayers()
        baseFogPPMultiplier = fogPP.multiplier
        wireSkillVFXController()
        applyVisualQualityTier()
    }

    private func wireSkillVFXController() {
        // Environment effects → fog multiplier
        skillVFXController.onEnvironmentEffectChanged = { [weak self] effects in
            guard let self else { return }
            if let mult = effects?.fogDensityMultFloat {
                self.environmentFogMultiplier = mult
            } else {
                self.environmentFogMultiplier = 1.0
            }
            self.applyEffectiveFogMultiplier()
        }

        // Element state → publish element render states for MetalView
        skillVFXController.onElementStateChanged = { [weak self] elementState in
            guard let self else { return }

            let controllerState = self.skillVFXController.getState()
            let skillId = controllerState.skillId ?? "unknown"
            let phaseId = controllerState.currentPhaseId ?? "phase"

            // Stable-ish id so updates replace the same element instance.
            // (In the future we can extend with instance index if we allow overlapping plays.)
            let id = "\(skillId)|\(phaseId)|\(elementState.element.type.rawValue)|\(elementState.element.position.rawValue)|\(elementState.element.renderMode.rawValue)|\(elementState.element.texture ?? "procedural")"

            var next = self.vfxElementsById[id] ?? VFXElementRenderState(
                id: id,
                skillId: skillId,
                phaseId: phaseId,
                element: elementState.element,
                isActive: elementState.isActive,
                progress: elementState.progress
            )
            next.skillId = skillId
            next.phaseId = phaseId
            next.element = elementState.element
            next.isActive = elementState.isActive
            next.progress = elementState.progress

            self.vfxElementsById[id] = next
            self.activeVFXElements = self.vfxElementsById.values
                .filter { $0.isActive }
                .sorted { $0.id < $1.id }
        }
    }

    private func applyEffectiveFogMultiplier() {
        let effective = max(0.0, min(3.0, baseFogPPMultiplier * environmentFogMultiplier))
        fogPP.multiplier = effective
    }

    private func applyVisualQualityTier() {
        switch visualQualityTier {
        case .low:
            dynamicResolutionEnabled = true
            renderScalePermille = 850
            taaEnabled = false
            taaFeedbackPermille = 850
            ssaoEnabled = false
            ssaoStrength = 0.0
            ssaoRadiusPx = 1.0
            shadowStrength = 0.35
            godRayState.enabled = false
            bloomPP.intensity = 0.35
        case .medium:
            dynamicResolutionEnabled = true
            renderScalePermille = 900
            taaEnabled = false
            taaFeedbackPermille = 880
            ssaoEnabled = true
            ssaoStrength = 0.55
            ssaoRadiusPx = 1.5
            shadowStrength = 0.55
            godRayState.enabled = false
            godRayState.samples = 32
            bloomPP.intensity = 0.5
        case .high:
            dynamicResolutionEnabled = true
            renderScalePermille = 1000
            taaEnabled = false
            taaFeedbackPermille = 900
            ssaoEnabled = true
            ssaoStrength = 0.85
            ssaoRadiusPx = 2.0
            shadowStrength = 0.65
            godRayState.enabled = false
            godRayState.samples = 48
            bloomPP.intensity = 0.6
        case .ultra:
            dynamicResolutionEnabled = false
            renderScalePermille = 1000
            taaEnabled = false
            taaFeedbackPermille = 930
            ssaoEnabled = true
            ssaoStrength = 1.05
            ssaoRadiusPx = 2.5
            shadowStrength = 0.75
            godRayState.enabled = false
            godRayState.samples = 64
            bloomPP.intensity = 0.7
        }
    }

    private func setupDefaultLayers() {
        // 使用苍云界配置创建 8 层视差背景
        let quality = WindowConfig.currentQualityLevel
        let configs = CangyunSceneConfig.layers(for: quality)
        parallaxLayers = configs.map { ParallaxLayerState(from: $0) }

        // 应用质量档位的雾效配置
        let fogConfig = CangyunSceneConfig.fogConfig(for: quality)
        fogState = FogRenderState(
            densityPermille: fogConfig.densityPermille,
            colorR: fogConfig.colorR,
            colorG: fogConfig.colorG,
            colorB: fogConfig.colorB,
            depthStart: Float(fogConfig.depthStart) / 1000.0,
            depthEnd: Float(fogConfig.depthEnd) / 1000.0
        )

        // Default fog postprocess multiplier baseline (can be overridden by scene pack / environment effects)
        baseFogPPMultiplier = fogPP.multiplier
        applyEffectiveFogMultiplier()

        // 应用风场配置
        let windConfig = CangyunSceneConfig.wind
        windStrength = Float(windConfig.strengthPermille) / 1000.0
        windSpeed = Float(windConfig.phaseSpeed) / 100.0
        windDirection = windConfig.directionRadians

        // 默认 God Rays（与 CangyunSceneConfig 同步）
        let gr = CangyunSceneConfig.godRays
        godRayState = GodRayRenderState(
            enabled: gr.enabled,
            lightPosition01: SIMD2<Float>(gr.positionX, gr.positionY),
            intensityPermille: gr.intensityPermille,
            samples: gr.samples,
            decay: 0.95,
            density: 0.95,
            weight: 0.35,
            exposure: 0.9
        )
    }

    /// 按深度排序的视差层（用于渲染）
    /// Property 1: 深度排序 - 低 depthPermille 先渲染（在后面）
    public var sortedParallaxLayers: [ParallaxLayerState] {
        return parallaxLayers.sorted { $0.depthPermille < $1.depthPermille }
    }

    // MARK: - Update

    /// 更新渲染状态
    /// The ambience (wind, fog, breathing, effects) always moves on; combat, the traveller and her
    /// animation only while the arena is played.
    /// - Parameter dt: 时间增量（秒）
    public func update(dt: Float) {
        guard dt.isFinite, dt > 0 else { return }
        let dt = min(dt, 0.05)
        let played = arenaPhase == .live
        if played {
            for index in castEchoes.indices { castEchoes[index].since += dt }
            castEchoes.removeAll { $0.since >= Self.swordEchoLife }
        }
        // A cast cut short since the last update, by a blow, a dodge or a cast started over it, or one that has just
        // ended, is let go of from here, before the frame is drawn.
        defer { noteSwordMoment() }
        // A connected strike stops the fight, not the weather, for its hit-stop.
        let fought = played ? dt - advanceContact(dt) : 0
        combatClock += fought
        updateWind(dt: dt)
        updateBreathing(dt: dt)
        updateBlink(dt: dt)
        updateParallaxWindOffset()
        updateParallaxScroll()
        updateCharacterAnimation()
        updateSkillVFX(dt: dt)
        updateSkillCasting(dt: fought)
        updateVFX(dt: dt)
        guard fought > 0 else { return }
        let start = character3DPosition
        updatePlayerMovement(dt: fought)
        followArenaGait(from: start, seconds: fought)
        updateCombat(dt: fought)
        updateCharacterAnimationFSM(dt: fought)
    }

    /// Moves the arena into `phase`. Leaving play stops the traveller; coming back from the road loads
    /// the scene pack that arrived, or failed to, while it was away, and returns that load.
    @discardableResult
    func enterArenaPhase(_ phase: ArenaPhase) -> Task<Void, Never>? {
        let previous = arenaPhase
        guard phase != previous else { return nil }
        arenaPhase = phase
        if currentCast.flatMap({ SwordForm(rawValue: $0.skillId) }) != nil { AudioService.shared.holdSword(phase != .live) }
        if previous == .live { haltArena() }
        // The road shows no cast, and the arena it gives way to shows nothing of the casts shown before it: the picture
        // lets go of them here, not in an update that may never come while the road is shown.
        if phase == .hidden {
            shownMoment = nil
            castEchoes = []
        }
        guard previous == .hidden, lastLoadedPackId == nil else { return nil }
        return reloadScenePackNow()
    }

    private func updateSkillVFX(dt: Float) {
        // Drive `SkillVFXController` timelines.
        skillVFXController.update(dt: dt)

        // Prune inactive elements (avoid keeping old ids around forever).
        if !vfxElementsById.isEmpty {
            vfxElementsById = vfxElementsById.filter { $0.value.isActive }
            if activeVFXElements.count != vfxElementsById.count {
                activeVFXElements = vfxElementsById.values.sorted { $0.id < $1.id }
            }
        }
    }

    private func updateSkillCasting(dt: Float) {
        guard dt > 0 else { return }
        guard var cast = currentCast else {
            if skillCastHUD != nil {
                skillCastHUD = nil
            }
            return
        }

        cast.elapsedInPhase += dt

        func advancePhase(_ next: SkillCastRuntime.Phase, after duration: Float) {
            cast.phase = next
            cast.elapsedInPhase -= max(0, duration)
        }

        switch cast.phase {
        case .windup:
            if cast.elapsedInPhase >= max(0, cast.timings.windup) {
                advancePhase(.active, after: cast.timings.windup)
                // Active start = 命中窗口：在这里做结算（扣费/CD）+ 触发主要 VFX/动画
                if !cast.didCommitAtActive {
                    let ok = cast.callbacks.onCommitAtActive?() ?? true
                    cast.didCommitAtActive = true
                    if ok {
                        if let form = SwordForm(rawValue: cast.skillId) {
                            AudioService.shared.playSword(form)
                        } else {
                            activateVFX(skillId: cast.skillId)
                            trigger3DSkillAnimation(skillId: cast.skillId)
                        }
                    } else {
                        // Commit failed → treat as cancelled/fizzle
                        cast.callbacks.onCancelled?("commit_failed")
                        currentCast = nil
                        skillCastHUD = nil
                        // Also cancel buffered cast to avoid stuck pending closures.
                        if let buf = bufferedCast {
                            buf.callbacks.onCancelled?("commit_failed_cancel_buffer")
                            bufferedCast = nil
                        }
                        return
                    }
                }
            }
        case .active:
            if cast.elapsedInPhase >= max(0, cast.timings.active) {
                advancePhase(.recovery, after: cast.timings.active)
            }
        case .recovery:
            if cast.elapsedInPhase >= max(0, cast.timings.recovery) {
                cast.callbacks.onFinished?()
                currentCast = nil
                // Consume buffered cast if any
                if let buffered = bufferedCast {
                    bufferedCast = nil
                    startSkillCast(
                        skillId: buffered.skillId,
                        displayName: buffered.displayName,
                        timings: buffered.timings,
                        callbacks: buffered.callbacks
                    )
                } else {
                    skillCastHUD = nil
                }
                return
            }
        }

        if cast.phase == .active, cast.didCommitAtActive, !cast.didStrike,
           let form = SwordForm(rawValue: cast.skillId),
           cast.elapsedInPhase + 0.0001 >= Float(form.impactFrame - form.beats.release) / 30 {
            cast.didStrike = true
            if strike(form) {
                cast.sinceContact = 0
                cast.hitStop = form.hitStop
            }
        }
        currentCast = cast
        publishSkillCastHUD(cast)
    }

    private func publishSkillCastHUD(_ cast: SkillCastRuntime) {
        let duration: Float
        let phaseLabel: String
        switch cast.phase {
        case .windup:
            duration = max(0.01, cast.timings.windup)
            phaseLabel = "起手"
        case .active:
            duration = max(0.01, cast.timings.active)
            phaseLabel = "生效"
        case .recovery:
            duration = max(0.01, cast.timings.recovery)
            phaseLabel = "收招"
        }

        skillCastHUD = SkillCastHUDState(
            skillId: cast.skillId,
            displayName: cast.displayName,
            phaseLabel: phaseLabel,
            progress: max(0, min(1, cast.elapsedInPhase / duration)),
            hasBufferedSkill: bufferedCast != nil
        )
    }

    /// 中断当前（与缓冲的）技能释放，不触发结算
    public func interruptSkillCasting(reason: String, cancelBuffered: Bool = true) {
        if let cast = currentCast {
            if SwordForm(rawValue: cast.skillId) != nil { AudioService.shared.stopSword() }
            cast.callbacks.onCancelled?(reason)
        }
        currentCast = nil
        skillCastHUD = nil

        if cancelBuffered, let buf = bufferedCast {
            buf.callbacks.onCancelled?("buffer_cancelled:\(reason)")
            bufferedCast = nil
        }
    }

    private func lock3DAnimation(_ state: BoneAnimationSystem.AnimationState, seconds: Float) {
        animationLockedState = state
        animationLockTimer = max(animationLockTimer, max(0.05, seconds))
        apply3DAnimationStateIfNeeded(state)
    }

    private func apply3DAnimationStateIfNeeded(_ state: BoneAnimationSystem.AnimationState) {
        guard state != lastAppliedAnimationState else { return }
        lastAppliedAnimationState = state
        set3DAnimationState(state)
    }

    private func updateCharacterAnimationFSM(dt: Float) {
        guard use3DCharacter, character3DRenderer != nil else { return }

        // If locked (attack/skill/jump/hit), keep that state for the lock duration.
        if animationLockTimer > 0, let locked = animationLockedState {
            animationLockTimer = max(0, animationLockTimer - dt)
            apply3DAnimationStateIfNeeded(locked)
            if animationLockTimer == 0 {
                animationLockedState = nil
            }
            return
        }

        // Otherwise choose a base state from movement + combat context.
        let vx = character3DVelocity.x
        let vz = character3DVelocity.z
        let speed2 = vx * vx + vz * vz
        let moving = speed2 > 0.02

        // If an enemy is alive and nearby, stay in combat-ready stance even when standing still.
        let enemyNearby: Bool = {
            guard combatEnemy.isAlive else { return false }
            let dx = combatEnemy.position.x - character3DPosition.x
            let dz = combatEnemy.position.z - character3DPosition.z
            let d2 = dx * dx + dz * dz
            return d2 < (5.0 * 5.0)
        }()

        let base: BoneAnimationSystem.AnimationState = moving ? .walking : (enemyNearby ? .combatReady : .idle)
        apply3DAnimationStateIfNeeded(base)
    }

    private func updateVFX(dt: Float) {
        guard !activeVFX.isEmpty else { return }

        func duration(for skillId: String) -> Float {
            switch skillId {
            case "combat_attack": return 0.25
            case "combat_hit": return 0.35
            case "combat_ultimate": return 0.6
            case "ultimate": return 0.6
            case "attack": return 0.25
            case "skill_u", "skill_i", "skill_o", "skill_l": return 0.45
            default: return 0.4
            }
        }

        for i in activeVFX.indices {
            guard activeVFX[i].isActive else { continue }
            let d = max(0.1, duration(for: activeVFX[i].skillId))
            activeVFX[i].phaseProgress = min(1.0, activeVFX[i].phaseProgress + dt / d)
            if activeVFX[i].phaseProgress >= 1.0 {
                activeVFX[i].isActive = false
            }
        }
        activeVFX.removeAll(where: { !$0.isActive })
    }

    private func updateCombat(dt: Float) {
        // Timers
        if hitStunTimer > 0 { hitStunTimer = max(0, hitStunTimer - dt) }
        if dodgeInvulnTimer > 0 { dodgeInvulnTimer = max(0, dodgeInvulnTimer - dt) }
        if dodgeLockTimer > 0 { dodgeLockTimer = max(0, dodgeLockTimer - dt) }
        if combatShieldTimer > 0 {
            combatShieldTimer = max(0, combatShieldTimer - dt)
            if combatShieldTimer == 0, playerCombatShield > 0 {
                playerCombatShield = 0
                combatDummy.lastMessage = "金钟护体消散"
            }
        }

        // Decay hit effects
        if hitFxTimer > 0 {
            hitFxTimer = max(0, hitFxTimer - dt)
            let t = max(0, min(1, hitFxTimer / max(0.01, cameraFxDuration)))
            cameraState.zoomPermille = 1000 + Int32(Float(cameraFxPeak.zoomPermille - 1000) * t)
            cameraState.vignetteIntensityPermille = Int32(Float(cameraFxPeak.vignetteIntensityPermille) * t)
            cameraState.glowIntensityPermille = Int32(Float(cameraFxPeak.glowIntensityPermille) * t)
            cameraState.shakeOffset = Vec2(
                x: Int32(Float(cameraFxPeak.shakeOffset.x) * t),
                y: Int32(Float(cameraFxPeak.shakeOffset.y) * t)
            )
            if hitFxTimer == 0 {
                cameraState = .default
            }
        }

        // Enemy AI: chase + melee attack
        guard combatEnemy.isAlive else { return }
        guard playerCombatHP > 0 else { wolfStrideWeight = 0; return }

        var e = combatEnemy
        let p = character3DPosition
        let dx = p.x - e.position.x
        let dz = p.z - e.position.z
        let dist = sqrt(dx * dx + dz * dz)
        if !isCombatEngaged {
            if dist <= 2.8 {
                startCombatEncounter(message: "狂兽察觉你的气息，战斗开始！")
            } else {
                e.aiState = .idle
                combatEnemy = e
                return
            }
        }

        let attackRange: Float = 1.7
        let chaseSpeed: Float = 1.35
        let attackCooldown: Float = 1.1

        if dist > attackRange {
            e.aiState = .chase
            // simple steering toward player
            let step = min(dist - attackRange, chaseSpeed * dt)
            e.position.x += dx / dist * step
            e.position.z += dz / dist * step
            wolfStridePhase = (wolfStridePhase + step * 7.8).truncatingRemainder(dividingBy: 2 * .pi)
            wolfStrideWeight = min(1, wolfStrideWeight + dt * 8)
        } else {
            wolfStrideWeight = max(0, wolfStrideWeight - dt*8)
            // Keep the animal's body clear of the traveller even when she walks or dodges into it.
            if dist < 1.24 {
                let away = dist > 0.001 ? SIMD2(-dx,-dz)/dist : SIMD2(-sin(character3DYawRadians),cos(character3DYawRadians))
                e.position.x = p.x + away.x*1.24
                e.position.z = p.z + away.y*1.24
            }
            // in range: attack if cooldown ready
            if combatClock - e.lastAttackTime >= attackCooldown {
                e.aiState = .attackCooldown
                e.lastAttackTime = combatClock

                // If dodging with i-frames, negate damage.
                if dodgeInvulnTimer > 0 {
                    combatDummy.lastMessage = "闪避成功！"
                    activateVFX(skillId: "combat_dodge_success")
                    applyCameraImpulse(
                        shakeX: Int32.random(in: -1800...1800),
                        shakeY: Int32.random(in: -1200...1200),
                        vignette: 120,
                        duration: 0.10
                    )
                } else {
                    let rawDmg: Int32 = Int32(Int.random(in: 45...90))
                    let mitigation = mitigateIncomingDamage(rawDmg)
                    let dmg = mitigation.damage
                    playerCombatHP = max(0, playerCombatHP - dmg)
                    if playerCombatHP == 0 {
                        enterPlayerDefeatState(damage: dmg)
                    } else {
                        combatDummy.lastMessage = mitigation.absorbed > 0
                            ? "金钟护体吸收 \(mitigation.absorbed)，受击 -\(dmg) HP"
                            : "受到攻击：-\(dmg) HP"

                        // Hit-stun + cancel casting
                        hitStunTimer = max(hitStunTimer, 0.32)
                        interruptSkillCasting(reason: "hit_interrupt", cancelBuffered: true)

                        // Hit feedback
                        trigger3DDamageReaction()
                        lock3DAnimation(.injured, seconds: 0.34)
                        activateVFX(skillId: "combat_hit")
                        applyCameraImpulse(
                            shakeX: Int32.random(in: -4500...4500),
                            shakeY: Int32.random(in: -3200...3200),
                            vignette: 220,
                            duration: 0.18
                        )
                    }
                }
            } else {
                e.aiState = .attackCooldown
            }
        }

        combatEnemy = e
    }

    private func presentVictoryStoryChoiceIfNeeded() {
        guard !didPresentVictoryChoice, !combatEnemy.isAlive, combatEnemy.aiState == .dead else { return }
        didPresentVictoryChoice = true

        let choice = StoryChoice(
            id: "encounter_victory_01",
            title: "战后余波",
            body: "狂兽倒地，血腥味引来更深处的窥伺。你要如何收尾？",
            options: [
                .init(
                    id: "victory_safe",
                    title: "收敛锋芒（G）",
                    description: "用功德抹去痕迹，降低后续麻烦。",
                    cost: BranchCost(g: 60),
                    backlashLayersDelta: 0,
                    effects: [
                        .showToast(message: "你收敛锋芒，暗处窥伺散去。")
                    ]
                ),
                .init(
                    id: "victory_fast",
                    title: "天机掩护（T）",
                    description: "以天机券强行遮掩，稳妥但记一层反噬。",
                    cost: BranchCost(t: 1),
                    backlashLayersDelta: 1,
                    effects: [
                        .showToast(message: "天机掩护已落，反噬 +1。")
                    ]
                ),
                .init(
                    id: "victory_bold",
                    title: "硬闯前行（无耗）",
                    description: "不做处理，继续前行。可能引来后患。",
                    cost: BranchCost(),
                    backlashLayersDelta: 0,
                    effects: [
                        .showToast(message: "你踏血而行，前路未卜。")
                    ]
                )
            ],
            dismissLabel: nil
        )
        if let onWolfVictory {
            onWolfVictory(choice)
        } else {
            NotificationCenter.default.post(name: Notification.Name("DFC.PresentStoryChoice"), object: choice)
        }
    }

    // MARK: - Combat API

    public var isPlayerDefeated: Bool {
        playerCombatHP <= 0
    }

    private func startCombatEncounter(message: String? = nil) {
        guard !isCombatEngaged else { return }
        isCombatEngaged = true
        combatEnemy.aiState = .chase
        combatEnemy.lastAttackTime = combatClock + 0.6
        combatDummy.lastMessage = message ?? "战斗开始！"
    }

    private func enterPlayerDefeatState(damage: Int32) {
        guard !didEnterDefeatState else {
            combatDummy.lastMessage = "濒死倒地：按 R 重置遭遇战"
            return
        }

        didEnterDefeatState = true
        defeatStarted = combatClock
        moveInput = .zero
        character3DVelocity.x = 0
        character3DVelocity.z = 0
        dodgeInvulnTimer = 0
        dodgeLockTimer = 0
        interruptSkillCasting(reason: "player_defeated", cancelBuffered: true)
        combatDummy.lastMessage = "受到致命一击：-\(damage) HP。濒死倒地，按 R 重置遭遇战"
        lock3DAnimation(.injured, seconds: 0.9)
        activateVFX(skillId: "combat_defeat")
        applyCameraImpulse(
            shakeX: Int32.random(in: -6200...6200),
            shakeY: Int32.random(in: -4200...4200),
            vignette: 420,
            duration: 0.35
        )
    }

    private func canPerformCombatAction(_ actionName: String) -> Bool {
        guard arenaPhase == .live else { return false }
        if isPlayerDefeated {
            combatDummy.lastMessage = "濒死倒地，无法\(actionName)。按 R 重置遭遇战"
            return false
        }
        return true
    }

    public func setCombatMessage(_ message: String) {
        var next = combatDummy
        next.lastMessage = message
        combatDummy = next
    }

    public func applyCameraImpulse(
        zoom: Int32 = 1000,
        shakeX: Int32 = 0,
        shakeY: Int32 = 0,
        vignette: Int32 = 0,
        glow: Int32 = 0,
        duration: Float = 0.18
    ) {
        cameraFxDuration = max(0.01, duration)
        hitFxTimer = cameraFxDuration
        cameraFxPeak = CameraState(
            zoomPermille: zoom,
            shakeOffset: Vec2(x: shakeX, y: shakeY),
            vignetteIntensityPermille: vignette,
            glowIntensityPermille: glow
        )
        cameraState = cameraFxPeak
    }

    private func mitigateIncomingDamage(_ incoming: Int32) -> (damage: Int32, absorbed: Int32) {
        let rawDamage = combatProfile?()?.gear.bonuses.incoming(incoming) ?? incoming
        guard playerCombatShield > 0 else { return (rawDamage, 0) }
        let intendedAbsorb = max(1, rawDamage * 65 / 100)
        let absorbed = min(playerCombatShield, intendedAbsorb)
        playerCombatShield = max(0, playerCombatShield - absorbed)
        if playerCombatShield == 0 {
            combatShieldTimer = 0
        }
        return (max(1, rawDamage - absorbed), absorbed)
    }

    private func distanceXZ(_ a: SIMD3<Float>, _ b: SIMD3<Float>) -> Float {
        let dx = b.x - a.x
        let dz = b.z - a.z
        return sqrt(dx * dx + dz * dz)
    }

    @discardableResult
    private func damageNearestCombatTarget(
        damage: Int,
        range: Float,
        hitVerb: String,
        defeatVerb: String
    ) -> String {
        let p = character3DPosition
        let dEnemy = combatEnemy.isAlive ? distanceXZ(p, combatEnemy.position) : Float.greatestFiniteMagnitude
        let dDummy = combatDummy.isAlive ? distanceXZ(p, combatDummy.position) : Float.greatestFiniteMagnitude

        if dEnemy == Float.greatestFiniteMagnitude && dDummy == Float.greatestFiniteMagnitude {
            combatDummy.lastMessage = "周遭已无可攻击目标（按 R 重置）"
            return combatDummy.lastMessage
        }

        if dEnemy <= dDummy {
            guard dEnemy <= range else {
                combatDummy.lastMessage = "\(hitVerb)落空（距离 \(String(format: "%.1f", dEnemy))）"
                return combatDummy.lastMessage
            }
            var e = combatEnemy
            e.hp = max(0, e.hp - damage)
            if e.hp == 0 {
                e.isAlive = false
                e.aiState = .dead
                combatEnemy = e
                combatDummy.lastMessage = "\(defeatVerb) \(e.name)！按 R 重置"
                trigger3DVictoryAnimation()
                presentVictoryStoryChoiceIfNeeded()
            } else {
                combatEnemy = e
                combatDummy.lastMessage = "\(hitVerb) \(e.name)：-\(damage) HP"
            }
            return combatDummy.lastMessage
        }

        guard dDummy <= range else {
            combatDummy.lastMessage = "\(hitVerb)落空（距离 \(String(format: "%.1f", dDummy))）"
            return combatDummy.lastMessage
        }
        var next = combatDummy
        next.hp = max(0, next.hp - damage)
        if next.hp == 0 {
            next.isAlive = false
            next.lastMessage = "\(defeatVerb) \(next.name)！按 R 重置"
            combatDummy = next
            trigger3DVictoryAnimation()
        } else {
            next.lastMessage = "\(hitVerb) \(next.name)：-\(damage) HP"
            combatDummy = next
        }
        return combatDummy.lastMessage
    }

    @discardableResult
    public func resolveEquippedSkillCombatEffect(_ skill: EquippedSkill) -> String {
        if let form = SwordForm(rawValue: skill.id) {
            if form != .cloudWithoutForm { startCombatEncounter() }
            setCombatMessage(form.title + " · 起势")
            return combatDummy.lastMessage
        }
        startCombatEncounter(message: "功法灵压外放，遭遇战开始！")

        switch skill.id {
        case "sword_control":
            applyCameraImpulse(
                shakeX: skill.cameraShakeX * 900,
                shakeY: skill.cameraShakeY * 900,
                vignette: 70,
                glow: 120,
                duration: 0.22
            )
            return damageNearestCombatTarget(
                damage: hitPower(Int.random(in: 160...230), technique: skill.id),
                range: 4.6,
                hitVerb: "御剑穿刺",
                defeatVerb: "御剑斩落"
            )

        case "golden_bell":
            let shield = Int32((260 * potency(of: skill.id) + 500) / 1000)
            playerCombatShield = max(playerCombatShield, shield)
            combatShieldTimer = 6.0
            applyCameraImpulse(vignette: 140, glow: 180, duration: 0.28)
            combatDummy.lastMessage = "金钟罩展开：护盾 \(playerCombatShield)，持续 6 秒"
            return combatDummy.lastMessage

        case "spirit_burst":
            let p = character3DPosition
            let range: Float = 3.6
            var messages: [String] = []

            if combatEnemy.isAlive, distanceXZ(p, combatEnemy.position) <= range {
                var e = combatEnemy
                let damage = hitPower(Int.random(in: 190...280), technique: skill.id)
                e.hp = max(0, e.hp - damage)
                if e.hp == 0 {
                    e.isAlive = false
                    e.aiState = .dead
                    messages.append("灵爆击溃 \(e.name)")
                } else {
                    messages.append("灵爆命中 \(e.name) -\(damage)")
                }
                combatEnemy = e
                if !e.isAlive {
                    trigger3DVictoryAnimation()
                    presentVictoryStoryChoiceIfNeeded()
                }
            }

            if combatDummy.isAlive, distanceXZ(p, combatDummy.position) <= range {
                var d = combatDummy
                let damage = hitPower(Int.random(in: 150...220), technique: skill.id)
                d.hp = max(0, d.hp - damage)
                if d.hp == 0 {
                    d.isAlive = false
                    messages.append("震碎 \(d.name)")
                    trigger3DVictoryAnimation()
                } else {
                    messages.append("震荡 \(d.name) -\(damage)")
                }
                combatDummy = d
            }

            applyCameraImpulse(
                zoom: skill.cameraZoom,
                shakeX: 5200,
                shakeY: -3800,
                vignette: skill.vignetteIntensity,
                glow: max(skill.glowIntensity, 360),
                duration: 0.36
            )
            combatDummy.lastMessage = messages.isEmpty ? "灵气爆发落空，敌人仍在圈外" : messages.joined(separator: "，")
            return combatDummy.lastMessage

        case "teleport":
            let enemyPos = combatEnemy.position
            var away = SIMD2<Float>(
                character3DPosition.x - enemyPos.x,
                character3DPosition.z - enemyPos.z
            )
            let len = sqrt(away.x * away.x + away.y * away.y)
            if len > 0.001 {
                away /= len
            } else {
                away = SIMD2<Float>(sin(character3DYawRadians), cos(character3DYawRadians))
            }
            character3DPosition.x += away.x * 2.4
            character3DPosition.z += away.y * 2.4
            dodgeInvulnTimer = max(dodgeInvulnTimer, 0.22 * Float(potency(of: skill.id)) / 1000)
            applyCameraImpulse(shakeX: -1600, shakeY: 900, vignette: 90, glow: 160, duration: 0.18)
            combatDummy.lastMessage = "瞬移拉开身位，短暂无敌"
            return combatDummy.lastMessage

        default:
            if skill.hasCameraEffect {
                applyCameraImpulse(
                    zoom: skill.cameraZoom,
                    shakeX: skill.cameraShakeX,
                    shakeY: skill.cameraShakeY,
                    vignette: skill.vignetteIntensity,
                    glow: skill.glowIntensity,
                    duration: 0.24
                )
            }
            combatDummy.lastMessage = "施放 \(skill.name)"
            return combatDummy.lastMessage
        }
    }

    public func resetCombatDummy() {
        combatDummy = CombatDummyState()
        combatEnemy = CombatEnemyState()
        wolfStrideWeight = 0
        wolfStridePhase = 0
        defeatStarted = nil
        playerCombatHP = 1000
        isCombatEngaged = false
        hitFxTimer = 0
        cameraFxPeak = .default
        cameraFxDuration = 0.18
        hitStunTimer = 0
        dodgeInvulnTimer = 0
        dodgeLockTimer = 0
        dodgeDashDirXZ = .zero
        playerCombatShield = 0
        combatShieldTimer = 0
        lastDodgeClock = -999
        interruptSkillCasting(reason: "reset_combat", cancelBuffered: true)
        didPresentVictoryChoice = false
        didEnterDefeatState = false
        cameraState = .default
    }

    /// 普攻 (J). Returns true if an attack was executed (even if missed).
    @discardableResult
    public func performAttack() -> Bool {
        guard canPerformCombatAction("普攻") else { return false }
        startCombatEncounter(message: "你率先出手，遭遇战开始！")
        if hitStunTimer > 0 {
            combatDummy.lastMessage = "硬直中…"
            return false
        }
        if dodgeLockTimer > 0 {
            combatDummy.lastMessage = "闪避中…"
            return false
        }
        // Basic cooldown
        let cooldown: Float = 0.35
        if combatClock - lastAttackClock < cooldown {
            combatDummy.lastMessage = "攻击冷却中…"
            return false
        }
        lastAttackClock = combatClock

        // Play a quick casting/combat-ready animation and a simple screen VFX overlay
        // Attack "feel": lock animation briefly so it doesn't immediately snap back.
        lock3DAnimation(.combatReady, seconds: 0.18)
        trigger3DSkillAnimation(skillId: "attack")
        activateVFX(skillId: "combat_attack")

        // Choose nearest alive target (enemy first if closer, else dummy)
        let p = character3DPosition
        func distXZ(_ a: SIMD3<Float>, _ b: SIMD3<Float>) -> Float {
            let dx = b.x - a.x
            let dz = b.z - a.z
            return sqrt(dx * dx + dz * dz)
        }
        let range: Float = 2.0
        let dEnemy = combatEnemy.isAlive ? distXZ(p, combatEnemy.position) : Float.greatestFiniteMagnitude
        let dDummy = combatDummy.isAlive ? distXZ(p, combatDummy.position) : Float.greatestFiniteMagnitude

        if dEnemy < dDummy {
            if dEnemy <= range {
                let dmg = hitPower(Int.random(in: 90...150))
                var e = combatEnemy
                e.hp = max(0, e.hp - dmg)
                if e.hp == 0 {
                    e.isAlive = false
                    e.aiState = .dead
                    combatDummy.lastMessage = "击倒 \(e.name)！按 R 重置"
                    combatEnemy = e
                    trigger3DVictoryAnimation()
                    presentVictoryStoryChoiceIfNeeded()
                } else {
                    combatDummy.lastMessage = "命中 \(e.name)：-\(dmg) HP"
                    combatEnemy = e
                }
            } else {
                combatDummy.lastMessage = "未命中（距离 \(String(format: "%.1f", dEnemy))，需要 ≤ \(String(format: "%.1f", range))）"
            }
        } else {
            guard combatDummy.isAlive else {
                combatDummy.lastMessage = "目标已倒下（按 R 重置）"
                return true
            }
            if dDummy <= range {
                let dmg = hitPower(Int.random(in: 80...140))
                var next = combatDummy
                next.hp = max(0, next.hp - dmg)
                if next.hp == 0 {
                    next.isAlive = false
                    next.lastMessage = "击倒 \(next.name)！按 R 重置"
                    combatDummy = next
                    trigger3DVictoryAnimation()
                } else {
                    next.lastMessage = "命中 \(next.name)：-\(dmg) HP"
                    combatDummy = next
                }
            } else {
                combatDummy.lastMessage = "未命中（距离 \(String(format: "%.1f", dDummy))，需要 ≤ \(String(format: "%.1f", range))）"
            }
        }

        return true
    }

    /// 无双武技 (Space) — heavier hit + more feedback.
    @discardableResult
    public func performUltimate() -> Bool {
        guard canPerformCombatAction("施放无双") else { return false }
        startCombatEncounter(message: "无双起势，狂兽被彻底激怒！")
        if hitStunTimer > 0 {
            combatDummy.lastMessage = "硬直中…"
            return false
        }
        if dodgeLockTimer > 0 {
            combatDummy.lastMessage = "闪避中…"
            return false
        }
        let cooldown: Float = 2.5
        if combatClock - lastAttackClock < cooldown {
            combatDummy.lastMessage = "无双蓄势中…"
            return false
        }
        lastAttackClock = combatClock

        lock3DAnimation(.casting, seconds: 0.55)
        trigger3DSkillAnimation(skillId: "ultimate")
        activateVFX(skillId: "combat_ultimate")

        let p = character3DPosition
        func distXZ(_ a: SIMD3<Float>, _ b: SIMD3<Float>) -> Float {
            let dx = b.x - a.x
            let dz = b.z - a.z
            return sqrt(dx * dx + dz * dz)
        }
        let range: Float = 2.6
        let dEnemy = combatEnemy.isAlive ? distXZ(p, combatEnemy.position) : Float.greatestFiniteMagnitude
        let dDummy = combatDummy.isAlive ? distXZ(p, combatDummy.position) : Float.greatestFiniteMagnitude

        // stronger camera punch
        applyCameraImpulse(
            shakeX: Int32.random(in: -7000...7000),
            shakeY: Int32.random(in: -5200...5200),
            vignette: 320,
            glow: 180,
            duration: 0.22
        )

        if dEnemy < dDummy {
            if dEnemy <= range {
                let dmg = hitPower(Int.random(in: 220...320))
                var e = combatEnemy
                e.hp = max(0, e.hp - dmg)
                if e.hp == 0 {
                    e.isAlive = false
                    e.aiState = .dead
                    combatDummy.lastMessage = "无双斩杀 \(e.name)！按 R 重置"
                    combatEnemy = e
                    trigger3DVictoryAnimation()
                    presentVictoryStoryChoiceIfNeeded()
                } else {
                    combatDummy.lastMessage = "无双命中 \(e.name)：-\(dmg) HP"
                    combatEnemy = e
                }
            } else {
                combatDummy.lastMessage = "无双未命中（距离 \(String(format: "%.1f", dEnemy))）"
            }
        } else {
            guard combatDummy.isAlive else {
                combatDummy.lastMessage = "目标已倒下（按 R 重置）"
                return true
            }
            if dDummy <= range {
                let dmg = hitPower(Int.random(in: 180...260))
                var next = combatDummy
                next.hp = max(0, next.hp - dmg)
                if next.hp == 0 {
                    next.isAlive = false
                    next.lastMessage = "无双击倒 \(next.name)！按 R 重置"
                    combatDummy = next
                    trigger3DVictoryAnimation()
                } else {
                    next.lastMessage = "无双命中 \(next.name)：-\(dmg) HP"
                    combatDummy = next
                }
            } else {
                combatDummy.lastMessage = "无双未命中（距离 \(String(format: "%.1f", dDummy))）"
            }
        }

        return true
    }

    /// 闪避 (Shift) — short dash + i-frames + cancels casting.
    @discardableResult
    public func performDodge() -> Bool {
        guard canPerformCombatAction("闪避") else { return false }
        // Can't dodge while in hit-stun.
        if hitStunTimer > 0 {
            combatDummy.lastMessage = "硬直中…"
            return false
        }

        if combatClock - lastDodgeClock < dodgeCooldown {
            combatDummy.lastMessage = "闪避冷却中…"
            return false
        }
        lastDodgeClock = combatClock

        // i-frames + movement lock
        dodgeInvulnTimer = 0.18
        dodgeLockTimer = 0.22

        // Cancel skill casts (no settlement)
        interruptSkillCasting(reason: "dodge_interrupt", cancelBuffered: true)

        // Direction: prefer move input; fallback to backward relative to facing.
        var dir = SIMD2<Float>(moveInput.x, moveInput.y)
        let len2 = dir.x * dir.x + dir.y * dir.y
        if len2 < 0.0001 {
            // forward = (sin(yaw), -cos(yaw)) where -z is forward in this project
            let fwd = SIMD2<Float>(sin(character3DYawRadians), -cos(character3DYawRadians))
            dir = -fwd
        } else {
            let inv = 1.0 / sqrt(len2)
            dir *= inv
        }
        dodgeDashDirXZ = dir

        // Visual feedback
        lock3DAnimation(.combatReady, seconds: 0.20)
        activateVFX(skillId: "combat_dodge")
        applyCameraImpulse(
            shakeX: Int32.random(in: -1800...1800),
            shakeY: Int32.random(in: -1200...1200),
            vignette: 140,
            duration: 0.16
        )

        combatDummy.lastMessage = "闪避！"
        return true
    }

    /// 跳跃 (K)
    @discardableResult
    public func performJump() -> Bool {
        guard canPerformCombatAction("跳跃") else { return false }
        if hitStunTimer > 0 || dodgeLockTimer > 0 {
            combatDummy.lastMessage = "动作受限…"
            return false
        }
        guard character3DIsGrounded else { return false }
        character3DIsGrounded = false
        character3DVelocity.y = max(2.0, character3DJumpImpulse)
        combatDummy.lastMessage = "跃起！"
        lock3DAnimation(.combatReady, seconds: 0.22)
        trigger3DSkillAnimation(skillId: "jump")
        return true
    }

    /// 请求施放技能（统一的“技能释放管线”入口）
    /// - 参数 timings: 不传则使用内置默认表（按 skillId 做简单映射）
    /// - 参数 onCommitAtActive: **命中窗口（active 起点）**的结算回调。返回 true 表示结算成功并允许播放主 VFX；false 表示施放失败（不扣费/CD）。
    /// - 参数 onCancelled: 被取消/打断时回调（不会触发结算）
    public func requestSkillCast(
        skillId: String,
        displayName: String? = nil,
        timings: SkillCastTimings? = nil,
        onCommitAtActive: (() -> Bool)? = nil,
        onCancelled: ((String) -> Void)? = nil,
        onFinished: (() -> Void)? = nil
    ) {
        guard !isPlayerDefeated else {
            combatDummy.lastMessage = "濒死倒地，无法施放技能。按 R 重置遭遇战"
            onCancelled?("player_defeated")
            return
        }
        if skillId.hasPrefix("skill_") {
            startCombatEncounter(message: "功法灵压外放，遭遇战开始！")
        }

        let t = timings ?? defaultTimings(for: skillId)
        let callbacks = SkillCastCallbacks(
            onCommitAtActive: onCommitAtActive,
            onCancelled: onCancelled,
            onFinished: onFinished
        )

        // If we are already casting:
        // - during windup and within cancel window: cancel current cast into new cast
        // - otherwise: buffer (one-slot buffer; replace older buffer if any)
        if let cast = currentCast {
            let canCancelCurrent = (cast.phase == .windup) && (cast.timings.cancelWindow > 0) && (cast.elapsedInPhase <= max(0, cast.timings.cancelWindow))
            if canCancelCurrent {
                cast.callbacks.onCancelled?("cancelled_by_new_cast")
                currentCast = nil
                skillCastHUD = nil
                if let buf = bufferedCast {
                    buf.callbacks.onCancelled?("buffer_replaced_by_cancel")
                    bufferedCast = nil
                }
                startSkillCast(
                    skillId: skillId,
                    displayName: displayName ?? skillId,
                    timings: t,
                    callbacks: callbacks
                )
            } else {
                if let buf = bufferedCast {
                    buf.callbacks.onCancelled?("buffer_replaced")
                }
                bufferedCast = SkillCastRuntime(
                    skillId: skillId,
                    displayName: displayName ?? skillId,
                    phase: .windup,
                    elapsedInPhase: 0,
                    timings: t,
                    didCommitAtActive: false,
                    callbacks: callbacks
                )
            }
            return
        }

        startSkillCast(
            skillId: skillId,
            displayName: displayName ?? skillId,
            timings: t,
            callbacks: callbacks
        )
    }

    private func startSkillCast(
        skillId: String,
        displayName: String,
        timings: SkillCastTimings,
        callbacks: SkillCastCallbacks
    ) {
        let cast = SkillCastRuntime(
            skillId: skillId,
            displayName: displayName,
            phase: .windup,
            elapsedInPhase: 0,
            timings: timings,
            didCommitAtActive: false,
            callbacks: callbacks
        )
        if let form = SwordForm(rawValue: skillId) { aimSword(form) }
        currentCast = cast
        publishSkillCastHUD(cast)
        // Visual: lock casting animation for windup+active (recovery uses base state)
        lock3DAnimation(.casting, seconds: max(0.05, timings.windup + timings.active))
    }

    private func defaultTimings(for skillId: String) -> SkillCastTimings {
        if let form = SwordForm(rawValue: skillId) {
            let b = form.beats
            return SkillCastTimings(windup: Float(b.release)/30, active: Float(b.settle-b.release)/30,
                                    recovery: Float(b.end-b.settle)/30, vfxAt: 0, cancelWindow: 0.13)
        }
        switch skillId {
        // combat demo keys
        case "skill_u", "skill_i", "skill_o", "skill_l":
            return SkillCastTimings(windup: 0.18, active: 0.12, recovery: 0.22, vfxAt: 0.10, cancelWindow: 0.12)
        // “系统技能”（遮掩/推演/护道/锦鲤池）更偏“仪式感”
        case "concealment", "augury", "defense", "gacha":
            return SkillCastTimings(windup: 0.28, active: 0.16, recovery: 0.28, vfxAt: 0.18, cancelWindow: 0.10)
        default:
            return SkillCastTimings(windup: 0.20, active: 0.12, recovery: 0.24, vfxAt: 0.10, cancelWindow: 0.10)
        }
    }

    /// 技能键 (U/I/O/L)
    public func performSkillKey(_ key: Character) {
        guard canPerformCombatAction("施放技能") else { return }
        if hitStunTimer > 0 {
            combatDummy.lastMessage = "硬直中…"
            return
        }
        if dodgeLockTimer > 0 {
            combatDummy.lastMessage = "闪避中…"
            return
        }
        let skillId: String
        switch key {
        case "U": skillId = "skill_u"
        case "I": skillId = "skill_i"
        case "O": skillId = "skill_o"
        case "L": skillId = "skill_l"
        default: return
        }
        requestSkillCast(skillId: skillId)
        combatDummy.lastMessage = "施放技能 \(key)"
    }

    // MARK: - Player Movement (2D/3D)

    /// 设置主角移动输入（由键盘/手柄等驱动）
    public func setMoveInput(_ input: SIMD2<Float>) {
        guard input.x.isFinite, input.y.isFinite, arenaPhase == .live else {
            moveInput = .zero
            return
        }
        let bounded = SIMD2(max(-1, min(1, input.x)), max(-1, min(1, input.y)))
        let length = simd_length(bounded)
        moveInput = length > 1 ? bounded / length : bounded
    }

    /// Brings the arena's traveller to a standstill, as when the arena stops being played.
    private func haltArena() {
        moveInput = .zero
        character3DVelocity = .zero
        // She stands at once: the arena is no longer played, so there is no stopping to show.
        startArenaGait(arenaGait.map { LocomotionAnimator(clips: $0.clips) })
    }

    /// Gives the arena traveller `gait`, or none, with nothing carried over from the gait before it: neither part of a
    /// step's time nor ground waiting for a step.
    private func startArenaGait(_ gait: LocomotionAnimator?) {
        arenaGait = gait
        arenaGaitClock = FixedStepClock()
        arenaGround = 0
    }

    /// Steps the arena traveller's gait on by the ground her movement covered in `seconds`, which are a duration.
    /// The ground is shared out between the simulation steps the time fills; ground covered before a step is due waits
    /// for it. What lands is not heard: the arena has no footsteps.
    private func followArenaGait(from start: SIMD3<Float>, seconds: Float) {
        guard var gait = arenaGait else { return }
        let distance = hypot(character3DPosition.x - start.x, character3DPosition.z - start.z)
        arenaGround += distance
        let due = arenaGaitClock.advance(by: Double(seconds))
        guard due.steps > 0 else { return }
        for _ in 0..<due.steps {
            _ = gait.advance(distance: arenaGround / Float(due.steps), speed: distance / seconds, turnRate: 0,
                             reduceMotion: false)
        }
        arenaGait = gait
        arenaGround = 0
    }

    private var character2DPosPixels: SIMD2<Float> = .zero

    private func updatePlayerMovement(dt: Float) {
        // deadzone
        let len2 = moveInput.x * moveInput.x + moveInput.y * moveInput.y
        let hasInput = len2 > 0.0001

        let controlLocked = isPlayerDefeated || (hitStunTimer > 0) || (dodgeLockTimer > 0) || swordMoment != nil

        // 2D：像素/秒（UI 叠加层移动）—仅在有输入时移动
        if hasInput && !controlLocked {
            let speed2D: Float = 520.0
            character2DPosPixels.x += moveInput.x * speed2D * dt
            character2DPosPixels.y += moveInput.y * speed2D * dt
            characterState.position = Vec2(
                x: Int32(character2DPosPixels.x.rounded()),
                y: Int32(character2DPosPixels.y.rounded())
            )
        }

        // 3D：velocity-based controller (grounded + accel/decel + gravity)
        let maxSpeed = max(0.1, character3DMaxSpeed)
        let accel = max(0.1, character3DAcceleration)
        let decel = max(0.1, character3DDeceleration)

        let isDodging = dodgeLockTimer > 0
        if isDodging {
            // During dodge: override XZ velocity to preserve a snappy dash.
            character3DVelocity.x = dodgeDashDirXZ.x * dodgeDashSpeed
            character3DVelocity.z = dodgeDashDirXZ.y * dodgeDashSpeed
        } else {
            let allowInput = hasInput && !controlLocked
            let desiredVelXZ: SIMD2<Float>
            if allowInput {
                let yaw = arenaViewAzimuth
                let right = SIMD2<Float>(cos(yaw), -sin(yaw))
                let forward = SIMD2<Float>(-sin(yaw), -cos(yaw))
                let cameraRelativeMove = right * moveInput.x + forward * (-moveInput.y)
                desiredVelXZ = cameraRelativeMove * maxSpeed
            } else {
                desiredVelXZ = .zero
            }
            let currentVelXZ = SIMD2<Float>(character3DVelocity.x, character3DVelocity.z)

            // Critically damped-ish blend towards target velocity
            // If in hit-stun, decelerate faster (feels "hard stop").
            let effectiveDecel = (hitStunTimer > 0) ? max(decel, 28.0) : decel
            let rate = allowInput ? accel : effectiveDecel
            let t = 1.0 - exp(-rate * dt) // 0..1
            let newVelXZ = currentVelXZ + (desiredVelXZ - currentVelXZ) * t
            character3DVelocity.x = newVelXZ.x
            character3DVelocity.z = newVelXZ.y
        }

        // Gravity / ground
        let wasGrounded = character3DIsGrounded
        if !character3DIsGrounded {
            character3DVelocity.y += character3DGravity * dt
        }

        let ground = character3DGroundY
        character3DPosition += character3DVelocity * dt

        // Ground collision against a simple plane (y = groundY)
        if character3DPosition.y <= ground {
            character3DPosition.y = ground
            character3DVelocity.y = 0
            character3DIsGrounded = true
        } else {
            character3DIsGrounded = false
        }

        // Landing feedback (脚底贴地/落地感)
        if !wasGrounded && character3DIsGrounded {
            lock3DAnimation(.combatReady, seconds: 0.12)
            applyCameraImpulse(
                shakeX: Int32.random(in: -2200...2200),
                shakeY: Int32.random(in: -1400...1400),
                vignette: 90,
                duration: 0.12
            )
            combatDummy.lastMessage = "落地！"
        }

        // Yaw follows horizontal movement direction (face velocity)
        let horizSpeed2 = character3DVelocity.x * character3DVelocity.x + character3DVelocity.z * character3DVelocity.z
        if horizSpeed2 > 0.0001 {
            let desiredYaw = atan2(character3DVelocity.x, -character3DVelocity.z) // -z is forward
            let yawT = 1.0 - exp(-max(0.1, character3DTurnResponsiveness) * dt)
            // shortest-angle blend
            var delta = desiredYaw - character3DYawRadians
            while delta > .pi { delta -= 2 * .pi }
            while delta < -.pi { delta += 2 * .pi }
            character3DYawRadians += delta * yawT
        }
    }

    private func updateWind(dt: Float) {
        // 更新风相位
        windPhase += dt * windSpeed * 2 * .pi
        if windPhase > 2 * .pi {
            windPhase -= 2 * .pi
        }

        // 更新雾噪声偏移
        fogNoiseOffset = Vec2(
            x: Int32(sin(windPhase * fogPP.noiseSpeed) * 100),
            y: Int32(cos(windPhase * 0.7 * fogPP.noiseSpeed) * 50)
        )
    }

    private func updateBreathing(dt: Float) {
        // 呼吸频率：12-15 cpm，取 13.5 cpm = 0.225 Hz
        let breathingFrequency: Float = 0.225
        breathingPhase += dt * breathingFrequency * 2 * .pi
        if breathingPhase > 2 * .pi {
            breathingPhase -= 2 * .pi
        }
    }

    private func updateBlink(dt: Float) {
        blinkTimer += dt

        if isBlinking {
            // 眨眼动画进行中
            blinkProgress += dt * 10  // 0.1 秒完成眨眼
            if blinkProgress >= 1.0 {
                isBlinking = false
                blinkProgress = 0
                // 设置下次眨眼时间（2-4 秒）
                nextBlinkTime = Float.random(in: 2.0...4.0)
                blinkTimer = 0
            }
        } else if blinkTimer >= nextBlinkTime {
            // 开始眨眼
            isBlinking = true
            blinkProgress = 0
        }
    }

    private func updateParallaxWindOffset() {
        // Property 3: Wind Offset Application
        // Property 6: Wind Amplitude Hierarchy (L5 >= L4 >= L3)
        // 对于启用风动的层，根据 windPhase 计算偏移
        for i in 0..<parallaxLayers.count {
            // 更新 UV 滚动（云海层）
            if parallaxLayers[i].uvScrollEnabled {
                parallaxLayers[i].uvScrollOffset += parallaxLayers[i].uvScrollSpeed
                if parallaxLayers[i].uvScrollOffset > 1.0 {
                    parallaxLayers[i].uvScrollOffset -= 1.0
                }
            }

            // 更新风动偏移
            if parallaxLayers[i].windEnabled {
                let amplitude = parallaxLayers[i].windAmplitude
                let frequency = parallaxLayers[i].windFrequency
                let layerPhaseOffset = Float(i) * 0.3  // 每层相位偏移

                // 风向分量
                let windDirX = cos(windDirection)
                let windDirY = sin(windDirection)

                // 计算风动偏移
                let phase = windPhase * frequency + layerPhaseOffset
                let windMagnitude = sin(phase) * amplitude * windStrength * 30
                let windX = windMagnitude * windDirX
                let windY = windMagnitude * windDirY * 0.3  // Y 方向较小

                parallaxLayers[i].windOffset = Vec2(
                    x: Int32(windX * 1000),
                    y: Int32(windY * 1000)
                )
            } else {
                parallaxLayers[i].windOffset = .zero
            }
        }
    }

    /// 更新视差滚动偏移
    /// Property 2: Parallax Scroll Proportionality
    private func updateParallaxScroll() {
        for i in 0..<parallaxLayers.count {
            let scrollSpeed = Float(parallaxLayers[i].scrollSpeed) / 1000.0
            parallaxLayers[i].scrollOffset = Vec2(
                x: Int32(Float(cameraPosition.x) * scrollSpeed),
                y: Int32(Float(cameraPosition.y) * scrollSpeed)
            )
        }
    }

    private func updateCharacterAnimation() {
        // 呼吸偏移
        characterState.breathingOffset = sin(breathingPhase)

        // 眨眼帧
        if isBlinking {
            if blinkProgress < 0.3 {
                characterState.blinkFrame = 1  // 半闭
            } else if blinkProgress < 0.7 {
                characterState.blinkFrame = 2  // 全闭
            } else {
                characterState.blinkFrame = 1  // 半闭
            }
        } else {
            characterState.blinkFrame = 0  // 睁眼
        }

        // 风动偏移
        let windX = sin(windPhase * 1.5) * windStrength * 15
        let windY = cos(windPhase * 0.8) * windStrength * 8
        characterState.windOffset = Vec2(
            x: Int32(windX * 1000),
            y: Int32(windY * 1000)
        )

        // 光晕强度（与呼吸同步）
        characterState.haloIntensity = 0.3 + sin(breathingPhase) * 0.1
    }

    // MARK: - Public Methods

    /// 设置镜头状态
    public func setCameraState(_ state: CameraState) {
        cameraState = state
    }

    /// 设置雾效密度
    public func setFogDensity(_ densityPermille: Int32) {
        fogState.densityPermille = densityPermille
    }

    /// 设置风强度
    public func setWindStrength(_ strength: Float) {
        windStrength = max(0, min(1, strength))
    }

    /// 设置相机位置（用于视差滚动）
    public func setCameraPosition(_ position: Vec2) {
        cameraPosition = position
    }

    /// 获取当前风向（弧度）
    public var currentWindDirection: Float {
        return windDirection
    }

    /// 获取当前风强度（0-1）
    public var currentWindStrength: Float {
        return windStrength
    }

    /// 激活 VFX
    public func activateVFX(skillId: String) {
        // If the skillId maps to a data-driven SkillVFXConfig, play that instead of the legacy glow.
        if let config = skillVFXConfig(for: skillId) {
            playSkillVFX(config)
            return
        }
        let vfx = VFXRenderState(skillId: skillId, currentPhase: "cast", phaseProgress: 0, isActive: true)
        activeVFX.append(vfx)
    }

    /// 播放数据驱动技能 VFX（phase + elements + environment effects）
    public func playSkillVFX(_ config: SkillVFXConfig) {
        // Current controller supports one active config at a time.
        // Clear previous element list to avoid visual leftovers.
        vfxElementsById.removeAll()
        activeVFXElements.removeAll()
        skillVFXController.play(config)
    }

    private func skillVFXConfig(for skillId: String) -> SkillVFXConfig? {
        switch skillId {
        case "concealment": return .concealment
        case "augury": return .augury
        case "defense": return .defense
        case "gacha": return .gacha
        default: return nil
        }
    }

    /// 停止所有 VFX
    public func stopAllVFX() {
        activeVFX.removeAll()
        activeVFXElements.removeAll()
        vfxElementsById.removeAll()
        skillVFXController.cancel()
        environmentFogMultiplier = 1.0
        applyEffectiveFogMultiplier()
    }

    // MARK: - Asset Loading

    /// 使用 TextureManager 初始化视差背景纹理
    /// Requirements: 1.1 - 显示 8 层视差背景
    /// - Parameter textureManager: 纹理管理器
    public func initializeParallaxTextures(with textureManager: TextureManager) {
        // 定义每层的渐变颜色（从远到近，8 层苍云界配置）
        let layerColors: [(top: (UInt8, UInt8, UInt8), bottom: (UInt8, UInt8, UInt8))] = [
            // L0: 天穹/极远山影 - 深蓝到浅蓝
            (top: (10, 15, 40), bottom: (40, 60, 100)),
            // L1: 云海大体积 - 白灰到淡蓝
            (top: (180, 190, 200), bottom: (140, 160, 180)),
            // L2: 中远山脊 - 深紫到蓝紫
            (top: (30, 25, 50), bottom: (50, 45, 80)),
            // L3: 宗门建筑群 - 深绿到蓝绿
            (top: (20, 35, 40), bottom: (35, 55, 60)),
            // L4: 近景树木 - 深绿到绿
            (top: (15, 40, 30), bottom: (30, 60, 45)),
            // L5: 前景遮挡 - 深棕到绿棕（框住画面）
            (top: (25, 30, 20), bottom: (40, 50, 35)),
            // L6: 灵气丝带 - 淡紫到白（additive）
            (top: (100, 80, 120), bottom: (150, 130, 170)),
            // L7: 浮游粒子 - 白色点（additive）
            (top: (200, 200, 220), bottom: (220, 220, 240))
        ]

        // 为每层创建渐变纹理
        for i in 0..<min(parallaxLayers.count, layerColors.count) {
            let colors = layerColors[i]
            if let texture = textureManager.createGradientTexture(
                width: 256,
                height: 256,
                topColor: colors.top,
                bottomColor: colors.bottom
            ) {
                parallaxLayers[i].texture = texture
            }
        }

        // 雾效已在 setupDefaultLayers 中配置
    }

    /// 尝试加载场景资产包并应用到视差层
    @discardableResult
    public func loadScenePackIfAvailable(textureManager: TextureManager) -> Task<Void, Never>? {
        guard !didAttemptScenePackLoad else { return nil }
        didAttemptScenePackLoad = true
        useCangyunScene = AssetConfig.ScenePack.preferProceduralScene
        textureManagerRef = textureManager

        if AssetConfig.ScenePack.preferProceduralScene {
            return nil
        }

        let packId = AssetConfig.ScenePack.packId
        let version = AssetConfig.ScenePack.version
        let loader = scenePackLoader

        return Task { @MainActor [weak self] in
            guard let self = self else { return }
            do {
                let result = try await loader.loadScene(packId: packId, version: version)
                let packPath = AssetPackPathFinder.findPackPath(packId: packId, version: version)?.path
                print("[RenderState] Scene pack load: \(packId)@\(version), usedFallback=\(result.usedFallback), packPath=\(packPath?.path ?? "nil")")
                self.applyScenePack(
                    result: result,
                    packPath: packPath,
                    textureManager: textureManager
                )
            } catch {
                // Strict behavior: do NOT silently fallback to placeholder/pink.
                fatalError("[RenderState] Scene pack load failed (strict): \(packId)@\(version) error=\(error)")
            }
        }
    }

    // MARK: - Scene Pack Reload / Hot Reload

    /// Loads the scene pack again and returns the load, or nil before the renderer has supplied its textures.
    @MainActor
    @discardableResult
    public func reloadScenePackNow() -> Task<Void, Never>? {
        guard let textureManager = textureManagerRef else {
            print("[RenderState] reloadScenePackNow ignored: TextureManager not ready")
            return nil
        }
        let packId = lastLoadedPackId ?? AssetConfig.ScenePack.packId
        let version = lastLoadedPackVersion ?? AssetConfig.ScenePack.version
        let loader = scenePackLoader

        return Task { @MainActor [weak self] in
            guard let self else { return }
            await loader.unloadScene(packId: packId, version: version)
            do {
                let result = try await loader.loadScene(packId: packId, version: version)
                let packPath = AssetPackPathFinder.findPackPath(packId: packId, version: version)?.path
                self.applyScenePack(result: result, packPath: packPath, textureManager: textureManager)
            } catch {
                print("[RenderState] Scene pack reload failed: \(error)")
            }
        }
    }

    @MainActor
    public func setHotReloadEnabled(_ enabled: Bool) {
        hotReloadEnabled = enabled
        hotReloadTask?.cancel()
        hotReloadTask = nil
        lastSceneJsonMTime = nil

        guard enabled else { return }

        hotReloadTask = Task { [weak self] in
            while !Task.isCancelled {
                try? await Task.sleep(nanoseconds: 450_000_000) // ~0.45s
                guard let self else { continue }
                guard let packPath = self.lastLoadedPackPath else { continue }

                let sceneJsonURL = packPath.appendingPathComponent("scene.json")
                let mtime = (try? FileManager.default.attributesOfItem(atPath: sceneJsonURL.path)[.modificationDate] as? Date) ?? nil
                if let mtime, mtime != self.lastSceneJsonMTime {
                    self.lastSceneJsonMTime = mtime
                    await MainActor.run {
                        // The reload runs on by itself; the watcher does not wait for it.
                        _ = self.reloadScenePackNow()
                    }
                }
            }
        }
    }

    // MARK: - 3D Character Integration

    /// 初始化 3D 角色渲染器
    /// - Parameter device: Metal 设备
    public func initialize3DCharacter(with device: MTLDevice) {
        let environment = ProcessInfo.processInfo.environment
        let usesExternalPackage = ["DFC_LIQINGRAN_RUNTIME_ROOT", "DFC_LIQINGRAN_ASSET_ROOT"]
            .contains { !(environment[$0] ?? "").isEmpty }
        if !usesExternalPackage {
            do {
                let gait = LocomotionAnimator(clips: try LegacyLocomotion.walkOnly())
                let asset = try CharacterNativePackage.loadBundled(device: device)
                character3DRenderer = try Character3DRenderer(device: device, asset: asset)
                startArenaGait(gait)
                character3DRuntimeAssetStatus = .ready(asset.descriptor)
                use3DCharacter = true
                print("[RenderState] Li Qingran DCC scene character loaded: \(character3DRuntimeAssetStatus.message)")
            } catch {
                character3DRenderer = nil
                startArenaGait(nil)
                character3DRuntimeAssetStatus = .blocked(error.localizedDescription)
                use3DCharacter = false
                print("[RenderState] \(character3DRuntimeAssetStatus.message)")
            }
            return
        }
        switch Self.locateLiQingranRuntimePackage() {
        case .success(let packageLocation):
            do {
                let gait = LocomotionAnimator(clips: try LegacyLocomotion.walkOnly())
                let metalProfile = Character3DMetalRuntimeProfileFactory.makeProfile(for: device)
                let descriptor = try Character3DRuntimePackageGate().loadValidatedPackage(
                    manifestURL: packageLocation.manifestURL,
                    assetRoot: packageLocation.assetRoot,
                    metalProfile: metalProfile
                )
                let asset = try Character3DRuntimeAssetLoader(device: device).loadVerifiedAsset(
                    descriptor: descriptor,
                    manifestURL: packageLocation.manifestURL,
                    assetRoot: packageLocation.assetRoot
                )
                character3DRenderer = try Character3DRenderer(device: device, asset: asset)
                startArenaGait(gait)
                character3DRuntimeAssetStatus = .ready(descriptor)
                let metalMode = descriptor.metalRuntimeDecision?.mode.rawValue ?? "unverifiedMetalProfile"
                use3DCharacter = true
                print("[RenderState] Li Qingran runtime package loaded for \(metalMode): \(character3DRuntimeAssetStatus.message)")
            } catch {
                character3DRuntimeAssetStatus = .blocked("Li Qingran runtime package rejected: \(error)")
                character3DRenderer = nil
                startArenaGait(nil)
                use3DCharacter = false
                print("[RenderState] \(character3DRuntimeAssetStatus.message)")
            }
        case .failure(let reason):
            character3DRuntimeAssetStatus = .blocked(reason)
            character3DRenderer = nil
            startArenaGait(nil)
            use3DCharacter = false
            print("[RenderState] \(reason)")
        }
    }

    private struct LiQingranRuntimePackageLocation {
        let manifestURL: URL
        let assetRoot: URL
    }

    private enum LiQingranRuntimePackageLocationResult {
        case success(LiQingranRuntimePackageLocation)
        case failure(String)
    }

    private static func locateLiQingranRuntimePackage() -> LiQingranRuntimePackageLocationResult {
        let environment = ProcessInfo.processInfo.environment
        let explicitRoots = [
            environment["DFC_LIQINGRAN_RUNTIME_ROOT"],
            environment["DFC_LIQINGRAN_ASSET_ROOT"]
        ].compactMap { $0 }.filter { !$0.isEmpty }

        for rootPath in explicitRoots {
            if let location = runtimePackageLocation(from: URL(fileURLWithPath: rootPath)) {
                return .success(location)
            }
        }

        var candidates: [URL] = []
        if let resourceURL = Bundle.main.resourceURL {
            candidates.append(resourceURL)
        }
        candidates.append(Bundle.main.bundleURL)

        var seen: Set<String> = []
        for candidate in candidates {
            let key = candidate.standardizedFileURL.path
            guard seen.insert(key).inserted else { continue }
            if let location = runtimePackageLocation(from: candidate) {
                return .success(location)
            }
        }

        return .failure(
            "Li Qingran runtime package manifest not found. Set DFC_LIQINGRAN_RUNTIME_ROOT to the repository root, or embed the package in the app bundle, before enabling production 3D."
        )
    }

    private static func runtimePackageLocation(from candidate: URL) -> LiQingranRuntimePackageLocation? {
        let repoManifestURL = candidate
            .appendingPathComponent("LiQingran")
            .appendingPathComponent("Character3D")
            .appendingPathComponent("Contracts")
            .appendingPathComponent("li_qingran.character3d.json")
        if FileManager.default.fileExists(atPath: repoManifestURL.path) {
            return LiQingranRuntimePackageLocation(manifestURL: repoManifestURL, assetRoot: candidate)
        }

        let liQingranManifestURL = candidate
            .appendingPathComponent("Character3D")
            .appendingPathComponent("Contracts")
            .appendingPathComponent("li_qingran.character3d.json")
        if FileManager.default.fileExists(atPath: liQingranManifestURL.path) {
            return LiQingranRuntimePackageLocation(
                manifestURL: liQingranManifestURL,
                assetRoot: candidate.deletingLastPathComponent()
            )
        }

        return nil
    }
    /// 初始化苍云界场景渲染器
    /// - Parameter device: Metal 设备
    public func initializeCangyunScene(with device: MTLDevice) {
        cangyunSceneRenderer = CangyunSceneRenderer(device: device)
        if AssetConfig.ScenePack.preferProceduralScene {
            useCangyunScene = true
        }
        cangyunSceneRenderer?.debugStage = .full
        cangyunSceneRenderer?.disableSkyDraw = false
        print("[RenderState] Cangyun scene initialized")
    }

    /// 更新苍云界场景
    /// - Parameter dt: 时间增量（秒）
    public func updateCangyunScene(dt: Float) {
        guard let renderer = cangyunSceneRenderer, useCangyunScene else { return }
        renderer.update(dt: dt)
    }

    /// 设置苍云界时间
    /// - Parameter timeOfDay: 时间 (0=午夜, 0.5=正午, 1=午夜)
    public func setCangyunTimeOfDay(_ timeOfDay: Float) {
        cangyunSceneRenderer?.setTimeOfDay(timeOfDay)
    }

    /// 设置苍云界季节
    /// - Parameter season: 季节
    public func setCangyunSeason(_ season: Season) {
        cangyunSceneRenderer?.setSeason(season)
    }

    /// 切换 2D/3D 角色渲染模式
    public func toggle3DCharacter() {
        set3DCharacterEnabled(!use3DCharacter)
    }

    public func set3DCharacterEnabled(_ enabled: Bool) {
        guard enabled else {
            use3DCharacter = false
            print("[RenderState] Toggled 3D character: false")
            return
        }

        guard character3DRuntimeAssetStatus.isReady else {
            use3DCharacter = false
            print("[RenderState] Refused 3D character enable: \(character3DRuntimeAssetStatus.message)")
            return
        }

        guard character3DRenderer != nil else {
            use3DCharacter = false
            print("[RenderState] Refused 3D character enable: runtime package is marked ready but renderer is not constructed")
            return
        }

        use3DCharacter = true
        print("[RenderState] Toggled 3D character: true")
    }

    /// Shows the character `time` seconds into the ambience, `seconds` after the previous frame, travelling as
    /// `traveller` travels and turned to look as `gaze` turns her; see `Character3DRenderer.update`.
    func update3DCharacter(time: Double, seconds: Float, traveller: TravellerPose, gaze: GazePose, swords: [SwordMoment] = [],
                           falling: Float? = nil, drape: ChapterDrape = .openAir) {
        guard let renderer = character3DRenderer, use3DCharacter else { return }

        // 更新 3D 角色
        renderer.swordMoments = swords
        renderer.defeatSeconds = falling
        // Apply the current frame's pressure before advancing the hair.

        let windDirX = cos(windDirection)
        let windDirZ = sin(windDirection)
        renderer.setWind(
            direction: SIMD3<Float>(windDirX, 0, windDirZ),
            strength: windStrength * (1 - drape.stillAir)
        )
        renderer.setWindTurbulence(0.3 * (1 - drape.stillAir))
        renderer.update(time: time, seconds: seconds, traveller: traveller, gaze: gaze, drape: drape)
    }

    /// Shows the arena's traveller where the arena has moved her, as far into her gait as she has walked there,
    /// looking ahead, posed by every cast the picture shows; see `update3DCharacter`.
    func updateArena3DCharacter(time: Double, seconds: Float) {
        guard let gait = arenaGait else { return }
        update3DCharacter(time: time, seconds: seconds, traveller: gait.pose(at: character3DPosition, facing: character3DYawRadians),
                          gaze: .ahead, swords: swordMomentsShown, falling: defeatSeconds)
    }

    /// 设置 3D 角色动画状态
    /// - Parameter state: 动画状态
    public func set3DAnimationState(_ state: BoneAnimationSystem.AnimationState) {
        character3DRenderer?.setAnimationState(state)
    }

    /// 设置 3D 角色表情
    /// - Parameters:
    ///   - expression: 表情类型
    ///   - weight: 表情权重 (0-1)
    public func set3DExpression(_ expression: BlendShapeSystem.Expression, weight: Float = 1.0) {
        character3DRenderer?.setExpression(expression, weight: weight)
    }

    /// 设置 3D 角色灵力强度
    /// - Parameter energy: 灵力强度 (0-1)
    public func set3DSpiritualEnergy(_ energy: Float) {
        character3DRenderer?.setSpiritualEnergy(energy)
    }

    /// 触发 3D 角色技能动画
    /// - Parameter skillId: 技能 ID
    public func trigger3DSkillAnimation(skillId: String) {
        guard let renderer = character3DRenderer else { return }

        switch skillId {
        case "attack":
            renderer.setAnimationState(.combatReady)
            renderer.setExpression(.angry, weight: 0.35)
        case "ultimate":
            renderer.setAnimationState(.casting)
            renderer.setExpression(.surprised, weight: 0.8)
        case "jump":
            renderer.setAnimationState(.combatReady)
            renderer.setExpression(.neutral, weight: 1.0)
        case "skill_u":
            renderer.setAnimationState(.casting)
            renderer.setExpression(.thoughtful, weight: 0.7)
        case "skill_i":
            renderer.setAnimationState(.combatReady)
            renderer.setExpression(.neutral, weight: 1.0)
        case "skill_o":
            renderer.setAnimationState(.casting)
            renderer.setExpression(.angry, weight: 0.6)
        case "skill_l":
            renderer.setAnimationState(.meditation)
            renderer.setExpression(.smile, weight: 0.6)
        case "combat_hit":
            renderer.setAnimationState(.injured)
            renderer.setExpression(.sad, weight: 1.0)
        case "concealment":
            renderer.setAnimationState(.casting)
            renderer.setExpression(.thoughtful, weight: 0.8)
        case "augury":
            renderer.setAnimationState(.meditation)
            renderer.setExpression(.neutral, weight: 1.0)
        case "defense":
            renderer.setAnimationState(.combatReady)
            renderer.setExpression(.angry, weight: 0.5)
        case "gacha":
            renderer.setAnimationState(.casting)
            renderer.setExpression(.surprised, weight: 0.7)
        default:
            break
        }
    }

    /// 触发 3D 角色受伤反应
    public func trigger3DDamageReaction() {
        character3DRenderer?.setAnimationState(.injured)
        character3DRenderer?.setExpression(.sad, weight: 1.0)
    }

    /// 触发 3D 角色胜利动画
    public func trigger3DVictoryAnimation() {
        character3DRenderer?.setAnimationState(.victory)
        character3DRenderer?.setExpression(.smile, weight: 1.0)
    }

    // MARK: - Scene Pack Mapping

    func applyScenePack(
        result: SceneLoadResult,
        packPath: URL?,
        textureManager: TextureManager
    ) {
        // While the road is shown, the arena's pack must not change what is drawn; it is loaded on the way back.
        guard arenaPhase != .hidden else {
            print("[RenderState] Retained the active authored scene during legacy pack completion")
            return
        }
        let pack = result.pack

        if result.usedFallback {
            usesBundledTrainingCourt = false
            print("[RenderState] Scene pack fallback used: \(result.warnings.joined(separator: "; "))")
            if AssetConfig.ScenePack.allowProceduralFallback {
                useCangyunScene = true
            }
            return
        }

        let mappedLayers = pack.layers.enumerated().map { (index, layer) -> ParallaxLayerState in
            let layerIdLower = layer.layerId.lowercased()
            let fileLower = layer.textureFile.lowercased()
            // 最佳实践：优先尊重 scene.json 的显式标记；否则再 best-effort 猜测
            let looksLikeParticleLayer = layer.isParticleLayer
                ?? ((layer.blendMode == .additive) &&
                    (layerIdLower.contains("l7") || layerIdLower.contains("particle") || fileLower.contains("particle")))

            var state = ParallaxLayerState(
                id: layer.layerId,
                texture: nil,
                depthPermille: layer.depthPermille,
                scrollSpeed: layer.scrollSpeedPermille,
                scrollOffset: .zero,
                windOffset: .zero,
                opacity: Float(layer.opacityPermille) / 1000.0,
                windEnabled: layer.windFlags.affected,
                windAmplitude: Float(layer.windFlags.amplitudePermille) / 1000.0,
                windFrequency: Float(layer.windFlags.freqMultPermille) / 1000.0,
                blendMode: mapBlendMode(layer.blendMode),
                fogMultiplier: 1.0,
                uvScrollEnabled: false,
                uvScrollSpeed: 0.0,
                uvScrollOffset: 0.0,
                isParticleLayer: looksLikeParticleLayer
            )

            if let baseURL = packPath {
                let textureURL = baseURL.appendingPathComponent(layer.textureFile)
                // Prefer real file; if missing, try procedural fallback by fileName (dev-friendly).
                // If neither exists, fail fast (strict) to avoid magenta placeholder masking issues.
                let tex = textureManager.loadTexture(url: textureURL)
                    ?? textureManager.getProceduralTexture(fileName: layer.textureFile)
                if let tex {
                    state.texture = tex
                } else {
                    fatalError("[RenderState] Missing layer texture (no file, no procedural): \(layer.textureFile) at \(textureURL.path)")
                }
            }

            return state
        }

        parallaxLayers = mappedLayers

        // 应用雾效配置
        let fogConfig = pack.fogConfig
        let existingFog = fogState
        fogState = FogRenderState(
            densityPermille: fogConfig.densityPermille,
            colorR: existingFog.colorR,
            colorG: existingFog.colorG,
            colorB: existingFog.colorB,
            depthStart: fogConfig.depthStartFloat,
            depthEnd: fogConfig.depthEndFloat
        )

        // Scene pack fog textures (noise/depth mask)
        scenePackFogNoiseTexture = nil
        scenePackFogDepthMaskTexture = nil
        // fog postprocess params from scene pack
        baseFogPPMultiplier = max(0.0, min(3.0, fogConfig.multiplierFloat))
        applyEffectiveFogMultiplier()
        fogPP.noiseScale = max(0.5, min(12.0, fogConfig.noiseScaleFloat * 25.0))
        fogPP.noiseSpeed = max(0.0, min(3.0, fogConfig.noiseSpeedFloat * 20.0))
        scenePackFogNoiseScale = fogPP.noiseScale

        if let baseURL = packPath {
            let noiseName = fogConfig.noiseTexture ?? "fog_noise.png"
            let noiseURL = baseURL.appendingPathComponent(noiseName)
            scenePackFogNoiseTexture = textureManager.loadTexture(url: noiseURL)

            if fogConfig.depthSource == .depthMask {
                let maskName = fogConfig.depthMaskTexture ?? "depth_mask.png"
                let maskURL = baseURL.appendingPathComponent(maskName)
                scenePackFogDepthMaskTexture = textureManager.loadTexture(url: maskURL)
            } else {
                // layerDepth: depth mask 固定为白色（1.0）
                scenePackFogDepthMaskTexture = textureManager.createSolidColorTexture(r: 255, g: 255, b: 255, a: 255)
            }
        } else {
            // 没有 packPath 时：让渲染端自行走程序化 fallback
            scenePackFogNoiseTexture = nil
            scenePackFogDepthMaskTexture = textureManager.createSolidColorTexture(r: 255, g: 255, b: 255, a: 255)
        }

        // Scene pack particles: 选择一个 sprite texture（优先 spiritualEnergy，否则第一个 emitter）
        scenePackParticleSpriteTexture = nil
        scenePackParticleTexturesByType = [:]
        // Reset sim params to defaults first
        particleSimParamsByType = [
            .dust: ParticleSimParams(minLife: 4, maxLife: 8, size: 3.0, baseAlpha: 0.35, baseColor: SIMD3<Float>(0.8, 0.8, 0.85)),
            .lightPoint: ParticleSimParams(minLife: 3, maxLife: 6, size: 4.0, baseAlpha: 0.55, baseColor: SIMD3<Float>(1.0, 0.95, 0.8)),
            .spiritualEnergy: ParticleSimParams(minLife: 5, maxLife: 10, size: 5.0, baseAlpha: 0.6, baseColor: SIMD3<Float>(0.7, 0.8, 1.0))
        ]
        if let baseURL = packPath {
            let emitters = pack.particleConfig.emitters
            let preferredTextureName =
                emitters.first(where: { $0.type.rawValue == "spiritualEnergy" })?.texture
                ?? emitters.first?.texture
                ?? "particle_glow.png"
            let texURL = baseURL.appendingPathComponent(preferredTextureName)
            scenePackParticleSpriteTexture = textureManager.loadTexture(url: texURL) ?? textureManager.getProceduralTexture(fileName: preferredTextureName)

            // 按类型加载（最多 3 张纹理），用于最美观的多贴图粒子
            for emitter in emitters {
                let typeKey: ParticleType?
                switch emitter.type.rawValue {
                case "dust":
                    typeKey = .dust
                case "lightPoint":
                    typeKey = .lightPoint
                case "spiritualEnergy":
                    typeKey = .spiritualEnergy
                default:
                    typeKey = nil
                }
                guard let typeKey else { continue }
                let url = baseURL.appendingPathComponent(emitter.texture)
                let tex = textureManager.loadTexture(url: url)
                    ?? textureManager.getProceduralTexture(fileName: emitter.texture)
                    ?? textureManager.getProceduralTexture(fileName: {
                        switch typeKey {
                        case .dust: return "particle_dust.png"
                        case .lightPoint: return "particle_light.png"
                        case .spiritualEnergy: return "particle_spiritual.png"
                        }
                    }())
                if let tex { scenePackParticleTexturesByType[typeKey] = tex }

                // life range from emitter lifetime
                let life = max(0.2, emitter.lifetimeSeconds)
                let minLife = max(0.2, life * 0.8)
                let maxLife = max(minLife, life * 1.2)
                let size: Float
                let alpha: Float
                let color: SIMD3<Float>
                switch typeKey {
                case .dust:
                    size = 3.0
                    alpha = 0.30
                    color = SIMD3<Float>(0.82, 0.82, 0.86)
                case .lightPoint:
                    size = 4.0
                    alpha = 0.55
                    color = SIMD3<Float>(1.0, 0.95, 0.82)
                case .spiritualEnergy:
                    size = 5.0
                    alpha = 0.62
                    color = SIMD3<Float>(0.72, 0.84, 1.0)
                }
                particleSimParamsByType[typeKey] = ParticleSimParams(
                    minLife: minLife,
                    maxLife: maxLife,
                    size: size,
                    baseAlpha: alpha,
                    baseColor: color
                )
            }
        }

        // 粒子生成率：由 pack.emitters 合并到 2D ParticleSystem 的三类速率
        do {
            var dustRate: Float = 0
            var lightRate: Float = 0
            var spiritRate: Float = 0

            for emitter in pack.particleConfig.emitters {
                switch emitter.type.rawValue {
                case "dust":
                    dustRate += emitter.spawnRateFloat
                case "lightPoint":
                    lightRate += emitter.spawnRateFloat
                case "spiritualEnergy":
                    spiritRate += emitter.spawnRateFloat
                default:
                    break
                }
            }

            // 若 pack 未定义 emitters，则回退到默认配置
            if dustRate == 0 && lightRate == 0 && spiritRate == 0 {
                parallaxParticleConfig = CangyunSceneConfig.particles
            } else {
                parallaxParticleConfig = ParticleConfig(
                    maxCount: pack.particleConfig.maxCount,
                    dustSpawnRate: max(Float(0.001), dustRate),
                    lightPointSpawnRate: max(Float(0.001), lightRate),
                    spiritualEnergySpawnRate: max(Float(0.001), spiritRate)
                )
            }
        }

        // 应用风场配置
        let windConfig = pack.windConfig
        windStrength = windConfig.strengthFloat
        windSpeed = windConfig.phaseSpeedFloat
        windDirection = windConfig.directionFloat

        // God Rays（如果 pack 提供则覆盖默认）
        if let gr = pack.godRayConfig {
            godRayState = GodRayRenderState(
                enabled: gr.enabled,
                lightPosition01: SIMD2<Float>(
                    Float(gr.sourcePosition.x) / 1000.0,
                    Float(gr.sourcePosition.y) / 1000.0
                ),
                intensityPermille: gr.intensityPermille,
                samples: gr.samples,
                decay: max(0.85, min(0.999, gr.decayFloat)),
                density: 0.95,
                weight: 0.35,
                exposure: 0.9
            )
        }

        // Occlusion / Bloom (scene pack optional configs)
        if let oc = pack.occlusionConfig {
            occlusionPP = OcclusionPostProcessState(
                enabled: oc.enabled,
                threshold: oc.threshold,
                knee: oc.knee,
                intensity: oc.intensity
            )
        }
        if let bl = pack.bloomConfig {
            bloomPP = BloomPostProcessState(
                enabled: bl.enabled,
                threshold: bl.threshold,
                knee: bl.knee,
                intensity: bl.intensity
            )
        }

        // record pack info for reload/hot reload
        lastLoadedPackId = AssetConfig.ScenePack.packId
        lastLoadedPackVersion = AssetConfig.ScenePack.version
        lastLoadedPackPath = packPath
        let builtIn = AppResources.bundle.resourceURL?.appendingPathComponent("Packs/hub_cangyun/1.0.0")
        usesBundledTrainingCourt = packPath != nil && packPath?.standardizedFileURL.path == builtIn?.standardizedFileURL.path
        lastPackWarnings = result.warnings
        lastPackReloadTime = Date()

        // 成功加载时优先使用资产包视差层
        useCangyunScene = false

        print("[RenderState] Applied scene pack: \(pack.sceneId)@\(pack.version)")
    }

    private func mapBlendMode(_ blendMode: BlendMode) -> ParallaxBlendMode {
        switch blendMode {
        case .normal:
            return .normal
        case .additive:
            return .additive
        case .multiply:
            return .multiply
        case .screen:
            return .normal
        }
    }
}
