import TrailcheatKit
import UIKit

/// The sheet itself, drawn from its cut pictures: only the pieces on the screen are in memory.
private final class TiledLayer: CATiledLayer { override class func fadeDuration() -> CFTimeInterval { 0.1 } }
private final class TiledView: UIView {
  override class var layerClass: AnyClass { TiledLayer.self }
  private let p: SheetPictures, levels: Int
  init(_ p: SheetPictures) {
    self.p = p; levels = p.levels
    let s = p.scale(p.levels - 1)
    super.init(frame: CGRect(x: 0, y: 0, width: ceil(p.size.width * s), height: ceil(p.size.height * s)))
    let l = layer as! CATiledLayer
    l.levelsOfDetail = levels; l.tileSize = CGSize(width: SheetPictures.side, height: SheetPictures.side)
    contentScaleFactor = 1                       // otherwise the layer asks for pieces of another size on sharp screens
    isOpaque = false; backgroundColor = .clear
  }
  required init?(coder: NSCoder) { fatalError("not used") }
  override func didMoveToWindow() { super.didMoveToWindow(); contentScaleFactor = 1 }
  override func draw(_ rect: CGRect) {           // called on the layer's own threads
    guard let c = UIGraphicsGetCurrentContext() else { return }
    let k = abs(c.ctm.a), down = max(0, min(levels - 1, Int((-log2(k)).rounded()))), level = levels - 1 - down
    let side = CGFloat(SheetPictures.side) * pow(2, CGFloat(down)), grid = p.grid(level)
    let x0 = max(0, Int(rect.minX / side)), y0 = max(0, Int(rect.minY / side)), x1 = min(grid.0 - 1, Int((rect.maxX - 0.01) / side)), y1 = min(grid.1 - 1, Int((rect.maxY - 0.01) / side))
    guard x0 <= x1, y0 <= y1 else { return }
    for y in y0...y1 { for x in x0...x1 {
      guard let i = p.tile(level, x, y) else { continue }
      UIImage(cgImage: i).draw(in: CGRect(x: CGFloat(x) * side, y: CGFloat(y) * side, width: CGFloat(i.width) * side / CGFloat(SheetPictures.side), height: CGFloat(i.height) * side / CGFloat(SheetPictures.side)))
    } }
  }
}

final class SheetController: UIViewController, UIScrollViewDelegate {
  private let sheet: SheetLibrary.Sheet, phone: Phone, key = UUID().uuidString
  private var p: SheetPictures?, tiles: TiledView?, under = UIImageView(), clock: Timer?, placed = CGSize.zero, marks: UIView?
  private let scroll = UIScrollView(), holder = UIView(), dot = UIView(), ring = UIView(), foot = UIView(), note = UILabel(), bar = UIProgressView(progressViewStyle: .bar), wait = UIActivityIndicatorView(style: .large)
  private enum Do { case none, center, settings, retry, list }
  private var does = Do.none
  private lazy var act = UIButton(configuration: .bordered(), primaryAction: UIAction { [weak self] _ in self?.go() })
  init(_ s: SheetLibrary.Sheet, _ phone: Phone) { sheet = s; self.phone = phone; super.init(nibName: nil, bundle: nil); title = s.name }
  required init?(coder: NSCoder) { fatalError("not used") }

