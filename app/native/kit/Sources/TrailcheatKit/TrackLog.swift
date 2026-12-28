import Foundation

public struct Fix: Equatable {
  public var lat, lon, accuracy: Double, altitude: Double?, altitudeAccuracy: Double?, heading: Double?, speed: Double?, time: Date
  public init(lat: Double, lon: Double, accuracy: Double, altitude: Double? = nil, altitudeAccuracy: Double? = nil, heading: Double? = nil, speed: Double? = nil, time: Date) {
    self.lat = lat; self.lon = lon; self.accuracy = accuracy; self.altitude = altitude; self.altitudeAccuracy = altitudeAccuracy; self.heading = heading; self.speed = speed; self.time = time }
}

/// The one record of the track, in a file. Each point is on the disk before the next one comes: a crash loses at most the last.
/// Lines: {"s":time} a piece begins; [lon,lat,time,height or null] a point; {"x":"why","t":time} the recording ended.
/// Rules for a point as in js/tools.js: not rougher than 60 m, not standing still. No position for over 5 minutes AND more than 100 m further begins a new piece; a stop does not, also when the phone was silent.
public final class TrackLog {
  public struct Summary: Equatable { public var on = false, lines = 0, points = 0, metres = 0.0, climb = 0.0, since: Int? = nil, end: String? = nil, endTime: Int? = nil }
  public private(set) var summary = Summary()
  let file: URL
  /// Bytes of whole, good lines. What lies behind them does not count, and goes before the next line is written.
  /// `owed`: the line that says how a recording ended, when there was no room for it. `unread`: the file is there but could not be read.
  private var good = 0, owed: String?, unread = false
  private var last: (lon: Double, lat: Double, time: Int)?, low: Double?, handle: FileHandle?
  private var heard: Int?                       // the last good position, kept or not: somebody at lunch is still heard
  private var seen = (line: 0, byte: 0)         // where the last reading ended, so the next one does not read the whole file

  public init(folder: URL) {
    file = folder.appendingPathComponent("track.jsonl")
    load()
  }
  deinit { try? handle?.close() }

  /// Never throws: a full phone must still open the app, and the track in it. Writes only how a recording ended that the app did not live to end.
  private func load() {
    summary = Summary(); last = nil; low = nil; heard = nil; seen = (0, 0); good = 0; owed = nil; unread = false
    let data: Data
    do { data = try Data(contentsOf: file) } catch { unread = !Self.missing(error); return }
    for line in data.split(separator: 10, omittingEmptySubsequences: false) {
      let end = line.endIndex
      guard end < data.endIndex, read(Data(line)) else { break }       // no line end: cut off by a crash
      good = end - data.startIndex + 1
    }
    if summary.on { end("closed", at: last?.time ?? summary.since ?? 0); try? handle?.close(); handle = nil }       // the app was closed while recording: said, never started again by itself
  }
  static func missing(_ e: Error) -> Bool { let c = (e as? CocoaError)?.code; return c == .fileReadNoSuchFile || c == .fileNoSuchFile }
  /// Tries again when the file could not be read before.
  public func reload() { if unread { load() } }
  private func read(_ line: Data) -> Bool {
    guard let v = try? JSONSerialization.jsonObject(with: line) else { return false }
    if let p = v as? [Any], p.count == 4, let lon = p[0] as? Double, let lat = p[1] as? Double, let t = p[2] as? Int, abs(lat) <= 90, abs(lon) <= 180 { count(lon, lat, t, p[3] as? Double) }
    else if let m = v as? [String: Any], let t = m["s"] as? Int { begin(t) }
    else if let m = v as? [String: Any], let why = m["x"] as? String { summary.on = false; summary.end = why; summary.endTime = m["t"] as? Int }
    else { return false }
    summary.lines += 1
    return true
  }
  private func begin(_ t: Int) { last = nil; low = nil; heard = nil; if !summary.on { summary.since = t }; summary.on = true; summary.end = nil; summary.endTime = nil }
  private func count(_ lon: Double, _ lat: Double, _ t: Int, _ alt: Double?) {
    if let l = last { summary.metres += Self.metres(l.lat, l.lon, lat, lon) }
    last = (lon, lat, t); summary.points += 1
    guard let a = alt else { return }                                  // heights wander: only a rise of 8 m or more counts
    if let l = low { if a < l { low = a } else if a - l >= 8 { summary.climb += a - l; low = a } } else { low = a }
  }
  private func append(_ text: String) throws {
    if handle == nil {
      if !FileManager.default.fileExists(atPath: file.path) {
        try FileManager.default.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
        var o: [FileAttributeKey: Any] = [:]
        #if os(iOS)
        o[.protectionKey] = FileProtectionType.completeUntilFirstUserAuthentication        // written while the phone is locked
        #endif
        guard FileManager.default.createFile(atPath: file.path, contents: nil, attributes: o) else { throw CocoaError(.fileWriteUnknown) }
      }
      let h = try FileHandle(forWritingTo: file)
      do { if try h.seekToEnd() < good { throw CocoaError(.fileReadCorruptFile) }; try h.truncate(atOffset: UInt64(good)) } catch { try? h.close(); throw error }
      handle = h
    }
    let all = Data(((owed.map { $0 + "\n" } ?? "") + text + "\n").utf8)
    do { try handle!.write(contentsOf: all); try handle!.synchronize() }
    catch { try? handle!.truncate(atOffset: UInt64(good)); try? handle!.close(); handle = nil; throw error }      // no room: half a line never counts, see `good`
    good += all.count; summary.lines += owed == nil ? 1 : 2; owed = nil
  }

