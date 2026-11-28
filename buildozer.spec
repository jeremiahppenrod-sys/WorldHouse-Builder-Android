[app]
title = WorldHouse Builder
package.name = worldhousebuilder
package.domain = org.worldhousebuilder
source.dir = .
source.include_exts = py,kv,png,jpg,jpeg,json,mp4
source.exclude_dirs = tests,tools,.github,__pycache__,bin,.buildozer
version = 0.5.0
requirements = python3,kivy==2.3.1
orientation = landscape
fullscreen = 0
icon.filename = %(source.dir)s/assets/icon.png
# Draws everything from shapes; no storage, network or advertising permissions.
# Saves are private to the app; uninstalling the app can remove local saves.
android.permissions =
android.api = 36
android.minapi = 24
android.ndk = 29
android.ndk_api = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
android.enable_androidx = True
p4a.branch = develop
[buildozer]
log_level = 2
warn_on_root = 1