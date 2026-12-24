[app]
title = КЛИНКЕР
package.name = klinker
package.domain = org.klinker
source.dir = .
source.include_exts = py,png,jpg,jpeg,ttf,json
version = 1.0.0

requirements = python3,pygame-ce
orientation = landscape
fullscreen = 1
android.api = 33
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a
p4a.branch = master
p4a.bootstrap = sdl2

[buildozer]
log_level = 2
warn_on_root = 1
