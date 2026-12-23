![M2 Port Kit • GTA V for macOS • Sustained profile](assets/horizon.svg)

<p align="center"><strong>Apple Silicon</strong> &nbsp; · &nbsp; Mac Catalyst &nbsp; · &nbsp; MetalFX &nbsp; · &nbsp; <strong>0.1 preview</strong></p>

Build a local GTA V app from your own compatible ZIP. M2 Port Kit opens a native file picker, checks the archive, builds the port on your Mac and applies the **Sustained** profile on first launch.

[Gallery](#gallery) · [Install](#install) · [Graphics](#graphics) · [Performance](#performance) · [Troubleshooting](#troubleshooting) · [Development](#development)

> [!IMPORTANT]
> Requires web build `8b0b5899ed` in ZIP format. A Windows game folder, a Steam backup or a RAR archive won't work. Use files you have the right to use. The kit contains no game archive, compiled engine or saves.

## Gallery

[![Sandy Shores rooftops against the mountains](assets/ace-low.jpg)](assets/ace-low.jpg)

| Alamo Sea from above | Sandy Shores at street level |
| --- | --- |
| [![Shoreline](assets/trailers-far.jpg)](assets/trailers-far.jpg) | [![Palm trees along the road](assets/trailers-eye.jpg)](assets/trailers-eye.jpg) |

These 1720 × 1080 frames come from a separate Sandbox camera test with the HUD hidden. The renderer captured them before edge smoothing and MetalFX upscaling. Select any image for the full view.

## Install

You'll need an Apple Silicon Mac, full Xcode with Metal tools, Git, Python 3, CMake, XcodeGen and about **40 GiB free** in addition to your ZIP. Open Xcode once to finish setup. If you use Homebrew, you can install the two extra build tools with `brew install cmake xcodegen`.

**1.** Download [M2PortKit.py](./M2PortKit.py) to Downloads using GitHub's **Download raw file** button.

**2.** In Terminal, run

```sh
/usr/bin/python3 "$HOME/Downloads/M2PortKit.py"
```

**3.** Select your ZIP and leave Terminal open. The installer fetches a pinned port revision and build dependencies over the internet. It prints the build log location before compilation.

**4.** In Finder, press **⇧⌘G**, enter `~/Applications`, open **M2 Sustained** and click **Play**.

![Story Mode launcher](assets/launcher.jpg)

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

## Performance

**59.95 FPS on an 8 GB M2 MacBook Air** in the Sustained reference run. Both builds stayed close to 60 FPS early on. Around minute 13, the fixed-output Efficiency build began dipping into the low 50s. Sustained kept a steadier frame rate and reduced its MetalFX output to 85% near minute 14.

[![First 16 minutes of each run showing FPS and CPU and GPU temperatures](assets/benchmark.svg)](assets/benchmark.svg)

| Full session results | Sustained · kit default | Efficiency · comparison |
| :--- | ---: | ---: |
| Foreground sample time | 16 min 50 s | 20 min 40 s |
| Average frame rate | **59.95 FPS** | 59.20 FPS |
| Lowest 10-second average | **58.7 FPS** | 50.5 FPS |
| Median display interval | 16.7 ms | 16.7 ms |
| Peak app memory | 4,313 MB | 4,321 MB |
| CPU temperature · mean / peak | 70.6 / 93.3 °C | 77.7 / 98.3 °C |
| GPU temperature · mean / peak | 70.1 / 94.8 °C | 79.2 / 96.2 °C |
| Forced eviction requests | 0 | 0 |

<details>
<summary><strong>How to read the results</strong></summary>

These are two prior Story Mode runs on the same laptop, using the builds that informed the kit. Both rendered at 1720 × 1080 with edge smoothing and initially upscaled to 3820 × 2398. Efficiency held full output resolution. The routes, background load and session lengths differed, so these observations cannot isolate the effect of any single change.

- **Frame rate** uses total frames divided by timed foreground seconds, including menus and excluding the final shutdown intervals. The lowest 10-second average is not a 1% low.
- **Temperatures** use the hottest available sensor for each processor every five seconds across the whole recording, including startup and cooldown. Missing readings are excluded. The recordings lasted 17 min 30 s and 21 min 30 s respectively.
- **Chart** shows the first 16 minutes from the start of each metric's own recording. Frame timing starts after loading, so its clock differs slightly from sensor time.
- **Memory** comes from macOS peak process footprint. Both builds used roughly the same amount.

</details>

### Gallery

[![Sandy Shores rooftops against the mountains](assets/ace-low.jpg)](assets/ace-low.jpg)

| Alamo Sea from above | Sandy Shores at street level |
| --- | --- |
| [![Shoreline](assets/trailers-far.jpg)](assets/trailers-far.jpg) | [![Palm trees along the road](assets/trailers-eye.jpg)](assets/trailers-eye.jpg) |

These 1720 × 1080 frames come from a separate Sandbox camera test with the HUD hidden. The renderer captured them before edge smoothing and MetalFX upscaling. Select any image for the full view.

## Installer validation

The installer passed archive extraction against 5,829 required files, patch application, launcher compilation and signing in a staged install with cached build inputs. A clean-machine installation and an extended gameplay test of the packaged app are still pending.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Missing compiler | Run `xcodebuild -version` and `xcrun -sdk macosx -f metal`. Check Xcode's selected toolchain and components. |
| Version mismatch | Use the supported ZIP. Renaming an archive won't change its contents. |
| Build stopped | Check the latest `~/Library/Logs/M2PortKit-*.log` and your internet connection. Remove personal paths from logs before sharing. |
| App already exists | The installer refuses to overwrite it. Move the existing app to a backup location before reinstalling. |

The app is signed locally and uses its own sandbox under `~/Library/Containers/local.m2sustained.portkit`. It won't import saves from another build automatically. Keep your original ZIP and back up saves before removing an installation. The finished app contains your game files. **Keep it private.**

## Support

I got GTA V running on a fanless MacBook Air. Now I’m trying to get my ChatGPT subscription to run on spare change. 🪙

If the kit helped, you can chip in any amount toward the ChatGPT subscription I use for development. The kit is free either way. A GitHub star also works, though my bank keeps declining those.

<details>
<summary>Buy me a coffee ☕</summary>

[![Buy Me a Coffee QR code](assets/support.png)](https://www.buymeacoffee.com/rawnav)

Scan the QR code or [visit Buy Me a Coffee](https://www.buymeacoffee.com/rawnav).

</details>

## Development

[Installer and embedded patch](./M2PortKit.py) · [Archive tests](./tests/test_archive.py) · [Upstream source](https://github.com/dedsec1911/gta5-macos-port/tree/57be6ebccc1b56b5c7059a9b2866bf3955d80694) · [Upstream MIT notice](./UPSTREAM-LICENSE.txt)

Run `python3 -m unittest discover -s tests -v` from the repository root. The tests use synthetic ZIPs and require no game files or network access.

Independent project by [rawnav](https://github.com/rawnav), based on the work of the GTA V iOS port contributors and the macOS port maintainers. Unaffiliated with Rockstar Games or Take-Two Interactive. All game rights remain with their respective owners.
