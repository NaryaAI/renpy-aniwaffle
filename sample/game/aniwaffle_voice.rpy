# Made by aniwaffle_voice.py. Plays the voice file of each line, and keeps the tool's own files out of builds.
define config.auto_voice = "voice/{id}.wav"

init python:
    build.classify("aniwaffle*", None)
    build.classify("aniwaffle*/**", None)
