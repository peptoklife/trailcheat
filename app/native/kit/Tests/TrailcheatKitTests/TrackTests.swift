import Foundation
import Testing
@testable import TrailcheatKit

func folder() -> URL { let u = FileManager.default.temporaryDirectory.appendingPathComponent("tk-" + UUID().uuidString); try! FileManager.default.createDirectory(at: u, withIntermediateDirectories: true); return u }
let t0 = Date(timeIntervalSince1970: 1_790_000_000)
func fix(_ metres: Double, _ seconds: Double, accuracy: Double = 5, alt: Double? = nil) -> Fix { Fix(lat: 44.8 + metres / 111_195, lon: -118.4, accuracy: accuracy, altitude: alt, altitudeAccuracy: alt == nil ? nil : 4, time: t0.addingTimeInterval(seconds)) }

final class Phone: LocationSource {
  var access = Access.notAsked, precise = true, changed: (() -> Void)?, found: (([Fix]) -> Void)?, failed: (() -> Void)?, asked = 0, modes: [Mode] = [], afterPrecise = true, hold = false, late: [() -> Void] = []
  func ask() { asked += 1 }
  func askPrecise(_ done: @escaping () -> Void) { if hold { late.append(done) } else { precise = afterPrecise; done() } }
  func run(_ m: Mode) { modes.append(m) }
  func answer(_ a: Access) { access = a; changed?() }
}

