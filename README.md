# Aniwaffle voices for Ren'Py

[日本語](README.ja.md)

Character voices for your [Ren'Py](https://www.renpy.org) game, down to a whisper at the player's left ear. One Python file reads the lines of your game, has [Aniwaffle](https://aniwaffle.com) speak them, and saves one sound file per line where Ren'Py's [automatic voice](https://www.renpy.org/doc/html/voice.html#automatic-voice) finds it.

- **One voice for English and Japanese.** Your character sounds like the same person in both.
- **Acting that follows your script.** `k happy "Hi!"` is spoken happily. Characters whisper, shout, laugh and sigh.
- **Native stereo for headphone and ASMR scenes.** Place a line close to one ear or far away on one side.

And for your work on the game:

- Your script stays as it is.
- The finished game plays offline and holds no key.
- After you write more, run it again. Only new and changed lines are sent.

![The sample game: Kohana and Miharu whisper into the player's left and right ear](picture.png)

## Hear it first

The game in [`sample`](sample) has its voices already, so it speaks without a key. Put on headphones: at the end Kohana whispers into your left ear and Miharu into your right. Select **Code** > **Download ZIP** above, copy the folder `sample` to your Ren'Py projects folder, and launch it.

## Install

1. Download [`aniwaffle_voice.py`](https://github.com/NaryaAI/renpy-aniwaffle/releases/latest/download/aniwaffle_voice.py) and put it in the Ren'Py folder, next to `renpy.py`.
2. Create an [Aniwaffle API key](https://aniwaffle.com/app/keys).
3. Open a terminal in the Ren'Py folder and run the line for your system, with the folder of your game at the end. It uses the Python inside Ren'Py, so there is nothing else to install.

```bash
# Windows
lib\py3-windows-x86_64\python.exe aniwaffle_voice.py "C:\Games\mygame"
# macOS
lib/py3-mac-universal/python aniwaffle_voice.py ~/Games/mygame
# Linux
lib/py3-linux-x86_64/python aniwaffle_voice.py ~/Games/mygame
```

## Use

1. The first run writes `aniwaffle.ini` in the folder of your game, with the characters it found. Give each one a voice ID, or leave it empty for no voice:

   ```ini
   [voices]
   k = builtin_voice_068
   m = builtin_voice_067
   narrator =
   ```

   These are Kohana and Miharu. Shiho is `builtin_voice_069`. `--voices` lists all voices your key can use.
2. Run the same command again. It says how many lines and characters of text it will send. Paste your key, then type `y`.
3. Launch your game. Each line speaks as it appears.

## Direct the voice

**With the expression on the line.** Image attributes such as `happy`, `sad`, `angry` or `whispering` become the emotion of the voice. `[emotions]` in `aniwaffle.ini` says which attribute means which [tag](https://aniwaffle.com/docs/emotion-tags). Add your own names there.

**For one line.** `--all --dry-run` shows every line with its identifier. Write under `[lines]` what the voice should say, with any tags:

```ini
[lines]
start_bbc63570 = <happy>[laughing] No way.</happy>
```

## Whisper into one ear

This is how the sample game does it. In `aniwaffle.ini`, choose the stereo model and give two attributes a position:

```ini
[settings]
model = waffle:0.1-stereo-preview

[emotions]
leftear = left:near whispering
rightear = right:near whispering
```

Then use them in your script, like any other expression. Each needs its image, here `kohana leftear` and `miharu rightear`:

```renpy
k leftear "Then close your eyes. I'm right here, by your left ear."
m rightear "And I'm by your right ear. Good night."
```

- The positions are `left:near`, `left:far`, `center`, `right:near` and `right:far`. An attribute takes one position or one emotion, plus `whispering` or `shouting`.
- For a position and an emotion together, or when you have no image for the attribute, write the tags under `[lines]`: `<right:far><happy>[laughing] Wait for me!</happy></right:far>`.
- The files have two channels, and Ren'Py plays both.
- The model counts for the whole game. If you change it later, all lines are sent again, so choose it before you voice a long script.
- Free and Starter include a number of Stereo trials. See [Stereo and positioning](https://aniwaffle.com/docs/stereo).

## Options

| Option | Use |
| --- | --- |
| `--dry-run` | Say what would be sent, then stop. Needs no key. Nothing is sent, and no audio, setup or settings are written. Ren'Py still reads the dialogue, which can renew its own files. |
| `--all` | Show every line with its identifier and state. Add `--dry-run` to only look. |
| `--voices` | List the voices your key can use, with their licence. |
| `--yes` | Do not ask before sending lines or moving files. For scripts. Set `ANIWAFFLE_API_KEY`. |
| `--renpy FOLDER` | The Ren'Py SDK, when you run this with another Python (3.9 or later). |

## Cost

Speech uses the credits of your Aniwaffle plan. Nothing is sent before you type `y`.

- **A finished line is not sent again** as long as its text, voice, model and emotion stay the same. Running the command again then costs nothing.
- **A line that got no answer is charged once**, also when you run the command again. `aniwaffle-orders.json` in your project keeps its order number until the audio is saved. Do not change that line in between.
- **When Aniwaffle no longer has the audio of an earlier try**, the tool names the line at the end and says that it may already have been charged. Only the next run orders it again.
- For another take of a line, delete its file in `game/voice` and run the command again. That is a new order.

Free is for personal use only. For commercial use, generate on a paid plan with Kohana, Miharu or Shiho.

## Your own recordings

Save a recording in `game/voice` with the identifier of the line as its name, for example `start_bbc63570.wav`. `--all --dry-run` shows the identifiers. The tool does not send that line. `.wav`, `.ogg`, `.opus`, `.mp3`, `.flac` and `.mp2` work.

Finish your recordings before you start the tool, and leave the voice files and `dialogue.tab` alone until it has ended. A line that is already queued may still be sent and charged. If the tool reports a conflict when it saves, the audio you paid for is under the `aniwaffle-off` path it names.

## Limits

- Tested with Ren'Py 8.6.2 on Linux.
- It voices the original language of the game, not its translations.
- A line with a `[variable]` is skipped, because its text is only known while playing. Write what to say under `[lines]` in `aniwaffle.ini`, and it is voiced.
- Menu choices, and menu questions that no character says, stay silent. Ren'Py has no voice for them.
- The Free plan does not accept more than 500 characters in one line.
- If your game sets `config.auto_voice` to another type than `.wav`, the tool needs [ffmpeg](https://ffmpeg.org) to convert.

## Good to know

- If your game has no `config.auto_voice`, the tool adds `game/aniwaffle_voice.rpy`, which sets it to `voice/{id}.wav` and keeps the files of the tool out of your builds.
- `aniwaffle-voiced.json` in your project remembers what was made. Keep it, also in version control.
- If you take the voice away from a character, the tool asks before it moves the audio to `aniwaffle-off`. It deletes nothing.
- The reading of furigana is spoken. Text tags are left out. Any `[`, `<` or `\` that is not part of a voice tag is spoken as a character.
- One command at a time works on a game. A second one stops.
- What is sent: the text of the line, the voice and the model, to `aniwaffle.com` only. Each request names the tool in the header `X-Aniwaffle-Client: renpy/0.1.0`.

## Tests

```bash
python3 -m unittest discover tests
```

They need no key and no network.

## License

[MIT](LICENSE) for the code and the drawings of the sample. The audio you make follows the licence of the voice and your Aniwaffle plan.
