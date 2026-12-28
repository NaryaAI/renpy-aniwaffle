# Aniwaffle voices for Ren'Py

[日本語](README.ja.md)

Voice a [Ren'Py](https://www.renpy.org) game with [Aniwaffle](https://aniwaffle.com?utm_source=github&utm_medium=referral&utm_campaign=integration-renpy-en) and one Python file. Keep the same voice in English and Japanese, cue a laugh, or bring a whisper close to one ear in stereo.

We voiced 30 lines for five characters in *One Last Candy Apple*. Then we changed “I love fireworks” to “I love you” and kept the line ID `f30`. Only that last line was generated again. The other 29 audio files stayed identical.

[![Friends at the fireworks festival in One Last Candy Apple](docs/renpy-one-rewrite.jpg)](https://aniwaffle.com/docs/renpy?utm_source=github&utm_medium=referral&utm_campaign=integration-renpy-en)

[Read the Ren'Py setup guide](https://aniwaffle.com/docs/renpy?utm_source=github&utm_medium=referral&utm_campaign=integration-renpy-en)

## Hear it first

The download is a separate two-character stargazing scene with six lines in each language, English and Japanese.

The game in [`sample`](sample) speaks without a key. Download and extract the [project ZIP](https://github.com/NaryaAI/renpy-aniwaffle/archive/refs/heads/main.zip), copy `sample` to your Ren'Py projects folder and launch it from the Ren'Py launcher. Put on headphones. At the end Kohana whispers into your left ear and Miharu into your right.

![Kohana and Miharu](picture.png)

Copy the whole `sample` project and change `Good night.` to `Sweet dreams.` in the copy of `game/script.rpy`. Point the step 2 command below at your copy and append `--all --dry-run`. Expect one line queued and 11 already voiced. Change the text back to queue zero. The old file may be listed as unused because this edit changes the line ID. This check needs no key or credits.

## Voice your game in three steps

**1. Get the tool.** Download [`aniwaffle_voice.py`](https://github.com/NaryaAI/renpy-aniwaffle/releases/latest/download/aniwaffle_voice.py), put it in the Ren'Py folder, next to `renpy.py`, and create an [Aniwaffle API key](https://aniwaffle.com/app/keys?utm_source=github&utm_medium=referral&utm_campaign=integration-renpy-en).

**2. Choose the voices.** Open a terminal in the Ren'Py folder and run the line for your system. At the end goes the folder of your project, the one that contains `game`.

```bash
# Windows
.\lib\py3-windows-x86_64\python.exe aniwaffle_voice.py "C:\Games\mygame"
# macOS
lib/py3-mac-universal/python aniwaffle_voice.py "$HOME/Games/mygame"
# Linux
lib/py3-linux-x86_64/python aniwaffle_voice.py "$HOME/Games/mygame"
```

For a new project, this creates `aniwaffle.ini`. The sample already has one. Under `[voices]`, enter a voice ID for at least one character and leave the others blank for silence.

```ini
[voices]
k = builtin_voice_068
m = builtin_voice_067
narrator =
```

These are Kohana and Miharu. Shiho is `builtin_voice_069`. To list compatible voices, replace the project path with `--voices`.

**3. Let them speak.** Run the step 2 command with your project path again. Check the line count. If there are lines to send, paste your key when prompted and type `y`. Wait for generation to finish, then launch your game.

## Before you run it again

Back up the whole project before you generate. To undo a take, restore the script, settings, audio and `aniwaffle-voiced.json` together.

After you write more, run the same command. It sends only what is new or changed. To see that first, add `--all --dry-run`:

```bash
lib/py3-linux-x86_64/python aniwaffle_voice.py "$HOME/Games/mygame" --all --dry-run
```

This lists every line with its state, such as `to send`, `voiced` or `your recording`. It sends nothing and needs no key. Lines marked `to send` may cost credits. Check the list especially in these two cases:

- **You renamed a label or reorganized the script.** Ren'Py can give unchanged dialogue new IDs. The tool treats those lines as new.
- **You added your own recordings.** Match the folder and filename in `config.auto_voice`. The default is `game/voice/{id}.wav`. For `"dub/v_{id}.ogg"`, use `game/dub/v_start_bbc63570.ogg` for line `start_bbc63570`. Check that the line says `your recording` before you confirm.

## Direct the voice

**With the expression on the line.** `happy`, `sad`, `angry`, `whispering` and other image attributes become the emotion of the voice. Under `[emotions]` in `aniwaffle.ini` you can add your own names and choose their [tags](https://aniwaffle.com/docs/emotion-tags?utm_source=github&utm_medium=referral&utm_campaign=integration-renpy-en).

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
- Free and Starter include a limited number of short [Stereo trials](https://aniwaffle.com/docs/stereo?utm_source=github&utm_medium=referral&utm_campaign=integration-renpy-en). They are for trying a line, not for a long scene.

## Cost

Speech uses the credits of your Aniwaffle plan. The tool asks before it sends any dialogue. Only `--yes` skips the question.

- **Reusing a take costs nothing.** Keep the generated file and `aniwaffle-voiced.json`. The Ren'Py line ID, voice, model and text sent to Aniwaffle (including tags) must match.
- **If the connection drops, retry within 24 hours with the same API key.** Keep `aniwaffle-orders.json` and leave the line ID, voice, model and tagged text unchanged. The tool can then retrieve a completed take without a second charge. If it warns that the audio is gone, the next order may cost credits again.
- **For another take**, delete the file the tool made for that line and run the command again. That costs credits.

For commercial projects using Aniwaffle-provided voices, check the Commercial label and your [eligibility at generation time](https://aniwaffle.com/docs/api-reference#billing). You need a paid plan, an active Creator gift or a remaining paid early access balance. For custom voices, check your permissions for the speaker and source recording under the [Terms of Use](https://aniwaffle.com/terms.html#commercial-use).

## Good to know

- Tested with Ren'Py 8.6.2 on Linux.
- The tool voices the original language of the game, not its translations.
- A line with a `[variable]` is skipped until you write what to say under `[lines]`.
- Menu choices, and menu questions that no character says, are not voiced. Ren'Py's [automatic voice](https://www.renpy.org/doc/html/voice.html#automatic-voice) does not cover them.
- The standard Free limit is 500 characters per line, including tags.
- Furigana: write `【東｜とう】`, and only the reading is spoken.
- **Your own recordings** can be WAV, OGG, Opus, MP3, FLAC or MP2. Keep the same filename apart from the extension. If the format differs from the game's, the tool needs [ffmpeg](https://ffmpeg.org) to make a converted copy, even for WAV output. Put recordings in place before you start and leave the files alone until the tool finishes.
- **Custom `config.auto_voice`** must be a literal path containing `{id}`, such as `"voice/{id}.ogg"`. Output can be `.wav`, `.ogg`, `.opus`, `.mp3` or `.flac`. All except WAV require ffmpeg. If you have no setting, the tool sets `"voice/{id}.wav"` in `game/aniwaffle_voice.rpy`.
- **Keep `aniwaffle-voiced.json`** together with the voice files, also in version control. It tells the tool which files it made.
- If you take the voice away from a character, the tool asks before it moves that audio to `aniwaffle-off`, where it is kept. New audio also goes there if you add a file for the same line while the tool runs.
- One command at a time works on a game.
- **What is sent**, to `aniwaffle.com` only: your key, also to read the voice list before the question, then the text, voice and model of each line. The header `X-Aniwaffle-Client: renpy/0.1.0` names the tool.

| Option | Use |
| --- | --- |
| `--dry-run` | Say what would be sent, then stop. |
| `--all` | Show every line with its identifier and state. |
| `--voices` | List compatible voices and their licences. |
| `--yes` | Do not ask. For scripts, with the key in `ANIWAFFLE_API_KEY`. |
| `--renpy FOLDER` | The Ren'Py folder, when you use another Python (3.9 or later). |

The tests need no key and no network: `python3 -m unittest discover tests`

## License

[MIT](LICENSE) for the code and the drawings of the sample. The sample's voice files (`sample/game/voice`) were made with Aniwaffle for this sample: you may play and share them as part of it, and the MIT license does not cover them. The audio you make follows the licence of the voice and your Aniwaffle plan.
