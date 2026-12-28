import Foundation

public enum FileProblem: Error { case name, size, room, host, text }

/// Saved areas as files: one folder a "cache", one file an entry, one line an entry in the folder's index. The same answers as app/test/fake-phone.cjs.
/// A file is whole before its line is written. Names that lead out of the folder are refused.
public final class AreaFiles {
  public let root: URL, kept: URL
  private let fm = FileManager.default
  /// Picture servers a save may ask, and the site itself. Fixed here: the page cannot add one.
  public static let hosts: Set<String> = ["trailcheat.com", "files.trailcheat.com", "basemap.nationalmap.gov", "imagery.nationalmap.gov", "s3.amazonaws.com"]

  /// Never fails: the app must open whatever is on the disk. Folders that could not be made are tried again when they are used.
  public init(folder: URL) {
    root = folder.appendingPathComponent("offline"); kept = folder.appendingPathComponent("kept.json")
    try? home()
  }
  /// Big, and can be fetched again: not in the phone's backup, also when the folder is made later. A mark that fails is no reason to stop.
  private func home() throws {
    if fm.fileExists(atPath: root.path) { return mark() }
    try fm.createDirectory(at: root, withIntermediateDirectories: true); mark()
  }
  private func mark() { var r = root, v = URLResourceValues(); v.isExcludedFromBackup = true; try? r.setResourceValues(v) }
  func dir(_ c: String) throws -> URL {
    guard c.range(of: "\\A[a-z0-9-]{1,80}\\z", options: .regularExpression) != nil else { throw FileProblem.name }
    return root.appendingPathComponent(c)
  }
  func path(_ c: String, _ f: String) throws -> URL {
    guard f.range(of: "\\A[0-9a-f]{28}\\z", options: .regularExpression) != nil else { throw FileProblem.name }
    return try dir(c).appendingPathComponent(f)
  }
  static func full(_ e: Error) -> Bool {
    let n = e as NSError
    return (n.domain == NSCocoaErrorDomain && n.code == CocoaError.Code.fileWriteOutOfSpace.rawValue) || (n.domain == NSPOSIXErrorDomain && n.code == Int(ENOSPC))
  }
  private func room<T>(_ work: () throws -> T) throws -> T { do { return try work() } catch { throw Self.full(error) ? FileProblem.room : error } }
  private func add(_ line: String, _ c: String, safe: Bool = false) throws {
    guard !line.contains("\n") else { throw FileProblem.text }
    let i = try dir(c).appendingPathComponent("index")
    try room {
      if !fm.fileExists(atPath: i.path) { guard fm.createFile(atPath: i.path, contents: nil) else { throw CocoaError(.fileWriteUnknown) } }
      let h = try FileHandle(forUpdating: i); defer { try? h.close() }
      let end = try h.seekToEnd()
      if end > 0 { try h.seek(toOffset: end - 1); if try h.read(upToCount: 1) != Data([10]) { try h.write(contentsOf: Data([10])) } }      // a line cut off by a crash must not eat the next
      try h.write(contentsOf: Data((line + "\n").utf8)); if safe { try h.synchronize() }
    }
  }
  /// The index as text, after throwing out files no line names: a save or a replacement that was cut off.
  /// The list of files is read BEFORE the index, so a file saved meanwhile is safe. An index that cannot be read stops this: it must never look like an empty one.
  /// `cut`: also the .part files. Only when the app opens: later one may belong to a picture that is just arriving.
  @discardableResult private func tidy(_ d: URL, cut: Bool) throws -> String {
    let files = try fm.contentsOfDirectory(at: d, includingPropertiesForKeys: nil), i = d.appendingPathComponent("index")
    let text = fm.fileExists(atPath: i.path) ? String(decoding: try Data(contentsOf: i), as: UTF8.self) : ""
    var named = Set<Substring>()
    for part in text.components(separatedBy: "\"f\":\"").dropFirst() { named.insert(Substring(part.prefix(28))) }
    for f in files where f.pathExtension == "part" ? cut : (f.lastPathComponent != "index" && !named.contains(Substring(f.lastPathComponent))) { try? fm.removeItem(at: f) }
    return text
  }

