import CoreGraphics
import Foundation

/// Where a PDF's page lies on the ground, from the geo data in the PDF itself: the ISO form (VP / Measure, ours) or the older one (LGIDict: UTM or degrees).
/// nil when the page has none, or has one we cannot read: then the viewer says so and never guesses.
public struct GeoSheet {
  let project: (Double, Double) -> (Double, Double), toPage: CGAffineTransform
  public let frame: [CGPoint]            // the map on the page, in the page's own points
  /// The sheet was made on the 1927 datum, which lies up to about 200 m from GPS in the west
  public let old: Bool

  public func point(lat: Double, lon: Double) -> CGPoint { let p = project(lat, lon); return CGPoint(x: p.0, y: p.1).applying(toPage) }
  public func covers(_ p: CGPoint) -> Bool {
    var inside = false, j = frame.count - 1
    for i in frame.indices { let a = frame[i], b = frame[j]; if (a.y > p.y) != (b.y > p.y), p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x { inside.toggle() }; j = i }
    return inside
  }
  /// Points of the page for a metre on the ground, for the circle of the accuracy
  public func scale(lat: Double, lon: Double) -> Double { let a = point(lat: lat, lon: lon), b = point(lat: lat + 100 / 111_195.0, lon: lon); return hypot(b.x - a.x, b.y - a.y) / 100 }

  public init?(page: CGPDFPage) {
    guard let d = page.dictionary, let s = Self.iso(d) ?? Self.lgi(d, page.getBoxRect(.cropBox)) else { return nil }
    self = s
  }
  init(project: @escaping (Double, Double) -> (Double, Double), toPage: CGAffineTransform, frame: [CGPoint], old: Bool) { self.project = project; self.toPage = toPage; self.frame = frame; self.old = old }

  // ---- ISO 32000: the largest viewport with a GEO measure
  static func iso(_ page: CGPDFDictionaryRef) -> GeoSheet? {
    guard let vp = array(page, "VP") else { return nil }
    var best: GeoSheet?, size = 0.0
    for i in 0..<min(CGPDFArrayGetCount(vp), 50) {
      var v: CGPDFDictionaryRef?
      guard CGPDFArrayGetDictionary(vp, i, &v), let v, let b = numbers(array(v, "BBox")), b.count == 4, let m = dict(v, "Measure"), name(m, "Subtype") == "GEO",
            let g = numbers(array(m, "GPTS")), g.count >= 6, g.count % 2 == 0, g.count <= 2000 else { continue }
      let l = numbers(array(m, "LPTS")) ?? [0, 0, 0, 1, 1, 1, 1, 0]
      guard l.count == g.count else { continue }
      let on = { (x: Double, y: Double) in CGPoint(x: b[0] + (b[2] - b[0]) * x, y: b[1] + (b[3] - b[1]) * y) }
      let ground = stride(from: 0, to: g.count, by: 2).map { (g[$0], g[$0 + 1]) }, paper = stride(from: 0, to: l.count, by: 2).map { on(l[$0], l[$0 + 1]) }
      guard ground.allSatisfy({ abs($0.0) < 85 && abs($0.1) <= 180 }) else { continue }
      let lat0 = ground.map(\.0).reduce(0, +) / Double(ground.count), lon0 = ground.map(\.1).reduce(0, +) / Double(ground.count)
      let area = abs((b[2] - b[0]) * (b[3] - b[1]))
      guard area > size, let (pr, t) = bend(drawn(m), ground, paper, lat0, lon0, 0.004 * sqrt(area)) else { continue }
      let bounds = numbers(array(m, "Bounds")) ?? [], frame = bounds.count >= 6 && bounds.count % 2 == 0 ? bounds : [0, 0, 0, 1, 1, 1, 1, 0]
      var words = ""; for k in ["GCS", "DCS"] { if let c = dict(m, k) { words += string(c, "WKT") } }
      best = GeoSheet(project: pr, toPage: t, frame: stride(from: 0, to: frame.count, by: 2).map { on(frame[$0], frame[$0 + 1]) }, old: words.contains("1927")); size = area
    }
    return best
  }

