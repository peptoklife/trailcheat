import CoreGraphics
import Foundation
import ImageIO
import UniformTypeIdentifiers

/// Cuts one page of a PDF into small pictures, once, and keeps them. What is on the screen comes first; the rest is cut while nobody waits.
/// Level 0 is the whole page in at most 1,024 points; each level is twice as sharp.
public final class SheetPictures {
  public static let side = 512
  public let size: CGSize                 // the page as it is seen (turned, cropped), in points
  public let levels: Int, toView: CGAffineTransform, geo: GeoSheet?
  public let folder: URL
  public var count: Int { (0..<levels).reduce(0) { let g = grid($1); return $0 + g.0 * g.1 } }
  private let file: URL, base: CGFloat, box: CGRect, gate = NSLock(), fm = FileManager.default
  let lock = NSCondition()                // held while a picture is drawn
  private var page: CGPDFPage, drawn = 0, wanted = 0, over = false
  /// `over` and `wanted` have their own lock, held only for a moment: closing never waits for a drawing, and the screen can say it is waiting while one goes on.
  private func quick<T>(_ f: () -> T) -> T { gate.lock(); defer { gate.unlock() }; return f() }
  private var stopped: Bool { quick { over } }

  public init?(pdf: URL, cache: URL) {
    guard let doc = CGPDFDocument(pdf as CFURL), !doc.isEncrypted || doc.isUnlocked || doc.unlockWithPassword(""), let p = doc.page(at: 1) else { return nil }
    file = pdf; page = p; folder = cache; box = p.getBoxRect(.cropBox).intersection(p.getBoxRect(.mediaBox))
    guard box.width > 10, box.height > 10, box.width < 20_000, box.height < 20_000 else { return nil }
    let turn = ((Int(p.rotationAngle) % 360) + 360) % 360, w = box.width, h = box.height
    let zero = CGAffineTransform(translationX: -box.minX, y: -box.minY)
    switch turn {                          // page points (y up) to view points (y down)
    case 90: size = CGSize(width: h, height: w); toView = zero.concatenating(CGAffineTransform(a: 0, b: 1, c: 1, d: 0, tx: 0, ty: 0))
    case 180: size = CGSize(width: w, height: h); toView = zero.concatenating(CGAffineTransform(a: -1, b: 0, c: 0, d: 1, tx: w, ty: 0))
    case 270: size = CGSize(width: h, height: w); toView = zero.concatenating(CGAffineTransform(a: 0, b: -1, c: -1, d: 0, tx: h, ty: w))
    default: size = CGSize(width: w, height: h); toView = zero.concatenating(CGAffineTransform(a: 1, b: 0, c: 0, d: -1, tx: 0, ty: h))
    }
    geo = GeoSheet(page: p)
    base = min(1, 1024 / max(size.width, size.height))
    let sharp = min(6, max(3, Self.sharpness(p, box)))          // pixels a point that the sheet really has
    var n = 1; while base * pow(2, CGFloat(n - 1)) < sharp * 0.95 && n < 9 { n += 1 }
    levels = n
    do { try fm.createDirectory(at: folder, withIntermediateDirectories: true) } catch { return nil }
    var f = folder, v = URLResourceValues(); v.isExcludedFromBackup = true; try? f.setResourceValues(v)
  }
  /// How many pixels a point the pictures inside the page have, taken together
  static func sharpness(_ p: CGPDFPage, _ box: CGRect) -> CGFloat {
    guard let d = p.dictionary, let r = GeoSheet.dict(d, "Resources"), let x = GeoSheet.dict(r, "XObject") else { return 0 }
    var pixels = 0.0
    CGPDFDictionaryApplyBlock(x, { _, o, _ in
      var s: CGPDFStreamRef?
      if CGPDFObjectGetValue(o, .stream, &s), let s, let i = CGPDFStreamGetDictionary(s), GeoSheet.name(i, "Subtype") == "Image" { pixels += (GeoSheet.number(i, "Width") ?? 0) * (GeoSheet.number(i, "Height") ?? 0) }
      return true }, nil)
    return sqrt(pixels / (box.width * box.height))
  }
  public func scale(_ level: Int) -> CGFloat { base * pow(2, CGFloat(level)) }
  public func grid(_ level: Int) -> (Int, Int) { let s = scale(level); return (Int(ceil(size.width * s / CGFloat(Self.side))), Int(ceil(size.height * s / CGFloat(Self.side)))) }
  private func name(_ l: Int, _ x: Int, _ y: Int) -> URL { folder.appendingPathComponent("\(l)-\(x)-\(y).jpg") }
  public func ready(_ l: Int, _ x: Int, _ y: Int) -> Bool { fm.fileExists(atPath: name(l, x, y).path) }

