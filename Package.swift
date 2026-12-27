// swift-tools-version: 6.2
import PackageDescription

let package = Package(
    name: "DivineFavoredCouple",
    platforms: [
        .macOS(.v15)
    ],
    products: [
        .executable(
            name: "DivineFavoredCoupleApp",
            targets: ["DivineFavoredCoupleApp"]
        ),
        .library(
            name: "GameKernel",
            targets: ["GameKernel"]
        )
    ],
    targets: [
        .target(
            name: "GameKernel",
            path: "Sources/GameKernel",
            resources: [
                .process("Config")
            ],
            swiftSettings: [
                .swiftLanguageMode(.v6)
            ]
        ),
        .executableTarget(
            name: "DivineFavoredCoupleApp",
            dependencies: ["GameKernel"],
            path: "Sources/DivineFavoredCoupleApp",
            exclude: ["Resources/CangyunJourney"],
            resources: [
                .copy("Rendering/Shaders.metal"),
                .copy("Rendering/WalkLighting.metal"),
                .copy("Rendering/SwordLighting.metalh"),
                .copy("Rendering/Daylight.metalh"),
                .copy("Rendering/JourneyLighting.metalh"),
                .copy("Rendering/JourneyWeather.metalh"),
                .copy("Resources/Packs"),
                .copy("Resources/CangyunAtlas"),
                .process("Resources/CangyunWalk"),
                .process("Resources/SwordAudio"),
                .copy("Resources/ArenaWolf"),
                .process("Resources/Folio"),
                .process("Resources/RentalRoom"),
                .copy("Resources/RainStage"),
                .process("Resources/LiQingran3D"),
                .process("Resources/li_qingran_portrait_1.jpg"),
                .process("Resources/li_qingran_portrait_2.jpg"),
                .process("Resources/li_qingran_realistic_reference.png"),
                .process("Resources/li_qingran_reference_cutout.png")
            ],
            swiftSettings: [
                .swiftLanguageMode(.v6)
            ]
        ),
        .testTarget(
            name: "DivineFavoredCoupleTests",
            dependencies: ["GameKernel", "DivineFavoredCoupleApp"],
            path: "Tests/DivineFavoredCoupleTests",
            swiftSettings: [
                .swiftLanguageMode(.v6)
            ]
        )
    ]
)
