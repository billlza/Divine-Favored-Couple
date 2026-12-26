#!/bin/zsh
# Run from the project root on Apple Silicon with the project's native SwiftPM build.
set -eu
here="${0:A:h}"
case "${DFC_PINGXI_SPRING:-0}" in
  0) movie=Ridge.mp4 ;;
  1) movie=Spring.mp4 ;;
  *) echo "DFC_PINGXI_SPRING must be 0 or 1" >&2; exit 2 ;;
esac
scratch="${1:-$PWD/.build/reeds-world}"
mkdir -p "$scratch"
out=$(mktemp -d "$scratch/pingxi-traverse.XXXXXX")
export DFC_WORLD_EVIDENCE="$out"
swift test --build-system native --jobs 2 --scratch-path "$scratch" --filter PingxiRidgeTests
bundle="$scratch/arm64-apple-macosx/debug/DivineFavoredCouple_DivineFavoredCoupleApp.bundle"
for file in Sources/DivineFavoredCoupleApp/Resources/LiQingran3D/*(.) Sources/DivineFavoredCoupleApp/Rendering/*.metal Sources/DivineFavoredCoupleApp/Resources/CangyunWalk/pingxi.*; do
  cmp "$file" "$bundle/${file:t}"
done
w=$out
cp "$here/Traverse.swift" "$out/study.swift"
ARCHDIR="$scratch/arm64-apple-macosx/debug"
DEVELOPER="$(xcode-select -p)/Platforms/MacOSX.platform/Developer"
outdir="$w/Stream.xctest/Contents/MacOS"
mkdir -p "$outdir"
rg '/(DivineFavoredCoupleApp|GameKernel)\.build/.*\.o$' "$ARCHDIR/DivineFavoredCouplePackageTests.product/Objects.LinkFileList" > "$w/objects.txt"
swiftc -c -parse-as-library -swift-version 6 -target arm64-apple-macosx15.0 -I "$ARCHDIR/Modules" -F "$DEVELOPER/Library/Frameworks" -I "$DEVELOPER/usr/lib" -module-name DivineFavoredCoupleTests "$w/study.swift" -o "$w/study.o"
swiftc -target arm64-apple-macosx15.0 -Xlinker -bundle -F "$DEVELOPER/Library/Frameworks" -L "$DEVELOPER/usr/lib" -L "$ARCHDIR" -Xlinker -rpath -Xlinker "$DEVELOPER/Library/Frameworks" -Xlinker -rpath -Xlinker "$DEVELOPER/usr/lib" -Xlinker -no_warn_duplicate_libraries @"$w/objects.txt" "$w/study.o" -o "$outdir/Stream"
xcrun xctest -XCTest All "$out/Stream.xctest"
ffmpeg -hide_banner -v error -nostdin -threads 2 -xerror -i "$out/$movie" -f null -
ffprobe -v error -show_entries stream=width,height,codec_type,nb_frames,duration,r_frame_rate -of json "$out/$movie" > "$out/frames.json"
echo "Capture saved at $out"
