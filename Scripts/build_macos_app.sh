#!/usr/bin/env bash
set -euo pipefail
# A relative cd looks in the folders CDPATH names before the current one and prints the path of a folder it finds there,
# which would add a line to ROOT_DIR or take another clone's root for this one's.
unset CDPATH

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIGURATION="${1:-debug}"
PRODUCT_NAME="DivineFavoredCoupleApp"
APP_NAME="Divine Favored Couple"
BUNDLE_ID="com.divinefavoredcouple.app"

case "$CONFIGURATION" in
  debug|release) ;;
  *)
    echo "Usage: $0 [debug|release]" >&2
    exit 64
    ;;
esac

cd "$ROOT_DIR"

BUILD_OPTIONS=(--jobs 3)
if [ -n "${DFC_SWIFT_BUILD_SYSTEM:-}" ]; then
  BUILD_OPTIONS+=(--build-system "$DFC_SWIFT_BUILD_SYSTEM")
fi
if [ -n "${DFC_SWIFT_SCRATCH_PATH:-}" ]; then
  BUILD_OPTIONS+=(--scratch-path "$DFC_SWIFT_SCRATCH_PATH")
fi
swift build "${BUILD_OPTIONS[@]}" --product "$PRODUCT_NAME" -c "$CONFIGURATION"

BUILD_DIR="$(swift build "${BUILD_OPTIONS[@]}" --show-bin-path -c "$CONFIGURATION")"
APP_DIR="${DFC_APP_OUTPUT_DIR:-$ROOT_DIR/.build/app/$CONFIGURATION}/$APP_NAME.app"
CONTENTS_DIR="$APP_DIR/Contents"
MACOS_DIR="$CONTENTS_DIR/MacOS"
RESOURCES_DIR="$CONTENTS_DIR/Resources"

rm -rf "$APP_DIR"
mkdir -p "$MACOS_DIR" "$RESOURCES_DIR"

cp -c "$BUILD_DIR/$PRODUCT_NAME" "$MACOS_DIR/$PRODUCT_NAME"

# The games category is how macOS recognises a game for Game Mode, and LSSupportsGameMode opts in from macOS 26.
# The controller keys declare the extended gamepad, the one profile the game reads, which also lets players
# remap their controller for this game in System Settings.
cat > "$CONTENTS_DIR/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleDevelopmentRegion</key>
  <string>zh_CN</string>
  <key>CFBundleExecutable</key>
  <string>$PRODUCT_NAME</string>
  <key>CFBundleIdentifier</key>
  <string>$BUNDLE_ID</string>
  <key>CFBundleInfoDictionaryVersion</key>
  <string>6.0</string>
  <key>CFBundleName</key>
  <string>$APP_NAME</string>
  <key>CFBundlePackageType</key>
  <string>APPL</string>
  <key>CFBundleShortVersionString</key>
  <string>0.1.0</string>
  <key>CFBundleVersion</key>
  <string>1</string>
  <key>LSMinimumSystemVersion</key>
  <string>15.0</string>
  <key>NSHighResolutionCapable</key>
  <true/>
  <key>NSSupportsAutomaticGraphicsSwitching</key>
  <true/>
  <key>LSApplicationCategoryType</key>
  <string>public.app-category.games</string>
  <key>LSSupportsGameMode</key>
  <true/>
  <key>GCSupportsControllerUserInteraction</key>
  <true/>
  <key>GCSupportedGameControllers</key>
  <array>
    <dict>
      <key>ProfileName</key>
      <string>ExtendedGamepad</string>
    </dict>
  </array>
</dict>
</plist>
PLIST

# Swift Build embeds resource files under Contents/Resources. The native
# backend places the same files at the root of the resource bundle.
for target in GameKernel DivineFavoredCoupleApp; do
  bundle="$BUILD_DIR/DivineFavoredCouple_$target.bundle"
  if [ ! -d "$bundle" ]; then
    echo "Missing game resources at $bundle" >&2
    exit 1
  fi
  # Clone the multi-gigabyte bundles on APFS. macOS cp falls back to a
  # regular copy across volumes. In both cases the app is independent
  # of the build directory, including later code-signing changes.
  cp -cR "$bundle" "$RESOURCES_DIR/"
done
resources="$RESOURCES_DIR/DivineFavoredCouple_DivineFavoredCoupleApp.bundle"
if [ -d "$resources/Contents/Resources" ]; then
  resources="$resources/Contents/Resources"
fi
for shader in Shaders.metal WalkLighting.metal Daylight.metalh SwordLighting.metalh JourneyLighting.metalh JourneyWeather.metalh; do
  cmp "$ROOT_DIR/Sources/DivineFavoredCoupleApp/Rendering/$shader" "$resources/$shader"
done
# A reused build directory can contain an older embedded resource bundle.
# Verify the exact files the app will open, including both halves of each
# interaction and the panorama stage alongside the compressed walk.
kernel="$RESOURCES_DIR/DivineFavoredCouple_GameKernel.bundle"
if [ -d "$kernel/Contents/Resources" ]; then
  kernel="$kernel/Contents/Resources"
fi
assets="$ROOT_DIR/Sources/DivineFavoredCoupleApp/Resources"
for layout in "$ROOT_DIR"/Sources/GameKernel/Config/cangyun_walk_*.json; do
  route="${layout##*/cangyun_walk_}"
  route="${route%.json}"
  for entry in "cangyun_walk_$route" "interactables_$route" "dialogue_$route"; do
    cmp "$ROOT_DIR/Sources/GameKernel/Config/$entry.json" "$kernel/$entry.json"
  done
  for ext in runtime.json vertices indices; do
    cmp "$assets/CangyunWalk/$route.$ext" "$resources/$route.$ext"
  done
  for ext in json usdc sky.png; do
    cmp "$assets/CangyunAtlas/$route.$ext" "$resources/CangyunAtlas/$route.$ext"
  done
done
for layer in "$assets"/CangyunAtlas/Layers/*.usdc; do
  cmp "$layer" "$resources/CangyunAtlas/Layers/${layer##*/}"
done
# Keep the same portrait, actor layers and linked texture set as the verified sources.
for item in "$assets"/LiQingran3D/*; do
  cmp "$item" "$resources/${item##*/}"
done
diff -qr "$assets/RainStage" "$resources/RainStage"
for actor in Qingran QingranFlute; do
  if [ -e "$resources/RainStage/$actor.usdz" ]; then
    echo "Stale RainStage archive in the game bundle: $actor.usdz" >&2
    exit 1
  fi
done
for strike in ascension_bell talon_strike yaochi_clap knuckles deck_left deck_right; do
  cmp "$assets/Folio/$strike.wav" "$resources/$strike.wav"
done
for tile in "$assets"/CangyunAtlas/Surfaces/Chapter_*.png; do
  cmp "$tile" "$resources/CangyunAtlas/Surfaces/${tile##*/}"
done

codesign --force --deep --sign - "$APP_DIR" >/dev/null

echo "$APP_DIR"
