// Octavian at work on your screen: the floating bar, his own cursor, what he draws, and a live view of the one window he works in.
// The bar is a page of the dashboard (dashboard/bar.html), and the work itself is in dashboard/control.py. Here is only what a page cannot do.
import AppKit
import Carbon.HIToolbox
import ScreenCaptureKit
import WebKit

// A live view of one window. No other window is in it, nothing is saved, and it goes only to the dashboard on this Mac.
final class Eyes: NSObject, SCStreamOutput, SCStreamDelegate, @unchecked Sendable {
  private let line = DispatchQueue(label: "eyes"), draw = CIContext(), net = URLSession(configuration: .ephemeral)
  private var stream: SCStream?, clock: DispatchSourceTimer?, id = 0, token = "", frame: CVPixelBuffer?, moved = 0.0, told = 0.0, sent = true

  func watch(_ window: Int, _ key: String) {
    line.async { [self] in
      guard window != id else { return }
      id = window; token = key; clock?.cancel(); clock = nil; frame = nil
      let old = stream; stream = nil; Task { try? await old?.stopCapture() }
      guard window != 0, CGPreflightScreenCaptureAccess() else { return }        // without the permission he still works: the driver tells him when things are still
      Task { [self] in
        guard let all = try? await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: true), let w = all.windows.first(where: { Int($0.windowID) == window }) else { return }
        let how = SCStreamConfiguration(), scale = min(2, 1440 / max(w.frame.width, w.frame.height))
        how.width = Int(w.frame.width * scale); how.height = Int(w.frame.height * scale); how.minimumFrameInterval = CMTime(value: 1, timescale: 20); how.showsCursor = false; how.queueDepth = 4
        let s = SCStream(filter: SCContentFilter(desktopIndependentWindow: w), configuration: how, delegate: self)
        do { try s.addStreamOutput(self, type: .screen, sampleHandlerQueue: line); try await s.startCapture() } catch { return }
        line.async { [self] in
          guard id == window else { Task { try? await s.stopCapture() }; return }        // he already went to another window
          stream = s; let c = DispatchSource.makeTimerSource(queue: line); c.schedule(deadline: .now(), repeating: 0.04); c.setEventHandler { [weak self] in self?.look() }; c.resume(); clock = c
        }
      }
    }
  }
  func stream(_: SCStream, didOutputSampleBuffer b: CMSampleBuffer, of _: SCStreamOutputType) {
    guard let info = (CMSampleBufferGetSampleAttachmentsArray(b, createIfNecessary: false) as? [[SCStreamFrameInfo: Any]])?.first, info[.status] as? Int == SCFrameStatus.complete.rawValue, let image = b.imageBuffer else { return }
    let all = Double(CVPixelBufferGetWidth(image) * CVPixelBufferGetHeight(image)), part = (info[.dirtyRects] as? [Any])?.compactMap { CGRect(dictionaryRepresentation: $0 as! CFDictionary) }.reduce(0) { $0 + $1.width * $1.height } ?? all
    frame = image; sent = false
    if part > all * 0.002 { moved = CACurrentMediaTime() }                        // a blinking text cursor is not movement
  }
  private func look() {
    let now = CACurrentMediaTime(), busy = now - moved < 0.13
    if busy { if now - told > 0.08 { tell(true, nil) } } else if !sent, let f = frame { sent = true; tell(false, draw.jpegRepresentation(of: CIImage(cvPixelBuffer: f), colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!)) } else if now - told > 0.8 { tell(false, nil) }
  }
  private func tell(_ moving: Bool, _ picture: Data?) {
    told = CACurrentMediaTime(); var r = URLRequest(url: home.appending(path: "api/eyes")); r.httpMethod = "POST"; r.httpBody = picture ?? Data()
    r.setValue(token, forHTTPHeaderField: "X-Token"); r.setValue("\(id)", forHTTPHeaderField: "X-Window"); r.setValue(moving ? "1" : "0", forHTTPHeaderField: "X-Moved"); net.dataTask(with: r).resume()
  }
}

