import Foundation
import Testing
@testable import TrailcheatKit
let name = String(repeating: "a1", count: 14)

@Test func savedFilesComeBackWhole() throws {
  let f = folder(), a = AreaFiles(folder: f)
  try a.write("area-1", name, Data("hel".utf8), first: true); try a.write("area-1", name, Data("lo".utf8), first: false)
  #expect(throws: FileProblem.size) { try a.commit("area-1", name, size: 4, line: "{}") }
  try a.commit("area-1", name, size: 5, line: "{\"f\":\"\(name)\",\"n\":5}")
  #expect(try String(contentsOf: a.path("area-1", name), encoding: .utf8) == "hello"); #expect(try a.open() == ["area-1": "{\"f\":\"\(name)\",\"n\":5}\n"])
  try a.write("area-1", name, Data("newer".utf8), first: true); #expect(try String(contentsOf: a.path("area-1", name), encoding: .utf8) == "hello")       // the old one stays until the new one is whole
  _ = try AreaFiles(folder: f).open(); #expect(!FileManager.default.fileExists(atPath: try a.path("area-1", name).path + ".part"))
  let i = a.root.appendingPathComponent("area-1/index"), h = try FileHandle(forWritingTo: i); try h.seekToEnd(); try h.write(contentsOf: Data("{\"cut".utf8)); try h.close()
  try a.remove("area-1", name, line: "{\"x\":1}"); #expect(try a.open()["area-1"] == "{\"f\":\"\(name)\",\"n\":5}\n{\"cut\n{\"x\":1}\n")
  try a.drop("area-1"); #expect(try a.open().isEmpty); try a.keepWrite("{\"m\":1}"); #expect(try a.keepRead() == "{\"m\":1}"); #expect(a.free() > 0)
}
@Test func aReplacementCutOffKeepsTheOlderCopy() throws {
  let f = folder(), a = AreaFiles(folder: f), next = String(repeating: "b2", count: 14), there = { (n: String) in FileManager.default.fileExists(atPath: try a.path("bcm-meta", n).path) }
  let line = { (n: String, s: Int) in "{\"u\":\"list\",\"f\":\"\(n)\",\"n\":\(s)}" }
  try a.write("bcm-meta", name, Data("one".utf8), first: true); try a.commit("bcm-meta", name, size: 3, line: line(name, 3))
  try Data("longer".utf8).write(to: a.path("bcm-meta", next))                       // closed after the new file was put in place, before its line
  #expect(try a.open()["bcm-meta"] == line(name, 3) + "\n"); #expect(try there(name)); #expect(try !there(next))
  try a.write("bcm-meta", next, Data("longer".utf8), first: true); try a.commit("bcm-meta", next, size: 6, line: line(next, 6), old: name)
  #expect(try !there(name)); #expect(try there(next)); #expect(throws: FileProblem.name) { try a.commit("bcm-meta", next, size: 6, line: "{}", old: "../../kept.json") }
  try a.index("bcm-meta", line(next, 6) + "\n"); #expect(try there(next))
  let i = a.root.appendingPathComponent("bcm-meta/index"); try FileManager.default.setAttributes([.posixPermissions: 0], ofItemAtPath: i.path)
  #expect(throws: (any Error).self) { try a.open() }; #expect(try there(next))       // a list that cannot be read is not an empty list
}
@Test func aListWrittenAgainLeavesAnArrivingPictureAlone() throws {
  let f = folder(), a = AreaFiles(folder: f), name = String(repeating: "a", count: 28); try a.write("bcm-x", name, Data("half".utf8), first: true)
  try a.index("bcm-x", ""); try a.commit("bcm-x", name, size: 4, line: "{\"u\":\"u\",\"f\":\"\(name)\",\"n\":4}")
  try a.write("bcm-x", String(repeating: "b", count: 28), Data("cut".utf8), first: true); _ = try a.open()
  #expect(Set(try FileManager.default.contentsOfDirectory(atPath: f.appendingPathComponent("offline/bcm-x").path)) == [name, "index"])
}
@Test func aFolderMadeLaterStaysOutOfTheBackupToo() throws {
  let f = folder(), a = AreaFiles(folder: f), off = f.appendingPathComponent("offline"); try FileManager.default.removeItem(at: off)
  try a.write("bcm-x", String(repeating: "a", count: 28), Data("x".utf8), first: true); #expect(try URL(fileURLWithPath: off.path).resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true)
}
@Test func namesOutsideTheFolderAreRefused() throws {
  let a = AreaFiles(folder: folder()); try a.keepWrite("mine")
  for c in ["../x", "..", "/etc", "a/b", "", "A b", "a\n", "."] {
    #expect(throws: FileProblem.name) { try a.write(c, name, Data(), first: true) }; #expect(throws: FileProblem.name) { try a.drop(c) }; #expect(throws: FileProblem.name) { try a.index(c, "") } }
  for f in ["../../kept.json", "index", "", name + "/..", name + "\n"] {
    #expect(throws: FileProblem.name) { try a.write("bcm-meta", f, Data(), first: true) }; #expect(throws: FileProblem.name) { try a.remove("bcm-meta", f, line: "{}") } }
  #expect(throws: FileProblem.text) { try a.remove("bcm-meta", name, line: "{}\n{}") }
  #expect(try a.keepRead() == "mine")
}
@Test func onlyTheListedPictureServers() {
  for (u, ok) in [("https://basemap.nationalmap.gov/arcgis/x", true), ("https://trailcheat.com/layers/a.json", true), ("https://s3.amazonaws.com/elevation-tiles-prod/terrarium/1/1/1.png", true),
    ("https://s3.amazonaws.com/other/x", false), ("https://s3.amazonaws.com/elevation-tiles-prod/../x", false), ("http://trailcheat.com/", false), ("https://trailcheat.com.evil.org/", false), ("https://a@trailcheat.com/", false),
    ("https://trailcheat.com:8443/", false), ("file:///etc/passwd", false), ("https://imagery.oregonexplorer.info/x", false)] { #expect(AreaFiles.allowed(URL(string: u)!) == ok, "\(u)") }
}
@Test func aKeptFileThatCannotBeReadIsNotAnEmptyOne() throws {
  let a = AreaFiles(folder: folder()); #expect(try a.keepRead() == ""); try a.keepWrite("mine")
  try FileManager.default.setAttributes([.posixPermissions: 0], ofItemAtPath: a.kept.path); #expect(throws: (any Error).self) { try a.keepRead() }
}
/// A file lies where the app's folder should be: nothing can be read or written, and nothing may crash. Later it works.
@Test func theAppOpensWhateverIsOnTheDisk() throws {
  let f = folder().appendingPathComponent("app"), fm = FileManager.default; try Data("x".utf8).write(to: f)
  let a = AreaFiles(folder: f), s = SheetLibrary(folder: f), l = TrackLog(folder: f)
  #expect(throws: (any Error).self) { try a.open() }; #expect(s.all().isEmpty); #expect(!l.summary.on && l.lines(from: 0).isEmpty)
  #expect(throws: (any Error).self) { try l.start() }; #expect(throws: (any Error).self) { try a.keepWrite("mine") }
  try fm.removeItem(at: f)
  #expect(try a.open().isEmpty); try a.keepWrite("mine"); #expect(try a.keepRead() == "mine"); try l.start(); #expect(l.summary.on)
}
