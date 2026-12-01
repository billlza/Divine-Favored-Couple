// BoneAnimationSystem.swift
// 骨骼动画系统
// Requirements: 2.1, 2.2, 2.3, 2.4, 2.5

import Metal
import simd

/// 骨骼动画系统
/// 支持 60+ 骨骼和状态机动画
public final class BoneAnimationSystem {
    
    // MARK: - Bone Structure
    
    /// 骨骼定义
    public struct Bone: Sendable {
        public let id: Int
        public let name: String
        public let parentId: Int?
        public var localTransform: simd_float4x4
        public var worldTransform: simd_float4x4
        public var bindPose: simd_float4x4
        
        public init(
            id: Int,
            name: String,
            parentId: Int?,
            localTransform: simd_float4x4 = matrix_identity_float4x4,
            bindPose: simd_float4x4 = matrix_identity_float4x4
        ) {
            self.id = id
            self.name = name
            self.parentId = parentId
            self.localTransform = localTransform
            self.worldTransform = matrix_identity_float4x4
            self.bindPose = bindPose
        }
    }
    
    /// 动画状态
    public enum AnimationState: String, CaseIterable, Sendable {
        case idle           // 待机
        case walking        // 行走（DCC 循环）
        case meditation     // 打坐
        case combatReady    // 战斗准备
        case casting        // 施法
        case injured        // 受伤
        case victory        // 胜利
    }
    
    // MARK: - Properties
    
    /// 骨骼数组 (68 骨骼)
    public private(set) var bones: [Bone] = []
    
    /// 当前动画状态
    public private(set) var currentState: AnimationState = .idle
    
    /// 目标动画状态 (用于混合)
    private var targetState: AnimationState?
    
    /// 混合进度 (0-1)
    private var blendProgress: Float = 1.0
    
    /// 混合时长
    private var blendDuration: Float = 0.4
    
    /// 动画时间
    private var animationTime: Float = 0
    
    /// 呼吸时间
    private var breathingTime: Float = 0
    
    /// 呼吸频率 (每分钟次数)
    public var breathingCPM: Float = 13.0
    
    /// Metal 设备
    private let device: MTLDevice
    
    /// 骨骼矩阵缓冲区
    private var boneMatrixBuffer: MTLBuffer?
    
    // MARK: - Initialization
    
    public init(device: MTLDevice) {
        self.device = device
        setupBoneHierarchy()
        createBoneMatrixBuffer()
    }
    