// His cursor and his drawings, over everything, on the screen where he works. Clicks go straight through.
final class Glass {
  private let panel: NSPanel, arrow = CALayer(), ring = CAShapeLayer(), said = CATextLayer(), tag = CALayer(); private var fade: DispatchWorkItem?
  private let gold = NSColor(red: 0.96, green: 0.74, blue: 0.33, alpha: 1).cgColor
  init() {
    panel = NSPanel(contentRect: .zero, styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
    panel.isOpaque = false; panel.backgroundColor = .clear; panel.hasShadow = false; panel.ignoresMouseEvents = true; panel.level = .screenSaver; panel.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .stationary, .ignoresCycle]
    let v = NSView(); v.wantsLayer = true; panel.contentView = v
    let shape = CAShapeLayer(), p = CGMutablePath(); p.addLines(between: [CGPoint(x: 0, y: 0), CGPoint(x: 26, y: -13), CGPoint(x: 14, y: -17), CGPoint(x: 8, y: -28)]); p.closeSubpath()
    shape.path = p; shape.fillColor = CGColor(red: 1, green: 0.86, blue: 0.58, alpha: 1); shape.strokeColor = CGColor(red: 0.09, green: 0.07, blue: 0.03, alpha: 1); shape.lineWidth = 2; shape.lineJoin = .round
    shape.shadowColor = gold; shape.shadowRadius = 12; shape.shadowOpacity = 0.9; shape.shadowOffset = .zero; shape.shadowPath = p; arrow.addSublayer(shape); arrow.opacity = 0
    ring.fillColor = nil; ring.strokeColor = gold; ring.lineWidth = 5; ring.lineCap = .round; ring.shadowColor = gold; ring.shadowRadius = 10; ring.shadowOpacity = 0.7; ring.shadowOffset = .zero; ring.opacity = 0
    tag.backgroundColor = CGColor(red: 0.10, green: 0.08, blue: 0.05, alpha: 0.96); tag.cornerRadius = 16; tag.borderWidth = 1; tag.borderColor = CGColor(red: 1, green: 0.85, blue: 0.58, alpha: 0.4); tag.opacity = 0; said.fontSize = 15; said.font = NSFont.systemFont(ofSize: 15, weight: .medium); said.foregroundColor = CGColor(red: 0.96, green: 0.93, blue: 0.87, alpha: 1); said.contentsScale = 2; tag.addSublayer(said)
    for l in [ring, tag, arrow] { v.layer?.addSublayer(l) }
  }
  // Places come with the top left of the main screen as zero. AppKit counts from the bottom.
  private func spot(_ x: Double, _ y: Double) -> CGPoint { let top = NSScreen.screens.first?.frame.maxY ?? 0; return CGPoint(x: x - panel.frame.minX, y: top - y - panel.frame.minY) }
  // On the screen of that place. macOS shows one window on one screen only, so a single one over all of them would be cut off.
  private func up(_ x: Double, _ y: Double) {
    let top = NSScreen.screens.first?.frame.maxY ?? 0
    if let s = NSScreen.screens.first(where: { $0.frame.contains(CGPoint(x: x, y: top - y)) }) ?? NSScreen.screens.first, panel.frame != s.frame { arrow.opacity = 0; clear(); panel.setFrame(s.frame, display: true) }
    panel.orderFrontRegardless()
  }
  private var still: Bool { NSWorkspace.shared.accessibilityDisplayShouldReduceMotion }

