# Only what this scene needs: the text box and the choice at the start.

style default:
    font "SourceHanSansLite.ttf"
    language "japanese-normal"
    size 30

screen say(who, what):
    window:
        id "window"
        background "#141a45e6"
        yalign 1.0
        xfill True
        yminimum 190
        padding (90, 26)
        vbox:
            spacing 10
            if who is not None:
                text who id "who" size 28
            text what id "what" color "#ffffff"

screen choice(items):
    vbox:
        align (0.5, 0.45)
        spacing 18
        for item in items:
            button:
                action item.action
                background "#141a45e6"
                hover_background "#c96f88"
                xsize 320
                padding (20, 14)
                text item.caption xalign 0.5 color "#ffffff"
    text "Best with headphones / ヘッドホンがおすすめです" align (0.5, 0.72) size 24 color "#ffffff"

# Starts with the scene, without a title screen.
label main_menu:
    return
