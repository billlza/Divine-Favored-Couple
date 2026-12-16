/// The repertoire that Li Qingran can rehearse in the arena. Keys also name the
/// Blender actions, the runtime silhouettes and their individual sound cues.
public enum SwordForm: String, CaseIterable, Codable, Sendable {
  case breakingWaves = "breaking_waves"
  case whiteStag = "white_stag"
  case overCangzhou = "over_cangzhou"
  case cloudWithoutForm = "cloud_without_form"
  case daoOne = "dao_one"
  case startledBough = "startled_bough"
  case drivingRain = "driving_rain"
  case dappledCanopy = "dappled_canopy"

  public static let arenaLoadout: [Self] = [
    .breakingWaves, .overCangzhou, .cloudWithoutForm, .daoOne,
  ]

  public var title: String {
    switch self {
    case .breakingWaves: "长风破浪"
    case .whiteStag: "白鹿青崖"
    case .overCangzhou: "剑凌沧洲"
    case .cloudWithoutForm: "云霓无相"
    case .daoOne: "道生一剑"
    case .startledBough: "惊枝头"
    case .drivingRain: "雨淋漓"
    case .dappledCanopy: "树影婆娑"
    }
  }

  public var school: String {
    switch self {
    case .breakingWaves: "青莲剑典 · 第一式"
    case .whiteStag: "青莲剑典 · 第三式"
    case .overCangzhou: "青莲剑典 · 第二式"
    case .cloudWithoutForm: "青莲剑典 · 第四式"
    case .daoOne: "渡劫剑意"
    case .startledBough: "小无相剑 · 第一式"
    case .drivingRain: "小无相剑 · 第六式"
    case .dappledCanopy: "小无相剑 · 第九式"
    }
  }

  public var gameDescription: String {
    switch self {
    case .breakingWaves: "素弦引出一线青光，两侧浪脊依次翻开。"
    case .whiteStag: "白虹自空中坠下，凝成白鹿，前蹄踏碎剑幕。"
    case .overCangzhou: "提剑上引，数层银蓝长弧越过水纹，在远处合拢。"
    case .cloudWithoutForm: "身形化云，脱出原位，再从余雾中现身。"
    case .daoOne: "雷眼将合时，一线素光升起，雷光从中央分开。"
    case .startledBough: "身影一动，剑光先到，枝叶般的光屑随后散去。"
    case .dappledCanopy: "衣袖随身势展开，斑驳剑光如日色穿过叶隙。"
    case .drivingRain: "四十九道剑影由疏至密，收束为最后一道明线。"
    }
  }

  /// Authoring beats in frames at 30 fps. The end of recovery is the last
  /// authored frame (the Blender timeline begins at frame one).
  public var beats: (release: Int, settle: Int, end: Int) {
    switch self {
    case .breakingWaves: (14, 32, 47)
    case .whiteStag: (19, 43, 57)
    case .overCangzhou: (19, 39, 53)
    case .cloudWithoutForm: (14, 30, 43)
    case .daoOne: (34, 58, 78)
    case .startledBough: (9, 17, 25)
    case .drivingRain: (10, 38, 46)
    case .dappledCanopy: (13, 30, 39)
    }
  }

  public var impactFrame: Int {
    switch self {
    case .breakingWaves: 23
    case .whiteStag: 38
    case .overCangzhou: 32
    case .cloudWithoutForm: 14
    case .daoOne: 45
    case .startledBough: 12
    case .drivingRain: 35
    case .dappledCanopy: 22
    }
  }

  /// Seconds the fight stands still when the stroke connects, longer for heavier forms. Cloud Without Form never
  /// strikes anyone, so it has none.
  public var hitStop: Float {
    switch self {
    case .startledBough: 0.045
    case .dappledCanopy: 0.05
    case .drivingRain: 0.06
    case .breakingWaves: 0.07
    case .overCangzhou: 0.08
    case .whiteStag: 0.09
    case .daoOne: 0.14
    case .cloudWithoutForm: 0
    }
  }

  public var reach: Float {
    switch self {
    case .startledBough: 4.5
    case .drivingRain: 6
    case .dappledCanopy: 5.6
    case .breakingWaves: 7
    case .whiteStag: 7.5
    case .overCangzhou: 8.5
    case .cloudWithoutForm: 2.6
    case .daoOne: 10
    }
  }

  public var equipped: EquippedSkill {
    let icon: String
    let cooldown: Double
    switch self {
    case .breakingWaves: (icon, cooldown) = ("water.waves", 4)
    case .whiteStag: (icon, cooldown) = ("sparkles", 6)
    case .overCangzhou: (icon, cooldown) = ("wind", 5)
    case .cloudWithoutForm: (icon, cooldown) = ("cloud.fog", 6)
    case .daoOne: (icon, cooldown) = ("sun.max", 10)
    case .startledBough: (icon, cooldown) = ("leaf", 2)
    case .dappledCanopy: (icon, cooldown) = ("tree", 4)
    case .drivingRain: (icon, cooldown) = ("cloud.rain", 5)
    }
    return EquippedSkill(id: rawValue, name: title, icon: icon, vfxId: rawValue, cooldown: cooldown)
  }
}