  override func viewDidLoad() {
    super.viewDidLoad()
    view.backgroundColor = Look.ground
    navigationItem.largeTitleDisplayMode = .never
    scroll.delegate = self; scroll.contentInsetAdjustmentBehavior = .never; scroll.showsHorizontalScrollIndicator = false; scroll.showsVerticalScrollIndicator = false
    let twice = UITapGestureRecognizer(target: self, action: #selector(closer(_:))); twice.numberOfTapsRequired = 2; scroll.addGestureRecognizer(twice)
    dot.frame.size = CGSize(width: 20, height: 20); dot.layer.cornerRadius = 10; dot.layer.borderWidth = 3; dot.layer.borderColor = UIColor.white.cgColor
    ring.backgroundColor = UIColor.systemBlue.withAlphaComponent(0.15); ring.layer.borderWidth = 1; ring.layer.borderColor = UIColor.systemBlue.withAlphaComponent(0.5).cgColor
    for v in [dot, ring] { v.isUserInteractionEnabled = false; v.isHidden = true }
    note.font = .preferredFont(forTextStyle: .subheadline); note.adjustsFontForContentSizeCategory = true; note.numberOfLines = 0; note.textColor = Look.green
    act.configuration?.baseForegroundColor = Look.green; act.configuration?.background.strokeColor = Look.green; act.configuration?.background.backgroundColor = .clear; act.setContentCompressionResistancePriority(.required, for: .horizontal)
    foot.backgroundColor = Look.paper; bar.progressTintColor = Look.green; wait.color = Look.green; scroll.clipsToBounds = true
    navigationItem.rightBarButtonItem = UIBarButtonItem(title: "Share", style: .plain, target: self, action: #selector(share))
    let over = UIView(); over.isUserInteractionEnabled = false; over.clipsToBounds = true; over.addSubview(ring); over.addSubview(dot); marks = over
    let row = UIStackView(arrangedSubviews: [note, act]); row.spacing = 12; row.alignment = .center; foot.addSubview(row)
    for v in [scroll, over, foot, bar, wait] { view.addSubview(v) }
    for v in [scroll, over, foot, row, bar, wait] { v.translatesAutoresizingMaskIntoConstraints = false }
    let g = view.safeAreaLayoutGuide, readable = view.readableContentGuide
    NSLayoutConstraint.activate([
      scroll.topAnchor.constraint(equalTo: g.topAnchor), scroll.bottomAnchor.constraint(equalTo: foot.topAnchor), scroll.leadingAnchor.constraint(equalTo: view.leadingAnchor), scroll.trailingAnchor.constraint(equalTo: view.trailingAnchor),
      over.topAnchor.constraint(equalTo: scroll.topAnchor), over.bottomAnchor.constraint(equalTo: scroll.bottomAnchor), over.leadingAnchor.constraint(equalTo: scroll.leadingAnchor), over.trailingAnchor.constraint(equalTo: scroll.trailingAnchor),
      foot.leadingAnchor.constraint(equalTo: view.leadingAnchor), foot.trailingAnchor.constraint(equalTo: view.trailingAnchor), foot.bottomAnchor.constraint(equalTo: view.bottomAnchor),
      row.topAnchor.constraint(equalTo: foot.topAnchor, constant: 10), row.bottomAnchor.constraint(equalTo: g.bottomAnchor, constant: -10), row.leadingAnchor.constraint(equalTo: readable.leadingAnchor), row.trailingAnchor.constraint(equalTo: readable.trailingAnchor),
      row.heightAnchor.constraint(greaterThanOrEqualToConstant: 44), act.heightAnchor.constraint(greaterThanOrEqualToConstant: 44),
      bar.topAnchor.constraint(equalTo: g.topAnchor), bar.leadingAnchor.constraint(equalTo: view.leadingAnchor), bar.trailingAnchor.constraint(equalTo: view.trailingAnchor),
      wait.centerXAnchor.constraint(equalTo: scroll.centerXAnchor), wait.centerYAnchor.constraint(equalTo: scroll.centerYAnchor)
    ])
    say("Preparing the sheet…", .none); wait.startAnimating(); bar.isHidden = true
    let s = sheet
    DispatchQueue.global(qos: .userInitiated).async { [weak self] in let p = SheetPictures(pdf: s.pdf, cache: s.cache); DispatchQueue.main.async { if let me = self { me.ready(p) } else { p?.close() } } }
  }
  private func ready(_ p: SheetPictures?) {
    guard let p else { wait.stopAnimating(); say("This PDF could not be opened.", .list); return }
    self.p = p
    let t = TiledView(p); tiles = t
    holder.frame = t.bounds; under.frame = t.bounds; holder.addSubview(under); holder.addSubview(t); scroll.addSubview(holder); scroll.contentSize = t.bounds.size
    placed = .zero; view.setNeedsLayout()
    if p.geo != nil {
      phone.recorder.ask { [weak self] _ in self?.place() }
      phone.recorder.watch(key, view.window != nil)
    }
    clock = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { [weak self] _ in self?.place() }
    place(); cut(p)
  }
  /// First the whole sheet, small, to lie under everything; then the rest while the person looks around. The screen's own pieces go before both.
  private func cut(_ p: SheetPictures) {
    DispatchQueue.global(qos: .utility).async { [weak self] in
      let g = p.grid(0), s = p.scale(0), size = CGSize(width: ceil(p.size.width * s), height: ceil(p.size.height * s)), f = UIGraphicsImageRendererFormat(); f.scale = 1; f.opaque = true
      let whole = UIGraphicsImageRenderer(size: size, format: f).image { _ in
        for y in 0..<g.1 { for x in 0..<g.0 { if let i = p.tile(0, x, y) { UIImage(cgImage: i).draw(at: CGPoint(x: x * SheetPictures.side, y: y * SheetPictures.side)) } } }
      }
      DispatchQueue.main.async { self?.under.image = whole; self?.wait.stopAnimating() }
      var last = -1
      p.cutAll { done, all in
        let part = done * 100 / max(1, all)
        if part != last { last = part; DispatchQueue.main.async { self?.bar.isHidden = done == all; self?.bar.progress = Float(part) / 100; self?.bar.accessibilityLabel = "Preparing the sheet" } }
        return self != nil
      }
    }
  }
  override func viewWillAppear(_ a: Bool) { super.viewWillAppear(a); if p?.geo != nil { phone.recorder.watch(key, true) } }
  override func viewWillDisappear(_ a: Bool) { super.viewWillDisappear(a); phone.recorder.watch(key, false) }
  override func viewDidDisappear(_ a: Bool) { super.viewDidDisappear(a); if isMovingFromParent || navigationController?.isBeingDismissed == true { clock?.invalidate(); p?.close() } }

  // ---- Moving around
  override func viewDidLayoutSubviews() {
    super.viewDidLayoutSubviews()
    guard let t = tiles, scroll.bounds.width > 0, scroll.bounds.size != placed else { return }
    let first = placed == .zero, wasFit = scroll.zoomScale <= scroll.minimumZoomScale * 1.01
    let middle = CGPoint(x: (scroll.contentOffset.x + placed.width / 2) / scroll.zoomScale, y: (scroll.contentOffset.y + placed.height / 2) / scroll.zoomScale)
    placed = scroll.bounds.size
    scroll.minimumZoomScale = min(scroll.bounds.width / t.bounds.width, scroll.bounds.height / t.bounds.height); scroll.maximumZoomScale = max(1.5, scroll.minimumZoomScale)
    if first || wasFit { scroll.zoomScale = scroll.minimumZoomScale }
    else {                                          // turned the device: the same spot stays in the middle
      scroll.zoomScale = max(scroll.zoomScale, scroll.minimumZoomScale)
      center(middle, scroll.zoomScale, animated: false)
    }
    inset(); place()
  }
  func viewForZooming(in s: UIScrollView) -> UIView? { tiles == nil ? nil : holder }
  func scrollViewDidZoom(_ s: UIScrollView) { inset(); place() }
  func scrollViewDidScroll(_ s: UIScrollView) { place() }
  private func inset() {
    let x = max(0, (scroll.bounds.width - scroll.contentSize.width) / 2), y = max(0, (scroll.bounds.height - scroll.contentSize.height) / 2)
    scroll.contentInset = UIEdgeInsets(top: y, left: x, bottom: y, right: x)
  }
  private func center(_ c: CGPoint, _ z: CGFloat, animated: Bool) { let w = scroll.bounds.width / z, h = scroll.bounds.height / z; scroll.zoom(to: CGRect(x: c.x - w / 2, y: c.y - h / 2, width: w, height: h), animated: animated) }
  @objc private func closer(_ g: UITapGestureRecognizer) {
    guard tiles != nil else { return }
    if scroll.zoomScale >= scroll.maximumZoomScale * 0.99 { scroll.setZoomScale(scroll.minimumZoomScale, animated: true) } else { center(g.location(in: holder), min(scroll.maximumZoomScale, scroll.zoomScale * 2.5), animated: true) }
  }
  private func go() {
    switch does {
    case .none: break
    case .list: navigationController?.popViewController(animated: true)
    case .settings: if let u = URL(string: UIApplication.openSettingsURLString) { UIApplication.shared.open(u) }
    case .retry: phone.recorder.watch(key, false); phone.recorder.watch(key, true)
    case .center:
      guard let p, let g = p.geo, let f = phone.recorder.latest else { return }
      let at = g.point(lat: f.lat, lon: f.lon); guard g.covers(at) else { return }
      center(spot(at, p), max(scroll.zoomScale, min(scroll.maximumZoomScale, 0.75)), animated: true)
    }
  }
  @objc private func share() {
    // Under its own name, not "sheet.pdf": a link to the same file, so nothing big is copied
    let fm = FileManager.default, dir = fm.temporaryDirectory.appendingPathComponent("share"), named = dir.appendingPathComponent(sheet.name.replacingOccurrences(of: "/", with: "-") + ".pdf")
    try? fm.removeItem(at: dir); try? fm.createDirectory(at: dir, withIntermediateDirectories: true); try? fm.linkItem(at: sheet.pdf, to: named)
    let a = UIActivityViewController(activityItems: [fm.fileExists(atPath: named.path) ? named : sheet.pdf], applicationActivities: nil)
    a.popoverPresentationController?.barButtonItem = navigationItem.rightBarButtonItem; present(a, animated: true)
  }

  // ---- Where the person is: answers that never look alike
  private func spot(_ page: CGPoint, _ p: SheetPictures) -> CGPoint { let v = page.applying(p.toView), s = p.scale(p.levels - 1); return CGPoint(x: v.x * s, y: v.y * s) }
  private func length(_ m: Double) -> String { Locale.current.measurementSystem == .metric ? "\(Int(m.rounded())) m" : "\(Int((m * 3.28084).rounded())) ft" }
  private func say(_ t: String, _ d: Do) {
    if note.text != t { note.text = t }
    does = d; act.isHidden = d == .none
    let title: String; switch d { case .none: title = ""; case .center: title = "Center on me"; case .settings: title = "Settings"; case .retry: title = "Retry"; case .list: title = "PDF maps" }
    if act.configuration?.title != title { act.configuration?.title = title }
  }
  private func place() {
    guard let p, let t = tiles, let marks else { return }
    func hide() { dot.isHidden = true; ring.isHidden = true }
    guard let g = p.geo else { hide(); say("No map coordinates in this PDF.", .none); return }
    guard phone.recorder.access != .denied else { hide(); say("Location is off for Trailcheat.", .settings); return }
    guard let f = phone.recorder.latest else { hide(); say("Looking for your position…", .retry); return }
    let at = g.point(lat: f.lat, lon: f.lon), age = -f.time.timeIntervalSinceNow, old = age > 30, exact = phone.recorder.precise ? "" : " Exact location is off in Settings."
    let ago = age < 120 ? "\(Int(age)) seconds" : "\(Int(age / 60)) minutes"
    guard g.covers(at) else { hide(); say(old ? "Off this sheet \(ago) ago. Location unavailable now." : "You’re off this sheet." + exact, old ? .retry : .list); return }
    let c = marks.convert(spot(at, p), from: t), r = max(0, f.accuracy * g.scale(lat: f.lat, lon: f.lon) * p.scale(p.levels - 1) * scroll.zoomScale)
    dot.isHidden = false; dot.center = c; dot.backgroundColor = old ? .systemGray : .systemBlue
    ring.isHidden = r < 12 || old; ring.bounds.size = CGSize(width: 2 * r, height: 2 * r); ring.layer.cornerRadius = r; ring.center = c
    var words = old ? "Location unavailable now. The gray dot is from \(ago) ago." : "Your position, within about \(length(f.accuracy))." + exact
    if g.old { words += " This sheet uses an old grid (NAD 27): it can be off by \(length(100))." }
    say(words, old ? .retry : .center)
  }
}
