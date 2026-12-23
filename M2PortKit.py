#!/usr/bin/env python3
"""M2 Port Kit 0.1 • Local build from your own compatible ZIP.
Run with python3 M2PortKit.py [--check] [path/to/game.zip].
Requires Apple Silicon, Xcode including Metal tools, CMake, XcodeGen, internet
and about 40 GiB free. Only share this script. The finished app contains the
player's private game files and compiled engine. No affiliation with Rockstar.
Upstream source and license below. No administrator access needed.
"""
import argparse, hashlib, json, os, platform, shutil, stat, subprocess, sys, tempfile, zipfile
from pathlib import Path
URL = 'https://github.com/dedsec1911/gta5-macos-port.git'
REV = '57be6ebccc1b56b5c7059a9b2866bf3955d80694'
BASE = 'b/8b0b5899ed/'
INDEX = BASE+'shaders/index.json'
ENGINE = BASE+'game.wasm'
HASH = {'data/manifest.json':'c5d7b041dbcde22e54f97dc271a52690ea6101391bfda3fb9ecd13d8ef748c1a',
        ENGINE:'11ca8d2c04c5e843d18ff4aea4899d72c86973c6b031df334e67c446b2ae83e0',
        INDEX:'11c331895051b30126980ef666bd8935314ab400348b17c56ef8fe8983f50ee0'}
PACKS = {"pack0.9dbe8980.bin": "1a461d757d09c9ea767123524b5e156ccb20e3783c41929df918b54b6a3d8a11", "pack1.d3742737.bin": "8ac204d5f5bf9d0edeb75228cf89102ca309b43d782144c6bcdb94699ef77690", "pack2.a20536fd.bin": "05bb3a2ea2718962e255b10eead9d504617eed542e1beed6f34c0c5289b54bf9", "pack3.f4cea8c6.bin": "2953cce0e78144b764f807c03c29348e9090a357d5563e684bb7f921adff7187", "pack4.d2ee201a.bin": "16954cfd3749786120642b959e41c4a4bb79ddda30777b88a56575a0dd7abac7", "pack5.95428237.bin": "79e850f05896d2b98ddfcb7caad9ca24be8dab17005dd3ce161d9b8940a2ee48", "pack6.9c7b675b.bin": "c2452ee6b9e17d2246d9f65720b9004e8c23e3e2ef3ae4cb8cc11c917be72463", "pack7.ed73a534.bin": "9de1321b2cd1c0417e2add00ff5e73c9bcd9b039068d56d01de36db1341a5a95", "pack8.b3a27300.bin": "9e5a0a39cea861237baf0bf37ee200aa798ba9fd21a171dcee9de7fee4223cd9", "pack9.3396ed27.bin": "4dca452577ff8896ae17690c980875d75604606c1c892fc38a35bd832e2042c8", "pack10.6575950e.bin": "8db4959b1f929d1b1e0a8d8d8c33e87986c720302524a23bedb34fc6e5d53005", "pack11.e0073b7d.bin": "35f8747e61849f03d9b68647930f92d0926e60915d4fb00f1e5f0e031ff6e1fb", "pack12.1d6edb08.bin": "239b5aa3a17e7f21303092085d7668b931149225f7c603ad19cddb96f1d90c7b", "pack13.cfffe2fb.bin": "0ca9e129c4321e05cec0d8b0e90770ec7e7d09e68a7a52906d8c48f820371a1c", "pack14.40a1313e.bin": "1ef197d71ef16572be6c4d1da909d7b1ba4bfba3856c5d72b34ec2790bd5df2f", "pack15.b3b18db2.bin": "ff88c42222b44b63ebc44ad6b8396d6eb12819138017a5c0eaabb9e2a819d0c5", "pack16.bbdfb437.bin": "1129837db51cdb74f05e19f01ba4e5a33e453ec00a1b38d6fcd34feac2f444f9", "pack17.6e3bb314.bin": "cc2d36ccbe7924515b0821514eea1bb40ed603c9de1ce35d5ff4a8d3141c37cf"}
HASH.update({BASE+'shaders/'+name:h for name,h in PACKS.items()})
PICKER = """
import AppKit
import UniformTypeIdentifiers
let app = NSApplication.shared
app.setActivationPolicy(.regular)
let panel = NSOpenPanel()
panel.title = "M2 Port Kit"
panel.message = "Select your own game ZIP for web build 8b0b5899ed."
panel.allowedContentTypes = [.zip]
panel.allowsMultipleSelection = false
panel.canChooseDirectories = false
app.activate(ignoringOtherApps: true)
if panel.runModal() == .OK, let url = panel.url {
    print(url.path, terminator: "")
}
"""
def require(ok, message):
    if not ok: raise ValueError(message)
def run(*args, **kw):
    return subprocess.run(args, check=True, **kw)
def pick():
    result=run('xcrun','swift','-',input=PICKER,text=True,stdout=subprocess.PIPE)
    if not result.stdout: raise SystemExit('Cancelled. No app created.')
    return Path(result.stdout)
def inspect_zip(z):
    roots=[i.filename[:-len(ENGINE)] for i in z.infolist()
           if i.filename==ENGINE or i.filename.endswith('/'+ENGINE)]
    require(len(roots)==1,'Choose one ZIP containing web build 8b0b5899ed with data/ and b/.')
    prefix=roots[0]
    info={}
    for entry in z.infolist():
        if not entry.filename.startswith(prefix) or entry.is_dir(): continue
        name=entry.filename[len(prefix):]
        require(name not in info,'Duplicate ZIP entry.')
        info[name]=entry
    for name in HASH:
        require(name in info and 0<info[name].file_size<=128*1024**2,'Missing or invalid '+name)
    m=z.read(info['data/manifest.json'])
    require(hashlib.sha256(m).hexdigest()==HASH['data/manifest.json'],'Unsupported data manifest.')
    selected=dict.fromkeys(HASH)
    for path,size,*_ in json.loads(m)['files']:
        if path.startswith('common/non_final/www/'): continue
        name='data/'+path
        require(name in info and info[name].file_size==size,'Missing or wrong size: '+name)
        selected[name]=None
    for name in selected:
        entry=info[name]
        require(not stat.S_ISLNK(entry.external_attr>>16) and not entry.flag_bits&1 and
                not set(name.split('/')) & {'','.','..'} and '\\' not in name,'Invalid file: '+name)
    return [info[name] for name in selected],prefix
