// swift-tools-version: 6.0
// What the app does without the map: record a track, keep saved areas in files, put a position on a PDF sheet, cut a sheet into pictures.
// No outside code. Runs on a Mac too, so `swift test` checks it without a phone.
import PackageDescription
let package = Package(name: "TrailcheatKit", platforms: [.iOS(.v16), .macOS(.v14)],
  products: [.library(name: "TrailcheatKit", targets: ["TrailcheatKit"])],
  targets: [.target(name: "TrailcheatKit", swiftSettings: [.swiftLanguageMode(.v5)]),
            .testTarget(name: "TrailcheatKitTests", dependencies: ["TrailcheatKit"], swiftSettings: [.swiftLanguageMode(.v5)])])