  // Four corners fit more than one kind of map, and between them the kinds can be hundreds of metres apart. So the kind the PDF names counts;
  // where it names none we know, the position is shown only on a sheet so small that all kinds agree.
  enum Drawn: CaseIterable { case metres, degrees, web }
  static let agree = 30.0, widest = 200_000.0, unnamed = 100_000.0     // metres on the ground; the last for a kind we do not know
  static func drawn(_ measure: CGPDFDictionaryRef) -> Drawn? {
    guard let c = dict(measure, "GCS") else { return nil }
    let w = string(c, "WKT").uppercased().replacingOccurrences(of: " ", with: "_"), code = Int(exactly: number(c, "EPSG") ?? 0) ?? 0
    let flat = name(c, "Type") == "PROJCS" || w.hasPrefix("PROJC")
    if !flat { return name(c, "Type") == "GEOGCS" || w.hasPrefix("GEOG") ? .degrees : nil }
    if ["TRANSVERSE_MERCATOR", "UTM", "LAMBERT_CONFORMAL", "GAUSS"].contains(where: w.contains) || (32601...32660).contains(code) || (32701...32760).contains(code) || (26901...26923).contains(code) || (26701...26722).contains(code) { return .metres }
    if w.contains("OBLIQUE") { return nil }
    return w.contains("MERCATOR") || [3857, 3395, 900913].contains(code) ? .web : nil
  }
  static func bend(_ kind: Drawn?, _ ground: [(Double, Double)], _ paper: [CGPoint], _ lat0: Double, _ lon0: Double, _ most: Double) -> ((Double, Double) -> (Double, Double), CGAffineTransform)? {
    func way(_ k: Drawn) -> (Double, Double) -> (Double, Double) {
      let east: (Double) -> Double = { let d = $0 - lon0; return d > 180 ? d - 360 : d < -180 ? d + 360 : d }
      switch k {
      case .metres: return { mercator($0, $1, lon0: lon0, lat0: lat0, k: 1) }
      case .degrees: return { (east($1), $0 - lat0) }
      case .web: return { (east($1), (asinh(tan($0 * .pi / 180)) - asinh(tan(lat0 * .pi / 180))) * 180 / .pi) }
      }
    }
    func fitted(_ k: Drawn) -> (pr: (Double, Double) -> (Double, Double), t: CGAffineTransform, miss: Double)? {
      let pr = way(k)
      guard let t = fit(ground.map { pr($0.0, $0.1) }, paper) else { return nil }
      let miss = zip(ground, paper).map { g, p -> Double in let q = pr(g.0, g.1), r = CGPoint(x: q.0, y: q.1).applying(t); return hypot(r.x - p.x, r.y - p.y) }.max()!
      return miss < most ? (pr, t, miss) : nil                          // the corners do not fit a map without a bend: no position is better than a wrong one
    }
    let la = ground.map(\.0), lo = ground.map(\.1), high = (la.max()! - la.min()!) * 111_195, wide = (lo.max()! - lo.min()!) * 111_195 * cos(lat0 * .pi / 180)
    if let kind { guard kind != .metres || max(high, wide) < widest, let f = fitted(kind) else { return nil }; return (f.pr, f.t) }
    let all = Drawn.allCases.compactMap(fitted)
    guard max(high, wide) < unnamed, let best = all.min(by: { $0.miss < $1.miss }) else { return nil }      // a larger one may fit only one kind, and still be another
    for i in 0...4 { for j in 0...4 {
      let a = la.min()! + (la.max()! - la.min()!) * Double(i) / 4, o = lo.min()! + (lo.max()! - lo.min()!) * Double(j) / 4
      func at(_ f: (pr: (Double, Double) -> (Double, Double), t: CGAffineTransform, miss: Double), _ a: Double) -> CGPoint { let q = f.pr(a, o); return CGPoint(x: q.0, y: q.1).applying(f.t) }
      let p = at(best, a), up = at(best, a + 100 / 111_195.0), metre = hypot(up.x - p.x, up.y - p.y) / 100
      for f in all { let q = at(f, a); if hypot(q.x - p.x, q.y - p.y) > agree * metre { return nil } }
    } }
    return (best.pr, best.t)
  }

