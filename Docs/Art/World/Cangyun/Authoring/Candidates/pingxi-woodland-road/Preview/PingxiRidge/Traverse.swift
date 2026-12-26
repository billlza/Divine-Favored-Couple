import CoreImage
import GameKernel
import MetalKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class Traverse: XCTestCase {
    func testWalk() throws {
        let env = ProcessInfo.processInfo.environment
        let spring = env["DFC_PINGXI_SPRING"] == "1"
        let out = URL(fileURLWithPath: try XCTUnwrap(env["DFC_WORLD_EVIDENCE"]))
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let format = MetalRenderer.chooseInternalColorPixelFormat(device: device, fallback: .bgra8Unorm)
        let scene = try CangyunRuntimeScene.load(.pingxi, device: device, colorFormat: format)
        let route = try XCTUnwrap(scene.walkway)
        let overlook = CangyunWalkCheckpoint(route: .pingxi, point: .init(x: -0.8, distance: 163), facing: -0.20)
        var stage = try WorldStage(route: route, checkpoint: spring ? overlook : nil, clips: LegacyLocomotion.walkOnly(), settings: .init())
        let roaming = PlayModeMachine(scene: .world, activity: .roaming, overlay: .none, host: .active).directive
        let state = RenderState()
        state.initialize3DCharacter(with: device)
        state.enterArenaPhase(.hidden)
        XCTAssertTrue(state.character3DRuntimeAssetStatus.isReady)
        let renderer = MetalRenderer(device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
        let layer = CAMetalLayer()
        layer.device = device
        layer.pixelFormat = .bgra8Unorm
        layer.framebufferOnly = false
        let width = spring ? 1600 : 1152, height = spring ? 900 : 648
        layer.drawableSize = CGSize(width: width, height: height)
        let copyQueue = try XCTUnwrap(device.makeCommandQueue())
        let buffer = try XCTUnwrap(device.makeBuffer(length: width * height * 4, options: .storageModeShared))
        let context = CIContext(mtlDevice: device)
        let srgb = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let pipe = Pipe(), encode = Process()
        encode.executableURL = URL(fileURLWithPath: "/opt/homebrew/bin/ffmpeg")
        let output = out.appendingPathComponent(spring ? "Spring.mp4" : "Ridge.mp4")
        encode.arguments = ["-v","error","-nostdin","-xerror","-n","-f","rawvideo","-pix_fmt","bgra","-s","\(width)x\(height)","-r",spring ? "30" : "24","-i","-","-an","-c:v","libx264","-threads","2","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",output.path]
        encode.standardInput = pipe
        try encode.run()
        defer { if encode.isRunning { encode.terminate() } }
        let writer = pipe.fileHandleForWriting
        var rows = ["frame,seconds,x,distance,height,yaw,eyeX,eyeY,eyeZ,place"]
        var glanceStep = 0
        var completed = false
        let substeps = spring ? 4 : 16
        let dt = FixedStepClock.stepSeconds
        func ease(_ low: Float, _ high: Float, _ t: Float) -> Float {
            let v = min(1, max(0, (t-low)/(high-low)))
            return v*v*(3-2*v)
        }
        var tap = Float(0)
        var turning = Float(0)
        var final = 0
        var elapsed = 0
        for i in 0..<(spring ? 300 : 1700) {
            try autoreleasepool {
                for _ in 0..<substeps {
                    var command = InputFrame(context: .world, device: .keyboardMouse)
                    let yaw: Float, trim: Float
                    if spring {
                        let progress = ease(0.35, 8.8, Float(elapsed) / 120)
                        yaw = 0.303 * progress
                        trim = 0.054 + 0.036 * progress
                    } else {
                        let d = -stage.simulation.motor.position.z
                        let approaching = d > 139.25 && glanceStep < 2304
                        if approaching { glanceStep += 1 }
                        let focus = Float(glanceStep) / 2304
                        let turn = ease(0,0.43,focus) - ease(0.57,1,focus)
                        yaw = turn * Float.pi
                        trim = .pi / 180 * (7.0 * ease(0, 30, d) + 7.0 * ease(49,69,d) - 10.0 * ease(133,149,d) - 11.0 * turn)
                        if !approaching, d < 162 {
                            command.move = SIMD2(0, 1)
                            command.down = [.moveForward]
                        }
                        if d >= 162 { final += 1 }
                    }
                    command.lookRadians = SIMD2(yaw - turning, trim - tap)
                    turning = yaw
                    tap = trim
                    let shown = try stage.advance(command, frameSeconds: dt, directive: roaming)
                    elapsed += 1
                    XCTAssertEqual(shown.steps, 1)
                }
                let time = Double(elapsed) * dt
                let subject = stage.shown.traveller
                let eye = stage.shown.camera.eye
                let seconds = Float(Double(substeps) * dt)
                state.update3DCharacter(time: time, seconds: seconds, traveller: subject, gaze: stage.shown.gaze)
                var light = state.godRayState
                light.enabled = false
                let frame = WorldFrame(ordinal: i + 1, interval: Double(seconds), ambienceSeconds: seconds, ambienceTime: time,
                    figure: .init(position: subject.position, facing: subject.facing, ground: subject.position.y),
                    camera: stage.shown.camera, projection: .outdoor, scene: scene, godRays: light, reduceMotion: false)
                let drawable = try XCTUnwrap(layer.nextDrawable())
                let done = expectation(description: "Frame \(i)")
                let result = try renderer.render(frame, renderState: state, outputSize: layer.drawableSize, scale: 1,
                    takeDrawable: { drawable }, completed: { seconds in XCTAssertNotNil(seconds); done.fulfill() })
                XCTAssertEqual(result, .committed)
                wait(for: [done], timeout: 12)
                let cmd = try XCTUnwrap(copyQueue.makeCommandBuffer())
                let blit = try XCTUnwrap(cmd.makeBlitCommandEncoder())
                blit.copy(from: drawable.texture, sourceSlice: 0, sourceLevel: 0, sourceOrigin: .init(),
                          sourceSize: .init(width: width, height: height, depth: 1), to: buffer, destinationOffset: 0,
                          destinationBytesPerRow: width * 4, destinationBytesPerImage: width * height * 4)
                blit.endEncoding()
                cmd.commit()
                cmd.waitUntilCompleted()
                XCTAssertEqual(cmd.status,.completed)
                try writer.write(contentsOf: Data(bytesNoCopy: buffer.contents(), count: buffer.length, deallocator: .none))
                let point = subject.position
                rows.append("\(i),\(time),\(point.x),\(-point.z),\(point.y),\(subject.facing),\(eye.x),\(eye.y),\(eye.z),\(stage.location)")
                if spring ? (i % 60 == 0 || i == 299) : (i % 72 == 0) {
                    let raw = try XCTUnwrap(CIImage(mtlTexture: drawable.texture, options: [.colorSpace: srgb]))
                    let image = raw.transformed(by: CGAffineTransform(translationX: 0, y: layer.drawableSize.height).scaledBy(x: 1, y: -1))
                    try context.writePNGRepresentation(of: image, to: out.appendingPathComponent("Step\(i).png"), format: .RGBA8, colorSpace: srgb)
                    print("Presented",i,time,stage.location,point)
                }
            }
            if final > 480 { completed = true; break }
        }
        if spring { XCTAssertEqual(elapsed, 1200) } else { XCTAssertTrue(completed) }
        XCTAssertEqual(stage.location,"平西镇 · 望山亭")
        try writer.close()
        encode.waitUntilExit()
        XCTAssertEqual(encode.terminationStatus, 0)
        try Data((rows.joined(separator: "\n")+"\n").utf8).write(to: out.appendingPathComponent("Path.csv"), options: .withoutOverwriting)
    }
}
