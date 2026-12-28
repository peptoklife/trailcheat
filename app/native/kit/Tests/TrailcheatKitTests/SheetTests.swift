import CoreGraphics
import Foundation
import ImageIO
import Testing
@testable import TrailcheatKit

/// A one-page PDF written by hand: a red square of 20 points at (300, 500), and whatever geo data is given
func pdf(_ extra: String, media: String = "0 0 600 800", rotate: Int = 0) -> URL {
  let body = "1 0 0 rg 300 500 20 20 re f", parts = ["<</Type/Catalog/Pages 2 0 R>>", "<</Type/Pages/Kids[3 0 R]/Count 1>>",
    "<</Type/Page/Parent 2 0 R/MediaBox[\(media)]/Rotate \(rotate)/Resources<<>>/Contents 4 0 R \(extra)>>", "<</Length \(body.count)>>stream\n\(body)\nendstream"]
  var s = "%PDF-1.7\n", at: [Int] = []; for (i, p) in parts.enumerated() { at.append(s.utf8.count); s += "\(i + 1) 0 obj\(p)endobj\n" }
  let x = s.utf8.count; s += "xref\n0 5\n0000000000 65535 f \n" + at.map { String(format: "%010d 00000 n \n", $0) }.joined() + "trailer<</Size 5/Root 1 0 R>>\nstartxref\n\(x)\n%%EOF"
  let u = folder().appendingPathComponent("a.pdf"); try! Data(s.utf8).write(to: u); return u
}
func sheet(_ u: URL) throws -> SheetPictures { try #require(SheetPictures(pdf: u, cache: folder())) }
let vp = "/VP[<</Type/Viewport/BBox[100 200 500 700]/Measure<</Type/Measure/Subtype/GEO/Bounds[0 0 0 1 1 1 1 0]/LPTS[0 0 0 1 1 1 1 0]/GPTS[44 -118 44.1 -118 44.1 -117.9 44 -117.9]>>>>]"

@Test func mercatorAgreesWithProj() {
  for (la, lo, zone, x, y) in [(44.8, -118.4, -117.0, 389275.297, 4961686.621), (43.1, -114.05, -117.0, 740066.523, 4776144.418), (48.2, 16.3, 15.0, 596597.831, 5339346.792), (-33.4, -70.6, -69.0, 351205.065, 6303223.751)] { let p = GeoSheet.mercator(la, lo, lon0: zone, lat0: 0, k: 0.9996); #expect(abs(p.0 + 500_000 - x) < 0.01 && abs(p.1 + (la < 0 ? 10_000_000 : 0) - y) < 0.01, "\(p)") }
}
@Test func isoPositionAndTheEdgeOfTheSheet() throws {
  let g = try #require(try sheet(pdf(vp)).geo), p = g.point(lat: 44, lon: -118), m = g.point(lat: 44.05, lon: -117.95)
  #expect(hypot(p.x - 100, p.y - 200) < 1.5); #expect(hypot(m.x - 300, m.y - 450) < 1.5)
  #expect(g.covers(m)); #expect(!g.covers(g.point(lat: 44.2, lon: -117.95))); #expect(!g.covers(g.point(lat: 44.05, lon: -118.01))); #expect(!g.old)
  #expect(abs(g.scale(lat: 44.05, lon: -117.95) - 500 / 11_112) < 0.0005)
}
@Test func betweenTheCornersTheKindOfMapCounts() throws {
  func big(_ gcs: String) throws -> GeoSheet? { try sheet(pdf(vp.replacingOccurrences(of: "GPTS[44 -118 44.1 -118 44.1 -117.9 44 -117.9]", with: "GPTS[44 -118 46 -118 46 -116 44 -116]" + gcs))).geo }
  let deg = try #require(try big("/GCS<</Type/GEOGCS/EPSG 4326>>")).point(lat: 45, lon: -117); #expect(hypot(deg.x - 300, deg.y - 450) < 0.01, "\(deg)")
  let up = { (f: Double) in atanh(sin(f * .pi / 180)) }, y = 200 + 500 * (up(45) - up(44)) / (up(46) - up(44))
  let web = try #require(try big("/GCS<</Type/PROJCS/EPSG 3857/WKT(PROJCS[\"WGS 84 / Pseudo-Mercator\",GEOGCS[\"WGS 84\"],PROJECTION[\"Mercator_1SP\"]])>>")).point(lat: 45, lon: -117); #expect(hypot(web.x - 300, web.y - y) < 0.01 && y < 448.5, "\(web) \(y)")
  #expect(try big("") == nil); #expect(try big("/GCS<</Type/PROJCS/WKT(PROJCS[\"x\",PROJECTION[\"Polyconic\"]])>>") == nil)       // too large to guess
  #expect(try big("/GCS<</Type/PROJCS/EPSG 26911/WKT(PROJCS[\"UTM\",PROJECTION[\"Transverse_Mercator\"]])>>") == nil)                  // too large to be exact
  let wide = vp.replacingOccurrences(of: "BBox[100 200 500 700]", with: "BBox[100 200 500 600]").replacingOccurrences(of: "GPTS[44 -118 44.1 -118 44.1 -117.9 44 -117.9]", with: "GPTS[42.2 -119.426 45.8 -119.58 45.8 -114.42 42.2 -114.574]")
  #expect(try sheet(pdf(wide)).geo == nil)                                                                                                  // 250 miles, and its corners fit only one of the kinds
  for code in ["99999999999999999999999", "-99999999999999999999999.0", "4326.5"] { #expect(try sheet(pdf(vp.replacingOccurrences(of: "/GPTS", with: "/GCS<</Type/PROJCS/EPSG \(code)>>/GPTS"))).geo != nil, "\(code)") }      // no number of ours: never a crash
  for g in ["", "/GCS<</Type/GEOGCS>>", "/GCS<</Type/PROJCS/EPSG 26911>>", "/GCS<</Type/PROJCS/WKT(PROJCS[\"x\"])>>"] { #expect(try sheet(pdf(vp.replacingOccurrences(of: "/GPTS", with: g + "/GPTS"))).geo != nil, "\(g)") }       // seven miles: all kinds agree
}
@Test func aSheetWithoutPositionSaysSo() throws {
  for bad in ["", "/VP 3", "/VP[<</BBox[0 0 1 1]>>]", vp.replacingOccurrences(of: "/GEO", with: "/RL"), vp.replacingOccurrences(of: "GPTS[44 -118 ", with: "GPTS[44.05 -118 "), vp.replacingOccurrences(of: "44.1 -118 44.1", with: "44 -117.95 44"),
              vp.replacingOccurrences(of: "GPTS[44 ", with: "GPTS["), "/LGIDict<</Projection<</ProjectionType(XX)>>/CTM[(1)(0)(0)(1)(0)(0)]>>"] { #expect(try sheet(pdf(bad)).geo == nil, "\(bad)") }
}
@Test func theOlderFormWithTextNumbers() throws {
  let c = GeoSheet.mercator(44.05, -117.95, lon0: -117, lat0: 0, k: 0.9996), e = c.0 + 500_000, n = c.1               // the middle, 10 m a point, map turned by nothing
  let ctm = "/LGIDict[<</Type/LGIDict/CTM[(10)(0)(0)(10)(\(e - 3000))(\(n - 4000))]/Neatline[(100)(200)(100)(700)(500)(700)(500)(200)]/Projection<</ProjectionType(UT)/Zone 11/Hemisphere(N)/Datum(DATUM)>>>>]"
  for (d, old) in [("WE", false), ("NAR", false), ("NAS", true)] { let g = try #require(try sheet(pdf(ctm.replacingOccurrences(of: "DATUM", with: d))).geo), p = g.point(lat: 44.05, lon: -117.95); #expect(hypot(p.x - 300, p.y - 400) < 0.01 && g.covers(p) && g.old == old, "\(d)") }
  let reg = "/LGIDict<</Registration[[(100)(200)(-118)(44)][(100)(700)(-118)(44.1)][(500)(700)(-117.9)(44.1)]]/Projection<</ProjectionType(GEOGRAPHIC)/Datum(WGE)>>>>"
  let p = try #require(try sheet(pdf(reg)).geo).point(lat: 44.05, lon: -117.95); #expect(hypot(p.x - 300, p.y - 450) < 0.01)
}
@Test(arguments: [0, 90, 180, 270]) func turnedAndCroppedSheetsKeepTheirPlaces(_ turn: Int) throws {
  let s = try sheet(pdf(vp + "/CropBox[50 100 550 750]", media: "-10 -20 600 800", rotate: turn)); #expect(s.size == (turn % 180 == 0 ? CGSize(width: 500, height: 650) : CGSize(width: 650, height: 500)))
  let at = CGPoint(x: 310, y: 510).applying(s.toView)                                                                 // the middle of the red square
  for l in 0..<s.levels {
    let k = s.scale(l), x = Int(at.x * k), y = Int(at.y * k), i = try #require(s.tile(l, x / 512, y / 512)), c = pixel(i, x % 512, y % 512); #expect(c.0 > 200 && c.1 < 60, "turn \(turn) level \(l): \(c)")
    let off = CGPoint(x: 340, y: 510).applying(s.toView), ox = Int(off.x * k), oy = Int(off.y * k); #expect(pixel(try #require(s.tile(l, ox / 512, oy / 512)), ox % 512, oy % 512).1 > 200)
  }
}
func pixel(_ i: CGImage, _ x: Int, _ y: Int) -> (Int, Int) {
  let c = CGContext(data: nil, width: 1, height: 1, bitsPerComponent: 8, bytesPerRow: 4, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
  c.draw(i, in: CGRect(x: -x, y: y - i.height + 1, width: i.width, height: i.height)); let p = c.data!.assumingMemoryBound(to: UInt8.self); return (Int(p[0]), Int(p[1]))
}
@Test func closingNeverWaitsForADrawing() throws {
  let s = try sheet(pdf(vp)), done = DispatchSemaphore(value: 0)
  s.lock.lock()                                                                        // as while a picture is drawn
  Thread.detachNewThread { s.close(); done.signal() }
  #expect(done.wait(timeout: .now() + 5) == .success); s.lock.unlock()
  #expect(s.tile(0, 0, 0) == nil)                                                      // nothing is drawn after that
}
@Test func theScreenGoesBeforeTheRest() throws {
  let s = try sheet(pdf(vp)), done = DispatchSemaphore(value: 0), first = NSMutableArray(), l = s.levels - 1
  s.lock.lock()                                                                        // while another picture is drawn: the rest asks, then the screen
  Thread.detachNewThread { _ = s.tile(l, 0, 0, urgent: false); first.add(s.ready(l, 1, 0)); done.signal() }; Thread.sleep(forTimeInterval: 0.2)
  Thread.detachNewThread { _ = s.tile(l, 1, 0); done.signal() }; Thread.sleep(forTimeInterval: 0.2)
  s.lock.unlock()
  for _ in 0..<2 { #expect(done.wait(timeout: .now() + 20) == .success) }
  #expect(first as? [Bool] == [true])                                                  // the screen's picture was there when the rest was done
}
@Test func cutPicturesAreKeptAndGoOnLater() throws {
  let u = pdf(vp), c = folder(), s = try #require(SheetPictures(pdf: u, cache: c)); var n = 0
  s.cutAll { d, _ in n = d; return d < 3 }; #expect(n == 3); #expect(try FileManager.default.contentsOfDirectory(atPath: c.path).count == 3)
  let again = try #require(SheetPictures(pdf: u, cache: c)); again.cutAll { d, all in n = d; #expect(all == again.count); return true }; #expect(n == again.count); #expect(try FileManager.default.contentsOfDirectory(atPath: c.path).count == again.count)
  #expect(again.tile(0, 99, 0) == nil && again.tile(-1, 0, 0) == nil); again.close(); #expect(SheetPictures(pdf: c.appendingPathComponent("none.pdf"), cache: c) == nil)
}
/// Real sheets, not in the repository: SHEETS=<folder with PDFs> swift test --filter realSheets
@Test(.enabled(if: ProcessInfo.processInfo.environment["SHEETS"] != nil)) func realSheets() throws {
  let dir = URL(fileURLWithPath: ProcessInfo.processInfo.environment["SHEETS"]!)
  for u in try FileManager.default.contentsOfDirectory(at: dir, includingPropertiesForKeys: nil).filter({ $0.pathExtension == "pdf" }).sorted(by: { $0.path < $1.path }) {
    let s = try sheet(u), g = try #require(s.geo, "\(u.lastPathComponent)"); var worst = 0.0
    // our sheets are drawn in UTM zone 11: straight in UTM metres means straight on the paper
    let f = g.frame, xs = f.map(\.x), ys = f.map(\.y); var ground: [(Double, Double)] = [], paper: [CGPoint] = []
    for i in 0...6 { for j in 0...6 { let p = CGPoint(x: xs.min()! + (xs.max()! - xs.min()!) * Double(i) / 6, y: ys.min()! + (ys.max()! - ys.min()!) * Double(j) / 6)
      var lat = 44.0, lon = -117.0; for _ in 0..<12 { let q = g.point(lat: lat, lon: lon), a = g.point(lat: lat + 1e-4, lon: lon), b = g.point(lat: lat, lon: lon + 1e-4)       // Newton: the ground under p
        let m = CGAffineTransform(a: (a.x - q.x) * 1e4, b: (a.y - q.y) * 1e4, c: (b.x - q.x) * 1e4, d: (b.y - q.y) * 1e4, tx: 0, ty: 0).inverted(), d = CGPoint(x: p.x - q.x, y: p.y - q.y).applying(m); lat += d.x; lon += d.y }
      ground.append(GeoSheet.mercator(lat, lon, lon0: -117, lat0: 0, k: 0.9996)); paper.append(p) } }
    let t = try #require(GeoSheet.fit(ground, paper)); for (a, p) in zip(ground, paper) { let q = CGPoint(x: a.0, y: a.1).applying(t); worst = max(worst, hypot(q.x - p.x, q.y - p.y)) }
    #expect(worst < 1, "\(u.lastPathComponent): \(worst) points")
    print(u.lastPathComponent, "levels", s.levels, "pictures", s.count, "position agrees with UTM within", String(format: "%.3f", worst), "points,", String(format: "%.1f", worst / sqrt(abs(t.a * t.d - t.b * t.c))), "m")
  }
}
/// Time and memory on a real sheet, one a run: SHEETS=<folder with ONE pdf> swift test --filter speedOnARealSheet
@Test(.enabled(if: ProcessInfo.processInfo.environment["SHEETS"] != nil)) func speedOnARealSheet() throws {
  let dir = URL(fileURLWithPath: ProcessInfo.processInfo.environment["SHEETS"]!), u = try #require(FileManager.default.contentsOfDirectory(at: dir, includingPropertiesForKeys: nil).first { $0.pathExtension == "pdf" })
  func ms(_ f: () throws -> Void) rethrows -> Int { let t = Date(); try f(); return Int(Date().timeIntervalSince(t) * 1000) }
  func peak() -> Int { var r = rusage(); getrusage(RUSAGE_SELF, &r); return Int(r.ru_maxrss) / 1_000_000 }
  var s: SheetPictures!; let open = try ms { s = try sheet(u) }, look = ms { let g = s.grid(0); for y in 0..<g.1 { for x in 0..<g.0 { _ = s.tile(0, x, y) } } }, first = peak()
  let l = s.levels - 1, g = s.grid(l); func close(_ k: Int) -> [Int] { (0..<8).map { i in ms { _ = s.tile(l, g.0 / k + i % 2, g.1 / k + i / 2) } } }      // what a phone shows at once, zoomed in all the way
  let cold = close(3), again = close(3), next = close(2), near = peak()
  print(u.lastPathComponent, "levels", s.levels, "pictures", s.count, "| open", open, "ms, whole page", look, "ms,", first, "MB | first close-up", cold, "total", cold.reduce(0, +), "ms | another", next.reduce(0, +), "ms | from files", again.reduce(0, +), "ms | peak", near, "MB")
}
