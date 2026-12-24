# ScummVM — Galaxy Fold Edition

A fork of [ScummVM](https://www.scummvm.org/) optimized for **Samsung Galaxy Fold 8** and **Galaxy Fold 8 Ultra** foldable smartphones, with an iPhone-DUO-style touch UI adapted for Android foldable displays.

## What's Different

### 🔄 Foldable Display Support
- **Edge-to-edge rendering** on the Fold's large ~7.6" inner display (2176×1812)
- **Cover display support** (~6.3", 2316×1080) — seamless transition when folding/unfolding
- **Immersive mode** re-applied on fold state transitions (Android 12+)
- Proper **safe area handling** for the Fold's under-display camera / hole punch
- `screenLayout|fontScale|uiMode|density` config change detection for seamless fold events

### 🎮 Foldable-Optimized Touch Controls
- **Aspect-ratio-aware** touch zones: on the Fold's near-square unfolded display (1.2:1), controls spread to the edges for a wider gameplay area (22% left, 56% center, 22% right vs. the standard phone 30-40-30 split)
- **Larger hit targets** (84dp vs 64dp) for the bigger canvas
- Controls positioned for **thumb-reachable zones** on the large unfolded screen

### 📱 iPhone DUO-Style Touch UX (iOS Port Concepts Ported to Android)
- Multitouch gestures: two-finger swipe for menu, tap for right-click, scroll
- Touchpad mode for precise point-and-click on the high-resolution inner display
- Gamepad overlay optimised for the Fold's landscape aspect ratio

### 🏗️ Build System
- Updated `minSdkVersion` to **31** (Android 12) for foldable API support
- `compileSdk` targeting Android 14+ (API 34+)
- `resizeableActivity="true"` for multi-window and freeform mode
- `android:largestWidthLimitDp="9999"` to prevent system from capping the large inner screen

## Galaxy Fold 8 & Fold 8 Ultra Specs

| Spec | Galaxy Fold 8 | Galaxy Fold 8 Ultra |
|------|---------------|---------------------|
| Inner display | ~7.6" 2176×1812 | ~8.0" 2208×1840 |
| Cover display | ~6.3" 2316×1080 | ~6.5" 2376×1080 |
| Aspect (unfolded) | ~1.2:1 (nearly square) | ~1.2:1 |
| Aspect (folded) | ~2.14:1 (phone-like) | ~2.2:1 |
| OS | Android 15 / One UI 7+ | Android 15+ / One UI 7+ |
| Chipset | Snapdragon 8 Gen 5 | Snapdragon 8 Gen 6 |

## Building

### Prerequisites
- Android NDK r23+ (or the version specified in `build.gradle`)
- Gradle 8.x+
- A recent JDK (17+)

### Build Steps

```bash
# 1. Ensure the submodules are initialised (skip if you don't use engines)
cd dists/android
./gradlew assembleDebug
```

For a full build guide, see the [official ScummVM Android build instructions](https://wiki.scummvm.org/index.php/Compiling_ScummVM/Android).

## Touch Controls

| Zone (landscape) | Function |
|---|---|
| Left 22% (unfolded) / 30% (folded) | Directional pad / joystick |
| Center 56% (unfolded) / 40% (folded) | Game engine view / point-and-click |
| Right 22% (unfolded) / 30% (folded) | Action buttons (A/B/X/Y) |

Switch between **touchpad**, **direct mouse**, and **gamepad** modes via the overlay button in the top-right corner.

## Credits

- Upstream ScummVM team for the incredible engine
- Samsung for the Galaxy Fold series reference specs
- The iOS ScummVM port team for the DUO touch UI inspiration

## License

GNU General Public License v3.0 or later — same as upstream ScummVM.
