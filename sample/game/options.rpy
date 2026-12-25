define config.name = "Aniwaffle sample"
define build.name = "AniwaffleSample"
define config.version = "0.1.0"
define config.save_directory = "AniwaffleSample"
define config.screen_width = 1280
define config.screen_height = 720
define config.window = "auto"
define config.quit_action = Quit(confirm=False)

# The Japanese font that comes with Ren'Py, as in its own example game.
init python:
    config.searchpath.append(config.renpy_base + "/sdk-fonts")
    build.classify_renpy("sdk-fonts/**", "all")
    build._sdk_fonts = True