  /// The picture, from its file or cut now. Call from any thread but the main one.
  public func tile(_ l: Int, _ x: Int, _ y: Int, urgent: Bool = true) -> CGImage? {
    let g = grid(l); guard l >= 0, l < levels, x >= 0, y >= 0, x < g.0, y < g.1 else { return nil }
    if let i = read(l, x, y) { return i }
    if urgent { quick { wanted += 1 } }
    defer { if urgent { quick { wanted -= 1 } } }
    lock.lock(); defer { lock.unlock() }
    while !urgent && quick({ wanted > 0 && !over }) { _ = lock.wait(until: Date(timeIntervalSinceNow: 0.05)) }        // the screen goes first. Looks again by itself: no wake-up can be missed
    if stopped { return nil }
    if let i = read(l, x, y) { return i }
    return autoreleasepool { cut(l, x, y) }
  }
  private func read(_ l: Int, _ x: Int, _ y: Int) -> CGImage? {
    guard let s = CGImageSourceCreateWithURL(name(l, x, y) as CFURL, nil) else { return nil }
    return CGImageSourceCreateImageAtIndex(s, 0, [kCGImageSourceShouldCacheImmediately: true] as CFDictionary)
  }
  private func cut(_ l: Int, _ x: Int, _ y: Int) -> CGImage? {
    drawn += 1
    if drawn % 24 == 0, let d = CGPDFDocument(file as CFURL), d.isUnlocked || d.unlockWithPassword(""), let p = d.page(at: 1) { page = p }      // lets go of what the system kept of the pictures inside
    let s = scale(l), side = CGFloat(Self.side), w = min(Self.side, Int(ceil(size.width * s)) - x * Self.side), h = min(Self.side, Int(ceil(size.height * s)) - y * Self.side)
    guard w > 0, h > 0, let c = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue) else { return nil }
    c.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1)); c.fill(CGRect(x: 0, y: 0, width: w, height: h))
    c.interpolationQuality = .medium
    c.translateBy(x: -CGFloat(x) * side, y: CGFloat(h) + CGFloat(y) * side); c.scaleBy(x: s, y: -s)       // view points, y down
    c.concatenate(toView); c.clip(to: box); c.drawPDFPage(page)
    guard let i = c.makeImage() else { return nil }
    let to = name(l, x, y), part = to.appendingPathExtension("part")
    if let d = CGImageDestinationCreateWithURL(part as CFURL, UTType.jpeg.identifier as CFString, 1, nil) {
      CGImageDestinationAddImage(d, i, [kCGImageDestinationLossyCompressionQuality: 0.85] as CFDictionary)
      if CGImageDestinationFinalize(d) { rename(part.path, to.path) } else { try? fm.removeItem(at: part) }          // no room: shown, not kept
    }
    return i
  }
  /// Cuts the rest, coarse to sharp. `each` is told how many are done; false from it stops.
  public func cutAll(_ each: (Int, Int) -> Bool) {
    let all = count; var n = 0
    for l in 0..<levels { let g = grid(l); for y in 0..<g.1 { for x in 0..<g.0 {
      if !ready(l, x, y) { _ = tile(l, x, y, urgent: false) }
      n += 1
      if stopped || !each(n, all) { return }
    } } }
  }
  /// At once, from the main thread too.
  public func close() { quick { over = true } }
}
