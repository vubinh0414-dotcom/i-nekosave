#!/bin/bash
# Build file .ipa chưa ký để SideStore tự ký lại khi cài.
set -euo pipefail
cd "$(dirname "$0")"
xcodebuild -version
brew list xcodegen >/dev/null 2>&1 || brew install xcodegen
xcodegen generate --spec project.yml
# Báo cho Xcode biết AppIcon.icon là file Icon Composer (nếu XcodeGen chưa tự nhận)
python3 - <<'PY'
import re
p='NekoSave.xcodeproj/project.pbxproj'; s=open(p).read(); n=0
def fix(m):
    global n; n+=1
    return re.sub(r'(lastKnownFileType|explicitFileType) = [^;]+;','lastKnownFileType = folder.iconcomposer.icon;',m.group(0))
s=re.sub(r'[^\n]*AppIcon\.icon[^\n]*isa = PBXFileReference[^\n]*|[^\n]*isa = PBXFileReference[^\n]*AppIcon\.icon[^\n]*',fix,s)
open(p,'w').write(s); print('AppIcon.icon references fixed:',n)
PY
rm -rf build out && mkdir out
xcodebuild -project NekoSave.xcodeproj -scheme NekoSave -configuration Release -sdk iphoneos \
  -derivedDataPath build CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY="" build
APP=build/Build/Products/Release-iphoneos/NekoSave.app
test -d "$APP"
echo "--- icon trong app:"; ls "$APP" | grep -iE 'Assets.car|AppIcon' || true
/usr/libexec/PlistBuddy -c 'Print :CFBundleIcons' "$APP/Info.plist" || true
mkdir -p out/Payload && cp -R "$APP" out/Payload/
(cd out && zip -qry NekoSave.ipa Payload && rm -rf Payload)
ls -la out