  public func start(at now: Date = Date()) throws {
    guard !summary.on else { return }
    reload(); if unread { throw CocoaError(.fileReadUnknown) }                              // never written behind something we cannot read
    let t = Int(now.timeIntervalSince1970)
    try append("{\"s\":\(t)}"); begin(t)
  }
  /// True when the point was kept.
  @discardableResult public func add(_ f: Fix) throws -> Bool {
    guard summary.on, f.accuracy >= 0, f.accuracy <= 60, abs(f.lat) <= 90, abs(f.lon) <= 180, f.lat.isFinite, f.lon.isFinite else { return false }
    let t = Int(f.time.timeIntervalSince1970.rounded())
    if let s = summary.since, t < s - 5, last == nil { return false }       // an old position the phone still had
    if let l = last {
      let before = max(heard ?? l.time, l.time)
      if t < before { return false }
      let far = Self.metres(l.lat, l.lon, f.lat, f.lon)
      if far < max(6, f.accuracy / 3) { heard = t; return false }
      if t - before > 300, far > 100 { try append("{\"s\":\(t)}"); begin(t) }
    }
    let alt = f.altitude.flatMap { ($0.isFinite && (f.altitudeAccuracy ?? 0) >= 0) ? $0.rounded() : nil }
    let lon = (f.lon * 1e6).rounded() / 1e6, lat = (f.lat * 1e6).rounded() / 1e6
    try append(String(format: "[%.6f,%.6f,%d,%@]", locale: Locale(identifier: "en_US_POSIX"), lon, lat, t, alt.map { String(Int($0)) } ?? "null"))
    count(lon, lat, t, alt); heard = t
    return true
  }
  private func end(_ why: String, at t: Int) {
    let line = "{\"x\":\"\(why)\",\"t\":\(t)}"
    do { try append(line) } catch { owed = line }
    summary.on = false; summary.end = why; summary.endTime = t
  }
  /// why: user, permission, room, closed
  public func stop(_ why: String = "user", at now: Date = Date()) {
    guard summary.on else { return }
    end(why, at: Int(now.timeIntervalSince1970))
    try? handle?.close(); handle = nil
  }
  public func clear() throws {
    try? handle?.close(); handle = nil
    if FileManager.default.fileExists(atPath: file.path) { try FileManager.default.removeItem(at: file) }
    load()
  }
  /// The lines from number `from` on, so the map only reads what it has not seen.
  public func lines(from: Int) -> [String] {
    let at = from == seen.line ? seen : (line: 0, byte: 0)
    guard good > at.byte, let h = try? FileHandle(forReadingFrom: file) else { return [] }
    defer { try? h.close() }
    guard (try? h.seek(toOffset: UInt64(at.byte))) != nil, let d = try? h.read(upToCount: good - at.byte), d.count == good - at.byte else { return [] }
    let all = String(decoding: d, as: UTF8.self).split(separator: "\n")
    seen = (at.line + all.count, good)
    return all.dropFirst(max(0, from - at.line)).map(String.init)
  }
  static func metres(_ a: Double, _ b: Double, _ c: Double, _ d: Double) -> Double {
    let r = Double.pi / 180, x = sin((c - a) * r / 2), y = sin((d - b) * r / 2)
    return 2 * 6371008.8 * asin(min(1, sqrt(x * x + cos(a * r) * cos(c * r) * y * y)))
  }
}
