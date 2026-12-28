import Foundation
import Testing
@testable import TrailcheatKit

@Test func aSheetIsCopiedInOnceAndGoesWhenDeleted() throws {
  let f = folder(), lib = try SheetLibrary(folder: f), from = f.appendingPathComponent("My_Ride_Map.pdf"); try FileManager.default.copyItem(at: pdf(vp), to: from)
  let s = try lib.add(from); #expect(s.name == "My Ride Map" && s.geo); #expect(try !lib.add(pdf("")).geo); try lib.remove(#require(lib.all().first { !$0.geo })); #expect(try lib.add(from).id == s.id); #expect(lib.all().map(\.id) == [s.id])
  try FileManager.default.removeItem(at: from); #expect(SheetPictures(pdf: s.pdf, cache: s.cache)?.geo != nil)       // its own copy
  #expect(try SheetLibrary(folder: f).all().map(\.id) == [s.id]); try lib.remove(s); #expect(lib.all().isEmpty); #expect(!FileManager.default.fileExists(atPath: s.pdf.path))
}
@Test func badSheetsAndNoRoomAreSaid() throws {
  let f = folder(), lib = try SheetLibrary(folder: f), text = f.appendingPathComponent("a.pdf"); try Data("not a pdf".utf8).write(to: text)
  #expect(throws: SheetProblem.notPDF) { try lib.add(text) }; #expect(throws: SheetProblem.gone) { try lib.add(f.appendingPathComponent("none.pdf")) }
  let cut = f.appendingPathComponent("cut.pdf"); try Data(contentsOf: pdf(vp)).prefix(60).write(to: cut); #expect(throws: SheetProblem.notPDF) { try lib.add(cut) }
  lib.free = { 1000 }; #expect(throws: SheetProblem.room) { try lib.add(pdf(vp)) }; #expect(lib.all().isEmpty)
}
@Test func aCopyCutOffByACrashIsTidiedAway() throws {
  let f = folder(), lib = try SheetLibrary(folder: f), half = lib.root.appendingPathComponent("abc.part"); try FileManager.default.createDirectory(at: half, withIntermediateDirectories: true)
  #expect(try SheetLibrary(folder: f).all().isEmpty); #expect(!FileManager.default.fileExists(atPath: half.path))
}
