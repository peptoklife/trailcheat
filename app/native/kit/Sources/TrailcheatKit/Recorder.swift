import Foundation

public enum Access: String { case notAsked = "prompt", denied, allowed = "granted" }
public enum Mode: Equatable { case idle, map, record }
public enum Problem: String, Error { case denied = "DENIED", approximate = "APPROXIMATE", room = "ROOM", busy = "BUSY", stopped = "STOPPED", file = "FILE" }

/// The phone's location service, or a stand-in in tests.
public protocol LocationSource: AnyObject {
  var access: Access { get }
  var precise: Bool { get }
  var changed: (() -> Void)? { get set }                 // access or precision changed
  var found: (([Fix]) -> Void)? { get set }
  var failed: (() -> Void)? { get set }                   // no position for now
  func ask()
  func askPrecise(_ done: @escaping () -> Void)
  func run(_ mode: Mode)
}

/// The ONE place that knows whether a track is being recorded. The map, the PDF viewer and the app's own screens only ask it.
/// All on the main thread.
public final class Recorder {
  public let log: TrackLog
  public private(set) var latest: Fix?
  public var position: ((Fix) -> Void)?, trackChanged: (() -> Void)?, accessChanged: (() -> Void)?, lost: (() -> Void)?
  private let source: LocationSource
  private var watchers = Set<String>(), front = true, mode = Mode.idle, starting: ((Result<Void, Problem>) -> Void)?, waiting: [(Access) -> Void] = [], attempt = 0

  public init(source: LocationSource, log: TrackLog) {
    self.source = source; self.log = log
    source.changed = { [weak self] in self?.accessMayHaveChanged() }
    source.found = { [weak self] in self?.take($0) }
    source.failed = { [weak self] in self?.lost?() }
  }
  public var access: Access { source.access }
  public var precise: Bool { source.precise }
  public var recording: Bool { log.summary.on }

  /// One question by the phone, however many parts of the app want a position.
  public func ask(_ done: @escaping (Access) -> Void) {
    if source.access != .notAsked { done(source.access); return }
    waiting.append(done)
    if waiting.count == 1 { source.ask() }
  }
  public func watch(_ who: String, _ on: Bool) { if on { watchers.insert(who) } else { watchers.remove(who) }; settle() }
  public func inFront(_ yes: Bool) { front = yes; if yes { log.reload() }; settle() }

  /// Begins only after the phone said yes to an exact position. Never by itself.
  public func start(_ done: @escaping (Result<Void, Problem>) -> Void) {
    if recording { done(.success(())); return }
    if starting != nil { done(.failure(.busy)); return }
    starting = done; attempt += 1; let mine = attempt
    ask { [weak self] a in
      guard let me = self, me.attempt == mine else { return }                              // stopped meanwhile: a late answer starts nothing
      guard a == .allowed else { me.finish(.failure(.denied)); return }
      if me.source.precise { me.begin(); return }
      me.source.askPrecise { [weak me] in if let me, me.attempt == mine { me.begin() } }
    }
  }
  private func begin() {
    guard source.access == .allowed else { finish(.failure(.denied)); return }              // may have changed while the phone was asking
    guard source.precise else { finish(.failure(.approximate)); return }
    do { try log.start() } catch { finish(.failure(AreaFiles.full(error) ? .room : .file)); return }
    settle(); finish(.success(())); trackChanged?()
  }
  private func finish(_ r: Result<Void, Problem>) { let s = starting; starting = nil; s?(r) }
  private func cancel() { attempt += 1; finish(.failure(.stopped)) }
  public func stop() { cancel(); log.stop(); settle(); trackChanged?() }
  public func clear() throws { cancel(); log.stop(); defer { settle(); trackChanged?() }; try log.clear() }      // also when the file could not go: the recording has ended

  private func settle() {
    let want: Mode = recording ? .record : (front && !watchers.isEmpty && source.access == .allowed ? .map : .idle)
    if want != mode { mode = want; source.run(want) }
  }
  private func accessMayHaveChanged() {
    let a = source.access
    if a != .notAsked, !waiting.isEmpty { let w = waiting; waiting = []; w.forEach { $0(a) } }
    if recording && a != .allowed { log.stop("permission"); trackChanged?() }
    else if recording && !source.precise { log.stop("approximate"); trackChanged?() }       // every position would be too rough to keep
    settle(); accessChanged?()
  }
  private func take(_ fixes: [Fix]) {
    var kept = false
    for f in fixes {
      if recording { do { if try log.add(f) { kept = true } } catch { log.stop("room"); kept = true; settle() } }
      if f.accuracy >= 0 { latest = f; if front { position?(f) } }
    }
    if kept { trackChanged?() }
  }
}
