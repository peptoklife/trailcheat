import Capacitor
import SafariServices
import TrailcheatKit
import UIKit

/// What the page may ask of the phone. The same calls and answers as app/test/fake-phone.cjs.
@objc(TrailcheatPlugin)
public class TrailcheatPlugin: CAPPlugin, CAPBridgedPlugin {
  public let identifier = "TrailcheatPlugin", jsName = "Trailcheat"
  public let pluginMethods: [CAPPluginMethod] = ["storeOpen", "storeWrite", "storeFetch", "storeCommit", "storeRemove", "storeIndex", "storeDrop", "storeFree", "keepRead", "keepWrite", "open", "awake",
    "geoState", "geoAsk", "geoWatch", "trackStart", "trackStop", "trackState", "trackRead", "trackClear", "sheets"].map { CAPPluginMethod(name: $0, returnType: CAPPluginReturnPromise) }
  private var phone: Phone { Phone.shared }
  private var openURL: NSObjectProtocol?

  override public func load() {
    let r = phone.recorder
    r.position = { [weak self] f in self?.notifyListeners("position", data: Self.fix(f)) }
    r.lost = { [weak self] in if Phone.shared.front { self?.notifyListeners("lost", data: [:]) } }
    r.accessChanged = { [weak self] in self?.notifyListeners("access", data: Self.access()) }
    r.trackChanged = { [weak self] in if Phone.shared.front { self?.notifyListeners("track", data: Self.track()) } }      // a page in the background is asleep: it asks when it is back
    phone.cameBack = { [weak self] in self?.notifyListeners("access", data: Self.access()); self?.notifyListeners("track", data: Self.track()) }
    #if targetEnvironment(simulator)
    pictures()
    #endif
    openURL = NotificationCenter.default.addObserver(forName: .capacitorOpenURL, object: nil, queue: .main) { [weak self] n in
      if let u = (n.object as? [String: Any])?["url"] as? URL, u.isFileURL { self?.opened(u) }
    }
  }
  #if targetEnvironment(simulator)
  /// For the pictures of the cloud build (app/test/simulator.sh): opens a file, or a step on the page. In no app for a phone.
  private func pictures() {
    let o = ProcessInfo.processInfo.environment, file = o["SHOT_FILE"], page = o["SHOT_PAGE"]
    func step() {                    // once, when the map is there: sent too early it is lost with the empty page
      webView?.evaluateJavaScript("(function(){ var m = window.BCM && BCM.held && BCM.map; if (window.shot || !m || !m.style || !m.style._loaded) return !!window.shot; window.shot = true; setTimeout(function(){ \(page ?? "") }, 1500); return true; })()") { [weak self] r, _ in
        if r as? Bool != true, self != nil { DispatchQueue.main.asyncAfter(deadline: .now() + 1) { step() } } }
    }
    if page != nil { step() }
    if let file { SceneDelegateProxy.shared.handle(openURL: URL(fileURLWithPath: file)) }      // at once, by the way a file from Files takes when it starts the app: Capacitor holds it until the map's view is there
  }
  #endif
  deinit { if let o = openURL { NotificationCenter.default.removeObserver(o) } }

  // ---- Files of the saved areas
  private func code(_ e: Error) -> String? {
    if let f = e as? FileProblem { switch f { case .room: return "ROOM"; case .host: return "HOST"; default: return nil } }
    return nil
  }
  private func answer(_ call: CAPPluginCall, _ work: () throws -> [String: Any]) { do { call.resolve(try work()) } catch { call.reject("\(error)", code(error)) } }
  private func text(_ call: CAPPluginCall, _ k: String) throws -> String { if let s = call.getString(k) { return s }; throw FileProblem.text }

  @objc func storeOpen(_ call: CAPPluginCall) { answer(call) { ["caches": try phone.areas.open(), "path": phone.areas.root.path] } }
  @objc func storeWrite(_ call: CAPPluginCall) {
    answer(call) {
      guard let d = Data(base64Encoded: try text(call, "data")) else { throw FileProblem.text }
      try phone.areas.write(text(call, "cache"), text(call, "file"), d, first: call.getBool("first", false)); return [:]
    }
  }
  @objc func storeCommit(_ call: CAPPluginCall) { answer(call) { try phone.areas.commit(text(call, "cache"), text(call, "file"), size: call.getInt("size", -1), line: text(call, "line"), old: call.getString("old")); return [:] } }
  @objc func storeRemove(_ call: CAPPluginCall) { answer(call) { try phone.areas.remove(text(call, "cache"), text(call, "file"), line: text(call, "line")); return [:] } }
  @objc func storeIndex(_ call: CAPPluginCall) { answer(call) { try phone.areas.index(text(call, "cache"), text(call, "text")); return [:] } }
  @objc func storeDrop(_ call: CAPPluginCall) { answer(call) { try phone.areas.drop(text(call, "cache")); return [:] } }
  @objc func storeFree(_ call: CAPPluginCall) { answer(call) { ["free": phone.areas.free()] } }
  @objc func keepRead(_ call: CAPPluginCall) { answer(call) { ["text": try phone.areas.keepRead()] } }
  @objc func keepWrite(_ call: CAPPluginCall) { answer(call) { try phone.areas.keepWrite(text(call, "text")); return [:] } }
  @objc func storeFetch(_ call: CAPPluginCall) {
    let areas = phone.areas
    guard let u = call.getString("url"), let c = call.getString("cache"), let f = call.getString("file") else { call.reject("text"); return }
    Task {
      do { let g = try await areas.fetch(u, c, f); call.resolve(["status": g.status, "size": g.size, "headers": g.headers]) }
      catch { call.reject("\(error)", self.code(error)) }
    }
  }