def extract(z,root):
    items,prefix=inspect_zip(z)
    total=sum(i.file_size for i in items)
    require(shutil.disk_usage(root).free>=total+(16<<30),'Free about 40 GiB on the home volume first.')
    done=0
    for entry in items:
        name=entry.filename[len(prefix):]
        dst=root/name
        dst.parent.mkdir(parents=True,exist_ok=True)
        digest=hashlib.sha256() if name in HASH else None
        with z.open(entry) as stream, dst.open('xb') as sink:
            while True:
                block=stream.read(1024**2)
                if not block: break
                sink.write(block)
                if digest: digest.update(block)
        if digest: require(digest.hexdigest()==HASH[name],'Version mismatch: '+name)
        if (done+entry.file_size)*10//total!=done*10//total:
            print('Checked and unpacked %d%%'%((done+entry.file_size)*100//total), flush=True)
        done+=entry.file_size
    print(len(items),'required files verified. ZIP unchanged.',flush=True)
def source(src):
    run('git','init','-q',src)
    run('git','fetch','--depth=1',URL,REV,cwd=src)
    run('git','checkout','-q','--detach',REV,cwd=src)
    run('git','apply','-',input=PATCH.encode(),cwd=src)
def finish(src,mirror,dest):
    project=src/'app'
    app=project/'Build/Mac/Build/Products/Release-maccatalyst/PlayGTA5Native.app'
    kit=app/'Contents/Resources/KitFiles'
    kit.mkdir()
    (mirror/'data').rename(kit/'data')
    shutil.copyfile(src/'LICENSE',kit/'Port-LICENSE.txt')
    print('Signing your local app and verifying the installation…',flush=True)
    run('codesign','--force','--sign','-','--entitlements',project/'App/Mac.entitlements',app)
    run('codesign','--verify','--strict',app)
    require(not os.path.lexists(dest),'Existing application left untouched.')
    app.rename(dest)
    print('Installed',dest)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zip',type=Path,nargs='?')
    parser.add_argument('--check',action='store_true',help='verify archive contents without building or installing')
    args=parser.parse_args()
    os.environ['PATH']='/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin:'+os.environ.get('PATH','')
    require(platform.system()=='Darwin' and platform.machine()=='arm64','Run in native Terminal on Apple Silicon.')
    dest=Path.home()/'Applications'/'M2 Sustained.app'
    parent=Path(tempfile.gettempdir()) if args.check else dest.parent
    if not args.check:
        require(not os.path.lexists(dest),'Already installed at '+str(dest)+'. No files changed.')
        run('xcodebuild','-version')
        run('xcrun','-sdk','macosx','-f','metal')
        missing=[name for name in ('cmake','xcodegen') if not shutil.which(name)]
        require(not missing,'Install the missing tools first, e.g. brew install '+' '.join(missing))
    archive=(args.zip or pick()).expanduser().resolve()
    print('Checking',archive,flush=True)
    parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.m2kit-',dir=parent) as tmp:
        root=Path(tmp)
        mirror=root/'input'
        mirror.mkdir()
        with zipfile.ZipFile(archive) as z: extract(z,mirror)
        if args.check:return
        src=root/'source'
        print('Getting pinned port source and applying Sustained settings…',flush=True)
        source(src)
        project=src/'app'
        run('/usr/bin/python3','Scripts/check_game_files.py','--mirror',mirror,cwd=project)
        print('Building locally. This can take a while. Leave Terminal open.',flush=True)
        env=dict(os.environ,PG_NO_STATS='1',MAC_JOBS='4')
        log=Path.home()/'Library/Logs'
        log.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w',prefix='M2PortKit-',suffix='.log',dir=log,delete=False) as fh:
            print('Build log',fh.name,flush=True)
            for cmd in [('/usr/bin/python3','-u','Scripts/prepare.py','--mirror',mirror),('sh','Scripts/build_mac.sh')]:
                run(*cmd,cwd=project,env=env,stdout=fh,stderr=subprocess.STDOUT)
        finish(src,mirror,dest)
    print('Open M2 Sustained from your home Applications folder and click Play.')

LICENSE = 'MIT License\n\nCopyright (c) 2026 GTA V iOS port contributors\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software and associated documentation files (the "Software"), to deal\nin the Software without restriction, including without limitation the rights\nto use, copy, modify, merge, publish, distribute, sublicense, and/or sell\ncopies of the Software, and to permit persons to whom the Software is\nfurnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in all\ncopies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\nIMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\nFITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\nAUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\nLIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\nOUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE\nSOFTWARE.\n\nThis license covers only the code written for this project. It does not cover,\nand this repository does not contain, any Rockstar Games or Take-Two Interactive\ncode, data or assets, nor the third-party files fetched or patched at build time.\n'
PATCH = r'''--- a/app/App/AppDelegate.swift
+++ b/app/App/AppDelegate.swift
@@ -4,9 +4,25 @@
 /// use the scene lifecycle or it stops at launch (GTA-171). Info.plist's UIApplicationSceneManifest names the scenes.
 @main
 final class AppDelegate: UIResponder, UIApplicationDelegate {
+    func applicationWillTerminate(_ application: UIApplication) {
+        PGShutdownGraphics()
+    }
     func application(_ application: UIApplication, didFinishLaunchingWithOptions options: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
         // The Lite build (PGLiteMode in Info.plist, build_ipa.sh --lite): the engine and renderer read PG_LITE.
         if Theme.isLite && getenv("PG_LITE") == nil { setenv("PG_LITE", "1", 1) }
+        // Seed defaults once. Later edits, including resets, belong to the player.
+        let prefs = UserDefaults.standard
+        if !prefs.bool(forKey: "m2KitSeeded") {
+            let profile: [String: Any] = [
+                "graphicsPreset": 2, "renderHeight": 1080, "matchScreenShape": true,
+                "frameRateCap": 0, "sharperUpscaling": true, "adaptiveM2": true,
+                "edgeAA": true, "m2GPUStrips": true, "gameMode": 1,
+                "graphicsOverrides": ["textureQuality":"2", "shadowQuality":"1",
+                    "reflectionQuality":"1", "grassQuality":"1", "particleQuality":"1", "cityDensity":"0.4"]
+            ]
+            for (key, value) in profile where prefs.object(forKey:key) == nil { prefs.set(value, forKey:key) }
+            prefs.set(true, forKey:"m2KitSeeded")
+        }
         GameSettings.applyExperimentalSwitches()
         // Test (GTA-77): PG_TEST_COLD_SHADERS=1 deletes the system's compiled-shader cache for this app first (every
         // "com.apple.metal" folder in Library/Caches, two levels deep), so the launch compiles every pipeline again, as
--- a/app/App/GameFolder.swift
+++ b/app/App/GameFolder.swift
@@ -41,9 +41,17 @@
         #endif
     }()
 
-    static var isChosen: Bool { inAppFolder || UserDefaults.standard.data(forKey: bookmarkKey) != nil }
+    // Bundled read-only data needs no sandbox bookmark. An explicit folder still takes precedence.
+    private static var kitFiles: URL? {
+        guard !inAppFolder, UserDefaults.standard.data(forKey: bookmarkKey) == nil,
+              let dir = Bundle.main.resourceURL?.appendingPathComponent("KitFiles/data", isDirectory: true),
+              FileManager.default.fileExists(atPath: dir.appendingPathComponent("manifest.json").path)
+        else { return nil }
+        return dir
+    }
+    static var isChosen: Bool { kitFiles != nil || inAppFolder || UserDefaults.standard.data(forKey: bookmarkKey) != nil }
     static var inAppFolder: Bool { UserDefaults.standard.bool(forKey: inAppKey) }
-    static var name: String { UserDefaults.standard.string(forKey: nameKey) ?? "folder" }
+    static var name: String { kitFiles != nil ? "M2 Sustained" : UserDefaults.standard.string(forKey: nameKey) ?? "folder" }
     static var appFolder: URL { FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0] }
 
     static func clear() {
@@ -176,6 +184,7 @@
 
     /// The chosen game's data/ folder, with access granted for the rest of this launch.
     static func open() -> URL? {
+        if let files = kitFiles { return files }
         let subpath = UserDefaults.standard.string(forKey: subpathKey) ?? ""
         if inAppFolder {
             let data = subpath.isEmpty ? appFolder : appFolder.appendingPathComponent(subpath)
--- a/app/App/GameSettings.swift
+++ b/app/App/GameSettings.swift
@@ -230,6 +230,18 @@
     var steadyWhenHot: Bool {
         get { defaults.bool(forKey: "steadyWhenHot") }
         set { defaults.set(newValue, forKey: "steadyWhenHot") }
+    }
+    var adaptiveM2: Bool {
+        get { (defaults.object(forKey: "adaptiveM2") as? Bool) ?? true }
+        set { defaults.set(newValue, forKey: "adaptiveM2") }
+    }
+    var gpuStrips: Bool {
+        get { (defaults.object(forKey: "m2GPUStrips") as? Bool) ?? true }
+        set { defaults.set(newValue, forKey: "m2GPUStrips"); PGSetGPUStrips(newValue ? 1 : 0) }
+    }
+    var edgeAA: Bool {
+        get { (defaults.object(forKey: "edgeAA") as? Bool) ?? true }
+        set { defaults.set(newValue, forKey: "edgeAA"); PGSetEdgeAA(newValue ? 1 : 0) }
     }
     /// Graphics › Sharper upscaling (MetalFX), off by default: it costs some GPU time.
     var sharperUpscaling: Bool {
--- a/app/App/GraphicsOptions.swift
+++ b/app/App/GraphicsOptions.swift
@@ -280,6 +280,8 @@
             }
         }
         PGSetMemoryCap(Int32(settings.memoryCapMB))
+        PGSetGPUStrips(settings.gpuStrips ? 1 : 0)
+        PGSetEdgeAA(settings.edgeAA ? 1 : 0)
         PGSetSharperUpscaling(settings.sharperUpscaling ? 1 : 0)
         PGSetPresentInterval(GameSettings.presentInterval(settings.frameRateCap))
         var pointers = options.map { strdup($0) }
--- a/app/App/NativePortViewController.swift
+++ b/app/App/NativePortViewController.swift
@@ -201,6 +201,42 @@
     private var lastCPU: (cpu: Double, wall: Double)?
     private var thermalFrameLimit: Int32 = -1
     private var thermalPresentInterval = 0.0
+    private var sustain = PGSustained(pct: 100, stressed: 0, recovered: 0)
+    private var temperatureText = ""
+    private var sensorsUnavailable = false
+    private var readingSensors = false
+    private var lastGPUms = 0.0
+    private var lastBusyCores = 0.0
+    private func sampleTemperatures() {
+        guard !readingSensors, !sensorsUnavailable else { return }
+        readingSensors = true
+        DispatchQueue.global(qos: .utility).async { [weak self] in
+            var cpu: Float = 0, gpu: Float = 0
+            let status = PGReadChipTemperature(&cpu, &gpu)
+            let labels = [(cpu,"CPU"),(gpu,"GPU")].compactMap { value, name in
+                value > 0 ? String(format: "%@ %.1f°C", name, value) : nil
+            }.joined(separator: " · ")
+            DispatchQueue.main.async {
+                guard let self else { return }
+                self.readingSensors = false
+                self.sensorsUnavailable = status < 0
+                self.temperatureText = labels
+                self.appendLog(labels.isEmpty ? "Sensors: chip temperatures unavailable (status \(status)), using macOS thermal state." : "Sensors: hottest reported core · " + labels)
+            }
+        }
+    }
+    private func adaptOutput(_ fps: Double) {
+        guard ProcessInfo.processInfo.environment["PG_BENCHMARK"] == nil else { return }
+        let settings = GameSettings.shared
+        let active = settings.adaptiveM2 && settings.sharperUpscaling && settings.frameRateCap != 30
+        let prior = sustain.pct
+        let thermal = Int32(ProcessInfo.processInfo.thermalState.rawValue)
+        let pct = PGUpdateScale(&sustain, active ? 1 : 0, thermal, fps, lastGPUms, lastBusyCores)
+        if pct != prior {
+            PGSetOutputPercent(pct)
+            appendLog("Adaptive performance: MetalFX output \(pct)% per axis, render resolution unchanged.")
+        }
+    }
 
     /// A hot phone runs slower (iOS lowers the chip's speed), so uncapped frame rates swing between
     /// 60 and 15 within minutes; a player's log went "serious" 30 s in. With "Steady frame rate when
@@ -214,7 +250,11 @@
             let chosen = GameSettings.engineFrameLimit(cap)
             let state = ProcessInfo.processInfo.thermalState
             var limit = chosen
-            if GameSettings.shared.steadyWhenHot {
+            if GameSettings.shared.adaptiveM2 && cap == 0 { limit = 1 }
+            if !GameSettings.shared.adaptiveM2 || state == .serious || state == .critical {
+                adaptOutput(0)
+            }
+            if GameSettings.shared.steadyWhenHot || GameSettings.shared.adaptiveM2 {
                 if state == .fair, cap == 0 { limit = 1 }
                 if state == .serious || state == .critical { limit = 2 }
             }
@@ -283,6 +323,10 @@
         var shown = 0.0, fastGap = 0.0, medianGap = 0.0, notShown: UInt32 = 0
         PGShownFrameStats(&shown, &fastGap, &medianGap, &notShown)
         let now = CACurrentMediaTime()
+        if UIApplication.shared.applicationState == .active, presentedViewController == nil,
+           let ready = worldReadyAt, now-ready > 15, now-displayLinkSince < 15 {
+            adaptOutput(shown)
+        }
         let calls = Double(displayLinkCalls) / max(0.001, now - displayLinkSince)
         displayLinkCalls = 0; displayLinkSince = now
         let touched = now - GameWindow.lastTouch < 10
@@ -1787,6 +1831,9 @@
         let wall = CACurrentMediaTime()
         let cores = lastCPU.map { (cpu - $0.cpu) / max(0.001, wall - $0.wall) } ?? 0
         lastCPU = (cpu, wall)
+        lastGPUms = gpuMS
+        lastBusyCores = cores
+        sampleTemperatures()
         // Which mission and where (GTA-106), so a report can be replayed at the same moment in the simulator.
         var name = [CChar](repeating: 0, count: 64), position: (Float, Float, Float) = (0, 0, 0), replay: Int32 = -1
         let story = withUnsafeMutablePointer(to: &position) { $0.withMemoryRebound(to: Float.self, capacity: 3) { PGStoryContext(&name, name.count, $0, &replay) } }
@@ -2153,9 +2200,10 @@
                     lastPowerSample = now
                 }
                 text += powerText
+                if !temperatureText.isEmpty { text += " · " + temperatureText }
             }
             // Room for the longer text (the counter is 68 points wide for the frame rate alone).
-            let width: CGFloat = powerText.isEmpty || text.count < 12 ? (lowMemoryDevice ? 84 : 68) : (lowMemoryDevice ? 250 : 234)
+            let width: CGFloat = text.count < 12 ? (lowMemoryDevice ? 84 : 68) : (temperatureText.isEmpty ? 284 : 460)
             if let constraint = fpsLabel.constraints.first(where: { $0.firstAttribute == .width && $0.secondItem == nil }), constraint.constant != width { constraint.constant = width }
             if lowMemoryDevice {
                 let line = NSMutableAttributedString(attributedString: lowMemoryMark)
--- a/app/App/SettingsViewController.swift
+++ b/app/App/SettingsViewController.swift
@@ -159,7 +159,7 @@
         switch sectionKind(section) {
         // While the game runs, settings that only take effect at the next start are hidden.
         case .mode: return engineRunning ? 0 : importSaveRow + 1
-        case .graphics: return engineRunning ? Self.liveGraphicsRows.count : settings.tier.allowed.count + 7 + GraphicsDetail.all.count
+        case .graphics: return engineRunning ? Self.liveGraphicsRows.count : settings.tier.allowed.count + 10 + GraphicsDetail.all.count
         case .controls: return controlsRows.count
         case .cheats: return engineRunning ? StoryCheats.all.count + storyCheatStart : 0
         case .gyro: return (settings.gyroAim == .off ? 1 : 3) + (settings.tiltSteer == .off ? 1 : 2)
@@ -184,7 +184,7 @@
 
     /// Graphics rows that act during play: resolution, fill the screen, FPS counter, steady when hot,
     /// sharper upscaling (row numbers after the presets). Presets and the frame rate apply at the next start.
-    private static let liveGraphicsRows = [0, 1, 3, 4, 6]
+    private static let liveGraphicsRows = [0, 1, 3, 4, 6, 7, 8, 9]
 
     override func tableView(_ tableView: UITableView, titleForFooterInSection section: Int) -> String? {
         if engineRunning, [.mode, .files].contains(sectionKind(section)) { return nil }
@@ -292,9 +292,28 @@
                     cell.accessoryView = toggle(settings.matchScreenShape, label: AppLanguage.choose("Fill the screen")) { [weak self] in
                         self?.settings.matchScreenShape = $0; self?.resolutionChanged?(); self?.tableView.reloadData()
                     }
-                } else if row >= 7, row - 7 < GraphicsDetail.all.count {
+                } else if row == 7 {
+                    content.text = "Edge smoothing"
+                    content.secondaryText = "Smooth jagged edges before upscaling. May soften fine text."
+                    cell.accessoryView = toggle(settings.edgeAA, label: "Edge smoothing") { [weak self] in
+                        self?.settings.edgeAA = $0
+                    }
+                } else if row == 8 {
+                    content.text = "GPU triangle strips"
+                    content.secondaryText = "Let Metal assemble geometry to reduce CPU work. Turn off if you see streaks or gaps in roads."
+                    cell.accessoryView = toggle(settings.gpuStrips, label: "GPU triangle strips") { [weak self] in
+                        self?.settings.gpuStrips = $0
+                    }
+                } else if row == 9 {
+                    content.text = "Adaptive performance"
+                    content.secondaryText = "Limit unlocked play to 60 FPS and reduce MetalFX output under sustained load. Keeps your render resolution."
+                    cell.accessoryView = toggle(settings.adaptiveM2, label: "Adaptive performance") { [weak self] in
+                        self?.settings.adaptiveM2 = $0
+                        NotificationCenter.default.post(name: ProcessInfo.thermalStateDidChangeNotification, object: nil)
+                    }
+                } else if row >= 10, row - 10 < GraphicsDetail.all.count {
                     // The player's own details over the preset (GTA-84): kept when the preset changes.
-                    let detail = GraphicsDetail.all[row - 7]
+                    let detail = GraphicsDetail.all[row - 10]
                     let presetValue = detail.presetValue(settings.graphicsPreset)
                     let own = settings.graphicsOverrides[detail.option]
                     content.text = detail.title
--- a/app/Scripts/prepare.py
+++ b/app/Scripts/prepare.py
@@ -153,7 +153,7 @@
 shaders = root / 'Build/Inputs/shaders'
 run('python3', 'Scripts/unpack_shaders.py', '--shaders', str((options.mirror / 'b/8b0b5899ed/shaders').resolve()), '--out', str(shaders))
 sdk_args = []
-for sdk in options.sdk or ['iphoneos']:
+for sdk in options.sdk or ['maccatalyst']:
     sdk_args += ['--sdk', sdk]
 run('python3', 'Scripts/build_metal_shaders.py', str(shaders), *sdk_args)
 run('python3', 'Scripts/build_opus.py', *sdk_args)
--- a/app/Source/EngineHost.c
+++ b/app/Source/EngineHost.c
@@ -550,6 +550,7 @@
 // process limit, with the textures counted; if iOS won't reserve this much (no extended-address entitlement),
 // the reservation steps down (the fallback steps where it is mapped).
 void PGSetMemoryCap(int mb) { if (!atomic_load(&started)) memoryCapMB = mb > 0 ? (uint64_t)mb : 0; }
+#include "SustainedPolicy.h"
 static uint64_t pg_engine_memory_mb(void){
  const char *configured=getenv("PG_ENGINE_MEMORY_MB");
  if(configured){long mb=atol(configured);if(mb>=1024&&mb<=8192)return (uint64_t)mb;}
@@ -563,7 +564,11 @@
    limitMB=memoryCapMB;
   }
   processLimitMB=limitMB;
-  if(limitMB>4095+1024)return limitMB-1024<7168?limitMB-1024:7168;
+  uint64_t original=limitMB>5119?(limitMB-1024<7168?limitMB-1024:7168):4095;
+#if TARGET_OS_MACCATALYST
+  if(!memoryCapMB && !getenv("PG_LITE"))return PGM2Reservation(limitMB,original);
+#endif
+  return original;
  }
 #endif
  return 4095;
--- /dev/null
+++ b/app/Source/M2Temperature.h
@@ -0,0 +1,32 @@
+#include <IOKit/IOKitLib.h>
+#include <math.h>
+#include <string.h>
+// AppleSMC read-only temperature requests on M2. Reject unsupported types and idle sensor values.
+typedef struct {
+ uint32_t key; uint8_t version[6]; uint16_t pad; uint8_t limits[16];
+ uint32_t size, type; uint8_t attrs, reserved[3], result, status, operation, align;
+ uint32_t data; uint8_t bytes[32];
+} PGSMC;
+_Static_assert(sizeof(PGSMC)==80, "SMC layout");
+static float readDegrees(io_connect_t c,const char *key){
+ PGSMC in={0}, out={0}; size_t n=sizeof out;
+ in.key=((uint32_t)key[0]<<24)|(key[1]<<16)|(key[2]<<8)|key[3]; in.operation=9;
+ if(IOConnectCallStructMethod(c,2,&in,sizeof in,&out,&n)||n!=sizeof out||out.result||out.size!=4||out.type!=0x666c7420)return 0;
+ in.size=4;in.operation=5;memset(&out,0,sizeof out);
+ if(IOConnectCallStructMethod(c,2,&in,sizeof in,&out,&n)||n!=sizeof out||out.result)return 0;
+ float temp; memcpy(&temp,out.bytes,4);return isfinite(temp)&&temp>=12&&temp<125?temp:0;
+}
+static int sampleM2(float *cpu,float *gpu){
+ *cpu=*gpu=0;
+ io_service_t s=IOServiceGetMatchingService(0,IOServiceMatching("AppleSMC"));
+ if(!s)return -1;
+ io_connect_t c=0; kern_return_t k=IOServiceOpen(s,mach_task_self(),0,&c);IOObjectRelease(s);
+ if(k||!c)return -2;
+ const char *keys[]={"Tp1h","Tp1t","Tp1p","Tp1l","Tp01","Tp05","Tp09","Tp0D","Tg0f","Tg0j"};
+ for(unsigned i=0;i<10;i++){
+  float v=readDegrees(c,keys[i]);float *target=i<8?cpu:gpu;
+  if(v>*target)*target=v;
+ }
+ IOServiceClose(c);
+ return (*cpu>0||*gpu>0)?1:0;
+}
--- a/app/Source/MetalRenderer/MRInternal.h
+++ b/app/Source/MetalRenderer/MRInternal.h
@@ -52,7 +52,7 @@
 struct ShaderInfo {
 	std::string hash, label;
 	uint8_t stage = 0;		// 0 vs, 1 ps, 2 cs
-	std::vector<ResBinding> res;
+	std::vector<ResBinding> res, depthBindings, samplerBindings;
 	std::vector<uint32_t> inputs, outputs;
 	uint32_t wg[3] = {1, 1, 1};
 	std::vector<uint32_t> wgMem;
--- a/app/Source/MetalRenderer/MRRenderer.mm
+++ b/app/Source/MetalRenderer/MRRenderer.mm
@@ -225,6 +225,9 @@
 static std::atomic<uint64_t> presentedFrames{0};
 
 struct Renderer {
+    // Cache lifetime follows the engine, including when macOS finalizes C++ statics on quit.
+    std::unordered_map<uint32_t,uint32_t> meshWrites;
+    std::unordered_set<uint64_t> pedChecks;
 	uint8_t *mem = nullptr;
 	uint64_t memSize = 0, ring = 0;
 	uint32_t ringSize = 0;
@@ -296,7 +299,9 @@
 	id<MTLBuffer> zeroBuffer;
 	std::unordered_map<uint32_t, id<MTLTexture>> dummyTextures;
 	id<MTLSamplerState> dummySampler, dummyCompare;
-	id<MTLRenderPipelineState> blitPipe, capturePipe;
+	id<MTLRenderPipelineState> blitPipe, capturePipe, aaPipe;
+    id<MTLTexture> aaOutput;
+    bool aaFailed = false;
 	id<MTLDepthStencilState> noDepth;
 
 	// game shader objects by program (the first object created for each), for program substitutions
@@ -323,6 +328,19 @@
 };
 
 static Renderer *R;
+static std::atomic<bool> stopRequested{false}, rendererRunning{false};
+static std::atomic<int> outputPct{100};
+extern "C" void PGSetOutputPercent(int pct) {
+    outputPct.store(pct==85 || pct==75 ? pct : 100);
+}
+// Called on termination only, never on an app switch. Wait for the renderer and its queue
+// before global destruction, with a timeout for a stalled driver or an unavailable drawable.
+extern "C" void PGShutdownGraphics(void) {
+    if (!rendererRunning.load()) return;
+    stopRequested.store(true);
+    PGGraphicsNotify(R->ring);
+    for (int i=0; i<900 && rendererRunning.load(); ++i) usleep(1000);
+}
 
 // ---- debug trace (simulator only, env PG_MR_TRACE=<seconds after the world is shown>) ---------------------------------
 // Writes every command of one frame (draws with their shaders, targets, states and textures; clears, copies) to
@@ -457,8 +475,17 @@
 	Renderer *r = R;
 	[cb addCompletedHandler:^(id<MTLCommandBuffer> done) {
 		if (done.status == MTLCommandBufferStatusError) logOnce("cmderr" + std::to_string(done.error.code), "Metal renderer: command buffer failed: %s", done.error.localizedDescription.UTF8String);
-		double gpu = done.GPUEndTime - done.GPUStartTime;
-		if (gpu > 0 && gpu < 1) { gGPUMicros += (uint64_t)(gpu * 1e6); gGPUFrames++; }
+		// Count non-overlapping command intervals on this queue, and one denominator
+        // per completed frame. This estimates GPU time, not electrical power.
+        static std::atomic<uint64_t> lastEnd{0};
+        const double begin = done.GPUStartTime, end = done.GPUEndTime;
+        if (begin > 0 && end > begin && end - begin < 1) {
+            const auto until = (uint64_t)(end * 1e6);
+            uint64_t previous = lastEnd.load(std::memory_order_relaxed);
+            while (previous < until && !lastEnd.compare_exchange_weak(previous, until, std::memory_order_relaxed)) {}
+            if (previous < until) gGPUMicros += until - std::max(previous, (uint64_t)(begin * 1e6));
+        }
+        if (reason == CPresent) gGPUFrames++;
 		for (auto &f : *callbacks) f();
 		delete callbacks;
 		uint64_t prev = r->completed.load();
@@ -474,7 +501,7 @@
 	R->commitReasons[reason]++;
 }
 static void waitSerial(uint64_t s) {
-	while (R->completed.load() < s) dispatch_semaphore_wait(R->completion, dispatch_time(DISPATCH_TIME_NOW, 2 * NSEC_PER_MSEC));
+	while (!stopRequested.load() && R->completed.load() < s) dispatch_semaphore_wait(R->completion, dispatch_time(DISPATCH_TIME_NOW, 2 * NSEC_PER_MSEC));
 }
 static inline bool inFlight(uint64_t lastUse) { return lastUse > R->completed.load(std::memory_order_relaxed); }
 static uint64_t currentSerial() { return R->serial; }
@@ -552,10 +579,15 @@
 // roads drawn as large rectangles (GTA-77, iPhone 14) and ground turning see-through (GTA-208); neither showed in the
 // simulator or on a Mac. Both fixes are on by default; PG_STRIP_LISTS_OLD=1 draws strips as strips again and
 // PG_NAN_CLAMP_OLD=1 writes what the shader computed. PG_NAN_CLAMP=all (test) cleans every float target.
+// Only choose a new path on frame boundaries, including live UI changes.
+static std::atomic<bool> gRequestedGPUStrips{false};
+static bool gUseGPUStrips = false;
+extern "C" void PGSetGPUStrips(int on) { gRequestedGPUStrips.store(on != 0); }
 static std::atomic<int> gStripLists{1};		// 1: triangle strips go to the GPU as indexed triangle lists
 static std::atomic<int> gNanClamp{1};		// 0 off, 1 RG11B10/RGB9E5 targets, 2 every float target, 3 = 1 + float targets up to 256x256
 static int gLaunchStripLists = 1, gLaunchNanClamp = 1;		// what the environment chose; test shots go back to it
 static struct FixStats {
+	uint64_t directStrips = 0, directVertices = 0;
 	uint64_t stripDraws = 0, stripIndexed = 0, stripInstanced = 0, stripIndirect = 0, asList = 0, keptStrips = 0;
 	uint64_t stripTris = 0, listTris = 0, degenerate = 0, restarts = 0, converts = 0, dynamicConverts = 0, hits = 0;
 	double convertMs = 0;
@@ -732,7 +764,12 @@
 	d.lodMinClamp = minLod; d.lodMaxClamp = std::max(minLod, maxLod);
 	if (filter & 0x80) d.compareFunction = w[6] >= 1 && w[6] <= 8 ? (MTLCompareFunction)(w[6] - 1) : MTLCompareFunctionAlways;
 	if (aniso) { d.magFilter = d.minFilter = MTLSamplerMinMagFilterLinear; d.mipFilter = MTLSamplerMipFilterLinear; d.maxAnisotropy = std::max(1u, std::min(16u, w[5])); }
-	s->sampler = [R->device newSamplerStateWithDescriptor:d];
+	#if TARGET_OS_MACCATALYST
+    // Improve oblique views of repeating mipmapped surfaces. Preserve shadow, point and UI sampling.
+    if ((filter == 0x15 || filter == 0x55) && w[1] == 1 && w[2] == 1 && maxLod > minLod &&
+        !getenv("PG_M2_ORIGINAL_FILTERING") && d.maxAnisotropy < 4) d.maxAnisotropy = 4;
+#endif
+    s->sampler = [R->device newSamplerStateWithDescriptor:d];
 	d.magFilter = d.minFilter = MTLSamplerMinMagFilterNearest; d.maxAnisotropy = 1;
 	s->samplerNearest = [R->device newSamplerStateWithDescriptor:d];
 }
@@ -1159,11 +1196,11 @@
 }
 
 // Times each vertex or index buffer was written (the ped spike check below runs again after a rewrite).
-static std::unordered_map<uint32_t, uint32_t> gMeshWrites;
+
 static void uploadBuffer(const uint32_t *p, bool noOverwrite) {
 	Buffer *b = buffer(p[0]);
 	if (!b) return;
-	if (b->bind & (BIND_VB | BIND_IB)) gMeshWrites[p[0]]++;
+	if (b->bind & (BIND_VB | BIND_IB)) R->meshWrites[p[0]]++;
 	uint32_t offset = p[1], size = p[2];
 	const uint8_t *data = (const uint8_t *)(p + 3);
 	if (b->meshPages) { PGMeshForgetMesh(b->oid, b->meshPage, b->meshPages, 0); b->meshPages = 0; }		// rewritten: the engine's bytes go back first
@@ -1647,8 +1684,7 @@
 	t->lastUse = R->serial;
 }
 static void prepareProxies(ShaderInfo *info, int stage) {
-	for (const ResBinding &b : info->res) {
-		if (b.kind != RDepth) continue;
+	for (const ResBinding &b : info->depthBindings) {
 		View *v = view(R->srv[stage][(b.binding - 32) & 127], OSrv);
 		Texture *t = v && !v->isBuf ? texture(v->res) : nullptr;
 		if (t && t->tex && !t->isDepth && t->samples == 1 && t->dim != 3) refreshDepthProxy(t);
@@ -1760,8 +1796,7 @@
 		}
 		}
 	}
-	for (const ResBinding &b : info->res) {
-		if (b.kind != RSampler) continue;
+	for (const ResBinding &b : info->samplerBindings) {
 		uint32_t slot = (b.binding - 16) & 15;
 		State *s = state(R->smp[stage][slot]);
 		id<MTLSamplerState> st = nil;
@@ -2044,8 +2079,8 @@
 	if (!vb || !vb->buf || !ib || !ib->buf || !v.stride) return;
 	const uint32_t count = p[1], start = p[3];
 	const int32_t baseVertex = (int32_t)p[4];
-	static std::unordered_set<uint64_t> checked;
-	uint64_t key = fnv(fnv(fnv(fnv(fnv(fnv(1469598103934665603ull, v.buf), gMeshWrites[v.buf]), R->ib.buf), gMeshWrites[R->ib.buf]), R->ib.offset + (uint64_t)start * (R->ib.fmt == 57 ? 2 : 4)), count);
+	auto &checked = R->pedChecks;
+	uint64_t key = fnv(fnv(fnv(fnv(fnv(fnv(1469598103934665603ull, v.buf), R->meshWrites[v.buf]), R->ib.buf), R->meshWrites[R->ib.buf]), R->ib.offset + (uint64_t)start * (R->ib.fmt == 57 ? 2 : 4)), count);
 	key = fnv(fnv(key, (uint32_t)baseVertex), v.offset);
 	if (checked.size() > 200000) checked.clear();
 	if (!checked.insert(key).second) return;
@@ -2159,7 +2194,7 @@
 		return true;
 	}
 	if (ib->bind & BIND_UAV) return false;		// the GPU may write it: the CPU copy can't be trusted
-	const uint32_t ibId = R->ib.buf, version = gMeshWrites[ibId];
+	const uint32_t ibId = R->ib.buf, version = R->meshWrites[ibId];
 	const uint64_t at = (uint64_t)R->ib.offset + (uint64_t)start * isz;
 	const uint64_t key = fnv(fnv(fnv(fnv(1469598103934665603ull, ibId), at), count), isz);
 	const bool dynamic = gStripDynamic.count(ibId) != 0;
@@ -2374,7 +2409,12 @@
 		if (!dCount || !dInst) { drawOutcome = "SKIP-clamp"; R->skipped++; R->skipReasons[4]++; return; }
 	}
 	if (!dCount || !dInst) return;
-	if (strip && gStripLists.load(std::memory_order_relaxed)) {
+	// Use Metal's native primitive assembly for simple strips, after the buffer bounds checks.
+    // Keep the original fixes for indexed, instanced and diagnostic draws.
+    const bool direct = strip && gUseGPUStrips && !indexed && inst == 1 && dCount >= 3 &&
+                        !gCensusOn.load(std::memory_order_relaxed);
+    if (direct) { ++gFix.directStrips; gFix.directVertices += dCount; }
+    if (strip && !direct && gStripLists.load(std::memory_order_relaxed)) {
 		if (drawStripAsList(indexed, ib, isz, start, dCount, dInst, baseVertex, foldV, vFirst, iFirst, lay)) {
 			gFix.asList++; drawOutcome = "ok-list";
 			R->draws++; R->drawsInCmd++;
@@ -2834,38 +2874,68 @@
 
 // Sharper upscaling (GTA-10): instead of the screen stretching the picture, MetalFX's spatial scaler
 // brings it to the screen's own resolution (up to 3 times the render size) with edge-aware sharpening.
+static std::atomic<bool> gEdgeAA{true};
+extern "C" void PGSetEdgeAA(int on) { gEdgeAA.store(on != 0); }
+static id<MTLTexture> smoothEdges(id<MTLTexture> src) {
+    if (!gEdgeAA.load() || !R->aaPipe || R->aaFailed || src.textureType != MTLTextureType2D) return src;
+    if (!R->aaOutput || R->aaOutput.width != src.width || R->aaOutput.height != src.height) {
+        auto td = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatBGRA8Unorm width:src.width height:src.height mipmapped:NO];
+        td.storageMode = MTLStorageModePrivate;
+        td.usage = MTLTextureUsageRenderTarget | MTLTextureUsageShaderRead;
+        R->aaOutput = [R->device newTextureWithDescriptor:td];
+        if (!R->aaOutput) { R->aaFailed = true; pg_log("Edge smoothing unavailable: texture allocation failed."); return src; }
+        logf("Edge smoothing: active at %ux%u before scaling.", (unsigned)src.width, (unsigned)src.height);
+    }
+    auto rp = [MTLRenderPassDescriptor renderPassDescriptor];
+    rp.colorAttachments[0].texture = R->aaOutput;
+    rp.colorAttachments[0].loadAction = MTLLoadActionDontCare;
+    rp.colorAttachments[0].storeAction = MTLStoreActionStore;
+    id<MTLRenderCommandEncoder> enc = [commandBuffer() renderCommandEncoderWithDescriptor:rp];
+    if (!enc) return src;
+    [enc setRenderPipelineState:R->aaPipe];
+    [enc setFragmentTexture:src atIndex:0];
+    [enc drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
+    [enc endEncoding];
+    return R->aaOutput;
+}
 static std::atomic<bool> gUpscale{false};
 extern "C" void PGMetalRendererSetUpscaling(int on) { gUpscale.store(on != 0); }
 extern "C" void PGMetalRendererSetPresentInterval(double seconds) { gPresentInterval.store(seconds > 0 && seconds < 1 ? seconds : 0); }
 #if PG_METALFX
 static struct { id<MTLFXSpatialScaler> scaler; id<MTLTexture> out; uint32_t inW, inH, outW, outH; MTLPixelFormat format; bool unsupported; } FX;
-static id<MTLTexture> upscaled(Texture *t) {
+static id<MTLTexture> upscaled(id<MTLTexture> src) {
 	if (!gUpscale.load() || FX.unsupported || !R->layer) return nil;
 	if (![MTLFXSpatialScalerDescriptor supportsDevice:R->device]) { FX.unsupported = true; pg_log("Sharper upscaling: MetalFX isn't available on this device."); return nil; }
+	uint32_t inW = (uint32_t)src.width, inH = (uint32_t)src.height;
 	CGSize screen = R->layer.bounds.size; CGFloat scale = R->layer.contentsScale;
-	uint32_t outW = (uint32_t)std::min<double>(screen.width * scale, t->width * 3.0), outH = (uint32_t)std::min<double>(screen.height * scale, t->height * 3.0);
-	if (outW < t->width * 1.05 || outH < t->height * 1.05) return nil;		// the picture is already about screen size
-	if (!FX.scaler || FX.inW != t->width || FX.inH != t->height || FX.outW != outW || FX.outH != outH || FX.format != t->tex.pixelFormat) {
+	uint32_t outW = (uint32_t)std::min<double>(screen.width * scale, inW * 3.0), outH = (uint32_t)std::min<double>(screen.height * scale, inH * 3.0);
+	const int pct = outputPct.load(std::memory_order_relaxed);
+    if (pct < 100) {
+        outW = (outW * pct / 100u) & ~1u;
+        outH = (outH * pct / 100u) & ~1u;
+    }
+    if (outW < inW * 1.05 || outH < inH * 1.05) return nil;		// the picture is already about screen size
+	if (!FX.scaler || FX.inW != inW || FX.inH != inH || FX.outW != outW || FX.outH != outH || FX.format != src.pixelFormat) {
 		MTLFXSpatialScalerDescriptor *d = [MTLFXSpatialScalerDescriptor new];
-		d.inputWidth = t->width; d.inputHeight = t->height; d.outputWidth = outW; d.outputHeight = outH;
-		d.colorTextureFormat = t->tex.pixelFormat; d.outputTextureFormat = t->tex.pixelFormat;
+		d.inputWidth = inW; d.inputHeight = inH; d.outputWidth = outW; d.outputHeight = outH;
+		d.colorTextureFormat = src.pixelFormat; d.outputTextureFormat = src.pixelFormat;
 		d.colorProcessingMode = MTLFXSpatialScalerColorProcessingModePerceptual;
 		FX.scaler = [d newSpatialScalerWithDevice:R->device];
-		MTLTextureDescriptor *td = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:t->tex.pixelFormat width:outW height:outH mipmapped:NO];
+		MTLTextureDescriptor *td = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:src.pixelFormat width:outW height:outH mipmapped:NO];
 		td.storageMode = MTLStorageModePrivate;
 		td.usage = (FX.scaler ? FX.scaler.outputTextureUsage : 0) | MTLTextureUsageShaderRead;
 		FX.out = FX.scaler ? [R->device newTextureWithDescriptor:td] : nil;
-		FX.inW = t->width; FX.inH = t->height; FX.outW = outW; FX.outH = outH; FX.format = t->tex.pixelFormat;
-		if (!FX.scaler || !FX.out) { FX.unsupported = true; FX.scaler = nil; FX.out = nil; logf("Sharper upscaling: MetalFX couldn't scale format %lu; off.", (unsigned long)t->tex.pixelFormat); return nil; }
-		logf("Sharper upscaling: MetalFX %ux%u to %ux%u.", t->width, t->height, outW, outH);
-	}
-	FX.scaler.colorTexture = t->tex; FX.scaler.outputTexture = FX.out;
-	FX.scaler.inputContentWidth = t->width; FX.scaler.inputContentHeight = t->height;
+		FX.inW = inW; FX.inH = inH; FX.outW = outW; FX.outH = outH; FX.format = src.pixelFormat;
+		if (!FX.scaler || !FX.out) { FX.unsupported = true; FX.scaler = nil; FX.out = nil; logf("Sharper upscaling: MetalFX couldn't scale format %lu; off.", (unsigned long)src.pixelFormat); return nil; }
+		logf("Sharper upscaling: MetalFX %ux%u to %ux%u.", inW, inH, outW, outH);
+	}
+	FX.scaler.colorTexture = src; FX.scaler.outputTexture = FX.out;
+	FX.scaler.inputContentWidth = inW; FX.scaler.inputContentHeight = inH;
 	[FX.scaler encodeToCommandBuffer:commandBuffer()];
 	return FX.out;
 }
 #else
-static id<MTLTexture> upscaled(Texture *) {
+static id<MTLTexture> upscaled(id<MTLTexture>) {
 	static bool told;
 	if (gUpscale.load() && !told) { told = true; pg_log("Sharper upscaling: MetalFX isn't available on this device."); }
 	return nil;
@@ -2929,10 +2999,13 @@
 			{ std::lock_guard<std::mutex> g(R->captureLock); if (R->burstLeft > 0) { R->burstLeft--; char n[160]; snprintf(n, sizeof n, "%s-%03d", R->burstName.c_str(), R->burstIndex++); burst = n; } }
 			if (!burst.empty()) capture(t, burst);
 		}
-		id<MTLTexture> picture = upscaled(t) ?: t->tex;
+		id<MTLTexture> resolved = smoothEdges(t->tex);
+		id<MTLTexture> picture = upscaled(resolved) ?: resolved;
 		CGSize size = CGSizeMake(picture.width, picture.height);
 		if (!CGSizeEqualToSize(R->layer.drawableSize, size)) { R->layer.drawableSize = size; gDrawablePixels = (uint64_t)picture.width * picture.height; }
-		drawable = [R->layer nextDrawable];
+		if (stopRequested.load()) return;
+        drawable = [R->layer nextDrawable];
+        if (stopRequested.load()) return;
 		if (drawable) {
 			MTLRenderPassDescriptor *rp = [MTLRenderPassDescriptor renderPassDescriptor];
 			rp.colorAttachments[0].texture = drawable.texture; rp.colorAttachments[0].loadAction = MTLLoadActionDontCare; rp.colorAttachments[0].storeAction = MTLStoreActionStore;
@@ -2987,7 +3060,14 @@
 			pg_log("WORLD_READY");
 		}
 	}
-	R->pendingAtPresent = R->pendingSkips;
+	#if TARGET_OS_MACCATALYST
+    bool requested = gRequestedGPUStrips.load(std::memory_order_relaxed);
+    if (requested != gUseGPUStrips) {
+        gUseGPUStrips = requested;
+        logf("[metal] Direct GPU triangle strips %s", requested ? "enabled" : "disabled");
+    }
+#endif
+    R->pendingAtPresent = R->pendingSkips;
 	R->pipeWaitMs = 0;
 	// the next frame's ring slot must be idle on the GPU
 	R->frame++;
@@ -3073,7 +3153,7 @@
 	if (o->kind == OQuery) for (auto &pq : R->pendingQueries) if (pq.q == o) pq.q = nullptr;
 	if (o->kind == OShader) { Shader *s = (Shader *)o; auto it = s->info ? R->shaderObjects.find(s->info) : R->shaderObjects.end(); if (it != R->shaderObjects.end() && it->second == oid) R->shaderObjects.erase(it); }
 	if (o->kind == OBuffer || o->kind == OLayout || o->kind == OState || o->kind == OShader) R->pipeDirty = true;
-	if (o->kind == OBuffer) { gMeshWrites.erase(oid); if (!gStripCacheKeys.empty() || !gStripDynamic.empty()) stripForgetBuffer(oid); }
+	if (o->kind == OBuffer) { R->meshWrites.erase(oid); if (!gStripCacheKeys.empty() || !gStripDynamic.empty()) stripForgetBuffer(oid); }
 	if (gTraceHeld > 0) gHeld.erase(oid);
 	R->objs.erase(oid);
 }
@@ -3304,8 +3384,9 @@
 		logf("[metal] packed float targets (GTA-77): %.1f of %.1f passes/frame draw into RG11B10/RGB9E5 (%.1f draws/frame, %.1f compute writes/frame); "
 		     "NaN/infinity clamp %s, %.1f passes/frame cleaned; strips as lists %s",
 		     gFix.packedPasses / fr, gFix.passes / fr, gFix.packedDraws / fr, gFix.packedDispatches / fr,
-		     gNanClamp.load() == 2 ? "on (every float target)" : gNanClamp.load() == 3 ? "on (with small float targets)" : gNanClamp.load() ? "on" : "off", gFix.cleanedPasses / fr, gStripLists.load() ? "on" : "off");
-		gFix = FixStats();
+		     gNanClamp.load() == 2 ? "on (every float target)" : gNanClamp.load() == 3 ? "on (with small float targets)" : gNanClamp.load() ? "on" : "off", gFix.cleanedPasses / fr, !gStripLists.load() ? "off" : gUseGPUStrips ? "indexed and instanced only" : "on");
+		logf("[metal] Direct GPU strips: %.1f draws/frame, %.0f vertices/frame", gFix.directStrips / fr, gFix.directVertices / fr);
+        gFix = FixStats();
 		if (gDrawStats > 0) {
 			std::vector<std::pair<std::string, LabelStat>> list(gLabelStats.begin(), gLabelStats.end());
 			std::sort(list.begin(), list.end(), [](auto &a, auto &b) { return a.second.strips + a.second.packed > b.second.strips + b.second.packed; });
@@ -3379,7 +3460,7 @@
 	hdr[1].store(tail);
 	hdr[2].store(1);
 	uint32_t executed = 0, sinceYield = 0;
-	for (;;) {
+	while (!stopRequested.load()) {
 		@autoreleasepool {
 			uint32_t head = hdr[0].load(std::memory_order_acquire);
 			if (head == tail) {
@@ -3394,11 +3475,11 @@
 				if (hdr[0].load() == tail) PGGraphicsWait(R->ring, tail, (waiting ? 2 : 100) * 1000000ll);
 				R->work.idle += nowMs() - i0;
 				hdr[5].store(0);
-				report();
+				if (!stopRequested.load()) report();
 				continue;
 			}
 			double t0 = nowMs();
-			while (tail != head) {
+			while (tail != head && !stopRequested.load(std::memory_order_relaxed)) {
 				if (tail > R->ringSize - 8 || (tail < head && head - tail < 8)) ringFault(0, 0, tail, head);
 				const uint32_t *base = (const uint32_t *)(R->mem + R->ring + tail);
 				uint32_t op = base[0], n = base[1];
@@ -3423,6 +3504,57 @@
 }
 
 // ---- startup ------------------------------------------------------------------------------------------------------------
+static const char *kEdgeShader = R"MSL(
+#include <metal_stdlib>
+using namespace metal;
+struct V { float4 p [[position]]; };
+constexpr sampler linearClamp(coord::normalized, address::clamp_to_edge, filter::linear);
+inline float brightness(texture2d<float> src, float2 uv) {
+    return dot(src.sample(linearClamp, uv, level(0.0f)).rgb, float3(0.299f,0.587f,0.114f));
+}
+// Resolve staircase edges in source pixels, before spatial upscaling.
+fragment float4 pg_edge_aa(V in [[stage_in]], texture2d<float> src [[texture(0)]]) {
+    float2 stepUV = 1.0f / float2(src.get_width(),src.get_height());
+    float2 uv = in.p.xy * stepUV;
+    float2 x = float2(stepUV.x,0), y = float2(0,stepUV.y);
+    float4 original = src.read(uint2(in.p.xy));
+    float m = dot(original.rgb,float3(0.299f,0.587f,0.114f));
+    float n = brightness(src,uv-y), s = brightness(src,uv+y);
+    float w = brightness(src,uv-x), e = brightness(src,uv+x);
+    float hi = max(m,max(max(n,s),max(w,e)));
+    float lo = min(m,min(min(n,s),min(w,e)));
+    float span = hi-lo;
+    if (span < max(0.035f, hi*0.115f)) return original;
+    float nw = brightness(src,uv-x-y), ne = brightness(src,uv+x-y);
+    float sw = brightness(src,uv-x+y), se = brightness(src,uv+x+y);
+    float h = 2*abs(n+s-2*m) + abs(nw+sw-2*w) + abs(ne+se-2*e);
+    float v = 2*abs(w+e-2*m) + abs(nw+ne-2*n) + abs(sw+se-2*s);
+    bool horizontal = h >= v;
+    float a = horizontal ? n : w, b = horizontal ? s : e;
+    bool negative = abs(a-m) >= abs(b-m);
+    float adjacent = negative ? a : b;
+    float2 normal = (horizontal ? y : x) * (negative ? -1.0f : 1.0f);
+    float2 tangent = horizontal ? x : y;
+    float2 edge = uv + normal*0.5f;
+    float middle = (m+adjacent)*0.5f;
+    float threshold = max(0.001f,abs(m-adjacent)*0.25f);
+    // Search in both directions for the ends of this stair step.
+    float l = 0, r = 0, dl = 0, dr = 0;
+    for (int i=0; i<6; ++i) {
+        float distancePx = float(i+1) + float(max(i-2,0));
+        if (abs(l)<threshold) { dl=distancePx; l=brightness(src,edge-tangent*dl)-middle; }
+        if (abs(r)<threshold) { dr=distancePx; r=brightness(src,edge+tangent*dr)-middle; }
+        if (abs(l)>=threshold && abs(r)>=threshold) break;
+    }
+    float side = dl<dr ? l : r;
+    float shift = side*(m-middle)<0 ? 0.5f-min(dl,dr)/(dl+dr) : 0.0f;
+    float mean = (2*(n+s+w+e)+nw+ne+sw+se)/12;
+    float fine = smoothstep(0.0f,1.0f,abs(mean-m)/span);
+    float amount = max(shift,0.42f*fine*fine);
+    float3 color = src.sample(linearClamp,uv+normal*amount,level(0.0f)).rgb;
+    return float4(color,original.a);
+}
+)MSL";
 static const char *kHelperShaders = R"(
 #include <metal_stdlib>
 using namespace metal;
@@ -3509,6 +3641,12 @@
 	pd.colorAttachments[0].pixelFormat = MTLPixelFormatBGRA8Unorm;
 	R->blitPipe = [R->device newRenderPipelineStateWithDescriptor:pd error:&error];
 	R->capturePipe = R->blitPipe;
+    // Keep the original present path available if edge smoothing cannot compile.
+    NSError *aaError = nil;
+    id<MTLLibrary> aaLib = [R->device newLibraryWithSource:[NSString stringWithUTF8String:kEdgeShader] options:nil error:&aaError];
+    pd.fragmentFunction = [aaLib newFunctionWithName:@"pg_edge_aa"];
+    if (pd.fragmentFunction) R->aaPipe = [R->device newRenderPipelineStateWithDescriptor:pd error:&aaError];
+    if (!R->aaPipe) logf("Edge smoothing unavailable: %s", aaError.localizedDescription.UTF8String ?: "missing shader");
 #if MR_TRACE
 	pd.fragmentFunction = [helpers newFunctionWithName:@"pg_alpha"];
 	T.alphaPipe = [R->device newRenderPipelineStateWithDescriptor:pd error:&error];
@@ -3551,11 +3689,21 @@
 			pg_log("Metal renderer could not start.");
 			auto *hdr = (std::atomic<uint32_t> *)(R->mem + R->ring);
 			hdr[2].store(2);
-			for (;;) { hdr[1].store(hdr[0].load()); PGGraphicsNotify(R->ring + 4); usleep(5000); }
-		}
-	}
-	loop();
-	return nullptr;
+			while (!stopRequested.load()) { hdr[1].store(hdr[0].load()); PGGraphicsNotify(R->ring + 4); usleep(5000); }
+            rendererRunning.store(false);
+            return nullptr;
+		}
+	}
+    loop();
+    @autoreleasepool {
+        endEncoders();
+        if (R->cmd) commit(CFence);
+        id<MTLCommandBuffer> fence = [R->queue commandBuffer];
+        [fence commit];
+        [fence waitUntilCompleted];
+    }
+    rendererRunning.store(false);
+    return nullptr;
 }
 
 }  // namespace mr
@@ -3588,7 +3736,10 @@
 	pthread_attr_set_qos_class_np(&attr, QOS_CLASS_USER_INTERACTIVE, 0);
 	pthread_attr_setstacksize(&attr, 8 << 20);
 	pthread_t thread;
-	pthread_create(&thread, &attr, threadMain, nullptr);
+	atexit(PGShutdownGraphics);
+    rendererRunning.store(true);
+    if (pthread_create(&thread, &attr, threadMain, nullptr)==0) pthread_detach(thread);
+    else {rendererRunning.store(false); pg_log("Metal renderer thread could not start.");}
 	pthread_attr_destroy(&attr);
 	startPeriodicShots();
 }
--- a/app/Source/MetalRenderer/MRShaders.mm
+++ b/app/Source/MetalRenderer/MRShaders.mm
@@ -99,6 +99,9 @@
 			b.compare = [r[5] boolValue];
 			b.size = [r[6] unsignedIntValue];
 			info->res.push_back(b);
+            // Keep the full table for reflection, but avoid two full scans per draw stage.
+            if (b.kind == RDepth) info->depthBindings.push_back(b);
+            if (b.kind == RSampler) info->samplerBindings.push_back(b);
 		}
 		for (NSArray *p in o[@"pairs"]) {		// [sampler binding, texture binding]
 			uint32_t s = [p[0] unsignedIntValue], t = [p[1] unsignedIntValue];
--- a/app/Source/Native-Bridging-Header.h
+++ b/app/Source/Native-Bridging-Header.h
@@ -3,4 +3,5 @@
 #include "NativeAssetPreload.h"
 
 #include "NativeGraphics.h"
+#include "SustainedPolicy.h"
 #include "GameInstallerShim.h"
--- a/app/Source/NativeGraphics.h
+++ b/app/Source/NativeGraphics.h
@@ -20,6 +20,11 @@
 void PGNoteTextureRatio(int64_t gpuBytes, int64_t gameBytes);
 // Settings › Sharper upscaling: MetalFX scales the picture to the screen's resolution (changes live).
 void PGSetSharperUpscaling(int on);
+void PGSetEdgeAA(int on);
+void PGSetGPUStrips(int on);
+void PGShutdownGraphics(void);
+void PGSetOutputPercent(int pct);
+int PGReadChipTemperature(float *cpu, float *gpu);
 // Frame rate 40 (ProMotion screens): each picture stays up at least this long; 0 for the other frame rates.
 void PGSetPresentInterval(double seconds);
 // Pictures that reached the screen since the last call (GTA-200): per second, the fastest 5% and the median gap between
--- a/app/Source/NativePerfCounters.m
+++ b/app/Source/NativePerfCounters.m
@@ -23,6 +23,16 @@
 #include <unistd.h>
 
 extern void pg_log(const char *line);
+#if TARGET_OS_MACCATALYST
+#include "M2Temperature.h"
+#endif
+int PGReadChipTemperature(float *cpu, float *gpu) {
+#if TARGET_OS_MACCATALYST
+ return sampleM2(cpu,gpu);
+#else
+ *cpu=*gpu=0;return -1;
+#endif
+}
 extern uint64_t PGMetalPresentedFrames(void);
 
 // libproc is in every iOS libSystem, but the iPhone SDK has no header for it. PROC_PIDTHREADCOUNTS (xnu
--- a/app/Source/NativeThreads.c
+++ b/app/Source/NativeThreads.c
@@ -32,6 +32,15 @@
 void pg_engine_thread_qos(const char *name) {
   static int map = -1;
   if (map < 0) { const char *v = getenv("PG_QOS_MAP"); map = v && atoi(v) == 1; if (map) pg_log("Engine thread classes: per thread (PG_QOS_MAP=1)."); }
+#if TARGET_OS_MACCATALYST
+  // Prioritize the two frame producers. Leave all streaming and audio workers at their original QoS.
+  if (!map && name && !getenv("PG_ENGINE_QOS") && !getenv("PG_QOS_MAP") &&
+      (!strcmp(name,"gta.engine.main") || !strcmp(name,"[RAGE] RenderThread"))) {
+    int rc=pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE,0);
+    char line[160]; snprintf(line,sizeof line,"Frame scheduling: %s interactive request %s", name,rc?"declined":"accepted");pg_log(line);
+    return;
+  }
+#endif
   if (!map || !name) return;
   static const char *const interactive[] = {"gta.engine.main", "[RAGE] RenderThread"};
   static const char *const utility[] = {"[RAGE] EnumerationThread", "ReplayFileManager", "User Music Scan", "fiWriteAsyncDataWorker", "[StreamingLive]"};
--- /dev/null
+++ b/app/Source/SustainedPolicy.h
@@ -0,0 +1,21 @@
+#pragma once
+#include <stdint.h>
+typedef struct { int pct, stressed, recovered; } PGSustained;
+// One sample every ten seconds. Ignore stalls and pauses, and never change engine resolution.
+static inline int PGUpdateScale(PGSustained *s,int enabled,int thermal,double fps,double gpu,double cores) {
+ if (!enabled) { s->pct=100; s->stressed=s->recovered=0; return 100; }
+ if (!s->pct) s->pct=100;
+ if (thermal>=2) { s->pct=75; s->stressed=s->recovered=0; return 75; }
+ if (fps<20 || gpu<=0 || cores<0.7) { s->stressed=s->recovered=0; return s->pct; }
+ int busy = (thermal==1 && s->pct==100 && gpu>=13) || (fps<55 && gpu>=14);
+ int cool = thermal==0 && fps>=58 && gpu<15.5;
+ s->stressed=busy?s->stressed+1:0;
+ s->recovered=cool?s->recovered+1:0;
+ if(s->stressed>=2){ s->pct=s->pct==100?85:75; s->stressed=0; }
+ if(s->recovered>=4){ s->pct=s->pct==75?85:100; s->recovered=0; }
+ return s->pct;
+}
+static inline uint64_t PGM2Reservation(uint64_t limitMB,uint64_t originalMB){
+ // The 64-bit engine may reserve more *address space*. Physical streaming limits still apply.
+ return limitMB>=4608 && originalMB<4608 ? 4608 : originalMB;
+}
--- a/app/project.yml
+++ b/app/project.yml
@@ -53,6 +53,8 @@
     "OTHER_LDFLAGS[sdk=macosx*]":
       - $(inherited)
       - -larchive
+      - -framework
+      - IOKit
       - -weak_framework
       - MetalFX
     OTHER_CFLAGS:
@@ -104,7 +106,7 @@
       - sdk: libbz2.tbd
     settings:
       base:
-        PRODUCT_BUNDLE_IDENTIFIER: io.github.playgta5ios.app
+        PRODUCT_BUNDLE_IDENTIFIER: local.m2sustained.portkit
         PRODUCT_NAME: PlayGTA5Native
         TARGETED_DEVICE_FAMILY: "1,2"
         # The same app runs on Apple Silicon Macs through Mac Catalyst (GTA-9, Scripts/build_mac.sh).
'''

if __name__=='__main__':
    try: main()
    except (OSError,ValueError,RuntimeError,zipfile.BadZipFile,subprocess.CalledProcessError) as err:
        sys.exit('M2 Port Kit stopped. '+str(err))
    except KeyboardInterrupt:
        sys.exit('Cancelled.')
