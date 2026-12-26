[app]
title = Pocket Analytics
package.name = pocketanalytics
package.domain = org.albarsun
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,csv
version = 1.0

requirements = python3,kivy,pillow,sqlite3,pyjnius,android

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,READ_MEDIA_IMAGES
android.api = 34
android.minapi = 26
android.ndk = 25b
android.archs = arm64-v8a
android.accept_sdk_license = True
android.enable_androidx = True
android.allow_backup = True

p4a.branch = develop

[buildozer]
log_level = 2
warn_on_root = 1