    /// 设置骨骼层级 (68 骨骼)
    private func setupBoneHierarchy() {
        bones.removeAll()
        var boneId = 0
        
        // 根骨骼 (骨盆)
        bones.append(Bone(id: boneId, name: "root", parentId: nil))
        let rootId = boneId
        boneId += 1
        
        // 脊柱链 (5 骨骼)
        var spineParent = rootId
        for i in 0..<5 {
            let name = ["spine_lower", "spine_middle", "spine_upper", "chest", "neck"][i]
            bones.append(Bone(id: boneId, name: name, parentId: spineParent))
            spineParent = boneId
            boneId += 1
        }
        let neckId = spineParent
        
        // 头部 (3 骨骼)
        bones.append(Bone(id: boneId, name: "head", parentId: neckId))
        let headId = boneId
        boneId += 1
        bones.append(Bone(id: boneId, name: "jaw", parentId: headId))
        boneId += 1
        bones.append(Bone(id: boneId, name: "eye_target", parentId: headId))
        boneId += 1
        
        // 左臂 (3 骨骼 + 15 手指骨骼)
        let chestId = neckId - 1
        bones.append(Bone(id: boneId, name: "shoulder_L", parentId: chestId))
        let shoulderLId = boneId
        boneId += 1
        bones.append(Bone(id: boneId, name: "upperarm_L", parentId: shoulderLId))
        let upperarmLId = boneId
        boneId += 1
        bones.append(Bone(id: boneId, name: "forearm_L", parentId: upperarmLId))
        let forearmLId = boneId
        boneId += 1
        bones.append(Bone(id: boneId, name: "hand_L", parentId: forearmLId))
        let handLId = boneId
        boneId += 1
        
        // 左手手指 (5 手指 x 3 关节 = 15)
        for finger in ["thumb", "index", "middle", "ring", "pinky"] {
            var fingerParent = handLId
            for joint in 0..<3 {
                bones.append(Bone(id: boneId, name: "\(finger)_\(joint)_L", parentId: fingerParent))
                fingerParent = boneId
                boneId += 1
            }
        }
        
        // 右臂 (3 骨骼 + 15 手指骨骼)
        bones.append(Bone(id: boneId, name: "shoulder_R", parentId: chestId))
        let shoulderRId = boneId
        boneId += 1
        bones.append(Bone(id: boneId, name: "upperarm_R", parentId: shoulderRId))
        let upperarmRId = boneId
        boneId += 1
        bones.append(Bone(id: boneId, name: "forearm_R", parentId: upperarmRId))
        let forearmRId = boneId
        boneId += 1
        bones.append(Bone(id: boneId, name: "hand_R", parentId: forearmRId))
        let handRId = boneId
        boneId += 1
        
        // 右手手指
        for finger in ["thumb", "index", "middle", "ring", "pinky"] {
            var fingerParent = handRId
            for joint in 0..<3 {
                bones.append(Bone(id: boneId, name: "\(finger)_\(joint)_R", parentId: fingerParent))
                fingerParent = boneId
                boneId += 1
            }
        }
        
        // 左腿 (3 骨骼)
        bones.append(Bone(id: boneId, name: "thigh_L", parentId: rootId))
        let thighLId = boneId
        boneId += 1
        bones.append(Bone(id: boneId, name: "calf_L", parentId: thighLId))
        let calfLId = boneId
        boneId += 1
        bones.append(Bone(id: boneId, name: "foot_L", parentId: calfLId))
        boneId += 1
        
        // 右腿 (3 骨骼)
        bones.append(Bone(id: boneId, name: "thigh_R", parentId: rootId))
        let thighRId = boneId
        boneId += 1
        bones.append(Bone(id: boneId, name: "calf_R", parentId: thighRId))
        let calfRId = boneId
        boneId += 1
        bones.append(Bone(id: boneId, name: "foot_R", parentId: calfRId))
        boneId += 1
        
        // 头发骨骼 (10 骨骼)
        for i in 0..<10 {
            let name = "hair_\(i)"
            bones.append(Bone(id: boneId, name: name, parentId: headId))
            boneId += 1
        }
        
        // 衣物骨骼 (8 骨骼)
        for i in 0..<4 {
            bones.append(Bone(id: boneId, name: "cloth_front_\(i)", parentId: rootId))
            boneId += 1
        }
        for i in 0..<4 {
            bones.append(Bone(id: boneId, name: "cloth_back_\(i)", parentId: rootId))
            boneId += 1
        }
        
        // 验证骨骼数量
        assert(bones.count >= 60, "Bone count must be >= 60, got \(bones.count)")
    }
    
    /// 创建骨骼矩阵缓冲区
    private func createBoneMatrixBuffer() {
        let bufferSize = bones.count * MemoryLayout<simd_float4x4>.stride
        boneMatrixBuffer = device.makeBuffer(length: bufferSize, options: .storageModeShared)
    }

    
    // MARK: - Animation Update
    
    /// 更新动画
    /// - Parameter dt: 时间增量 (秒)
    public func update(dt: Float) {
        animationTime += dt
        breathingTime += dt
        
        // 更新混合进度
        if let _ = targetState, blendProgress < 1.0 {
            blendProgress += dt / blendDuration
            if blendProgress >= 1.0 {
                blendProgress = 1.0
                if let target = targetState {
                    currentState = target
                    targetState = nil
                }
            }
        }
        
        // 应用动画
        applyAnimation()
        
        // 应用呼吸动画
        applyBreathingAnimation()
        
        // 更新世界变换
        updateWorldTransforms()
        
        // 上传到 GPU
        uploadBoneMatrices()
    }
    
    /// 应用当前状态动画
    private func applyAnimation() {
        let currentPose = getAnimationPose(for: currentState, time: animationTime)
        
        if let target = targetState {
            let targetPose = getAnimationPose(for: target, time: animationTime)
            // 混合两个姿态
            for i in 0..<bones.count {
                bones[i].localTransform = interpolateMatrix(
                    from: currentPose[i],
                    to: targetPose[i],
                    t: blendProgress
                )
            }
        } else {
            for i in 0..<bones.count {
                bones[i].localTransform = currentPose[i]
            }
        }
    }
    