@Test func pointsFollowTheRulesOfTheSite() throws {
  let l = TrackLog(folder: folder()); #expect(try !l.add(fix(0, 0)))              // not recording
  try l.start(at: t0)
  #expect(try !l.add(fix(0, -30)))                                                    // an old position
  #expect(try l.add(fix(0, 1))); #expect(try !l.add(fix(3, 2))); #expect(try l.add(fix(20, 10)))
  #expect(try !l.add(fix(40, 12, accuracy: 61))); #expect(try !l.add(fix(40, 12, accuracy: -1))); #expect(try !l.add(fix(30, 13, accuracy: 45)))
  #expect(try !l.add(fix(60, 5)))                                                     // time going backwards
  #expect(try l.add(fix(150, 400)))                                                   // after a pause: a new piece
  l.stop(at: t0.addingTimeInterval(500)); #expect(try !l.add(fix(200, 410)))
  let s = l.summary; #expect(s.points == 3 && !s.on && s.end == "user"); #expect(abs(s.metres - 20) < 0.5)
  #expect(l.lines(from: 0).filter { $0.contains("\"s\"") }.count == 2); #expect(l.lines(from: 0).count == s.lines); #expect(l.lines(from: 4).count == s.lines - 4)
}
@Test func aLunchStopDoesNotSplitTheTrack() throws {
  let l = TrackLog(folder: folder()); try l.start(at: t0); try l.add(fix(0, 1))
  for s in stride(from: 5.0, through: 3600, by: 5) { #expect(try !l.add(fix(s.truncatingRemainder(dividingBy: 4), s))) }      // an hour at the table, heard all the time
  #expect(try l.add(fix(20, 3605))); #expect(try l.add(fix(40, 3610)))
  #expect(l.summary.points == 3 && abs(l.summary.metres - 40) < 0.5 && l.lines(from: 0).filter { $0.contains("\"s\"") }.count == 1)
  #expect(try !l.add(fix(60, 3000)))                                                  // older than the last one heard
  #expect(try l.add(fix(500, 4000))); #expect(l.lines(from: 0).filter { $0.contains("\"s\"") }.count == 2 && abs(l.summary.metres - 40) < 0.5)      // nothing heard for over 5 minutes: a gap
}
@Test func aSilentPhoneAtAStopDoesNotSplitTheTrackEither() throws {
  let l = TrackLog(folder: folder()), pieces = { l.lines(from: 0).filter { $0.contains("\"s\"") }.count }; try l.start(at: t0); try l.add(fix(0, 1))
  #expect(try l.add(fix(90, 2000))); #expect(pieces() == 1 && abs(l.summary.metres - 90) < 0.5)          // over 5 minutes, but close by
  let m = TrackLog(folder: folder()); try m.start(at: t0); try m.add(fix(0, 1)); #expect(try !m.add(fix(0, 601))); #expect(try m.add(fix(10, 602)))       // silent for ten minutes, back at the same place: one piece, as on the website
  #expect(m.lines(from: 0).filter { $0.contains("\"s\"") }.count == 1)
  #expect(try l.add(fix(290, 2300))); #expect(pieces() == 1)                                              // far, but exactly 5 minutes
  #expect(try l.add(fix(400, 2700))); #expect(pieces() == 2 && abs(l.summary.metres - 290) < 0.5)         // both: a gap
}
@Test func theMapReadsOnlyWhatIsNew() throws {
  let l = TrackLog(folder: folder()); try l.start(at: t0); for i in 0..<5 { try l.add(fix(Double(i) * 20, Double(i) + 1)) }
  let all = l.lines(from: 0); #expect(all.count == 6 && l.lines(from: 6).isEmpty)
  try l.add(fix(200, 10)); try l.add(fix(300, 11)); let new = l.lines(from: 6); #expect(new.count == 2 && l.lines(from: 0) == all + new); #expect(l.lines(from: 7) == [new[1]])
  try l.clear(); #expect(l.lines(from: 8).isEmpty && l.lines(from: 0).isEmpty); try l.start(at: t0); #expect(l.lines(from: 0).count == 1)
}
@Test func aTrackThatCannotBeDeletedStillEndsTheRecording() throws {
  let f = folder().appendingPathComponent("in"), p = Phone(), r = Recorder(source: p, log: TrackLog(folder: f)); p.access = .allowed; r.start { _ in }; var told = 0; r.trackChanged = { told += 1 }
  try FileManager.default.setAttributes([.posixPermissions: 0o555], ofItemAtPath: f.path); defer { try? FileManager.default.setAttributes([.posixPermissions: 0o755], ofItemAtPath: f.path) }
  #expect(throws: (any Error).self) { try r.clear() }; #expect(!r.recording && p.modes.last == .idle && told == 1 && r.log.lines(from: 0).count == 2)
}
@Test func heightCountsOnlyRealRises() throws {
  let l = TrackLog(folder: folder()); try l.start(at: t0)
  for (i, h) in [1000.0, 1004, 999, 1005, 1012, 1030, 1025, 1032].enumerated() { try l.add(fix(Double(i) * 20, Double(i) * 10 + 1, alt: h)) }
  #expect(l.summary.climb == 31); try l.add(fix(200, 100, alt: 1033)); #expect(l.summary.climb == 39)       // 7 m do not count, 8 do
}
@Test func aClosedAppKeepsTheTrackAndDoesNotGoOn() throws {
  let f = folder(); var l: TrackLog? = TrackLog(folder: f); try l!.start(at: t0); for i in 0..<5 { try l!.add(fix(Double(i) * 20, Double(i) * 5 + 1)) }
  l = nil
  let file = f.appendingPathComponent("track.jsonl"), h = try FileHandle(forWritingTo: file); try h.seekToEnd(); try h.write(contentsOf: Data("[-118.4,44.9".utf8)); try h.close()       // cut off
  let again = TrackLog(folder: f)
  #expect(!again.summary.on && again.summary.end == "closed" && again.summary.points == 5); #expect(again.summary.endTime == 1_790_000_021)
  try again.start(at: t0.addingTimeInterval(900)); try again.add(fix(500, 901)); again.stop()
  #expect(TrackLog(folder: f).summary.points == 6); #expect(TrackLog(folder: f).summary.end == "user")
  #expect(again.lines(from: 0).allSatisfy { (try? JSONSerialization.jsonObject(with: Data($0.utf8))) != nil })
}
@Test func clearingTakesTheFileAway() throws { let f = folder(), l = TrackLog(folder: f); try l.start(); try l.clear(); #expect(!FileManager.default.fileExists(atPath: f.appendingPathComponent("track.jsonl").path)); #expect(l.summary == .init()) }

@Test func oneQuestionForTheMapAndTheRecording() throws {
  let p = Phone(), r = Recorder(source: p, log: TrackLog(folder: folder())); var said: [Access] = [], began: [Bool] = []
  r.ask { said.append($0) }; r.ask { said.append($0) }; r.start { if case .success = $0 { began.append(true) } else { began.append(false) } }
  #expect(p.asked == 1 && !r.recording); p.answer(.allowed)
  #expect(said == [.allowed, .allowed] && began == [true] && r.recording && p.modes.last == .record)
}
@Test func noStartWithoutAnExactPosition() throws {
  let p = Phone(), r = Recorder(source: p, log: TrackLog(folder: folder())); var got: [Problem] = []
  let note: (Result<Void, Problem>) -> Void = { if case .failure(let e) = $0 { got.append(e) } }
  r.start(note); p.answer(.denied); #expect(got == [.denied])
  p.access = .allowed; p.precise = false; p.afterPrecise = false; r.start(note); #expect(got == [.denied, .approximate] && !r.recording && p.modes.isEmpty)
  p.afterPrecise = true; r.start(note); #expect(r.recording)
}
@Test func takenBackPermissionEndsItAndSaysWhy() throws {
  let p = Phone(), r = Recorder(source: p, log: TrackLog(folder: folder())); p.access = .allowed; var told = 0; r.trackChanged = { told += 1 }
  r.start { _ in }; let begun = Date(); p.found?([Fix(lat: 44, lon: -118, accuracy: 5, time: begun)]); p.answer(.denied)
  #expect(!r.recording && r.log.summary.end == "permission" && r.log.summary.points == 1 && p.modes.last == .idle && told == 3)
  p.answer(.allowed); #expect(!r.recording)                                            // never again by itself
  r.start { _ in }; p.precise = false; p.changed?(); #expect(r.log.summary.end == "approximate")
}
@Test func theScreenOffStopsTheMapButNotTheRecording() throws {
  let p = Phone(), r = Recorder(source: p, log: TrackLog(folder: folder())); p.access = .allowed; var seen = 0; r.position = { _ in seen += 1 }
  r.watch("map", true); #expect(p.modes == [.map]); r.inFront(false); #expect(p.modes == [.map, .idle]); r.inFront(true)
  r.start { _ in }; r.inFront(false); #expect(p.modes.last == .record); p.found?([Fix(lat: 44, lon: -118, accuracy: 5, time: Date())])
  #expect(seen == 0 && r.log.summary.points == 1); r.watch("map", false); #expect(r.recording); r.stop(); #expect(p.modes.last == .idle)
}

@Test func aLateAnswerStartsNothingAfterStop() throws {
  let p = Phone(), r = Recorder(source: p, log: TrackLog(folder: folder())); var got: [String] = []
  let note: (Result<Void, Problem>) -> Void = { switch $0 { case .success: got.append("ok"); case .failure(let e): got.append(e.rawValue) } }
  p.access = .allowed; p.precise = false; p.hold = true
  r.start(note); r.stop(); #expect(got == ["STOPPED"])
  r.start(note); p.precise = true; p.late[0](); #expect(!r.recording && got == ["STOPPED"])        // the answer to the first question
  p.late[1](); #expect(r.recording && got == ["STOPPED", "ok"]); r.stop()
  p.precise = false; r.start(note); try r.clear(); p.precise = true; p.late[2](); #expect(!r.recording && got.last == "STOPPED")
  p.precise = false; r.start(note); p.access = .denied; p.precise = true; p.late[3](); #expect(!r.recording && got.last == "DENIED")
}
/// A phone with no room: the file can be read but not written.
@Test func aFullPhoneStillOpensTheTrack() throws {
  let f = folder(), file = f.appendingPathComponent("track.jsonl"), fm = FileManager.default
  try Data("{\"s\":1790000000}\n[-118.4,44.8,1790000001,null]\n[-118.4,44.80".utf8).write(to: file)
  try fm.setAttributes([.posixPermissions: 0o444], ofItemAtPath: file.path)
  let l = TrackLog(folder: f); #expect(!l.summary.on && l.summary.end == "closed" && l.summary.points == 1); #expect(l.lines(from: 0).count == 2 && l.summary.lines == 2)
  #expect(throws: (any Error).self) { try l.start(at: t0.addingTimeInterval(900)) }
  try fm.setAttributes([.posixPermissions: 0o644], ofItemAtPath: file.path)
  try l.start(at: t0.addingTimeInterval(900)); try l.add(fix(500, 901)); l.stop(at: t0.addingTimeInterval(950))
  #expect(l.lines(from: 0).count == l.summary.lines && l.summary.lines == 6)
  let again = TrackLog(folder: f); #expect(again.summary == l.summary && again.summary.points == 2 && again.summary.since == 1_790_000_900)
}
@Test func aTrackThatCannotBeReadIsLeftAlone() throws {
  let f = folder(), file = f.appendingPathComponent("track.jsonl"), fm = FileManager.default
  var l: TrackLog? = TrackLog(folder: f); try l!.start(at: t0); try l!.add(fix(0, 1)); l!.stop(at: t0.addingTimeInterval(9)); l = nil
  let was = try Data(contentsOf: file); try fm.setAttributes([.posixPermissions: 0o200], ofItemAtPath: file.path)
  let n = TrackLog(folder: f); #expect(throws: (any Error).self) { try n.start() }
  try fm.setAttributes([.posixPermissions: 0o644], ofItemAtPath: file.path); #expect(try Data(contentsOf: file) == was)
  n.reload(); #expect(n.summary.points == 1); try n.start(at: t0.addingTimeInterval(60)); #expect(n.summary.on && n.lines(from: 0).count == 4)
}
