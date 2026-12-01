import AVFoundation

enum RentalEffect: String, CaseIterable {
    case switchTV = "room_switch", motor = "desk_motor", cloth = "sleeve_lift"
    case touch = "phone_contact", shutter = "hut_shutter", bowl = "bowl_settle"
    case send = "talisman_thunder", knock = "landing_knock", paper = "parcel_paper"
}

extension AudioService {
    func setRentalScene(_ moment: RentalMoment, inspecting: Bool) {
        if moment.atDoor { setBGM(.morningLanding) }
        else if inspecting || !moment.inHands || moment == .balance || moment == .home { setBGM(.rentalWindow) }
        else if moment == .leak || moment == .wolves || moment == .warning { setBGM(.hutStorm) }
        else { setBGM(.hearth) }
    }

    func playAction(_ action: RentalAction) {
        let cue: RentalEffect = switch action {
        case .turnOffTV: .switchTV
        case .liftPhone: .cloth
        case .showHome, .openGame, .turnUpVolume, .hearOutside: .touch
        case .mendRoof: .shutter
        case .lookAtTable, .watchChopsticks: .bowl
        case .sendWarning: .touch
        case .answerDoor: .knock
        case .unwrap, .keepCharm: .paper
        case .closeMemory: .cloth
        }
        playRentalEffect(cue)
    }
}