    /// 获取动画姿态
    private func getAnimationPose(for state: AnimationState, time: Float) -> [simd_float4x4] {
        var pose = [simd_float4x4](repeating: matrix_identity_float4x4, count: bones.count)
        
        switch state {
        case .walking:
            applyIdlePose(to: &pose, time: time)
        case .idle:
            applyIdlePose(to: &pose, time: time)
        case .meditation:
            applyMeditationPose(to: &pose, time: time)
        case .combatReady:
            applyCombatReadyPose(to: &pose, time: time)
        case .casting:
            applyCastingPose(to: &pose, time: time)
        case .injured:
            applyInjuredPose(to: &pose, time: time)
        case .victory:
            applyVictoryPose(to: &pose, time: time)
        }
        
        return pose
    }
    
    // MARK: - Animation Poses
    
    /// 待机姿态
    private func applyIdlePose(to pose: inout [simd_float4x4], time: Float) {
        // 轻微的身体摇摆
        let swayAngle = sin(time * 0.5) * 0.02
        
        // 脊柱轻微摇摆
        for i in 1...5 {
            pose[i] = makeRotationMatrix(angle: swayAngle * Float(i) * 0.1, axis: SIMD3<Float>(0, 0, 1))
        }
        
        // 手臂自然下垂
        if let shoulderLIdx = boneIndex(named: "shoulder_L") {
            pose[shoulderLIdx] = makeRotationMatrix(angle: -0.1, axis: SIMD3<Float>(0, 0, 1))
        }
        if let shoulderRIdx = boneIndex(named: "shoulder_R") {
            pose[shoulderRIdx] = makeRotationMatrix(angle: 0.1, axis: SIMD3<Float>(0, 0, 1))
        }
    }
    
    /// 打坐姿态
    private func applyMeditationPose(to pose: inout [simd_float4x4], time: Float) {
        // 盘腿坐姿
        if let thighLIdx = boneIndex(named: "thigh_L") {
            pose[thighLIdx] = makeRotationMatrix(angle: -1.2, axis: SIMD3<Float>(1, 0, 0))
                * makeRotationMatrix(angle: 0.8, axis: SIMD3<Float>(0, 1, 0))
        }
        if let thighRIdx = boneIndex(named: "thigh_R") {
            pose[thighRIdx] = makeRotationMatrix(angle: -1.2, axis: SIMD3<Float>(1, 0, 0))
                * makeRotationMatrix(angle: -0.8, axis: SIMD3<Float>(0, 1, 0))
        }
        
        // 双手结印
        if let handLIdx = boneIndex(named: "hand_L") {
            pose[handLIdx] = makeRotationMatrix(angle: 0.5, axis: SIMD3<Float>(1, 0, 0))
        }
        if let handRIdx = boneIndex(named: "hand_R") {
            pose[handRIdx] = makeRotationMatrix(angle: 0.5, axis: SIMD3<Float>(1, 0, 0))
        }
        
        // 轻微的冥想呼吸
        let meditationBreath = sin(time * 0.3) * 0.01
        for i in 1...5 {
            pose[i] = pose[i] * makeRotationMatrix(angle: meditationBreath, axis: SIMD3<Float>(1, 0, 0))
        }
    }
    
    /// 战斗准备姿态
    private func applyCombatReadyPose(to pose: inout [simd_float4x4], time: Float) {
        // 微微下蹲
        pose[0] = makeTranslationMatrix(SIMD3<Float>(0, -0.05, 0))
        
        // 腿部弯曲
        if let thighLIdx = boneIndex(named: "thigh_L") {
            pose[thighLIdx] = makeRotationMatrix(angle: -0.3, axis: SIMD3<Float>(1, 0, 0))
        }
        if let calfLIdx = boneIndex(named: "calf_L") {
            pose[calfLIdx] = makeRotationMatrix(angle: 0.4, axis: SIMD3<Float>(1, 0, 0))
        }
        
        // 手臂抬起准备
        if let upperarmLIdx = boneIndex(named: "upperarm_L") {
            pose[upperarmLIdx] = makeRotationMatrix(angle: -0.8, axis: SIMD3<Float>(1, 0, 0))
        }
        if let upperarmRIdx = boneIndex(named: "upperarm_R") {
            pose[upperarmRIdx] = makeRotationMatrix(angle: -0.6, axis: SIMD3<Float>(1, 0, 0))
        }
        
        // 战斗准备的微动
        let readyPulse = sin(time * 2) * 0.01
        pose[0] = pose[0] * makeTranslationMatrix(SIMD3<Float>(0, readyPulse, 0))
    }
    
