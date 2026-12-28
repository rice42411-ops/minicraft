[app]
title = MiniCraft 3D
package.name = minicraft3d
package.domain = org.minicraft
source.dir = .
source.include_exts = py,txt,png,jpg,kv
version = 1.0.0
requirements = python3==3.11.9,pygame
p4a.local_recipes = ./p4a-recipes 
orientation = landscape
fullscreen = 1
android.skip_update = True
android.api = 36

[buildozer]
log_level = 2
warn_on_root = 1

[app:android]
# Android packaging is configured by the Buildozer defaults and p4a SDL2 bootstrap.
