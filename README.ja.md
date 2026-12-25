# Ren'PyのためのAniwaffleボイス

[English](README.md)

[Ren'Py](https://www.renpy.org)で作ったゲームのキャラクターに声を付けます。プレイヤーの左耳のすぐそばで、ささやかせることもできます。Pythonファイル1つがゲームのセリフを読み取り、[Aniwaffle](https://aniwaffle.com)で音声を作ります。音声は1行ごとのファイルとして、Ren'Pyの[自動ボイス](https://www.renpy.org/doc/html/voice.html#automatic-voice)が再生する場所に保存されます。

- **日本語も英語も、同じ声。** 言語が変わっても、キャラクターの声は変わりません。
- **スクリプトに合わせた演技。** `k happy "やあ！"`は、うれしそうに読まれます。ささやき、叫び、笑い声、ため息も使えます。
- **ヘッドホンで聞く場面やASMRのための、ネイティブのステレオ音声。** セリフを片方の耳のすぐそばや、左右の遠くに置けます。

ゲーム作りでは、次の点が便利です。

- スクリプトは変更しません。
- 完成したゲームはオフラインで再生でき、キーも入りません。
- 続きを書いたら、もう一度実行します。送信されるのは、新しいセリフと変更したセリフだけです。

![サンプルゲーム：こはなとみはるが、プレイヤーの左耳と右耳でささやく](picture.png)

## まず聞いてみる

[`sample`](sample)のゲームには音声が入っているので、キーがなくても声が流れます。ヘッドホンで聞いてください。最後に、こはなが左耳、みはるが右耳でささやきます。ページ上部の**Code** > **Download ZIP**でダウンロードし、`sample`フォルダをRen'Pyのプロジェクトフォルダにコピーして起動します。

## インストール

1. [`aniwaffle_voice.py`](https://github.com/NaryaAI/renpy-aniwaffle/releases/latest/download/aniwaffle_voice.py)をダウンロードし、Ren'Pyのフォルダの`renpy.py`と同じ場所に置きます。
2. [AniwaffleのAPIキー](https://aniwaffle.com/app/keys)を作ります。
3. Ren'Pyのフォルダでターミナルを開き、使っているOSの行を実行します。最後に自分のゲームのフォルダを指定します。Ren'Pyに入っているPythonを使うので、ほかに必要なものはありません。

```bash
# Windows
lib\py3-windows-x86_64\python.exe aniwaffle_voice.py "C:\Games\mygame"
# macOS
lib/py3-mac-universal/python aniwaffle_voice.py ~/Games/mygame
# Linux
lib/py3-linux-x86_64/python aniwaffle_voice.py ~/Games/mygame
```

## 使い方

1. 初めて実行すると、ゲームのフォルダに`aniwaffle.ini`ができ、見つかったキャラクターが並びます。それぞれにボイスIDを書きます。声を付けないキャラクターは空のままにします。

   ```ini
   [voices]
   k = builtin_voice_068
   m = builtin_voice_067
   narrator =
   ```

   この例はKohanaとMiharuです。Shihoは`builtin_voice_069`です。`--voices`を付けると、自分のキーで使えるボイスの一覧が出ます。
2. 同じコマンドをもう一度実行します。送信するセリフの数と文字数が表示されます。キーを貼り付け、`y`と入力します。
3. ゲームを起動します。セリフが表示されると、声が流れます。

## 声に演技を付ける

**セリフに表情を書く方法。** `happy`、`sad`、`angry`、`whispering`などの画像属性が、声の感情になります。どの属性をどの[タグ](https://aniwaffle.com/docs/ja/emotion-tags)にするかは、`aniwaffle.ini`の`[emotions]`で決めます。自分で付けた名前も追加できます。

**1つのセリフだけ変える方法。** `--all --dry-run`を付けると、すべてのセリフが識別子付きで表示されます。声で読ませる内容を、`[lines]`の下に書きます。タグも使えます。

```ini
[lines]
start_bbc63570 = <happy>[laughing] まさか。</happy>
```

## 片方の耳にささやく

サンプルゲームと同じ方法です。`aniwaffle.ini`でステレオのモデルを選び、2つの属性に位置を付けます。

```ini
[settings]
model = waffle:0.1-stereo-preview

[emotions]
leftear = left:near whispering
rightear = right:near whispering
```

スクリプトでは、ほかの表情と同じように書きます。それぞれの画像が必要です。この例では`kohana leftear`と`miharu rightear`です。

```renpy
k leftear "じゃあ、目を閉じて。左の耳の、すぐそばにいるよ。"
m rightear "右の耳には、わたし。おやすみなさい。"
```

- 位置は`left:near`、`left:far`、`center`、`right:near`、`right:far`の5つです。1つの属性に付けられるのは、位置か感情のどちらか1つと、`whispering`か`shouting`です。
- 位置と感情を組み合わせるときや、属性の画像がないときは、`[lines]`の下に`<right:far><happy>[laughing] 待ってよ！</happy></right:far>`のようにタグを書きます。
- 音声は2チャンネルのファイルになり、Ren'Pyは両方のチャンネルを再生します。
- モデルはゲーム全体に適用されます。後から変えるとすべてのセリフが送信し直されるので、長いスクリプトでは先に決めておきます。
- FreeとStarterには、Stereoの体験回数があります。詳しくは[ステレオと定位](https://aniwaffle.com/docs/ja/stereo)をご覧ください。

## オプション

| オプション | 用途 |
| --- | --- |
| `--dry-run` | 何を送信するかを表示して終わります。キーは不要です。何も送信せず、音声も設定も書き込みません。セリフの読み取りはRen'Pyが行うため、Ren'Py自身のファイルは更新されることがあります。 |
| `--all` | すべてのセリフを識別子と状態付きで表示します。確認だけなら`--dry-run`も付けます。 |
| `--voices` | 自分のキーで使えるボイスとライセンスを一覧にします。 |
| `--yes` | 送信やファイルの移動の前に確認しません。スクリプトから使うときのためのものです。`ANIWAFFLE_API_KEY`を設定しておきます。 |
| `--renpy FOLDER` | 別のPython（3.9以降）で実行するときに、Ren'Py SDKのフォルダを指定します。 |

## クレジット

音声の生成には、Aniwaffleのプランのクレジットを使います。`y`と入力するまで、何も送信されません。

- **完成したセリフは送信し直しません。** テキスト、ボイス、モデル、感情が同じなら、コマンドをもう一度実行してもクレジットはかかりません。
- **応答が届かなかったセリフも、クレジットがかかるのは1回だけです。** もう一度実行しても同じです。音声が保存されるまで、プロジェクトの`aniwaffle-orders.json`に注文番号が残ります。それまで、そのセリフは変えないでください。
- **前に作った音声がAniwaffleに残っていないとき**は、最後にそのセリフを示し、すでにクレジットがかかっている可能性があることを知らせます。新しく注文するのは、その次に実行したときだけです。
- 別のテイクがほしいときは、`game/voice`にあるそのセリフのファイルを消して、もう一度実行します。これは新しい注文になります。

Freeは個人利用のみです。商用利用するには、有料プランでKohana、Miharu、Shihoのいずれかを使って音声を生成します。

## 自分で録音した声

`start_bbc63570.wav`のように、セリフの識別子をファイル名にして`game/voice`に保存します。識別子は`--all --dry-run`で確認できます。そのセリフは送信されません。使える形式は`.wav`、`.ogg`、`.opus`、`.mp3`、`.flac`、`.mp2`です。

録音は、ツールを実行する前に済ませます。ツールが終わるまで、音声ファイルと`dialogue.tab`には触らないでください。送信待ちのセリフは、途中で録音を置いても送信され、クレジットがかかることがあります。保存のときにファイルの競合が報告されたら、クレジットを使って作った音声は、表示された`aniwaffle-off`の場所にあります。

## できないこと

- 確認したのは、Linux版のRen'Py 8.6.2です。
- 声が付くのはゲームの元の言語です。翻訳には付きません。
- `[variable]`を含むセリフは、プレイ中にしか内容が決まらないため飛ばします。`aniwaffle.ini`の`[lines]`に読ませる内容を書くと、声が付きます。
- メニューの選択肢と、話し手のいないメニューの質問には声が付きません。Ren'Pyにその仕組みがないためです。
- Freeプランでは、1つのセリフは500文字までです。
- ゲームの`config.auto_voice`が`.wav`以外の形式のときは、変換に[ffmpeg](https://ffmpeg.org)が必要です。

## ライセンス

コードとサンプルの絵は[MIT](LICENSE)です。作った音声には、ボイスのライセンスとAniwaffleのプランの条件が適用されます。
