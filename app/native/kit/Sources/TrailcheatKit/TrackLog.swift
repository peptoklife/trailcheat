import Foundation

public struct Fix: Equatable {
  public var lat, lon, accuracy: Double, altitude: Double?, altitudeAccuracy: Double?, heading: Double?, speed: Double?, time: Date
  public init(lat: Double, lon: Double, accuracy: Double, altitude: Double? = nil, altitudeAccuracy: Double? = nil, heading: Double? = nil, speed: Double? = nil, time: Date) {
    self.lat = lat; self.lon = lon; self.accuracy = accuracy; self.altitude = altitude; self.altitudeAccuracy = altitudeAccuracy; self.heading = heading; self.speed = speed; self.time = time }
}

/// The one record of the track, in a file. Each point is on the disk before the next one comes: a crash loses at most the last.
/// Lines: {"s":time} a piece begins; [lon,lat,time,height or null] a point; {"x":"why","t":time} the recording ended.
/// Rules for a point as in js/tools.js: not rougher than 60 m, not standing still, a pause over 5 minutes begins a new piece.
public final class TrackLog {
  public struct Summary: Equatable { public var on = false, lines = 0, points = 0, metres = 0.0, climb = 0.0, since: Int? = nil, end: String? = nil, endTime: Int? = nil }
  public private(set) var summary = Summary()
  let file: URL
  private var last: (lon: Double, lat: Double, time: Int)?, low: Double?, handle: FileHandle?

  public init(folder: URL) throws {
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    file = folder.appendingPathComponent("track.jsonl")
    try load()
  }
  deinit { try? handle?.close() }

  private func load() throws {
    guard let data = try? Data(contentsOf: file), !data.isEmpty else { return }
    var kept = 0                                                     // bytes up to the last good line
    for line in data.split(separator: 10, omittingEmptySubsequences: false) {
      let end = line.endIndex
      guard end < data.endIndex, read(Data(line)) else { break }       // no line end: cut off by a crash
      kept = end + 1
    }
    if kept < data.count { try data.prefix(kept).write(to: file, options: .atomic) }
    if summary.on { try end("closed", at: last?.time ?? summary.since ?? 0) }       // the app was closed while recording: said, never started again by itself
  }
  private func read(_ line: Data) -> Bool {
    guard let v = try? JSONSerialization.jsonObject(with: line) else { return false }
    if let p = v as? [Any], p.count == 4, let lon = p[0] as? Double, let lat = p[1] as? Double, let t = p[2] as? Int, abs(lat) <= 90, abs(lon) <= 180 { count(lon, lat, t, p[3] as? Double) }
    else if let m = v as? [String: Any], let t = m["s"] as? Int { begin(t) }
    else if let m = v as? [String: Any], let why = m["x"] as? String { summary.on = false; summary.end = why; summary.endTime = m["t"] as? Int }
    else { return false }
    summary.lines += 1
    return true
  }
  private func begin(_ t: Int) { last = nil; low = nil; if !summary.on { summary.since = t }; summary.on = true; summary.end = nil; summary.endTime = nil }
  private func count(_ lon: Double, _ lat: Double, _ t: Int, _ alt: Double?) {
    if let l = last { summary.metres += Self.metres(l.lat, l.lon, lat, lon) }
    last = (lon, lat, t); summary.points += 1
    guard let a = alt else { return }                                  // heights wander: only a rise of 8 m or more counts
    if let l = low { if a < l { low = a } else if a - l >= 8 { summary.climb += a - l; low = a } } else { low = a }
  }
  private func append(_ text: String) throws {
    if handle == nil {
      if !FileManager.default.fileExists(atPath: file.path) {
        var o: [FileAttributeKey: Any] = [:]
        #if os(iOS)
        o[.protectionKey] = FileProtectionType.completeUntilFirstUserAuthentication        // written while the phone is locked
        #endif
        guard FileManager.default.createFile(atPath: file.path, contents: nil, attributes: o) else { throw CocoaError(.fileWriteUnknown) }
      }
      handle = try FileHandle(forWritingTo: file)
      try handle!.seekToEnd()
    }
    let at = try handle!.offset()
    do { try handle!.write(contentsOf: Data((text + "\n").utf8)); try handle!.synchronize() }
    catch { try? handle!.truncate(atOffset: at); throw error }                             // no room: never half a line
    summary.lines += 1
  }

  public func start(at now: Date = Date()) throws {
    guard !summary.on else { return }
    let t = Int(now.timeIntervalSince1970)
    try append("{\"s\":\(t)}"); begin(t)
  }
  /// True when the point was kept.
  @discardableResult public func add(_ f: Fix) throws -> Bool {
    guard summary.on, f.accuracy >= 0, f.accuracy <= 60, abs(f.lat) <= 90, abs(f.lon) <= 180, f.lat.isFinite, f.lon.isFinite else { return false }
    let t = Int(f.time.timeIntervalSince1970.rounded())
    if let s = summary.since, t < s - 5, last == nil { return false }       // an old position the phone still had
    if let l = last {
      if t < l.time || Self.metres(l.lat, l.lon, f.lat, f.lon) < max(6, f.accuracy / 3) { return false }
      if t - l.time > 300 { try append("{\"s\":\(t)}"); begin(t) }
    }
    let alt = f.altitude.flatMap { ($0.isFinite && (f.altitudeAccuracy ?? 0) >= 0) ? $0.rounded() : nil }
    let lon = (f.lon * 1e6).rounded() / 1e6, lat = (f.lat * 1e6).rounded() / 1e6
    try append(String(format: "[%.6f,%.6f,%d,%@]", locale: Locale(identifier: "en_US_POSIX"), lon, lat, t, alt.map { String(Int($0)) } ?? "null"))
    count(lon, lat, t, alt)
    return true
  }
  private func end(_ why: String, at t: Int) throws { try append("{\"x\":\"\(why)\",\"t\":\(t)}"); summary.on = false; summary.end = why; summary.endTime = t }
  /// why: user, permission, room, closed
  public func stop(_ why: String = "user", at now: Date = Date()) {
    guard summary.on else { return }
    do { try end(why, at: Int(now.timeIntervalSince1970)) } catch { summary.on = false; summary.end = why }
    try? handle?.close(); handle = nil
  }
  public func clear() throws {
    try? handle?.close(); handle = nil
    if FileManager.default.fileExists(atPath: file.path) { try FileManager.default.removeItem(at: file) }
    summary = Summary(); last = nil; low = nil
  }
  /// The lines from number `from` on, so the map only reads what it has not seen.
  public func lines(from: Int) -> [String] {
    guard let d = try? Data(contentsOf: file), let s = String(data: d, encoding: .utf8) else { return [] }
    return s.split(separator: "\n").dropFirst(max(0, from)).map(String.init)
  }
  static func metres(_ a: Double, _ b: Double, _ c: Double, _ d: Double) -> Double {
    let r = Double.pi / 180, x = sin((c - a) * r / 2), y = sin((d - b) * r / 2)
    return 2 * 6371008.8 * asin(min(1, sqrt(x * x + cos(a * r) * cos(c * r) * y * y)))
  }
}
