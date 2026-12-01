import simd

public struct LiQingranAppearanceProfile: Sendable {
    public struct Palette: Sendable {
        public var skin: SIMD3<Float>
        public var hair: SIMD3<Float>
        public var robeWhite: SIMD3<Float>
        public var innerBlue: SIMD3<Float>
        public var skirtBlack: SIMD3<Float>
        public var teal: SIMD3<Float>
        public var silver: SIMD3<Float>

        public init(
            skin: SIMD3<Float>,
            hair: SIMD3<Float>,
            robeWhite: SIMD3<Float>,
            innerBlue: SIMD3<Float>,
            skirtBlack: SIMD3<Float>,
            teal: SIMD3<Float>,
            silver: SIMD3<Float>
        ) {
            self.skin = skin
            self.hair = hair
            self.robeWhite = robeWhite
            self.innerBlue = innerBlue
            self.skirtBlack = skirtBlack
            self.teal = teal
            self.silver = silver
        }
    }

    public var faceWidth: Float
    public var faceHeight: Float
    public var faceDepth: Float
    public var jawTaper: Float
    public var eyeY: Float
    public var eyeSeparation: Float
    public var lipY: Float
    public var shoulderWidth: Float
    public var waistWidth: Float
    public var hipWidth: Float
    public var robeLength: Float
    public var hemWidth: Float
    public var sleeveScale: Float
    public var hairLength: Float
    public var hairVolume: Float
    public var bunRadius: Float
    public var palette: Palette

    public init(
        faceWidth: Float,
        faceHeight: Float,
        faceDepth: Float,
        jawTaper: Float,
        eyeY: Float,
        eyeSeparation: Float,
        lipY: Float,
        shoulderWidth: Float,
        waistWidth: Float,
        hipWidth: Float,
        robeLength: Float,
        hemWidth: Float,
        sleeveScale: Float,
        hairLength: Float,
        hairVolume: Float,
        bunRadius: Float,
        palette: Palette
    ) {
        self.faceWidth = faceWidth
        self.faceHeight = faceHeight
        self.faceDepth = faceDepth
        self.jawTaper = jawTaper
        self.eyeY = eyeY
        self.eyeSeparation = eyeSeparation
        self.lipY = lipY
        self.shoulderWidth = shoulderWidth
        self.waistWidth = waistWidth
        self.hipWidth = hipWidth
        self.robeLength = robeLength
        self.hemWidth = hemWidth
        self.sleeveScale = sleeveScale
        self.hairLength = hairLength
        self.hairVolume = hairVolume
        self.bunRadius = bunRadius
        self.palette = palette
    }

    public static let reference = LiQingranAppearanceProfile(
        faceWidth: 0.125,
        faceHeight: 0.185,
        faceDepth: 0.105,
        jawTaper: 0.52,
        eyeY: 0.405,
        eyeSeparation: 0.32,
        lipY: 0.61,
        shoulderWidth: 0.18,
        waistWidth: 0.105,
        hipWidth: 0.18,
        robeLength: 0.78,
        hemWidth: 0.43,
        sleeveScale: 1.28,
        hairLength: 0.92,
        hairVolume: 0.14,
        bunRadius: 0.072,
        palette: Palette(
            skin: SIMD3<Float>(0.92, 0.74, 0.67),
            hair: SIMD3<Float>(0.018, 0.016, 0.018),
            robeWhite: SIMD3<Float>(0.90, 0.92, 0.90),
            innerBlue: SIMD3<Float>(0.70, 0.87, 0.91),
            skirtBlack: SIMD3<Float>(0.018, 0.016, 0.018),
            teal: SIMD3<Float>(0.02, 0.66, 0.72),
            silver: SIMD3<Float>(0.78, 0.80, 0.82)
        )
    )
}
