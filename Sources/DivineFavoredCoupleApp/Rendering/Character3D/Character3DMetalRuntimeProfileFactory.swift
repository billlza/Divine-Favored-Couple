import GameKernel
import Metal

public enum Character3DMetalRuntimeProfileFactory {
    public static func makeProfile(
        for device: MTLDevice,
        operatingSystemVersion: OperatingSystemVersion = ProcessInfo.processInfo.operatingSystemVersion
    ) -> Character3DMetalRuntimeProfile {
        let supportsMetal4Family: Bool
        if #available(macOS 26.0, *) {
            supportsMetal4Family = device.supportsFamily(.metal4)
        } else {
            supportsMetal4Family = false
        }

        return Character3DMetalRuntimeProfile(
            supportsMetal3Family: device.supportsFamily(.metal3),
            supportsMetal4Family: supportsMetal4Family,
            operatingSystemMajorVersion: operatingSystemVersion.majorVersion
        )
    }
}
