# MiRai Server for Irodori-TTS Distill

DeNA の Irodori-TTS v4.1 Small PDD 蒸留モデルを、MiRaiHead から利用するための HTTP サーバーです。[V4版の互換サーバー](https://github.com/Snail921/MiRai-Server-for-Irodori-TTS-V4)と同じフォーム形式で音声を要求でき、起動バッチで2ステップ版と4ステップ版を選べます。

## 主な機能

- MiRaiHead 向けの `POST /tts` と PCM 16 bit WAV の返却
- `voices` 内の参照音声、潜在表現、Speaker Inversion 埋め込みからの話者登録
- 起動時のモデル読み込み、LAN 接続用 URL の表示
- Voice Design 用の候補音声生成

## 動作条件

Windows、Git、uv が必要です。以下は NVIDIA GPU 向けの CUDA 12.8 構成です。RTX 4060 Ti、Python 3.11、PyTorch 2.10.0+cu128 で、両モデルのバッチ起動と `/tts` による WAV 生成を確認しています。初回は Hugging Face からモデルを取得します。

## セットアップ

### 1. 公式 Irodori-TTS の環境を作成する

PDD の出力層とサンプラーはランタイムの内部 API を使うため、モデル作者の動作確認済みコミットを指定します。コマンドプロンプトで以下を実行してください。

~~~cmd
git clone https://github.com/Aratako/Irodori-TTS.git Irodori-TTS-PDD
cd Irodori-TTS-PDD
git checkout --detach 89f9d8fbd4d51ea019867ee1197725ede1df13c5
uv sync --locked --python 3.11 --extra cu128
~~~

### 2. サーバーファイルを配置する

[配布ファイルを ZIP でダウンロード](https://github.com/Snail921/MiRai-Server-for-Irodori-TTS-Distill/archive/refs/heads/main.zip)して展開し、中にある Python ファイル2個、起動バッチ2個、LICENSE-PDD.txt を、手順1の `pyproject.toml` と同じ場所へドラッグ＆ドロップします。

~~~text
Irodori-TTS-PDD/
├─ pyproject.toml
├─ .venv/
├─ irodori_tts/
├─ mirai_server.py
├─ irodori_pdd.py
├─ start_mirai_server.bat
├─ start_mirai_server_4step.bat
├─ LICENSE-PDD.txt
└─ voices/                      （初回起動時に作成）
~~~

### 3. サーバーを起動する

| 使用モデル | ダブルクリックするバッチ |
| --- | --- |
| v4.1 Small PDD 2-step | `start_mirai_server.bat` |
| v4.1 Small PDD 4-step | `start_mirai_server_4step.bat` |

初回は選んだモデルの取得と読み込みが終わり、`Uvicorn running` と表示されるまで待ちます。切り替えるときは、使用中のサーバーを Ctrl+C で終了して、もう一方のバッチを起動してください。

## MiRaiHead 側の接続先

同じ PC では `http://127.0.0.1:5000/`、別端末では起動画面の LAN 用 URL を指定します。両モデルで同じ URL と話者フォルダーを使用します。サーバーには認証機能がないため、LAN 内で使用してください。

## 話者データの配置

たとえば `voices/ミライ.speaker.safetensors` または `voices/ミライ.wav` を配置し、MiRaiHead の `speaker_id` に `ミライ` を指定します。複数の参照音声は `voices/ミライ/01.wav` のようにまとめられます。同じ ID では Speaker Inversion 埋め込み、潜在表現、参照音声の順に優先します。追加した話者は次のリクエストから利用できます。未登録の ID は参照なしで合成されます。

## API

| メソッド | パス | 内容 |
| --- | --- | --- |
| GET | `/health` | モデル名、リビジョン、読み込み状態 |
| GET | `/voices` | 話者 ID と登録形式 |
| POST | `/tts` | フォームの本文を読み上げ、WAV を返す |
| POST | `/voice-design` | 候補 WAV とメタデータを ZIP で返す |

`/tts` は `multipart/form-data` で必須の `text` と、任意の `speaker_id`、`caption`、`seed`、`format=wav` などを受け取ります。従来の `num_steps` や CFG フィールドも送れますが、生成には起動時に選んだモデル固有のステップ数と蒸留済みの誘導を使用します。

~~~cmd
curl.exe -f http://127.0.0.1:5000/tts -F "text=こんにちは。音声のテストです。" -F "format=wav" -o test.wav
~~~

全項目は起動中の `http://127.0.0.1:5000/docs` で確認できます。

## 環境変数

| 環境変数 | 既定値 | 用途 |
| --- | --- | --- |
| `MIRAI_IRODORI_HOST` | `0.0.0.0` | 待ち受けアドレス |
| `MIRAI_IRODORI_PORT` | `5000` | 待ち受けポート |
| `MIRAI_IRODORI_VOICES_DIR` | `voices` | 登録話者フォルダー |
| `MIRAI_IRODORI_MODEL_DEVICE` / `MIRAI_IRODORI_CODEC_DEVICE` | `auto` | モデル／コーデックの実行デバイス |

## トラブルシューティング

- バッチが仮想環境を見つけられない場合は、手順1が完了し、バッチと同じ場所に `.venv/Scripts/python.exe` があるか確認してください。
- ポートが使用中の場合は、先に起動したサーバーを終了するか、起動前に `MIRAI_IRODORI_PORT` を変更し、MiRaiHead にも同じポートを設定してください。
- 指定した声にならない場合は `/voices` で ID を確認してください。`/tts` の応答ヘッダー `X-Irodori-Voice-Fallback: true` は話者が見つからなかったことを示します。

## 関連リンク・利用条件

- [Irodori-TTS 公式ランタイム](https://github.com/Aratako/Irodori-TTS)
- [MiRai Server for Irodori-TTS V4](https://github.com/Snail921/MiRai-Server-for-Irodori-TTS-V4)
- [DeNA PDD 2ステップ版の説明・利用条件](https://huggingface.co/dena-ai/Irodori-TTS-v4.1-Small-PDD-2step/blob/main/README_JA.md)
- [DeNA PDD 4ステップ版の説明・利用条件](https://huggingface.co/dena-ai/Irodori-TTS-v4.1-Small-PDD-4step/blob/main/README_JA.md)
- [モデルカードから取り込んだ PDD 実装のライセンス](LICENSE-PDD.txt)
