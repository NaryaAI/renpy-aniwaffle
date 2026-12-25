# Aniwaffle voices for Ren'Py

[日本語](README.ja.md)

Character voices for your [Ren'Py](https://www.renpy.org) game, down to a whisper at the player's left ear. One Python file has [Aniwaffle](https://aniwaffle.com) speak your lines and saves a sound file for each. Ren'Py plays it when the line appears.

- **One voice for English and Japanese.** Your character sounds like the same person in both.
- **Acting that follows your script.** `k happy "Hi!"` is spoken happily. Characters whisper, shout, laugh and sigh.
- **Native stereo for headphone and ASMR scenes.** Place a line close to one ear or far away on one side.
- **Nothing to change in your script.** The finished game plays offline, and players need no key.

![The sample game: Kohana and Miharu whisper into the player's left and right ear](picture.png)

## Hear it first

The game in [`sample`](sample) speaks without a key. Select **Code** > **Download ZIP** above, copy the folder `sample` to your Ren'Py projects folder, and launch it. Put on headphones: at the end Kohana whispers into your left ear and Miharu into your right.

## Voice your game in three steps

**1. Get the tool.** Download [`aniwaffle_voice.py`](https://github.com/NaryaAI/renpy-aniwaffle/releases/latest/download/aniwaffle_voice.py), put it in the Ren'Py folder, next to `renpy.py`, and create an [Aniwaffle API key](https://aniwaffle.com/app/keys).

**2. Choose the voices.** Open a terminal in the Ren'Py folder and run the line for your system. At the end goes the folder of your project, the one that contains `game`.

```bash
# Windows
lib\py3-windows-x86_64\python.exe aniwaffle_voice.py "C:\Games\mygame"
# macOS
lib/py3-mac-universal/python aniwaffle_voice.py ~/Games/mygame
# Linux
lib/py3-linux-x86_64/python aniwaffle_voice.py ~/Games/mygame
```

This writes `aniwaffle.ini` in your project, with the characters it found. Give each one a voice ID. Leave it empty for no voice.

```ini
[voices]
k = builtin_voice_068
m = builtin_voice_067
narrator =
```

These are Kohana and Miharu. Shiho is `builtin_voice_069`. With `--voices` in place of the folder, the command lists all voices your key can use.

**3. Let them speak.** Run the same command again. It says how many lines it will send. Paste your key, type `y`, and launch your game.

## Before you run it again

After you write more, run the same command. It sends only what is new or changed. To see that first, add `--all --dry-run`:

```bash
lib/py3-linux-x86_64/python aniwaffle_voice.py ~/Games/mygame --all --dry-run
```

This lists every line with its state, such as `to send`, `voiced` or `your recording`. It sends nothing and needs no key. Make it a habit in two cases, because lines marked `to send` cost credits:

- **You renamed a label.** All lines under it count as new.
- **You added your own recordings.** They belong in the folder your game plays voices from, which is `game/voice` unless your game sets `config.auto_voice`. In another folder the tool does not see them.

## Direct the voice

**With the expression on the line.** `happy`, `sad`, `angry`, `whispering` and other image attributes become the emotion of the voice. Under `[emotions]` in `aniwaffle.ini` you can add your own names and choose their [tags](https://aniwaffle.com/docs/emotion-tags).

**For one line.** `--all --dry-run` shows the identifier of each line. Write under `[lines]` what the voice should say:

```ini
[lines]
start_bbc63570 = <happy>[laughing] No way.</happy>
```

## Whisper into one ear

The sample game is set up like this. In your own `aniwaffle.ini`, choose the stereo model and give two attributes a position:

```ini
[settings]
model = waffle:0.1-stereo-preview

[emotions]
leftear = left:near whispering
rightear = right:near whispering
```

Then use them in your script. Like any expression, each needs its image, here `kohana leftear` and `miharu rightear`:

```renpy
k leftear "I'm right here, by your left ear."
m rightear "右の耳には、わたし。"
```

- The positions are `left:near`, `left:far`, `center`, `right:near` and `right:far`. An attribute takes one position or one emotion, plus `whispering` or `shouting`.
- For a position and an emotion together, or without an image, write the tags under `[lines]`: `<right:far><happy>[laughing] Wait for me!</happy></right:far>`.
- The model counts for the whole game. The default is Waffle Mono. If you change it, every line the tool voices is sent again, so choose before you voice a long script.
- Free and Starter include a limited number of short [Stereo trials](https://aniwaffle.com/docs/stereo). They are for trying a line, not for a long scene.

## Cost

Speech uses the credits of your Aniwaffle plan. The tool asks before it sends any dialogue. Only `--yes` skips the question.

- **A finished line costs nothing on the next run** while its label, text, voice, model and emotion stay the same and its file is in place.
- **If the connection drops, run the same command again.** A line that got no answer is charged once if you leave it and `aniwaffle-orders.json` as they are. Do it within 24 hours. If Aniwaffle no longer has the audio, the tool says so, and the run after that orders the line again, which can cost credits a second time.
- **For another take**, delete the file the tool made for that line and run the command again. That costs credits.

Free is for personal use only. For commercial use, generate on a paid plan with Kohana, Miharu or Shiho.

## Good to know

- Tested with Ren'Py 8.6.2 on Linux.
- The tool voices the original language of the game, not its translations.
- A line with a `[variable]` is skipped until you write what to say under `[lines]`.
- Menu choices, and menu questions that no character says, are not voiced. Ren'Py's [automatic voice](https://www.renpy.org/doc/html/voice.html#automatic-voice) does not cover them.
- On the Free plan a line can have up to 500 characters, tags included.
- Furigana: write `【東｜とう】`, and only the reading is spoken.
- **Your own recordings** have the identifier of the line as their name, such as `start_bbc63570.wav`. `.wav`, `.ogg`, `.opus`, `.mp3`, `.flac` and `.mp2` work. If the type is not the one your game plays, the tool adds a converted copy, for which it needs [ffmpeg](https://ffmpeg.org). Finish them before you start the tool, and leave the voice files alone until it has ended.
- **Your own `config.auto_voice`** must be a plain name with `{id}`, such as `"voice/{id}.ogg"`. Types other than `.wav` need ffmpeg. If your game has none, the tool adds `game/aniwaffle_voice.rpy`, which sets `"voice/{id}.wav"`.
- **Keep `aniwaffle-voiced.json`** together with the voice files, also in version control. It tells the tool which files it made.
- If you take the voice away from a character, the tool asks before it moves that audio to `aniwaffle-off`, where it is kept. New audio also goes there if you add a file for the same line while the tool runs.
- One command at a time works on a game.
- **What is sent**, to `aniwaffle.com` only: your key, also to read the voice list before the question, then the text, voice and model of each line. The header `X-Aniwaffle-Client: renpy/0.1.0` names the tool.

| Option | Use |
| --- | --- |
| `--dry-run` | Say what would be sent, then stop. |
| `--all` | Show every line with its identifier and state. |
| `--voices` | List the voices your key can use, with their licence. |
| `--yes` | Do not ask. For scripts, with the key in `ANIWAFFLE_API_KEY`. |
| `--renpy FOLDER` | The Ren'Py folder, when you use another Python (3.9 or later). |

The tests need no key and no network: `python3 -m unittest discover tests`

## License

[MIT](LICENSE) for the code and the drawings of the sample. The sample's voice files (`sample/game/voice`) were made with Aniwaffle for this sample: you may play and share them as part of it, and the MIT license does not cover them. The audio you make follows the licence of the voice and your Aniwaffle plan.
