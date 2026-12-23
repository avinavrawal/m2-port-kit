![M2 Port Kit • GTA V for macOS • Sustained profile](assets/horizon.svg)

<p align="center"><strong>Apple Silicon</strong> &nbsp; · &nbsp; Mac Catalyst &nbsp; · &nbsp; MetalFX &nbsp; · &nbsp; <strong>0.1 preview</strong></p>

Build a local GTA V app from your own compatible ZIP. M2 Port Kit opens a native file picker, checks the archive, builds the port on your Mac and applies the **Sustained** profile on first launch.

[Install](#install) · [Graphics](#graphics) · [Troubleshooting](#troubleshooting) · [Development](#development)

> [!IMPORTANT]
> Requires web build `8b0b5899ed` in ZIP format. A Windows game folder, a Steam backup or a RAR archive won't work. Use files you have the right to use. The kit contains no game archive, compiled engine or saves.

## Install

You'll need an Apple Silicon Mac, full Xcode with Metal tools, Git, Python 3, CMake, XcodeGen and about **40 GiB free** in addition to your ZIP. Open Xcode once to finish setup. If you use Homebrew, you can install the two extra build tools with `brew install cmake xcodegen`.

**1.** Download [M2PortKit.py](./M2PortKit.py) to Downloads using GitHub's **Download raw file** button.

**2.** In Terminal, run

```sh
/usr/bin/python3 "$HOME/Downloads/M2PortKit.py"
```

**3.** Select your ZIP and leave Terminal open. The installer fetches a pinned port revision and build dependencies over the internet. It prints the build log location before compilation.

**4.** In Finder, press **⇧⌘G**, enter `~/Applications`, open **M2 Sustained** and click **Play**.

<details>
<summary><strong>Already cloned the repo? Prefer to check the archive first?</strong></summary>

From the repository root, run either command. Replace the example ZIP path with your own.

```sh
# Check and temporarily unpack the required files. No app installed.
/usr/bin/python3 M2PortKit.py --check "$HOME/Downloads/GTA5Webport.zip"

# Build and install directly from a path.
/usr/bin/python3 M2PortKit.py "$HOME/Downloads/GTA5Webport.zip"
```

The installer locates the folder containing both `data/manifest.json` and `b/8b0b5899ed/game.wasm` inside the ZIP. It checks the engine, manifest, shader index and shader packs with SHA-256. It checks required data file sizes and ZIP checksums during extraction. The original ZIP stays untouched.

</details>

## Graphics

The Sustained profile targets smooth play on an **M2 MacBook Air with 8 GB unified memory**. You can change the defaults in Settings after installation.

| Setting | First launch |
| --- | --- |
| Render size | 1080 pixels high, width matched to your display |
| Frame pacing | 60 FPS target in gameplay, 30 FPS under serious thermal pressure |
| Image quality | Edge smoothing before MetalFX spatial upscaling |
| Adaptive output | 100%, 85% or 75% per axis, with gradual recovery |
| World | Balanced preset, texture quality 2, city density 0.4 |
| Rendering | GPU triangle strips enabled |

During sustained load the scaler can soften the final image while keeping the internal render resolution fixed. The standalone temperature monitor is separate from this installer.

### What we tested

The original Sustained build averaged **59.95 FPS** across 16 minutes 50 seconds of foreground samples on one M2 Air. That run included menus. It is a baseline for the profile, not a performance guarantee.

The installer passed archive extraction against 5,829 required files, patch application, launcher compilation and signing in a staged install with cached build inputs. A clean-machine installation and an extended gameplay test of the packaged app are still pending.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Missing compiler | Run `xcodebuild -version` and `xcrun -sdk macosx -f metal`. Check Xcode's selected toolchain and components. |
| Version mismatch | Use the supported ZIP. Renaming an archive won't change its contents. |
| Build stopped | Check the latest `~/Library/Logs/M2PortKit-*.log` and your internet connection. Remove personal paths from logs before sharing. |
| App already exists | The installer refuses to overwrite it. Move the existing app to a backup location before reinstalling. |

The app is signed locally and uses its own sandbox under `~/Library/Containers/local.m2sustained.portkit`. It won't import saves from another build automatically. Keep your original ZIP and back up saves before removing an installation. The finished app contains your game files. **Keep it private.**

## Development

[Installer and embedded patch](./M2PortKit.py) · [Archive tests](./tests/test_archive.py) · [Upstream source](https://github.com/dedsec1911/gta5-macos-port/tree/57be6ebccc1b56b5c7059a9b2866bf3955d80694) · [Upstream MIT notice](./UPSTREAM-LICENSE.txt)

Run `python3 -m unittest discover -s tests -v` from the repository root. The tests use synthetic ZIPs and require no game files or network access.

Independent project by [rawnav](https://github.com/rawnav), based on the work of the GTA V iOS port contributors and the macOS port maintainers. Unaffiliated with Rockstar Games or Take-Two Interactive. All game rights remain with their respective owners.
