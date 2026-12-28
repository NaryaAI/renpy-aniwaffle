# Ren'PyのためのAniwaffleボイス

[English](README.md)

[Aniwaffle](https://aniwaffle.com?utm_source=github&utm_medium=referral&utm_campaign=integration-renpy-ja)とPythonファイル1つで[Ren'Py](https://www.renpy.org)のセリフに声を付けられます。同じ声で英語と日本語を話せます。笑い声を添えたり、ステレオで片耳にそっとささやいたりできます。

『最後のりんご飴』では、5人分、計30行のセリフに声を付けました。最後の「花火が好き。」を「君が好き。」に書き換え、セリフのID（`f30`）はそのままにして再実行。新しく生成されたのは1行だけで、残り29個の音声ファイルは変わりませんでした。

[![花火大会を舞台にしたデモ「最後のりんご飴」](docs/renpy-one-rewrite.jpg)](https://aniwaffle.com/docs/ja/renpy?utm_source=github&utm_medium=referral&utm_campaign=integration-renpy-ja)

[Ren'Pyでの設定と使い方](https://aniwaffle.com/docs/ja/renpy?utm_source=github&utm_medium=referral&utm_campaign=integration-renpy-ja)

## まず聞いてみる

ダウンロードできるのは、星空を見上げる2人の別のシーンです。日本語と英語でそれぞれ6行のセリフが入っています。

[`sample`](sample)のゲームは、キーがなくても声が流れます。[プロジェクトのZIPファイル](https://github.com/NaryaAI/renpy-aniwaffle/archive/refs/heads/main.zip)をダウンロードして展開し、`sample`フォルダをRen'Pyのプロジェクトフォルダにコピーして、ランチャーから起動します。ヘッドホンで聞いてください。最後に、こはなが左耳、みはるが右耳でささやきます。

![こはなとみはる](picture.png)

`sample` を丸ごとコピーし、コピーの `game/script.rpy` で最後の「おやすみなさい。」を「いい夢を。」に変更します。下の手順2のコマンドでコピー先を指定し、末尾に `--all --dry-run` を付けます。送信予定は1行、音声ありは11行です。文を戻すと送信予定は0行になります。IDが変わるため、元の音声が使われなくなったという表示も出ます。確認にはキーもクレジットも不要です。

## 3つの手順で声を付ける

**1. ツールを用意する。** [`aniwaffle_voice.py`](https://github.com/NaryaAI/renpy-aniwaffle/releases/latest/download/aniwaffle_voice.py)をダウンロードし、Ren'Pyのフォルダの`renpy.py`と同じ場所に置きます。[AniwaffleのAPIキー](https://aniwaffle.com/app/keys?utm_source=github&utm_medium=referral&utm_campaign=integration-renpy-ja)も作っておきます。

**2. ボイスを選ぶ。** Ren'Pyのフォルダでターミナルを開き、使っているOSの行を実行します。最後に、自分のプロジェクトのフォルダ（中に`game`があるフォルダ）を指定します。

```bash
# Windows
.\lib\py3-windows-x86_64\python.exe aniwaffle_voice.py "C:\Games\mygame"
# macOS
lib/py3-mac-universal/python aniwaffle_voice.py "$HOME/Games/mygame"
# Linux
lib/py3-linux-x86_64/python aniwaffle_voice.py "$HOME/Games/mygame"
```

初回の実行でプロジェクトに`aniwaffle.ini`が作られます。サンプルには設定済みのファイルがあります。`[voices]`で少なくとも1人にボイスIDを指定し、声を付けないキャラクターは空欄にします。

```ini
[voices]
k = builtin_voice_068
m = builtin_voice_067
narrator =
```

この例はKohanaとMiharuです。Shihoは`builtin_voice_069`です。対応するボイスを一覧表示するには、プロジェクトのパスの代わりに`--voices`を指定します。

**3. 声を作る。** 手順2のコマンドにプロジェクトのパスを指定して、もう一度実行します。送信するセリフの数を確認します。送信するセリフがあれば、案内に従ってAPIキーを貼り付け、`y`を入力します。生成が終わったらゲームを起動します。

## もう一度実行する前に

生成前にプロジェクトを丸ごとコピーします。元に戻すときはスクリプト、設定、音声、`aniwaffle-voiced.json` を一緒に復元してください。

続きを書いたら、同じコマンドを実行します。送信されるのは、新しいセリフと変更したセリフだけです。先に確かめるには、`--all --dry-run`を付けます。

```bash
lib/py3-linux-x86_64/python aniwaffle_voice.py "$HOME/Games/mygame" --all --dry-run
```

すべてのセリフが、`to send`（送信する）、`voiced`（音声あり）、`your recording`（自分の録音）などの状態付きで表示されます。何も送信されず、キーも不要です。`to send`のセリフにはクレジットがかかることがあります。特に次の2つの場合は、先に一覧を確認してください。

- **ラベル名やスクリプトの構成を変えたとき。** セリフが同じでも、Ren'Pyが新しい識別子を付けることがあります。識別子が変わると、新しいセリフとして扱われます。
- **自分の録音を追加したとき。** 保存先とファイル名は`config.auto_voice`に合わせます。初期設定は`game/voice/{id}.wav`です。`"dub/v_{id}.ogg"`なら、識別子が`start_bbc63570`の録音は`game/dub/v_start_bbc63570.ogg`に保存します。送信前に、そのセリフに`your recording`と表示されることを確認してください。

## 声に演技を付ける

**セリフに表情を書く方法。** `happy`、`sad`、`angry`、`whispering`などの画像属性が、声の感情になります。`aniwaffle.ini`の`[emotions]`で、自分で付けた名前を追加し、[タグ](https://aniwaffle.com/docs/ja/emotion-tags?utm_source=github&utm_medium=referral&utm_campaign=integration-renpy-ja)を選べます。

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
- FreeとStarterには、回数の限られた短い[Stereoの体験](https://aniwaffle.com/docs/ja/stereo?utm_source=github&utm_medium=referral&utm_campaign=integration-renpy-ja)があります。セリフを試すためのもので、長い場面には足りません。

## クレジット

音声の生成には、Aniwaffleのプランのクレジットを使います。セリフを送信する前に、必ず確認があります。`--yes`を付けたときだけ、確認を省きます。

- **生成済みの音声をそのまま使う場合、クレジットはかかりません。** 音声ファイルと`aniwaffle-voiced.json`を残してください。Ren'Pyのセリフの識別子、ボイス、モデル、送信するテキスト（タグを含む）が前回と同じなら、音声を再利用できます。
- **接続が切れたら、24時間以内に同じAPIキーでもう一度実行してください。** `aniwaffle-orders.json`を残し、セリフの識別子、ボイス、モデル、タグを含むテキストは変えないでください。生成済みの音声を追加料金なしで取得できます。音声が残っていないという警告が出た場合は、次の生成で再びクレジットがかかることがあります。
- **別のテイクがほしいとき**は、ツールが作ったそのセリフのファイルを消して、もう一度実行します。クレジットがかかります。

Aniwaffle提供のボイスを商用作品で使う場合は、商用利用可の表示と、**生成時点**での[利用条件](https://aniwaffle.com/docs/ja/api-reference#billing)を確認してください。有料プラン、期間内のCreator特典、早期アクセス時の有料残高のいずれかが必要です。自分で作成したボイスは、元の音声や話者の許諾範囲を[利用規約](https://aniwaffle.com/terms.html#commercial-use)で確認してください。

## 動作環境と制限

- 動作確認済みの環境は、Linux版のRen'Py 8.6.2です。
- 声が付くのはゲームの元の言語です。翻訳には付きません。
- `[variable]`を含むセリフは、`[lines]`に読ませる内容を書くまで飛ばします。
- メニューの選択肢と、話し手のいないメニューの質問には声が付きません。Ren'Pyの[自動ボイス](https://www.renpy.org/doc/html/voice.html#automatic-voice)の対象外だからです。
- Freeプランの通常の上限は、タグを含めて1つのセリフにつき500文字です。
- ふりがなは`【東｜とう】`のように書くと、読みだけが読まれます。
- **自分で録音した音声**にはWAV、OGG、Opus、MP3、FLAC、MP2が使えます。拡張子以外は設定どおりのファイル名にしてください。ゲームの再生形式と異なる場合は、WAVに変換するときも[ffmpeg](https://ffmpeg.org)が必要です。ツールが変換したコピーを作ります。録音は実行前に配置し、処理が終わるまでファイルを変更しないでください。
- **`config.auto_voice`を自分で設定する場合**は、`"voice/{id}.ogg"`のように`{id}`を含むパスを文字列で直接指定します。出力形式は`.wav`、`.ogg`、`.opus`、`.mp3`、`.flac`です。WAV以外にはffmpegが必要です。設定がなければ、ツールが`game/aniwaffle_voice.rpy`に`"voice/{id}.wav"`を設定します。
- **音声ファイルと一緒に`aniwaffle-voiced.json`もバージョン管理に含めてください。** ツールが作ったファイルの記録です。
- キャラクターからボイスを外すと、確認のあとでその音声を`aniwaffle-off`に移し、そこに残します。ツールの実行中に同じセリフのファイルを追加したときも、新しい音声はそこに入ります。
- 1つのゲームに同時に使えるコマンドは1つです。
- **送信先は`aniwaffle.com`だけです。** 確認の前に、ボイスの一覧を読むためにキーを送ります。確認のあとに、各セリフのテキスト、ボイス、モデルを送ります。`X-Aniwaffle-Client: renpy/0.1.0`というヘッダーでツール名を伝えます。

| オプション | 用途 |
| --- | --- |
| `--dry-run` | 何を送信するかを表示して終わります。 |
| `--all` | すべてのセリフを識別子と状態付きで表示します。 |
| `--voices` | 対応するボイスとライセンスを一覧表示します。 |
| `--yes` | 確認しません。スクリプト用です。キーは`ANIWAFFLE_API_KEY`に設定します。 |
| `--renpy FOLDER` | 別のPython（3.9以降）を使うときに、Ren'Pyのフォルダを指定します。 |

テストにはキーもネットワークも不要です：`python3 -m unittest discover tests`

## ライセンス

コードとサンプルの絵は[MIT](LICENSE)です。サンプルの音声ファイル（`sample/game/voice`）は、このサンプルのためにAniwaffleで作ったものです。サンプルの一部として再生・共有できますが、MITライセンスの対象には含まれません。自分で作った音声には、ボイスのライセンスとAniwaffleのプランの条件が適用されます。