  // ---- Screen
  /// The phone drops a screen that is shown before the app's window is there, so this waits for it (up to 30 s).
  private func show(_ v: UIViewController, _ tries: Int = 300, then: (() -> Void)? = nil) {
    guard var top = bridge?.viewController, top.viewIfLoaded?.window != nil else {
      if tries > 0 { DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) { [weak self] in self?.show(v, tries - 1, then: then) } }
      return
    }
    while let next = top.presentedViewController, !next.isBeingDismissed { top = next }
    top.present(v, animated: true); then?()
  }
  /// Always a browser over the app, never the app's own view: pages of the website carry code the app did not come with (Apple 2.5.2).
  @objc func open(_ call: CAPPluginCall) {
    guard let s = call.getString("url"), let u = URL(string: s), let k = u.scheme?.lowercased(), k == "https" || k == "http" else { call.reject("not a web address"); return }
    DispatchQueue.main.async { self.show(SFSafariViewController(url: u)); call.resolve() }
  }
  @objc func awake(_ call: CAPPluginCall) { let on = call.getBool("on", false); DispatchQueue.main.async { UIApplication.shared.isIdleTimerDisabled = on; call.resolve() } }

  // ---- Where the phone is
  private static func fix(_ f: Fix) -> [String: Any] {
    var d: [String: Any] = ["lat": f.lat, "lon": f.lon, "accuracy": f.accuracy, "time": Int(f.time.timeIntervalSince1970 * 1000)]
    if let v = f.altitude { d["altitude"] = v }
    if let v = f.altitudeAccuracy { d["altitudeAccuracy"] = v }
    if let v = f.heading { d["heading"] = v }
    if let v = f.speed { d["speed"] = v }
    return d
  }
  private static func access() -> [String: Any] { ["state": Phone.shared.recorder.access.rawValue, "precise": Phone.shared.recorder.precise] }
  @objc func geoState(_ call: CAPPluginCall) { DispatchQueue.main.async { call.resolve(Self.access()) } }
  @objc func geoAsk(_ call: CAPPluginCall) { DispatchQueue.main.async { self.phone.recorder.ask { _ in call.resolve(Self.access()) } } }
  @objc func geoWatch(_ call: CAPPluginCall) { let on = call.getBool("on", false); DispatchQueue.main.async { self.phone.recorder.watch("map", on); call.resolve() } }

  // ---- The track. The phone knows whether it records; the page only shows it.
  private static func track() -> [String: Any] {
    let s = Phone.shared.recorder.log.summary
    var d: [String: Any] = ["on": s.on, "lines": s.lines, "points": s.points, "metres": s.metres, "climb": s.climb]
    if let v = s.since { d["since"] = v }
    if let v = s.end { d["end"] = v }
    if let v = s.endTime { d["endTime"] = v }
    return d
  }
  @objc func trackStart(_ call: CAPPluginCall) {
    DispatchQueue.main.async { self.phone.recorder.start { r in
      switch r { case .success: call.resolve(Self.track()); case .failure(let p): call.reject("not recording", p.rawValue) }
    } }
  }
  @objc func trackStop(_ call: CAPPluginCall) { DispatchQueue.main.async { self.phone.recorder.stop(); call.resolve(Self.track()) } }
  @objc func trackState(_ call: CAPPluginCall) { DispatchQueue.main.async { call.resolve(Self.track()) } }
  @objc func trackRead(_ call: CAPPluginCall) { let n = call.getInt("from", 0); DispatchQueue.main.async { call.resolve(["lines": self.phone.recorder.log.lines(from: n)]) } }
  @objc func trackClear(_ call: CAPPluginCall) { DispatchQueue.main.async { do { try self.phone.recorder.clear(); call.resolve(Self.track()) } catch { call.reject("\(error)") } } }

  // ---- PDF sheets, and files from Files or Mail
  @objc func sheets(_ call: CAPPluginCall) { DispatchQueue.main.async { self.showSheets(nil); call.resolve() } }
  private func showSheets(_ u: URL?) {
    if let list = SheetListController.current { if let u { list.bring(u) }; return }
    let list = SheetListController(phone), nav = UINavigationController(rootViewController: list)
    nav.modalPresentationStyle = .fullScreen; Look.dress(nav)
    show(nav) { if let u { list.bring(u) } }
  }
  private func opened(_ u: URL) {
    if u.pathExtension.lowercased() == "pdf" { showSheets(u); return }
    DispatchQueue.global(qos: .userInitiated).async {
      let scoped = u.startAccessingSecurityScopedResource(); defer { if scoped { u.stopAccessingSecurityScopedResource() }; Self.tidy(u) }
      let size = (try? FileManager.default.attributesOfItem(atPath: u.path)[.size] as? Int) ?? 0
      var used = String.Encoding.utf8
      guard size > 0, size <= 20_000_000, let t = (try? String(contentsOf: u, encoding: .utf8)) ?? (try? String(contentsOf: u, usedEncoding: &used)) else {
        self.notifyListeners("file", data: ["name": u.lastPathComponent, "problem": size > 20_000_000 ? "big" : "unreadable"], retainUntilConsumed: true); return }
      self.notifyListeners("file", data: ["name": u.lastPathComponent, "text": t], retainUntilConsumed: true)
    }
  }
  /// iOS puts a copy of an opened file in the app's Inbox and leaves it there.
  static func tidy(_ u: URL) {
    let inbox = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0].appendingPathComponent("Inbox").resolvingSymlinksInPath().path + "/"
    if u.resolvingSymlinksInPath().path.hasPrefix(inbox) { try? FileManager.default.removeItem(at: u) }
  }
}
