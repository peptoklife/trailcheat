// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "TrailcheatNative",
    platforms: [.iOS(.v16)],
    products: [.library(name: "TrailcheatNative", targets: ["TrailcheatPlugin"])],
    dependencies: [
        .package(name: "capacitor-ios", path: "../ios/App/CapApp-SPM/symlinks/capacitor-ios"),
        .package(name: "TrailcheatKit", path: "kit")
    ],
    targets: [
        .target(name: "TrailcheatPlugin", dependencies: [
            .product(name: "Capacitor", package: "capacitor-ios"),
            .product(name: "TrailcheatKit", package: "TrailcheatKit")
        ], path: "ios/Sources/TrailcheatPlugin")
    ]
)
