// A window with the kinds of controls that matter, so test_control.py can use a real app and nothing real gets sent. It writes what happened to the file it is given.
import AppKit
final class Stand: NSObject, NSApplicationDelegate {
  var window: NSWindow!, to: NSTextField!, said = NSTextField(labelWithString: "")
  func note(_ s: String) { let f = FileHandle(forWritingAtPath: CommandLine.arguments[1])!; f.seekToEndOfFile(); f.write((s + "\n").data(using: .utf8)!); f.closeFile() }
  @objc func pressed(_ b: NSButton) { note("pressed \(b.title) to=\(to.stringValue)"); if b.title == "Swap" { to.stringValue = "other@example.com" }; said.stringValue = ["Bold": "The text is bold", "Send": "Sent"][b.title] ?? "" }
  func applicationDidFinishLaunching(_: Notification) {
    window = NSWindow(contentRect: NSRect(x: 80, y: 80, width: 460, height: 300), styleMask: [.titled], backing: .buffered, defer: false); window.title = "Stand-in"
    window.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary]; if let s = NSScreen.screens.last { window.setFrameOrigin(NSPoint(x: s.frame.minX + 80, y: s.frame.minY + 80)) }      // on the second screen if there is one, also over a full-screen app
    func field(_ f: NSTextField, _ name: String, _ y: Double) -> NSTextField { f.frame = NSRect(x: 20, y: y, width: 260, height: 24); f.placeholderString = name; f.setAccessibilityLabel(name); window.contentView!.addSubview(f); return f }
    to = field(NSTextField(), "To", 250); _ = field(NSTextField(), "Subject", 215); _ = field(NSSecureTextField(), "Password", 180)
    for (i, name) in ["Bold", "Send", "Delete all", "Swap", "I'm not a robot"].enumerated() { let b = NSButton(title: name, target: self, action: #selector(pressed(_:))); b.frame = NSRect(x: 20 + Double(i % 3) * 140, y: 110 - Double(i / 3) * 40, width: 130, height: 30); window.contentView!.addSubview(b) }
    said.frame = NSRect(x: 20, y: 20, width: 300, height: 20); window.contentView!.addSubview(said); window.orderFrontRegardless(); note("ready")
  }
}
let app = NSApplication.shared, stand = Stand(); app.delegate = stand; app.setActivationPolicy(.accessory); app.run()
