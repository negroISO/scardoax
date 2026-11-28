# Scardoax

Source and build scripts for running DEAD OR ALIVE Xtreme 3 Scarlet for Nintendo Switch through nxnative on Apple hardware. The project name is a parody. This is an independent compatibility project with no publisher affiliation. Each build uses a copy of the game and console inputs you provide locally.

## Support and verification

The tested input is Switch update **1.0.6**, package `v393216`. Supported build targets are iOS, macOS, and native visionOS.

- The 384-entry guest shader set covers Niki Beach volleyball and was checked for missing guest programs. The geometry translator now preserves the viewport index written by Scarlet’s geometry shaders. This build recipe includes the optional vertex-pulling variants that were missing in the tested iPhone IPA. A startup speedup still needs a device comparison.
- The native visionOS launcher also supports a resizable game window and standard Bluetooth gamepad input. On visionOS, **Gameplay stereo (experimental)** in the launcher and gear menu creates two eye images from Scarlet’s reverse-Z depth. A captured volleyball scene produced distinct 1080p eye images, and the simulator passed 720p and 1080p presentation. The signed build installed on a physical headset. Live headset gameplay verification is pending. **Immersive theater** is a separate world-anchored presentation using one shared game image.

The 384-shader recipe needs two sets of captures recorded locally from update 1.0.6. Set `DM_NVN_CAPTURE` to the directory containing paired `.ctl` and `.code` files and `DM_GLSLC_CAPTURE` to the directory containing the 77 required `.glslc` files. The builder also recognizes the conventional `nvn_capture` and `glslc_capture` folders beside `RomFS.img` in the extracted version. The automatic startup capture only reaches early shaders. To collect the rest, use a provisional Mac build and play the scenes you need with `DM_NVN_SHDUMP` and `DM_GLSLC_CAPTURE` pointing to separate local output directories. See [the upstream build notes](https://github.com/seedds/nxnative/blob/7f50222003e4270e3655d4f798e85744d390edf0/docs/development.md).


## Frame-time evidence

Wired iPhone comparison at the Niki Beach opening serve with handheld graphics. The camera and court matched, and the opposing teams varied. Both requests settled into display-link mode 3, the runtime’s automatic 30 Hz pacing mode. These samples show stable pacing at the game’s 30 FPS target. The optional shader packaging change still needs a measured startup comparison.

| Run | Average FPS | Frame time p99 | On-screen p99 | Uneven intervals |
| --- | ---: | ---: | ---: | ---: |
| 120 Hz request | 30.00 | 36.28 ms | 33.33 ms | 0 / 900 |
| 60 Hz request | 30.00 | 36.93 ms | 33.33 ms | 0 / 900 |
| 60 Hz repeat | 30.00 | 36.66 ms | 33.33 ms | 0 / 900 |

Frame time measures the game frame interval. On-screen time measures how long a presented frame stayed visible. P99 is the 99th percentile. Uneven intervals differ from the target cadence by more than 1 ms. `NA` marks a missing observation in the TSV.

[Sampled frame timings](benchmarks/frame-timing.tsv) · [Runtime log excerpts](benchmarks/runtime-excerpts.txt)

## Build

Use an Apple silicon Mac, Xcode with the iOS SDK and Metal Toolchain, Python 3.12 or newer, and the .NET 10 SDK. Install the visionOS SDK in Xcode if building for Vision Pro. The builds here use the Xcode 27.2 toolchain. The wrapper rebuilds the translator from source and records the local tools in a fresh compatibility stamp.

```sh
xcodebuild -downloadComponent MetalToolchain
brew install xcodegen zstd glslang
brew install --cask dotnet-sdk
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install lz4 'capstone>=5,<6' fonttools nsz zbic \
  "backports.zstd; python_version < '3.14'"
```

Put your base game and its `v393216` update outside this repository. Supply the path to your own `prod.keys` file. Keep extracted files, shader dumps, and app packages on a local drive with enough space.

```sh
python3 port.py prepare
python3 port.py build ios "$HOME/Games/scardoax" "$HOME/keys/prod.keys"
python3 port.py build mac "$HOME/Games/scardoax" "$HOME/keys/prod.keys"
```

The iOS command produces an unsigned IPA. `--prepare-xcode` on the iOS build generates an editable Xcode project. Use your own development signing for device installation. Increased Memory Limit requires a provisioning profile that authorizes it. The launcher reports memory headroom for the running process. The OS manages the actual limit.

For the native Vision Pro project, keep the same local captures and use a bundle ID owned by your team if you intend to sign it:

```sh
python3 port.py build visionos "$HOME/Games/scardoax" "$HOME/keys/prod.keys" \
  --bundle-id org.example.scardoax
```

Open the generated `xcode-xros/DmIOS.xcodeproj` path printed by the builder. Choose the visionOS device destination and sign through Xcode with your own team for installation. Metal 4 guest replay requires a physical headset. The published recipe compiled all 384 shaders for the Mac and visionOS and built the unsigned visionOS Release target.

## Project dependencies

- [nxnative](https://github.com/seedds/nxnative/tree/7f50222003e4270e3655d4f798e85744d390edf0) is the pinned execution host, NSO rewriting tool, and NVN-on-Metal renderer. `port.py prepare` fetches it into `.work/` and applies the source overlay.
- Upstream credits [d2r-mobile](https://github.com/jhaizhou-ops/d2r-mobile) for the native host approach, [Ryujinx](https://github.com/seedds/nxnative/tree/7f50222003e4270e3655d4f798e85744d390edf0/dm/third_party/ryujinx) for shader translation, [LibHac](https://github.com/Thealexbarney/LibHac) for container tooling, and [SPIRV-Cross](https://github.com/KhronosGroup/SPIRV-Cross) and [glslang](https://github.com/KhronosGroup/glslang) for shader conversion. The upstream checkout retains [its component licenses](https://github.com/seedds/nxnative/blob/7f50222003e4270e3655d4f798e85744d390edf0/dm/third_party/README.md).
- **Performance Lab** is the optional local companion app. The receiver uses the version 2 gaming profile contract at `nxnative-01009cc00c97c000://profile` on iOS and `nxnative-01009cc00c97c000-vision://profile` on visionOS. Balanced requests handheld/60 Hz, Performance requests handheld/up to 120 Hz, and Quality requests docked/60 Hz. The app shows the active preset and honors its screen-awake setting. Profiles received during play apply the next time you press Play. The companion is a separate project and the game can build without it.

The overlay follows the [MIT license](LICENSE). Third-party components retain their own licenses. Copyright in each game and its assets belongs to their respective owners.
