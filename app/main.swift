// A small window for the dashboard, so it opens like any other app. The page itself comes from the local server.
import AppKit
import Carbon.HIToolbox
import ScreenCaptureKit
import ServiceManagement
import UserNotifications
import WebKit

let home = URL(string: ProcessInfo.processInfo.environment["OCTAVIAN_HOME"] ?? "http://127.0.0.1:8420/")!        // another place only for a test

// The top of the page moves the window, as a title bar does.
final class Strip: NSView {
  override func mouseDown(with e: NSEvent) { if e.clickCount == 2 { window?.performZoom(nil) } else { window?.performDrag(with: e) } }
}

final class App: NSObject, NSApplicationDelegate, WKUIDelegate, WKNavigationDelegate, WKScriptMessageHandlerWithReply, UNUserNotificationCenterDelegate, NSMenuDelegate {
  var window: NSWindow!, web: WKWebView!, awake: NSObjectProtocol?, item: NSStatusItem!, key: EventHotKeyRef?, handsKey: EventHotKeyRef?, hands: Hands!, before: NSRect?

  func applicationDidFinishLaunching(_: Notification) {
    awake = ProcessInfo.processInfo.beginActivity(options: .userInitiatedAllowingIdleSystemSleep, reason: "Listening for his name")      // the Mac itself may still sleep
    let settings = WKWebViewConfiguration()
    settings.mediaTypesRequiringUserActionForPlayback = []          // he may speak without a click first
    settings.preferences.inactiveSchedulingPolicy = .none           // he keeps working when the window is closed
    for name in ["look", "tell"] { settings.userContentController.addScriptMessageHandler(self, contentWorld: .page, name: name) }
    web = WKWebView(frame: .zero, configuration: settings)
    web.uiDelegate = self; web.navigationDelegate = self
    web.underPageBackgroundColor = NSColor(red: 0.027, green: 0.027, blue: 0.04, alpha: 1)

    window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1280, height: 820),
                      styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView], backing: .buffered, defer: false)
    window.title = "Octavian"
    window.titlebarAppearsTransparent = true; window.titleVisibility = .hidden        // the page goes up to the edge
    window.appearance = NSAppearance(named: .darkAqua)
    window.backgroundColor = web.underPageBackgroundColor
    window.isReleasedWhenClosed = false
    window.minSize = NSSize(width: 380, height: 520)
    window.contentView = web
    let strip = Strip(frame: NSRect(x: 0, y: web.bounds.height - 20, width: web.bounds.width, height: 20)); strip.autoresizingMask = [.width, .minYMargin]; web.addSubview(strip)
    window.center()
    window.setFrameAutosaveName("Octavian")
    window.makeKeyAndOrderFront(nil)
    window.makeFirstResponder(web)
    NSApp.activate()
    web.load(URLRequest(url: home))
    UNUserNotificationCenter.current().delegate = self
    hands = Hands(settings, self); hands.aside = { [weak self] in self?.window.orderBack(nil); NSApp.deactivate() }      // when he starts, this window goes behind the others, so you see what he does
    corner(); shortcut()
  }

  // Closing the window leaves him in the menu bar. Quit really quits.
  func applicationShouldTerminateAfterLastWindowClosed(_: NSApplication) -> Bool { false }
  func applicationShouldHandleReopen(_: NSApplication, hasVisibleWindows _: Bool) -> Bool { show(); return true }

  @objc func show() { NSApp.activate(); window.makeKeyAndOrderFront(nil); window.makeFirstResponder(web) }
  @objc func onScreen() { hands.open() }
  @objc func toggle() { NSApp.isActive && window.isKeyWindow ? NSApp.hide(nil) : show() }
  func go(_ screen: String) { show(); web.callAsyncJavaScript("window.octavianGo?.(to)", arguments: ["to": screen], in: nil, in: .page) }
  @objc func pick(_ from: NSMenuItem) { go(from.representedObject as? String ?? "home") }
  @objc func atLogin(_: NSMenuItem) {
    do { if SMAppService.mainApp.status == .enabled { try SMAppService.mainApp.unregister() } else { try SMAppService.mainApp.register() } }
    catch { NSAlert(error: error).runModal() }
  }

  // His mark in the menu bar
  func corner() {
    item = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
    let icon = NSImage(size: NSSize(width: 20, height: 18), flipped: false) { _ in      // his heart, and eight arms that sweep round it
      let c = NSPoint(x: 10, y: 9); func at(_ r: Double, _ a: Double) -> NSPoint { NSPoint(x: c.x + r * cos(a), y: c.y + r * sin(a)) }
      NSColor.black.set(); NSBezierPath(ovalIn: NSRect(x: c.x - 3.1, y: c.y - 3.1, width: 6.2, height: 6.2)).fill()
      for i in 0..<8 {
        let a = Double(i) * .pi / 4 + 0.35, arm = NSBezierPath()
        arm.move(to: at(4.1, a - 0.20)); arm.curve(to: at(9, a - 0.80), controlPoint1: at(5.8, a - 0.26), controlPoint2: at(7.4, a - 0.45))
        arm.curve(to: at(4.1, a + 0.20), controlPoint1: at(8.6, a - 0.25), controlPoint2: at(6.6, a + 0.20)); arm.close(); arm.fill()
      }
      return true
    }
    icon.isTemplate = true; icon.accessibilityDescription = "Octavian"      // black on a light menu bar, white on a dark one
    item.button?.image = icon
    item.menu = NSMenu(); item.menu?.delegate = self
  }
  func menuNeedsUpdate(_ menu: NSMenu) {
    menu.removeAllItems()
    menu.addItem(withTitle: key == nil ? "Open Octavian" : "Open Octavian   (Control Option Space)", action: #selector(show), keyEquivalent: "").target = self
    menu.addItem(withTitle: handsKey == nil ? "Work on My Screen" : "Work on My Screen   (Control Option Return)", action: #selector(onScreen), keyEquivalent: "").target = self
    menu.addItem(.separator())
    for name in ["Today", "Mail", "Work", "Notes", "Chats", "Settings"] {
      let i = menu.addItem(withTitle: name, action: #selector(pick(_:)), keyEquivalent: ""); i.target = self; i.representedObject = name.lowercased()
    }
    menu.addItem(.separator())
    let login = menu.addItem(withTitle: "Open when the Mac starts", action: #selector(atLogin(_:)), keyEquivalent: ""); login.target = self
    login.state = SMAppService.mainApp.status == .enabled ? .on : .off
    menu.addItem(withTitle: "Quit Octavian", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "")
  }

  // Control Option Space brings him up from any app, and puts him away again. This way of asking for a key needs no permission.
  func shortcut() {
    var kind = EventTypeSpec(eventClass: OSType(kEventClassKeyboard), eventKind: UInt32(kEventHotKeyPressed))
    InstallEventHandler(GetApplicationEventTarget(), { _, event, _ in
      var id = EventHotKeyID(); GetEventParameter(event, EventParamName(kEventParamDirectObject), EventParamType(typeEventHotKeyID), nil, MemoryLayout<EventHotKeyID>.size, nil, &id); let which = id.id
      DispatchQueue.main.async { which == 1 ? delegate.toggle() : which == 2 ? delegate.onScreen() : delegate.hands.stop() }; return noErr
    }, 1, &kind, nil, nil)
    RegisterEventHotKey(UInt32(kVK_Space), UInt32(controlKey | optionKey), EventHotKeyID(signature: 0x4F435456, id: 1), GetApplicationEventTarget(), 0, &key)     // stays nil if another app has it
    RegisterEventHotKey(UInt32(kVK_Return), UInt32(controlKey | optionKey), EventHotKeyID(signature: 0x4F435456, id: 2), GetApplicationEventTarget(), 0, &handsKey)
  }

  // What the page tells the Mac: a notice to show
  func told(_ d: [String: Any]) async {
    if let place = d["place"] as? String { move(place); return }
    if let task = d["screen"] as? String { hands.open(task); return }
    guard let title = d["title"] as? String, let text = d["text"] as? String else { return }
    let center = UNUserNotificationCenter.current()                 // macOS asks Myst once, at the first notice
    guard (try? await center.requestAuthorization(options: [.alert, .sound])) == true else { return }
    let note = UNMutableNotificationContent()
    note.title = title; note.body = text; note.sound = .default; note.userInfo = ["to": d["to"] as? String ?? "home"]
    try? await center.add(UNNotificationRequest(identifier: UUID().uuidString, content: note, trigger: nil))
  }
  // For a human check his own browser window comes up on the right, so this one makes room on the left, and goes back afterwards.
  func move(_ place: String) {
    if place == "left", let s = window.screen?.visibleFrame { if before == nil { before = window.frame }; window.setFrame(NSRect(x: s.minX, y: s.minY, width: min(480, s.width / 3), height: s.height), display: true, animate: true) }
    else if place == "back", let old = before { before = nil; window.setFrame(old, display: true, animate: true) }
  }
  func userNotificationCenter(_: UNUserNotificationCenter, didReceive answer: UNNotificationResponse) async {
    let to = answer.notification.request.content.userInfo["to"] as? String ?? "home"
    await MainActor.run { go(to) }
  }

  // The server starts at login. If it is not up yet, start it and try again.
  func webView(_ web: WKWebView, didFailProvisionalNavigation _: WKNavigation!, withError _: Error) {
    let start = Process()
    start.executableURL = URL(fileURLWithPath: "/bin/launchctl")
    start.arguments = ["kickstart", "gui/\(getuid())/ai.octavian.dashboard"]
    try? start.run()
    DispatchQueue.main.asyncAfter(deadline: .now() + 1) { web.load(URLRequest(url: web === self.web ? home : home.appending(path: "bar"))) }
  }
  func webViewWebContentProcessDidTerminate(_ web: WKWebView) { web.load(URLRequest(url: web === self.web ? home : home.appending(path: "bar"))) }

  func ours(_ host: String, _ port: Int) -> Bool { host == home.host && port == home.port }

  // Only the dashboard opens here. A link you click to somewhere else opens in your browser.
  func webView(_: WKWebView, decidePolicyFor action: WKNavigationAction) async -> WKNavigationActionPolicy {
    guard let url = action.request.url else { return .cancel }
    if ours(url.host ?? "", url.port ?? 80), action.targetFrame != nil { return .allow }
    if url.host == "127.0.0.1", url.port == 6080, action.targetFrame?.isMainFrame == false { return .allow }      // his own computer, inside the page
    if action.navigationType == .linkActivated, ["https", "obsidian"].contains(url.scheme) { NSWorkspace.shared.open(url) }
    return .cancel
  }
  // macOS itself asks about the microphone the first time. Only the dashboard may use it.
  func webView(_: WKWebView, decideMediaCapturePermissionsFor origin: WKSecurityOrigin, initiatedBy _: WKFrameInfo, type: WKMediaCaptureType) async -> WKPermissionDecision {
    ours(origin.host, origin.port) && type == .microphone ? .grant : .deny
  }

  // One picture of the screen this window is on, without this window in it. The page asks only when you press Look or say so. Nothing is saved.
  func userContentController(_: WKUserContentController, didReceive message: WKScriptMessage) async -> (Any?, String?) {
    let from = message.frameInfo.securityOrigin
    guard message.frameInfo.isMainFrame, ours(from.host, from.port) else { return (nil, "Not allowed.") }
    if message.name == "tell" { let d = message.body as? [String: Any] ?? [:]; if message.webView === web { await told(d) } else { hands.told(d) }; return (true, nil) }
    do {
      let all = try await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: true)
      let here = (window.screen?.deviceDescription[NSDeviceDescriptionKey("NSScreenNumber")] as? NSNumber)?.uint32Value
      guard let display = all.displays.first(where: { $0.displayID == here }) ?? all.displays.first else { return (nil, "There is no screen to look at.") }
      let filter = SCContentFilter(display: display, excludingApplications: all.applications.filter { $0.processID == getpid() }, exceptingWindows: [])
      let how = SCStreamConfiguration(), scale = min(1, 1800 / Double(max(display.width, display.height)))
      how.width = Int(Double(display.width) * scale); how.height = Int(Double(display.height) * scale); how.showsCursor = false
      let picture = try await SCScreenshotManager.captureImage(contentFilter: filter, configuration: how)
      guard let jpeg = NSBitmapImageRep(cgImage: picture).representation(using: .jpeg, properties: [.compressionFactor: 0.8]) else { return (nil, "The picture did not work.") }
      return (jpeg.base64EncodedString(), nil)
    } catch { return (nil, "He cannot see your screen yet. In System Settings, under Privacy & Security, allow Octavian for Screen Recording, then open the app again.") }
  }

  // Choosing a file, for "Add a file"
  func webView(_: WKWebView, runOpenPanelWith how: WKOpenPanelParameters, initiatedByFrame _: WKFrameInfo) async -> [URL]? {
    let panel = NSOpenPanel(); panel.allowsMultipleSelection = how.allowsMultipleSelection
    return await panel.beginSheetModal(for: window) == .OK ? panel.urls : nil
  }
}

func menu() -> NSMenu {               // without these, copy, paste and quit have no keys
  let bar = NSMenu()
  func add(_ title: String, _ items: [(String, Selector, String)]) {
    let sub = NSMenu(title: title), top = NSMenuItem()
    for (name, action, key) in items { sub.addItem(withTitle: name, action: action, keyEquivalent: key) }
    top.submenu = sub; bar.addItem(top)
  }
  add("Octavian", [("Hide Octavian", #selector(NSApplication.hide(_:)), "h"), ("Quit Octavian", #selector(NSApplication.terminate(_:)), "q")])
  add("Edit", [("Undo", Selector(("undo:")), "z"), ("Redo", Selector(("redo:")), "Z"), ("Cut", #selector(NSText.cut(_:)), "x"), ("Copy", #selector(NSText.copy(_:)), "c"),
               ("Paste", #selector(NSText.paste(_:)), "v"), ("Select All", #selector(NSText.selectAll(_:)), "a")])
  add("Window", [("Reload", #selector(WKWebView.reload(_:)), "r"), ("Minimize", #selector(NSWindow.performMiniaturize(_:)), "m"),
                 ("Close", #selector(NSWindow.performClose(_:)), "w"), ("Full Screen", #selector(NSWindow.toggleFullScreen(_:)), "f")])
  return bar
}

let app = NSApplication.shared, delegate = App()
app.delegate = delegate
app.setActivationPolicy(.regular)
app.mainMenu = menu()
app.run()