  // ---- The older form (TerraGo, many USGS sheets)
  static func lgi(_ page: CGPDFDictionaryRef, _ box: CGRect) -> GeoSheet? {
    var all: [CGPDFDictionaryRef] = []
    if let one = dict(page, "LGIDict") { all = [one] }
    else if let a = array(page, "LGIDict") { for i in 0..<min(CGPDFArrayGetCount(a), 50) { var d: CGPDFDictionaryRef?; if CGPDFArrayGetDictionary(a, i, &d), let d { all.append(d) } } }
    var best: GeoSheet?, size = 0.0
    for d in all {
      guard let p = dict(d, "Projection") else { continue }
      var datum = string(p, "Datum"); if datum.isEmpty, let dd = dict(p, "Datum") { datum = string(dd, "Description") }
      let old = datum.hasPrefix("NA") && !datum.hasPrefix("NAR") || datum.contains("1927"), pr: (Double, Double) -> (Double, Double)
      switch string(p, "ProjectionType") {
      case "UT":
        guard let zone = number(p, "Zone"), (1...60).contains(zone) else { continue }
        let south = string(p, "Hemisphere").uppercased().hasPrefix("S")
        pr = { let q = mercator($0, $1, lon0: zone * 6 - 183, lat0: 0, k: 0.9996); return (q.0 + 500_000, q.1 + (south ? 10_000_000 : 0)) }
      case "GEOGRAPHIC": pr = { ($1, $0) }
      default: continue
      }
      var t: CGAffineTransform?
      if let c = numbers(array(d, "CTM")), c.count == 6 { let m = CGAffineTransform(a: c[0], b: c[1], c: c[2], d: c[3], tx: c[4], ty: c[5]); if abs(m.a * m.d - m.b * m.c) > 1e-14 { t = m.inverted() } }
      else if let r = array(d, "Registration") {
        var from: [(Double, Double)] = [], to: [CGPoint] = []
        for i in 0..<min(CGPDFArrayGetCount(r), 200) { var a: CGPDFArrayRef?; if CGPDFArrayGetArray(r, i, &a), let n = numbers(a), n.count == 4 { to.append(CGPoint(x: n[0], y: n[1])); from.append((n[2], n[3])) } }
        t = fit(from, to)
      }
      guard let t else { continue }
      let n = numbers(array(d, "Neatline")) ?? []
      let frame = n.count >= 6 && n.count % 2 == 0 ? stride(from: 0, to: n.count, by: 2).map { CGPoint(x: n[$0], y: n[$0 + 1]) }
        : [CGPoint(x: box.minX, y: box.minY), CGPoint(x: box.minX, y: box.maxY), CGPoint(x: box.maxX, y: box.maxY), CGPoint(x: box.maxX, y: box.minY)]
      var area = 0.0; for i in frame.indices { let a = frame[i], b = frame[(i + 1) % frame.count]; area += a.x * b.y - b.x * a.y }
      if abs(area) > size { size = abs(area); best = GeoSheet(project: pr, toPage: t, frame: frame, old: old) }
    }
    return best
  }