    /// 施法姿态
    private func applyCastingPose(to pose: inout [simd_float4x4], time: Float) {
        // 双手抬起施法
        if let upperarmLIdx = boneIndex(named: "upperarm_L") {
            pose[upperarmLIdx] = makeRotationMatrix(angle: -1.5, axis: SIMD3<Float>(1, 0, 0))
                * makeRotationMatrix(angle: 0.3, axis: SIMD3<Float>(0, 0, 1))
        }
        if let upperarmRIdx = boneIndex(named: "upperarm_R") {
            pose[upperarmRIdx] = makeRotationMatrix(angle: -1.5, axis: SIMD3<Float>(1, 0, 0))
                * makeRotationMatrix(angle: -0.3, axis: SIMD3<Float>(0, 0, 1))
        }
        
        // 手腕旋转
        let castRotation = time * 2
        if let handLIdx = boneIndex(named: "hand_L") {
            pose[handLIdx] = makeRotationMatrix(angle: sin(castRotation) * 0.3, axis: SIMD3<Float>(0, 1, 0))
        }
        if let handRIdx = boneIndex(named: "hand_R") {
            pose[handRIdx] = makeRotationMatrix(angle: -sin(castRotation) * 0.3, axis: SIMD3<Float>(0, 1, 0))
        }
        
        // 身体微微后仰
        for i in 1...3 {
            pose[i] = makeRotationMatrix(angle: -0.05, axis: SIMD3<Float>(1, 0, 0))
        }
    }
    
    /// 受伤姿态
    private func applyInjuredPose(to pose: inout [simd_float4x4], time: Float) {
        // 身体前倾
        for i in 1...5 {
            pose[i] = makeRotationMatrix(angle: 0.2, axis: SIMD3<Float>(1, 0, 0))
        }
        
        // 捂住伤口
        if let upperarmLIdx = boneIndex(named: "upperarm_L") {
            pose[upperarmLIdx] = makeRotationMatrix(angle: -0.8, axis: SIMD3<Float>(1, 0, 0))
                * makeRotationMatrix(angle: 0.5, axis: SIMD3<Float>(0, 0, 1))
        }
        if let forearmLIdx = boneIndex(named: "forearm_L") {
            pose[forearmLIdx] = makeRotationMatrix(angle: -1.2, axis: SIMD3<Float>(1, 0, 0))
        }
        
        // 痛苦的颤抖
        let tremor = sin(time * 15) * 0.005
        pose[0] = makeTranslationMatrix(SIMD3<Float>(tremor, 0, 0))
    }
    
    /// 胜利姿态
    private func applyVictoryPose(to pose: inout [simd_float4x4], time: Float) {
        // 挺胸抬头
        for i in 1...5 {
            pose[i] = makeRotationMatrix(angle: -0.1, axis: SIMD3<Float>(1, 0, 0))
        }
        
        // 手臂展开
        if let upperarmLIdx = boneIndex(named: "upperarm_L") {
            pose[upperarmLIdx] = makeRotationMatrix(angle: -0.5, axis: SIMD3<Float>(1, 0, 0))
                * makeRotationMatrix(angle: -0.8, axis: SIMD3<Float>(0, 0, 1))
        }
        if let upperarmRIdx = boneIndex(named: "upperarm_R") {
            pose[upperarmRIdx] = makeRotationMatrix(angle: -0.5, axis: SIMD3<Float>(1, 0, 0))
                * makeRotationMatrix(angle: 0.8, axis: SIMD3<Float>(0, 0, 1))
        }
        
        // 胜利的轻微摇摆
        let victorySway = sin(time * 1.5) * 0.02
        pose[0] = makeRotationMatrix(angle: victorySway, axis: SIMD3<Float>(0, 1, 0))
    }

    
    // MARK: - Breathing Animation
    
