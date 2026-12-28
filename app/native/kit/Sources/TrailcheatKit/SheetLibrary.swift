import CoreGraphics
import Foundation

public enum SheetProblem: Error { case notPDF, locked, room, gone }

/// The PDF sheets the person brought in: each a folder with the file, its name and its cut pictures. On the device only.
public final class SheetLibrary {
  public struct Sheet: Equatable { public let id: String, name: String, size: Int, geo: Bool; public let pdf: URL, cache: URL }
  public let root: URL
  private let fm = FileManager.default
  /// What the phone has free; a test puts its own number here.
  public var free: () -> Int = { .max }

  public init(folder: URL) {
    root = folder.appendingPathComponent("sheets")
    try? home()
    for d in (try? fm.contentsOfDirectory(at: root, includingPropertiesForKeys: nil)) ?? [] where d.pathExtension == "part" { try? fm.removeItem(at: d) }     // a copy cut off by a crash
  }
  private func home() throws {               // not in the phone's backup, also when the folder is made later
    try fm.createDirectory(at: root, withIntermediateDirectories: true)
    var r = root, v = URLResourceValues(); v.isExcludedFromBackup = true; try? r.setResourceValues(v)
  }
  private func sheet(_ d: URL) -> Sheet? {
    let pdf = d.appendingPathComponent("sheet.pdf")
    guard d.pathExtension.isEmpty, let a = try? fm.attributesOfItem(atPath: pdf.path), let n = a[.size] as? Int else { return nil }
    let name = (try? String(contentsOf: d.appendingPathComponent("name"), encoding: .utf8)) ?? "Sheet"
    return Sheet(id: d.lastPathComponent, name: name, size: n, geo: fm.fileExists(atPath: d.appendingPathComponent("geo").path), pdf: pdf, cache: d.appendingPathComponent("pictures"))
  }
  public func all() -> [Sheet] {
    ((try? fm.contentsOfDirectory(at: root, includingPropertiesForKeys: nil)) ?? []).compactMap(sheet).sorted { $0.name.localizedStandardCompare($1.name) == .orderedAscending }
  }
  /// Copies the file in. The same file a second time gives the sheet that is there.
  public func add(_ from: URL) throws -> Sheet {
    guard let size = try? fm.attributesOfItem(atPath: from.path)[.size] as? Int, let h = try? FileHandle(forReadingFrom: from) else { throw SheetProblem.gone }
    let head = (try? h.read(upToCount: 1024)) ?? Data(); try? h.close()
    guard head.range(of: Data("%PDF-".utf8)) != nil, let doc = CGPDFDocument(from as CFURL) else { throw SheetProblem.notPDF }
    guard doc.isUnlocked || doc.unlockWithPassword("") else { throw SheetProblem.locked }
    guard let page = doc.page(at: 1) else { throw SheetProblem.notPDF }
    let geo = GeoSheet(page: page) != nil
    let name = String(from.deletingPathExtension().lastPathComponent.replacingOccurrences(of: "_", with: " ").prefix(120))
    if let same = all().first(where: { $0.size == size && $0.name == name && fm.contentsEqual(atPath: $0.pdf.path, andPath: from.path) }) { return same }
    guard free() > size * 2 + 150_000_000 else { throw SheetProblem.room }             // the copy, its cut pictures, and some air
    let id = UUID().uuidString.lowercased(), to = root.appendingPathComponent(id), part = to.appendingPathExtension("part")
    do {
      try home()
      try fm.createDirectory(at: part, withIntermediateDirectories: true)
      try fm.copyItem(at: from, to: part.appendingPathComponent("sheet.pdf"))
      try Data(name.utf8).write(to: part.appendingPathComponent("name"))
      if geo { try Data().write(to: part.appendingPathComponent("geo")) }
      try fm.moveItem(at: part, to: to)
    } catch {
      try? fm.removeItem(at: part)
      if (error as? CocoaError)?.code == .fileWriteOutOfSpace { throw SheetProblem.room }
      throw error
    }
    guard let s = sheet(to) else { throw SheetProblem.gone }
    return s
  }
  public func remove(_ s: Sheet) throws { try fm.removeItem(at: root.appendingPathComponent(s.id)) }
}
