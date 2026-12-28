import SafariServices
import TrailcheatKit
import UIKit
import UniformTypeIdentifiers

/// The colors of the site and of Codex's screens. The viewer is always light, like the sheets.
enum Look {
  static let paper = UIColor(red: 1, green: 0.988, blue: 0.949, alpha: 1), green = UIColor(red: 0.071, green: 0.235, blue: 0.2, alpha: 1), ground = UIColor(red: 0.89, green: 0.91, blue: 0.882, alpha: 1)
  static func dress(_ n: UINavigationController) {
    let a = UINavigationBarAppearance(); a.configureWithOpaqueBackground(); a.backgroundColor = paper; a.titleTextAttributes = [.foregroundColor: green]
    n.navigationBar.standardAppearance = a; n.navigationBar.scrollEdgeAppearance = a; n.navigationBar.compactAppearance = a; n.navigationBar.tintColor = green
    n.overrideUserInterfaceStyle = .light
  }
}

/// The PDF sheets on this phone.
final class SheetListController: UITableViewController, UIDocumentPickerDelegate {
  static weak var current: SheetListController?
  private let phone: Phone
  private var all: [SheetLibrary.Sheet] = [], copying = false
  init(_ phone: Phone) { self.phone = phone; super.init(style: .insetGrouped); Self.current = self }
  required init?(coder: NSCoder) { fatalError("not used") }

  override func viewDidLoad() {
    super.viewDidLoad()
    title = "PDF maps"
    navigationItem.leftBarButtonItem = UIBarButtonItem(title: "Map", style: .plain, target: self, action: #selector(close))
    navigationItem.rightBarButtonItem = UIBarButtonItem(title: "Import PDF", style: .plain, target: self, action: #selector(pick))
    tableView.rowHeight = UITableView.automaticDimension; tableView.backgroundColor = Look.paper; tableView.cellLayoutMarginsFollowReadableWidth = true
    reload()
  }
  private func reload() { all = phone.sheets.all(); tableView.reloadData() }
  @objc private func close() { dismiss(animated: true) }
  @objc private func pick() {
    let p = UIDocumentPickerViewController(forOpeningContentTypes: [.pdf], asCopy: true); p.delegate = self
    present(p, animated: true)
  }
  func documentPicker(_ c: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) { if let u = urls.first { bring(u) } }

  /// Copies the file in, then shows it.
  func bring(_ u: URL) {
    loadViewIfNeeded()
    if copying { say("One moment", "Another PDF is still being copied. Open this one again after that."); return }
    copying = true
    let wheel = UIActivityIndicatorView(style: .medium); wheel.startAnimating(); wheel.accessibilityLabel = "Copying the PDF"
    let before = navigationItem.rightBarButtonItem; navigationItem.rightBarButtonItem = UIBarButtonItem(customView: wheel)
    let lib = phone.sheets
    DispatchQueue.global(qos: .userInitiated).async {
      let scoped = u.startAccessingSecurityScopedResource()
      let r = Result { try lib.add(u) }
      if scoped { u.stopAccessingSecurityScopedResource() }
      TrailcheatPlugin.tidy(u)
      DispatchQueue.main.async {
        self.copying = false; self.navigationItem.rightBarButtonItem = before; self.reload()
        switch r {
        case .success(let s): self.navigationController?.popToRootViewController(animated: false); self.show(s)
        case .failure(let e): self.say("This PDF did not open", Self.words(e))
        }
      }
    }
  }
  private static func words(_ e: Error) -> String {
    switch e as? SheetProblem {
    case .notPDF: return "The file is damaged, or it is not a PDF."
    case .locked: return "It is locked with a password. Save a copy without one, then open that."
    case .room: return "There is not enough room on this device. Free some space and try again."
    default: return "The file could not be read. Try to open it again."
    }
  }
  private func say(_ t: String, _ m: String) {
    let a = UIAlertController(title: t, message: m, preferredStyle: .alert); a.addAction(UIAlertAction(title: "OK", style: .default))
    (navigationController?.topViewController ?? self).present(a, animated: true)
  }
  private func show(_ s: SheetLibrary.Sheet) { navigationController?.pushViewController(SheetController(s, phone), animated: true) }

  override func numberOfSections(in t: UITableView) -> Int { 2 }
  override func tableView(_ t: UITableView, numberOfRowsInSection s: Int) -> Int { s == 0 ? all.count : 1 }
  override func tableView(_ t: UITableView, titleForFooterInSection s: Int) -> String? {
    s == 0 ? (all.isEmpty ? "No PDF maps on this device yet. Open one here, or from Files or Mail with \"Open in Trailcheat\"." : "They work with no signal and stay on this device until you remove them.") : nil
  }
  override func tableView(_ t: UITableView, cellForRowAt i: IndexPath) -> UITableViewCell {
    let c = UITableViewCell(style: .subtitle, reuseIdentifier: nil)
    var v = c.defaultContentConfiguration()
    if i.section == 0 { v.text = all[i.row].name; v.secondaryText = size(all[i.row]) + (all[i.row].geo ? " · Geotagged" : " · No map coordinates")
      v.image = UIImage(systemName: all[i.row].geo ? "map" : "doc.text"); v.imageProperties.tintColor = Look.green
      let b = UIButton(type: .system, primaryAction: UIAction(title: "Remove") { [weak self, s = all[i.row]] _ in self?.askRemove(s) }); b.tintColor = Look.green; b.accessibilityLabel = "Remove \(all[i.row].name)"
      b.frame.size = CGSize(width: max(72, b.intrinsicContentSize.width), height: 44); c.accessoryView = b }
    else { v.text = "Get Trailcheat's free PDF maps"; v.secondaryText = "Opens trailcheat.com. After the download, open the file from Files."; v.textProperties.color = Look.green }
    c.contentConfiguration = v
    return c
  }
  override func tableView(_ t: UITableView, didSelectRowAt i: IndexPath) {
    t.deselectRow(at: i, animated: true)
    if i.section == 0 { show(all[i.row]) } else { present(SFSafariViewController(url: URL(string: "https://trailcheat.com/downloads")!), animated: true) }
  }
  override func tableView(_ t: UITableView, trailingSwipeActionsConfigurationForRowAt i: IndexPath) -> UISwipeActionsConfiguration? {
    guard i.section == 0 else { return nil }
    let s = all[i.row]
    return UISwipeActionsConfiguration(actions: [UIContextualAction(style: .destructive, title: "Remove") { [weak self] _, _, done in done(false); self?.askRemove(s) }])
  }
  private func size(_ s: SheetLibrary.Sheet) -> String { ByteCountFormatter.string(fromByteCount: Int64(s.size), countStyle: .file) }
  private func askRemove(_ s: SheetLibrary.Sheet) {
    let a = UIAlertController(title: "Remove \(s.name)?", message: "This removes the \(size(s)) copy on this device.", preferredStyle: .alert)
    a.addAction(UIAlertAction(title: "Remove PDF", style: .destructive) { [weak self] _ in
      guard let me = self else { return }
      do { try me.phone.sheets.remove(s) } catch { me.say("Not removed", "Try again.") }
      me.reload()
    })
    a.addAction(UIAlertAction(title: "Cancel", style: .cancel)); present(a, animated: true)
  }
}
