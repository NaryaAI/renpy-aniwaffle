# Ren'PyのためのAniwaffleボイス

[English](README.md)

[Ren'Py](https://www.renpy.org)で作ったゲームのキャラクターに声を付けます。プレイヤーの左耳のすぐそばで、ささやかせることもできます。Pythonファイル1つが[Aniwaffle](https://aniwaffle.com)でセリフを音声にし、1行ごとのファイルに保存します。セリフが表示されると、Ren'Pyがその音声を再生します。

- **日本語も英語も、同じ声。** 言語が変わっても、キャラクターの声は変わりません。
- **スクリプトに合わせた演技。** `k happy "やあ！"`は、うれしそうに読まれます。ささやき、叫び、笑い声、ため息も使えます。
- **ヘッドホンで聞く場面やASMRのための、ネイティブのステレオ音声。** セリフを片方の耳のすぐそばや、左右の遠くに置けます。
- **スクリプトの書き換えは不要。** 完成したゲームはオフラインで遊べます。APIキーは不要です。

![サンプルゲーム：こはなとみはるが、プレイヤーの左耳と右耳でささやく](picture.png)

## まず聞いてみる

[`sample`](sample)のゲームは、キーがなくても声が流れます。ページ上部の**Code** > **Download ZIP**でダウンロードし、`sample`フォルダをRen'Pyのプロジェクトフォルダにコピーして起動します。ヘッドホンで聞いてください。最後に、こはなが左耳、みはるが右耳でささやきます。

## 3つの手順で声を付ける

**1. ツールを用意する。** [`aniwaffle_voice.py`](https://github.com/NaryaAI/renpy-aniwaffle/releases/latest/download/aniwaffle_voice.py)をダウンロードし、Ren'Pyのフォルダの`renpy.py`と同じ場所に置きます。[AniwaffleのAPIキー](https://aniwaffle.com/app/keys)も作っておきます。

**2. ボイスを選ぶ。** Ren'Pyのフォルダでターミナルを開き、使っているOSの行を実行します。最後に、自分のプロジェクトのフォルダ（中に`game`があるフォルダ）を指定します。

```bash
# Windows
lib\py3-windows-x86_64\python.exe aniwaffle_voice.py "C:\Games\mygame"
# macOS
lib/py3-mac-universal/python aniwaffle_voice.py ~/Games/mygame
# Linux
lib/py3-linux-x86_64/python aniwaffle_voice.py ~/Games/mygame
```

プロジェクトに`aniwaffle.ini`ができ、見つかったキャラクターが並びます。それぞれにボイスIDを書きます。声を付けないキャラクターは空のままにします。

```ini
[voices]
k = builtin_voice_068
m = builtin_voice_067
narrator =
```

この例はKohanaとMiharuです。Shihoは`builtin_voice_069`です。フォルダの代わりに`--voices`と書くと、自分のキーで使えるボイスの一覧が出ます。

**3. 声を作る。** 同じコマンドをもう一度実行します。送信するセリフの数が表示されます。キーを貼り付け、`y`と入力し、ゲームを起動します。

## もう一度実行する前に

続きを書いたら、同じコマンドを実行します。送信されるのは、新しいセリフと変更したセリフだけです。先に確かめるには、`--all --dry-run`を付けます。

```bash
lib/py3-linux-x86_64/python aniwaffle_voice.py ~/Games/mygame --all --dry-run
```

すべてのセリフが、`to send`（送信する）、`voiced`（音声あり）、`your recording`（自分の録音）などの状態付きで表示されます。何も送信されず、キーも不要です。`to send`のセリフにはクレジットがかかります。次の2つの場合は、必ず先に確かめてください。

- **ラベルの名前を変えたとき。** その下のセリフは、すべて新しいセリフとして扱われます。
- **自分の録音を追加したとき。** 録音は、ゲームがボイスを再生するフォルダに置きます。ゲームで`config.auto_voice`を設定していなければ、`game/voice`です。別のフォルダに置くと、ツールは録音を見つけられません。

## 声に演技を付ける

**セリフに表情を書く方法。** `happy`、`sad`、`angry`、`whispering`などの画像属性が、声の感情になります。`aniwaffle.ini`の`[emotions]`で、自分で付けた名前を追加し、[タグ](https://aniwaffle.com/docs/ja/emotion-tags)を選べます。

**1つのセリフだけ変える方法。** `--all --dry-run`で、セリフの識別子を確認します。声で読ませる内容を、`[lines]`の下に書きます。

```ini
[lines]
start_bbc63570 = <happy>[laughing] まさか。</happy>
```

## 片方の耳にささやく

サンプルゲームは、この設定になっています。自分のゲームでは、`aniwaffle.ini`でステレオのモデルを選び、2つの属性に位置を付けます。

```ini
[settings]
model = waffle:0.1-stereo-preview

[emotions]
leftear = left:near whispering
rightear = right:near whispering
```

スクリプトでは、ほかの表情と同じように書きます。それぞれの画像が必要です。この例では`kohana leftear`と`miharu rightear`です。

```renpy
k leftear "I'm right here, by your left ear."
m rightear "右の耳には、わたし。"
```

- 位置は`left:near`、`left:far`、`center`、`right:near`、`right:far`の5つです。1つの属性に付けられるのは、位置か感情のどちらか1つと、`whispering`か`shouting`です。
- 位置と感情を組み合わせるときや、画像がないときは、`[lines]`の下に`<right:far><happy>[laughing] 待ってよ！</happy></right:far>`のようにタグを書きます。
- モデルはゲーム全体に適用されます。最初の設定はWaffle Monoです。変えると、ツールで声を付けるセリフがすべて送信し直されるので、長いスクリプトでは先に決めておきます。
- FreeとStarterには、回数の限られた短い[Stereoの体験](https://aniwaffle.com/docs/ja/stereo)があります。セリフを試すためのもので、長い場面には足りません。

## クレジット

音声の生成には、Aniwaffleのプランのクレジットを使います。セリフを送信する前に、必ず確認があります。`--yes`を付けたときだけ、確認を省きます。

- **完成したセリフは、次の実行でクレジットがかかりません。** ラベル、テキスト、ボイス、モデル、感情が同じで、音声ファイルが元の場所にある場合です。
- **接続が切れたら、同じコマンドをもう一度実行します。** そのセリフと`aniwaffle-orders.json`を変えなければ、応答が届かなかったセリフも、クレジットがかかるのは1回だけです。24時間以内に実行してください。Aniwaffleに音声が残っていないときは、ツールが知らせます。その次の実行で注文し直すため、クレジットがもう一度かかることがあります。
- **別のテイクがほしいとき**は、ツールが作ったそのセリフのファイルを消して、もう一度実行します。クレジットがかかります。

Freeは個人利用のみです。商用利用するには、有料プランでKohana、Miharu、Shihoのいずれかを使って音声を生成します。

## 動作環境と制限

- 動作確認済みの環境は、Linux版のRen'Py 8.6.2です。
- 声が付くのはゲームの元の言語です。翻訳には付きません。
- `[variable]`を含むセリフは、`[lines]`に読ませる内容を書くまで飛ばします。
- メニューの選択肢と、話し手のいないメニューの質問には声が付きません。Ren'Pyの[自動ボイス](https://www.renpy.org/doc/html/voice.html#automatic-voice)の対象外だからです。
- Freeプランでは、1つのセリフはタグを含めて500文字までです。
- ふりがなは`【東｜とう】`のように書くと、読みだけが読まれます。
- **自分の録音**は、`start_bbc63570.wav`のように、セリフの識別子をファイル名にします。使える形式は`.wav`、`.ogg`、`.opus`、`.mp3`、`.flac`、`.mp2`です。ゲームで再生する形式と違うときは、変換したコピーを追加します。これには[ffmpeg](https://ffmpeg.org)が必要です。録音はツールを実行する前に済ませ、終わるまで音声ファイルに触らないでください。
- **自分で設定した`config.auto_voice`**は、`"voice/{id}.ogg"`のように`{id}`を含む文字列にします。`.wav`以外の形式にはffmpegが必要です。設定がなければ、ツールが`game/aniwaffle_voice.rpy`を追加し、`"voice/{id}.wav"`に設定します。
- **音声ファイルと一緒に`aniwaffle-voiced.json`もバージョン管理に含めてください。** ツールが作ったファイルの記録です。
- キャラクターからボイスを外すと、確認のあとでその音声を`aniwaffle-off`に移し、そこに残します。ツールの実行中に同じセリフのファイルを追加したときも、新しい音声はそこに入ります。
- 1つのゲームに同時に使えるコマンドは1つです。
- **送信先は`aniwaffle.com`だけです。** 確認の前に、ボイスの一覧を読むためにキーを送ります。確認のあとに、各セリフのテキスト、ボイス、モデルを送ります。`X-Aniwaffle-Client: renpy/0.1.0`というヘッダーでツール名を伝えます。

| オプション | 用途 |
| --- | --- |
| `--dry-run` | 何を送信するかを表示して終わります。 |
| `--all` | すべてのセリフを識別子と状態付きで表示します。 |
| `--voices` | 自分のキーで使えるボイスとライセンスを一覧にします。 |
| `--yes` | 確認しません。スクリプト用です。キーは`ANIWAFFLE_API_KEY`に設定します。 |
| `--renpy FOLDER` | 別のPython（3.9以降）を使うときに、Ren'Pyのフォルダを指定します。 |

テストにはキーもネットワークも不要です：`python3 -m unittest discover tests`

## ライセンス

コードとサンプルの絵は[MIT](LICENSE)です。サンプルの音声ファイル（`sample/game/voice`）は、このサンプルのためにAniwaffleで作ったものです。サンプルの一部として再生・共有できますが、MITライセンスの対象には含まれません。自分で作った音声には、ボイスのライセンスとAniwaffleのプランの条件が適用されます。