  // ---- Numbers
  /// Transverse Mercator on the WGS 84 ellipsoid, metres (Snyder, USGS Professional Paper 1395, page 61)
  static func mercator(_ lat: Double, _ lon: Double, lon0: Double, lat0: Double, k: Double) -> (Double, Double) {
    let a = 6378137.0, e = 0.0066943799901413165, r = Double.pi / 180, f = lat * r, s = sin(f), c = cos(f), t = s * s / (c * c), e2 = e / (1 - e), g = e2 * c * c
    var dl = lon - lon0; if dl > 180 { dl -= 360 } else if dl < -180 { dl += 360 }
    let n = a / sqrt(1 - e * s * s), A = dl * r * c
    func arc(_ f: Double) -> Double { a * ((1 - e / 4 - 3 * e * e / 64 - 5 * e * e * e / 256) * f - (3 * e / 8 + 3 * e * e / 32 + 45 * e * e * e / 1024) * sin(2 * f) + (15 * e * e / 256 + 45 * e * e * e / 1024) * sin(4 * f) - (35 * e * e * e / 3072) * sin(6 * f)) }
    let x = k * n * (A + (1 - t + g) * pow(A, 3) / 6 + (5 - 18 * t + t * t + 72 * g - 58 * e2) * pow(A, 5) / 120)
    let y = k * (arc(f) - arc(lat0 * r) + n * s / c * (A * A / 2 + (5 - t + 9 * g + 4 * g * g) * pow(A, 4) / 24 + (61 - 58 * t + t * t + 600 * g - 330 * e2) * pow(A, 6) / 720))
    return (x, y)
  }
  /// The straight (affine) fit of ground points onto the paper, least squares
  static func fit(_ g: [(Double, Double)], _ p: [CGPoint]) -> CGAffineTransform? {
    guard g.count == p.count, g.count >= 3 else { return nil }
    let n = Double(g.count), mx = g.map(\.0).reduce(0, +) / n, my = g.map(\.1).reduce(0, +) / n, px = p.map(\.x).reduce(0, +) / n, py = p.map(\.y).reduce(0, +) / n
    var xx = 0.0, xy = 0.0, yy = 0.0, xu = 0.0, yu = 0.0, xv = 0.0, yv = 0.0
    for (a, b) in zip(g, p) { let x = a.0 - mx, y = a.1 - my, u = b.x - px, v = b.y - py; xx += x * x; xy += x * y; yy += y * y; xu += x * u; yu += y * u; xv += x * v; yv += y * v }
    let d = xx * yy - xy * xy
    guard d > 1e-9 * max(xx * yy, 1e-300) else { return nil }              // all on one line
    let a = (xu * yy - yu * xy) / d, c = (yu * xx - xu * xy) / d, b = (xv * yy - yv * xy) / d, e = (yv * xx - xv * xy) / d
    let t = CGAffineTransform(a: a, b: b, c: c, d: e, tx: px - a * mx - c * my, ty: py - b * mx - e * my)
    return [t.a, t.b, t.c, t.d, t.tx, t.ty].allSatisfy(\.isFinite) && abs(a * e - b * c) > 1e-300 ? t : nil
  }

  // ---- Reading the PDF's own parts; numbers may be written as text in the older form
  static func dict(_ d: CGPDFDictionaryRef, _ k: String) -> CGPDFDictionaryRef? { var v: CGPDFDictionaryRef?; return CGPDFDictionaryGetDictionary(d, k, &v) ? v : nil }
  static func array(_ d: CGPDFDictionaryRef, _ k: String) -> CGPDFArrayRef? { var v: CGPDFArrayRef?; return CGPDFDictionaryGetArray(d, k, &v) ? v : nil }
  static func name(_ d: CGPDFDictionaryRef, _ k: String) -> String { var v: UnsafePointer<CChar>?; return CGPDFDictionaryGetName(d, k, &v) && v != nil ? String(cString: v!) : "" }
  static func string(_ d: CGPDFDictionaryRef, _ k: String) -> String { var v: CGPDFStringRef?; return CGPDFDictionaryGetString(d, k, &v) && v != nil ? (CGPDFStringCopyTextString(v!) as String? ?? "") : name(d, k) }
  static func value(_ o: CGPDFObjectRef) -> Double? {
    var r: CGPDFReal = 0, s: CGPDFStringRef?
    if CGPDFObjectGetValue(o, .real, &r) { return Double(r).isFinite ? Double(r) : nil }
    if CGPDFObjectGetValue(o, .string, &s), let s, let t = CGPDFStringCopyTextString(s) as String?, let v = Double(t.trimmingCharacters(in: .whitespaces)), v.isFinite { return v }
    return nil
  }
  static func number(_ d: CGPDFDictionaryRef, _ k: String) -> Double? { var o: CGPDFObjectRef?; return CGPDFDictionaryGetObject(d, k, &o) && o != nil ? value(o!) : nil }
  static func numbers(_ a: CGPDFArrayRef?) -> [Double]? {
    guard let a else { return nil }
    var out: [Double] = []
    for i in 0..<min(CGPDFArrayGetCount(a), 4000) { var o: CGPDFObjectRef?; guard CGPDFArrayGetObject(a, i, &o), let o, let v = value(o) else { return nil }; out.append(v) }
    return out
  }
}
