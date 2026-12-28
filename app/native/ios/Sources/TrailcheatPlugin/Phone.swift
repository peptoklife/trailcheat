import TrailcheatKit
import UIKit

/// The parts that live as long as the app does, however often the page is loaded again. Used on the main thread, but for the files.
final class Phone {
  static let shared = Phone()
  let recorder: Recorder, areas: AreaFiles, sheets: SheetLibrary
  private(set) var front = true
  var cameBack: (() -> Void)?

  private init() {
    let folder = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("trailcheat")
    do {
      areas = try AreaFiles(folder: folder)
      sheets = try SheetLibrary(folder: folder)
      recorder = Recorder(source: PhoneLocation(), log: try TrackLog(folder: folder))
    } catch { fatalError("The app's own folder cannot be used: \(error)") }          // nothing of the app could work or be kept
    let a = areas; sheets.free = { a.free() }
    let n = NotificationCenter.default
    n.addObserver(forName: UIApplication.didEnterBackgroundNotification, object: nil, queue: .main) { [weak self] _ in self?.front = false; self?.recorder.inFront(false) }
    n.addObserver(forName: UIApplication.willEnterForegroundNotification, object: nil, queue: .main) { [weak self] _ in self?.front = true; self?.recorder.inFront(true); self?.cameBack?() }
  }
}
