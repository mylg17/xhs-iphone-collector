#!/usr/bin/env bash
# Build & install WebDriverAgent for a physical iPhone.
# Normally Appium builds WDA automatically on first session; use this script
# if you want to build/pre-sign it yourself or to debug signing problems.
#
# Required env: XHS_UDID, XHS_XCODE_ORG_ID, XHS_WDA_BUNDLE_ID
# Optional:     XHS_XCODE_SIGNING_ID (default "Apple Development")
set -euo pipefail

: "${XHS_UDID:?set XHS_UDID}"
: "${XHS_XCODE_ORG_ID:?set XHS_XCODE_ORG_ID}"
: "${XHS_WDA_BUNDLE_ID:?set XHS_WDA_BUNDLE_ID}"
SIGN_ID="${XHS_XCODE_SIGNING_ID:-Apple Development}"

DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}"
export DEVELOPER_DIR

WDA_DIR="${WDA_DIR:-$HOME/.appium/node_modules/appium-xcuitest-driver/node_modules/appium-webdriveragent}"
if [ ! -d "$WDA_DIR" ]; then
  echo "WebDriverAgent project not found at $WDA_DIR" >&2
  echo "Install it first: appium driver install xcuitest" >&2
  exit 1
fi

cd "$WDA_DIR"
xcodebuild \
  -project WebDriverAgent.xcodeproj \
  -scheme WebDriverAgentRunner \
  -destination "id=$XHS_UDID" \
  -destination-timeout 900 \
  -allowProvisioningUpdates \
  -allowProvisioningDeviceRegistration \
  DEVELOPMENT_TEAM="$XHS_XCODE_ORG_ID" \
  CODE_SIGN_IDENTITY="$SIGN_ID" \
  PRODUCT_BUNDLE_IDENTIFIER="$XHS_WDA_BUNDLE_ID" \
  build-for-testing