  func point(_ x: Double, _ y: Double) {
    up(x, y); let to = spot(x, y); let from = arrow.opacity == 0 ? CGPoint(x: to.x + 120, y: to.y - 90) : (arrow.presentation() ?? arrow).position
    CATransaction.begin(); CATransaction.setDisableActions(true); arrow.position = to; arrow.opacity = 1; CATransaction.commit()
    if !still { let m = CASpringAnimation(keyPath: "position"); m.fromValue = from; m.toValue = to; m.stiffness = 420; m.damping = 34; m.duration = m.settlingDuration; arrow.add(m, forKey: "go") }
    if ring.opacity > 0 { fades(1.6) }                                             // long enough to see what he drew
  }
  func circle(_ f: NSRect, _ text: String) {
    up(f.midX, f.midY); let a = spot(f.minX - 14, f.minY - 10), b = spot(f.maxX + 14, f.maxY + 10), c = CGPoint(x: (a.x + b.x) / 2, y: (a.y + b.y) / 2), w = (b.x - a.x) / 2, h = (a.y - b.y) / 2, p = CGMutablePath()
    for i in 0...76 { let t = Double(i) / 72 * 2 * .pi + 2.0, k = 1 + 0.045 * sin(t * 1.5) + (i > 66 ? 0.05 * Double(i - 66) / 10 : 0), q = CGPoint(x: c.x + w * k * cos(t), y: c.y + h * k * sin(t)); i == 0 ? p.move(to: q) : p.addLine(to: q) }        // by hand, so not quite round, and the end goes past the start
    CATransaction.begin(); CATransaction.setDisableActions(true); ring.path = p; ring.opacity = 1
    if !text.isEmpty { let s = (text as NSString).size(withAttributes: [.font: NSFont.systemFont(ofSize: 15, weight: .medium)]), below = b.y > 60; said.string = text; tag.frame = CGRect(x: max(8, c.x - s.width / 2 - 16), y: below ? b.y - 48 : a.y + 12, width: ceil(s.width) + 32, height: 36); said.frame = CGRect(x: 16, y: 7, width: ceil(s.width) + 2, height: 20) }
    tag.opacity = text.isEmpty ? 0 : 1; CATransaction.commit()
    if !still { let d = CABasicAnimation(keyPath: "strokeEnd"); d.fromValue = 0; d.toValue = 1; d.duration = 0.55; d.timingFunction = CAMediaTimingFunction(name: .easeInEaseOut); ring.add(d, forKey: "draw") }
    fades(12)
  }
  private func fades(_ after: Double) { fade?.cancel(); let later = DispatchWorkItem { [weak self] in self?.clear() }; fade = later; DispatchQueue.main.asyncAfter(deadline: .now() + after, execute: later) }
  private func clear() { ring.opacity = 0; tag.opacity = 0 }
  func away() { arrow.opacity = 0; if ring.opacity == 0 { panel.orderOut(nil) } else { DispatchQueue.main.asyncAfter(deadline: .now() + 12.5) { [weak self] in if self?.arrow.opacity == 0 { self?.panel.orderOut(nil) } } } }
}

final class BarPanel: NSPanel { override var canBecomeKey: Bool { true } }        // you can type in it, and the app below stays the front one

