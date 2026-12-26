[app]
title = Pocket Analytics
package.name = pocketanalytics
package.domain = com.pocketanalytics
source.dir = .
source.include_exts = py,kv,png,jpg,jpeg,ttf,csv,txt
version = 2.0.0
requirements = python3,kivy==2.3.1,pyjnius
orientation = portrait
fullscreen = 0

# Android compatibility: modern Android with broad device support.
android.api = 35
android.minapi = 23
android.ndk = 27c
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.allow_backup = True
android.enable_androidx = True
android.private_storage = True

# No broad storage permission: CSV import/export uses Android's Storage Access Framework.
android.permissions =

[buildozer]
log_level = 2
warn_on_root = 1
