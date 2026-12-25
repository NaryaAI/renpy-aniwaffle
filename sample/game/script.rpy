# A short scene in English and Japanese. The same two voices speak both.
# Each line has its voice file in game/voice. The last two lines whisper into the left and the right ear.

define k = Character("Kohana / こはな", image="kohana", color="#ffb3c4")
define m = Character("Miharu / みはる", image="miharu", color="#ffd27a")

label start:
    scene bg hill
    show kohana at left
    show miharu at right

    menu:
        "English":
            jump english
        "日本語":
            jump japanese

label english:
    k happy "There you are! Look, the stars are so bright tonight."
    m surprised "Oh, wow! I have never seen this many."
    k whispering "Shh. If you shout, they will all run away."
    m happy "Come on. Stars don't do that."
    k leftear "Then close your eyes. I'm right here, by your left ear."
    m rightear "And I'm by your right ear. Good night."
    return

label japanese:
    k happy "お待たせ！ ほら、今夜は星がきれいだよ。"
    m surprised "わっ、本当だ。こんなに見えるんだ！"
    k whispering "しーっ。大きな声を出すと、星が逃げちゃうよ。"
    m happy "もう、そんなわけないでしょ。"
    k leftear "じゃあ、目を閉じて。左の耳の、すぐそばにいるよ。"
    m rightear "右の耳には、わたし。おやすみなさい。"
    return
