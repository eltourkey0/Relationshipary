[app]
title = Relationshipary
package.name = relationshipary
package.domain = org.relationshipary
version = 1.0.0

source.dir = .
source.include_exts = py,png,jpg,jpeg,ttf,wav
entrypoint = main.py

requirements = python3,kivy==2.3.0,plyer

orientation = portrait
fullscreen = 0

android.archs = arm64-v8a, armeabi-v7a
android.minapi = 21
android.api = 33
android.ndk = 25b

android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,READ_MEDIA_IMAGES
android.manifest.requestLegacyExternalStorage = True

android.allow_backup = True
android.accept_sdk_license = True
android.release_artifact = apk

[buildozer]
log_level = 2
warn_on_root = 0