    /// 应用呼吸动画 (12-15 cpm)
    private func applyBreathingAnimation() {
        // 呼吸周期 (秒)
        let breathingPeriod = 60.0 / breathingCPM
        let breathPhase = breathingTime / breathingPeriod * Float.pi * 2
        let breathFactor = sin(breathPhase)
        
        // 胸腔起伏
        let chestExpansion = breathFactor * 0.01
        if let chestIdx = boneIndex(named: "chest") {
            let currentTransform = bones[chestIdx].localTransform
            let breathTransform = makeScaleMatrix(SIMD3<Float>(1 + chestExpansion, 1 + chestExpansion * 0.5, 1 + chestExpansion))
            bones[chestIdx].localTransform = currentTransform * breathTransform
        }
        
        // 肩膀微动
        let shoulderRise = breathFactor * 0.005
        if let shoulderLIdx = boneIndex(named: "shoulder_L") {
            let currentTransform = bones[shoulderLIdx].localTransform
            bones[shoulderLIdx].localTransform = currentTransform * makeTranslationMatrix(SIMD3<Float>(0, shoulderRise, 0))
        }
        if let shoulderRIdx = boneIndex(named: "shoulder_R") {
            let currentTransform = bones[shoulderRIdx].localTransform
            bones[shoulderRIdx].localTransform = currentTransform * makeTranslationMatrix(SIMD3<Float>(0, shoulderRise, 0))
        }
    }
    
    // MARK: - State Transition
    
    /// 切换动画状态
    /// - Parameters:
    ///   - newState: 新状态
    ///   - blendDuration: 混合时长 (0.3-0.5 秒)
    public func transitionTo(_ newState: AnimationState, blendDuration: Float = 0.4) {
        guard newState != currentState else { return }
        
        // 限制混合时长在有效范围内
        self.blendDuration = max(0.2, min(0.5, blendDuration))
        self.targetState = newState
        self.blendProgress = 0
    }
    
    // MARK: - World Transform Update
    
    /// 更新世界变换矩阵
    private func updateWorldTransforms() {
        for i in 0..<bones.count {
            if let parentId = bones[i].parentId {
                bones[i].worldTransform = bones[parentId].worldTransform * bones[i].localTransform
            } else {
                bones[i].worldTransform = bones[i].localTransform
            }
        }
    }
    
    /// 上传骨骼矩阵到 GPU
    private func uploadBoneMatrices() {
        guard let buffer = boneMatrixBuffer else { return }
        
        let matrices = bones.map { bone -> simd_float4x4 in
            // 最终矩阵 = 世界变换 * 绑定姿态逆矩阵
            return bone.worldTransform * bone.bindPose.inverse
        }
        
        buffer.contents().copyMemory(
            from: matrices,
            byteCount: matrices.count * MemoryLayout<simd_float4x4>.stride
        )
    }
    
    /// 获取骨骼变换矩阵缓冲区
    public func getBoneMatrices() -> MTLBuffer? {
        return boneMatrixBuffer
    }
    
    // MARK: - Utility Functions
    
    /// 根据名称查找骨骼索引
    private func boneIndex(named name: String) -> Int? {
        return bones.firstIndex { $0.name == name }
    }
    
    /// 矩阵插值
    private func interpolateMatrix(from: simd_float4x4, to: simd_float4x4, t: Float) -> simd_float4x4 {
        // 简单的线性插值 (实际应使用四元数插值)
        var result = simd_float4x4()
        for i in 0..<4 {
            result[i] = simd_mix(from[i], to[i], SIMD4<Float>(repeating: t))
        }
        return result
    }
    
    /// 创建旋转矩阵
    private func makeRotationMatrix(angle: Float, axis: SIMD3<Float>) -> simd_float4x4 {
        let normalizedAxis = normalize(axis)
        let c = cos(angle)
        let s = sin(angle)
        let t = 1 - c
        
        let x = normalizedAxis.x
        let y = normalizedAxis.y
        let z = normalizedAxis.z
        
        return simd_float4x4(
            SIMD4<Float>(t*x*x + c,   t*x*y + s*z, t*x*z - s*y, 0),
            SIMD4<Float>(t*x*y - s*z, t*y*y + c,   t*y*z + s*x, 0),
            SIMD4<Float>(t*x*z + s*y, t*y*z - s*x, t*z*z + c,   0),
            SIMD4<Float>(0,           0,           0,           1)
        )
    }
    
    /// 创建平移矩阵
    private func makeTranslationMatrix(_ translation: SIMD3<Float>) -> simd_float4x4 {
        var matrix = matrix_identity_float4x4
        matrix[3] = SIMD4<Float>(translation, 1)
        return matrix
    }
    
    /// 创建缩放矩阵
    private func makeScaleMatrix(_ scale: SIMD3<Float>) -> simd_float4x4 {
        var matrix = matrix_identity_float4x4
        matrix[0][0] = scale.x
        matrix[1][1] = scale.y
        matrix[2][2] = scale.z
        return matrix
    }
}
