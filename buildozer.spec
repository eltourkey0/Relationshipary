[app]
title = Relationshipary
package.name = relationshipary
package.domain = org.relationshipary
source.dir = .
source.include_exts = py,png,jpg,jpeg,ttf,wav
version = 1.0.0
requirements = python3,kivy==2.3.0,plyer
orientation = portrait
fullscreen = 0
android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,READ_MEDIA_IMAGES
android.api = 33
android.minapi = 24
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
presplash_color = #1b0a1f
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
