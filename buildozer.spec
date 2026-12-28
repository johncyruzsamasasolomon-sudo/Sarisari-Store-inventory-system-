[app]
title = Sari Sari Store
package.name = sarisaristore
package.domain = org.mystore
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 1.0
requirements = python3,kivy,plyer
orientation = portrait,landscape
fullscreen = 0
android.permissions = POST_NOTIFICATIONS
android.api = 34
android.sdk_path = /usr/local/lib/android/sdk
android.skip_update = True
android.accept_sdk_license = True
android.minapi = 24
android.archs = arm64-v8a

[buildozer]
log_level = 2
