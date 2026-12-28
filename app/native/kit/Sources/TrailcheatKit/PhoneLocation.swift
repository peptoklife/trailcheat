#if os(iOS)
import CoreLocation

/// iPhone and iPad. "While using the app" is enough: a recording is started by a tap with the app open, and iOS shows its blue mark while it runs.
public final class PhoneLocation: NSObject, LocationSource, CLLocationManagerDelegate {
  public var changed: (() -> Void)?, found: (([Fix]) -> Void)?, failed: (() -> Void)?
  private let m = CLLocationManager()
  private var session: AnyObject?
  public override init() { super.init(); m.delegate = self }
  public var access: Access {
    switch m.authorizationStatus { case .notDetermined: return .notAsked; case .authorizedAlways, .authorizedWhenInUse: return .allowed; default: return .denied }
  }
  public var precise: Bool { m.accuracyAuthorization == .fullAccuracy }
  public func ask() { m.requestWhenInUseAuthorization() }
  public func askPrecise(_ done: @escaping () -> Void) { m.requestTemporaryFullAccuracyAuthorization(withPurposeKey: "Track") { _ in DispatchQueue.main.async(execute: done) } }
  public func run(_ mode: Mode) {
    let record = mode == .record
    m.activityType = .otherNavigation
    m.pausesLocationUpdatesAutomatically = false              // iOS would stop at a lunch break and not start again
    m.desiredAccuracy = kCLLocationAccuracyBest
    m.distanceFilter = kCLDistanceFilterNone                 // also while recording: standing still must not look like "no position". The track itself drops what is no real move
    m.allowsBackgroundLocationUpdates = record
    m.showsBackgroundLocationIndicator = record
    if #available(iOS 17.0, *) {
      if record { if session == nil { session = CLBackgroundActivitySession() } }
      else { (session as? CLBackgroundActivitySession)?.invalidate(); session = nil }
    }
    if mode == .idle { m.stopUpdatingLocation() } else { m.startUpdatingLocation() }
  }
  public func locationManagerDidChangeAuthorization(_ manager: CLLocationManager) { changed?() }
  public func locationManager(_ manager: CLLocationManager, didUpdateLocations l: [CLLocation]) {
    found?(l.map { Fix(lat: $0.coordinate.latitude, lon: $0.coordinate.longitude, accuracy: $0.horizontalAccuracy, altitude: $0.verticalAccuracy > 0 ? $0.altitude : nil,
      altitudeAccuracy: $0.verticalAccuracy > 0 ? $0.verticalAccuracy : nil, heading: $0.course >= 0 ? $0.course : nil, speed: $0.speed >= 0 ? $0.speed : nil, time: $0.timestamp) })
  }
  public func locationManager(_ manager: CLLocationManager, didFailWithError error: Error) { if (error as? CLError)?.code != .denied { failed?() } }
}
#endif