  public func open() throws -> [String: String] {
    var out: [String: String] = [:]
    try room { try home() }
    for d in try fm.contentsOfDirectory(at: root, includingPropertiesForKeys: nil) where (try? dir(d.lastPathComponent)) != nil {
      out[d.lastPathComponent] = try tidy(d, cut: true)
    }
    return out
  }
  public func write(_ c: String, _ f: String, _ data: Data, first: Bool) throws {
    let p = try path(c, f).appendingPathExtension("part")
    try room {
      if first, !fm.fileExists(atPath: root.path) { try home() }
      try fm.createDirectory(at: dir(c), withIntermediateDirectories: true)
      if first { try data.write(to: p) } else { let h = try FileHandle(forWritingTo: p); defer { try? h.close() }; try h.seekToEnd(); try h.write(contentsOf: data) }
    }
  }
  /// `old`: the file this one takes the place of. It goes last, when the new file and its line are on the disk.
  public func commit(_ c: String, _ f: String, size: Int, line: String, old: String? = nil) throws {
    let p = try path(c, f), before = try old.map { try path(c, $0) }, part = p.appendingPathExtension("part")
    guard try fm.attributesOfItem(atPath: part.path)[.size] as? Int == size else { throw FileProblem.size }
    if before != nil { let h = try FileHandle(forUpdating: part); defer { try? h.close() }; try h.synchronize() }
    try room { guard rename(part.path, p.path) == 0 else { throw NSError(domain: NSPOSIXErrorDomain, code: Int(errno)) } }      // in one step over an older copy
    try add(line, c, safe: before != nil)
    if let b = before, b != p { try? fm.removeItem(at: b) }
  }
  public func remove(_ c: String, _ f: String, line: String) throws { let p = try path(c, f); try add(line, c); try? fm.removeItem(at: p) }
  public func index(_ c: String, _ text: String) throws { let d = try dir(c); try room { try Data(text.utf8).write(to: d.appendingPathComponent("index"), options: .atomic) }; try tidy(d, cut: false) }
  public func drop(_ c: String) throws { let d = try dir(c); if fm.fileExists(atPath: d.path) { try fm.removeItem(at: d) } }
  public func free() -> Int {
    #if os(iOS)
    return Int((try? root.resourceValues(forKeys: [.volumeAvailableCapacityForImportantUsageKey]))?.volumeAvailableCapacityForImportantUsage ?? 0)
    #else
    return (try? root.resourceValues(forKeys: [.volumeAvailableCapacityKey]))?.volumeAvailableCapacity ?? 0
    #endif
  }
  /// Empty only when there is no file. One that cannot be read must not look empty: the page would write over it.
  public func keepRead() throws -> String { do { return try String(contentsOf: kept, encoding: .utf8) } catch { if TrackLog.missing(error) { return "" }; throw error } }
  public func keepWrite(_ text: String) throws { try room { try fm.createDirectory(at: kept.deletingLastPathComponent(), withIntermediateDirectories: true); try Data(text.utf8).write(to: kept, options: .atomic) } }

  // ---- A map picture straight from its server into its file, never through the page
  public static func allowed(_ u: URL) -> Bool {
    guard u.scheme == "https", u.user == nil, u.port == nil || u.port == 443, let h = u.host?.lowercased(), hosts.contains(h) else { return false }
    return h != "s3.amazonaws.com" || (u.path.hasPrefix("/elevation-tiles-prod/") && !u.path.contains(".."))
  }
  private final class Guard: NSObject, URLSessionTaskDelegate {
    func urlSession(_ s: URLSession, task: URLSessionTask, willPerformHTTPRedirection r: HTTPURLResponse, newRequest: URLRequest, completionHandler: @escaping (URLRequest?) -> Void) {
      completionHandler(newRequest.url.map(AreaFiles.allowed) == true ? newRequest : nil) }
  }
  private let net: URLSession = {
    let c = URLSessionConfiguration.ephemeral; c.httpCookieStorage = nil; c.urlCache = nil; c.timeoutIntervalForRequest = 60; c.httpMaximumConnectionsPerHost = 4
    return URLSession(configuration: c, delegate: Guard(), delegateQueue: nil)
  }()
  public struct Got { public var status: Int, size: Int, headers: [String: String] }
  /// Leaves a ".part" file for commit() when the answer is a picture; nothing for any other answer.
  public func fetch(_ url: String, _ c: String, _ f: String) async throws -> Got {
    guard let u = URL(string: url), Self.allowed(u) else { throw FileProblem.host }
    let part = try path(c, f).appendingPathExtension("part"), (tmp, r) = try await net.download(from: u)
    defer { try? fm.removeItem(at: tmp) }
    guard let h = r as? HTTPURLResponse else { throw URLError(.badServerResponse) }
    var heads: [String: String] = [:]
    for k in ["Content-Type", "Last-Modified", "ETag", "Retry-After"] { if let v = h.value(forHTTPHeaderField: k) { heads[k.lowercased()] = v } }
    let size = (try fm.attributesOfItem(atPath: tmp.path)[.size] as? Int) ?? 0
    if h.statusCode == 200, size > 0, heads["content-type"]?.hasPrefix("image/") == true {
      try room { try fm.createDirectory(at: dir(c), withIntermediateDirectories: true); try? fm.removeItem(at: part); try fm.moveItem(at: tmp, to: part) }
    }
    return Got(status: h.statusCode, size: size, headers: heads)
  }
}