@MainActor final class Hands {
  private let web: WKWebView, panel: BarPanel, glass = Glass(), eyes = Eyes(); private var watch: Any?, stopKey: EventHotKeyRef?, far = 0.0, since = 0.0
  var aside: () -> Void = {}
  init(_ settings: WKWebViewConfiguration, _ boss: WKUIDelegate & WKNavigationDelegate) {
    web = WKWebView(frame: .zero, configuration: settings); web.uiDelegate = boss; web.navigationDelegate = boss; web.setValue(false, forKey: "drawsBackground"); web.underPageBackgroundColor = .clear
    panel = BarPanel(contentRect: NSRect(x: 0, y: 0, width: 680, height: 144), styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
    panel.isOpaque = false; panel.backgroundColor = .clear; panel.hasShadow = false; panel.level = .statusBar; panel.isFloatingPanel = true; panel.hidesOnDeactivate = false; panel.appearance = NSAppearance(named: .darkAqua)
    panel.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary]; panel.contentView = web; panel.title = "Octavian on your screen"
    web.load(URLRequest(url: home.appending(path: "bar")))
  }
  func open(_ text: String = "") {
    if home.port == 8420, !CGPreflightScreenCaptureAccess() { CGRequestScreenCaptureAccess() }        // macOS asks once. Without it he works from the list of controls alone
    place(); panel.makeKeyAndOrderFront(nil); web.window?.makeFirstResponder(web); call("open(text)", ["text": text])
  }
  // At the top of the screen where your mouse is. It stays where you dragged it, as long as you are on that screen.
  private func place() {
    guard let s = NSScreen.screens.first(where: { NSMouseInRect(NSEvent.mouseLocation, $0.frame, false) }) ?? NSScreen.main, !placed || panel.screen != s else { return }
    panel.setFrameOrigin(NSPoint(x: s.visibleFrame.midX - 340, y: s.visibleFrame.maxY - panel.frame.height)); placed = true
  }
  private var placed = false
  var isOpen: Bool { panel.isVisible }
  func stop() { call("stop()") }
  func call(_ what: String, _ more: [String: Any] = [:]) { web.callAsyncJavaScript("window.octavianBar?.\(what)", arguments: more, in: nil, in: .page) }

  // What the bar's page asks for
  func told(_ d: [String: Any]) {
    if let b = d["bar"] as? [String: Double], let h = b["height"], h > 60, h < 900 { var f = panel.frame; f.origin.y += f.height - h; f.size.height = h; panel.setFrame(f, display: true) }
    if let p = d["point"] as? [String: Double], let x = p["x"], let y = p["y"] { glass.point(x, y) }
    if let f = d["draw"] as? [String: Double], let x = f["x"], let y = f["y"], let w = f["w"], let h = f["h"] { glass.circle(NSRect(x: x, y: y, width: w, height: h), d["text"] as? String ?? "") }
    if let id = d["watch"] as? Int { eyes.watch(id, d["token"] as? String ?? "") }
    if let on = d["hands"] as? Bool { working(on) }
    if d["ask"] != nil { panel.orderFrontRegardless() }
    if d["close"] != nil { panel.orderOut(nil) }
    if d["drag"] != nil, NSEvent.pressedMouseButtons & 1 == 1, let e = NSEvent.mouseEvent(with: .leftMouseDown, location: panel.mouseLocationOutsideOfEventStream, modifierFlags: [], timestamp: ProcessInfo.processInfo.systemUptime, windowNumber: panel.windowNumber, context: nil, eventNumber: 0, clickCount: 1, pressure: 1) { panel.performDrag(with: e) }
  }
  // While he works, your own mouse takes over and Escape stops him.
  private func working(_ on: Bool) {
    if let w = watch { NSEvent.removeMonitor(w); watch = nil }
    if let k = stopKey { UnregisterEventHotKey(k); stopKey = nil }
    guard on else { glass.away(); eyes.watch(0, ""); return }
    aside(); if !panel.isVisible { place() }; panel.orderFrontRegardless()
    RegisterEventHotKey(UInt32(kVK_Escape), 0, EventHotKeyID(signature: 0x4F435456, id: 3), GetApplicationEventTarget(), 0, &stopKey)
    watch = NSEvent.addGlobalMonitorForEvents(matching: [.mouseMoved, .leftMouseDown, .rightMouseDown, .leftMouseDragged]) { [weak self] e in
      guard let self, e.cgEvent?.getIntegerValueField(.eventSourceUnixProcessID) == 0 else { return }        // only a real hand: what the driver sends has its number on it
      if e.timestamp - since > 0.4 { since = e.timestamp; far = 0 }
      far += abs(e.deltaX) + abs(e.deltaY)
      if far > 48 || e.type != .mouseMoved { far = 0; call("taken()") }
    }
  }
}
