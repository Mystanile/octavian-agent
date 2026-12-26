// A small window for the dashboard, so it opens like any other app. The page itself comes from the local server.
import AppKit
import Carbon.HIToolbox
import ScreenCaptureKit
import ServiceManagement
import UserNotifications
import WebKit

let home = URL(string: "http://127.0.0.1:8420/")!

final class App: NSObject, NSApplicationDelegate, WKUIDelegate, WKNavigationDelegate, WKScriptMessageHandlerWithReply, UNUserNotificationCenterDelegate, NSMenuDelegate {
  var window: NSWindow!, web: WKWebView!, awake: NSObjectProtocol?, item: NSStatusItem!, key: EventHotKeyRef?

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
                      styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
    window.title = "Octavian"
    window.titlebarAppearsTransparent = true
    window.appearance = NSAppearance(named: .darkAqua)
    window.backgroundColor = web.underPageBackgroundColor
    window.isReleasedWhenClosed = false
    window.minSize = NSSize(width: 380, height: 520)
    window.contentView = web
    window.center()
    window.setFrameAutosaveName("Octavian")
    window.makeKeyAndOrderFront(nil)
    window.makeFirstResponder(web)
    NSApp.activate()
    web.load(URLRequest(url: home))
    UNUserNotificationCenter.current().delegate = self
    corner(); shortcut()
  }

  // Closing the window leaves him in the menu bar. Quit really quits.
  func applicationShouldTerminateAfterLastWindowClosed(_: NSApplication) -> Bool { false }
  func applicationShouldHandleReopen(_: NSApplication, hasVisibleWindows _: Bool) -> Bool { show(); return true }

  @objc func show() { NSApp.activate(); window.makeKeyAndOrderFront(nil); window.makeFirstResponder(web) }
  @objc func toggle() { NSApp.isActive && window.isKeyWindow ? NSApp.hide(nil) : show() }
  func go(_ screen: String) { show(); web.callAsyncJavaScript("window.octavianGo?.(to)", arguments: ["to": screen], in: nil, in: .page) }
  @objc func pick(_ from: NSMenuItem) { go(from.representedObject as? String ?? "home") }
  @objc func atLogin(_: NSMenuItem) {
    do { if SMAppService.mainApp.status == .enabled { try SMAppService.mainApp.unregister() } else { try SMAppService.mainApp.register() } }
    catch { NSAlert(error: error).runModal() }
  }

  // The small ring in the menu bar
  func corner() {
    item = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
    let icon = NSImage(size: NSSize(width: 22, height: 18), flipped: false) { _ in      // the orb with its ring: the ring passes behind it, and in front of it
      let move = NSAffineTransform(); move.translateX(by: 11, yBy: 9); move.rotate(byDegrees: -20); move.concat()
      let ring = NSBezierPath(ovalIn: NSRect(x: -9.8, y: -3.1, width: 19.6, height: 6.2)), ball = NSBezierPath(ovalIn: NSRect(x: -5.4, y: -5.4, width: 10.8, height: 10.8))
      NSColor.black.set(); ring.lineWidth = 1.2; ring.stroke(); ball.fill()
      NSBezierPath(rect: NSRect(x: -11, y: -9, width: 22, height: 9)).addClip()
      NSGraphicsContext.current?.compositingOperation = .clear; ring.lineWidth = 3.2; ring.stroke()
      NSGraphicsContext.current?.compositingOperation = .sourceOver; ring.lineWidth = 1.2; ring.stroke()
      return true
    }
    icon.isTemplate = true; icon.accessibilityDescription = "Octavian"      // black on a light menu bar, white on a dark one
    item.button?.image = icon
    item.menu = NSMenu(); item.menu?.delegate = self
  }
  func menuNeedsUpdate(_ menu: NSMenu) {
    menu.removeAllItems()
    menu.addItem(withTitle: key == nil ? "Open Octavian" : "Open Octavian   (Control Option Space)", action: #selector(show), keyEquivalent: "").target = self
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
    InstallEventHandler(GetApplicationEventTarget(), { _, _, _ in DispatchQueue.main.async { delegate.toggle() }; return noErr }, 1, &kind, nil, nil)
    RegisterEventHotKey(UInt32(kVK_Space), UInt32(controlKey | optionKey), EventHotKeyID(signature: 0x4F435456, id: 1), GetApplicationEventTarget(), 0, &key)     // stays nil if another app has it
  }

  // What the page tells the Mac: a notice to show
  func told(_ d: [String: Any]) async {
    guard let title = d["title"] as? String, let text = d["text"] as? String else { return }
    let center = UNUserNotificationCenter.current()                 // macOS asks Myst once, at the first notice
    guard (try? await center.requestAuthorization(options: [.alert, .sound])) == true else { return }
    let note = UNMutableNotificationContent()
    note.title = title; note.body = text; note.sound = .default; note.userInfo = ["to": d["to"] as? String ?? "home"]
    try? await center.add(UNNotificationRequest(identifier: UUID().uuidString, content: note, trigger: nil))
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
    DispatchQueue.main.asyncAfter(deadline: .now() + 1) { web.load(URLRequest(url: home)) }
  }
  func webViewWebContentProcessDidTerminate(_ web: WKWebView) { web.load(URLRequest(url: home)) }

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
    if message.name == "tell" { await told(message.body as? [String: Any] ?? [:]); return (true, nil) }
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
