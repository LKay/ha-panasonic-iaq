<div align="center">

<img src="custom_components/panasonic_iaq/brand/icon.png" width="128" alt="">

# Panasonic IAQ for Home Assistant

*全館空調向け Panasonic IAQ ポータルのローカル操作。*

</div>

<hr/>

<p align="center"><a href="README.md">English</a> | 日本語</p>

パナソニックの全館空調システムを Home Assistant から操作するためのインテグレーション（統合）です。
ご家庭のネットワーク内にあるコントローラーの Web 画面「IAQ ポータル」に接続します。ECHONET Lite は
必要ありません。

このプロジェクトはパナソニックとは関係がなく、パナソニックのサポート対象でもありません。

名前や状態の表示は、Home Assistant の言語設定に合わせて日本語または英語になります。

## ネットワークの設定

> [!WARNING]
> Home Assistant と IAQ ポータルは、同じローカルネットワークにある必要があります。Home Assistant は
> HTTP でポータルに直接接続します。リバースプロキシ経由では動きません。

## 動作を確認した機器

| 型番 | ファームウェア |
| --- | --- |
| Panasonic FY-SSC30 | Ver.1.40L-01 |

ほかの型番やファームウェアで試した方は、
[結果を教えてください](https://github.com/LKay/ha-panasonic-iaq/issues/new?template=device_report.yml)。

## 必要なもの

- Home Assistant 2026.12 以降
- ポータルのアドレス（コントローラーの IP アドレスは固定しておくと便利です）
- コントローラーに表示されるパスワード

## インストール

### Marketplace（旧 HACS）から

[![Home Assistant にリポジトリを追加](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=LKay&repository=ha-panasonic-iaq&category=integration)

上のボタンを押すか、次の手順で追加します。

1. **設定 > Marketplace** を開き、右上の **リンクから追加** を選びます。
2. `https://github.com/LKay/ha-panasonic-iaq` を貼り付けて **追加** を選びます。種類を聞かれたら
   **統合** を選びます。
3. **Marketplace** で **Panasonic IAQ** を探してダウンロードします。
4. Home Assistant を再起動します。

管理者権限と GitHub との連携が必要です。Marketplace でインストールできるのは公開済みのリリースだけです。

### Marketplace を使わない場合

1. [最新のリリース](https://github.com/LKay/ha-panasonic-iaq/releases/latest)から `panasonic_iaq.zip`
   をダウンロードします。
2. Home Assistant の設定フォルダーにある `custom_components/panasonic_iaq` に展開します。
3. Home Assistant を再起動します。

## セットアップ

**設定 > デバイスとサービス > 統合を追加** で **Panasonic IAQ** を選び、ポータルのアドレスとパスワードを
入力します。

コントローラーが複数ある場合は、台数分だけ追加してください。パスワードが変わると、Home Assistant が
新しいパスワードの入力を求めます。

## 使える機能

| エンティティ | 内容 |
| --- | --- |
| メインのサーモスタット | 設定温度の変更と、自動・暖房・冷房・オフの切り替え。オフにすると家全体の空調が止まります。ポータルには室温の情報がありません。 |
| ゾーンと部屋 | メインの設定温度に対して、低め (-2)、-1、基準温度 (0)、+1、高め (+2) から選びます。暖房と冷房は別々に記憶されます。 |
| 運転モード | 自動、自動セーブ、手動。自動セーブを使うには、ポータルで省エネのスケジュールを設定しておく必要があります。 |
| おでかけモード | オンとオフの切り替え。 |
| おでかけ時間 | おでかけモードの長さ（2〜12時間）。 |
| 冷房・暖房の開始日 | 自動モードで冷房と暖房が切り替わる月日（毎年）。 |
| 操作音と画面の明るさ | コントローラー本体の設定。 |
| 空調の状態 | 暖房、冷房、停止。 |
| 接続状態 | 直近のポータルへの接続が成功したかどうか。 |
| 型番、機器ID、ファームウェアバージョン | コントローラーの情報。 |

状態は約3秒ごとに読み込みます。ゾーン、部屋、冷暖房の開始日、機器の情報は起動時にだけ読み込むため、
ポータルで変更した場合は統合を再読み込みしてください。

## 困ったとき

- **接続できない:** 同じネットワークから `http://<アドレス>/iaq/login` が開けるか、コントローラーの時計が
  合っているかを確認してください。パスワードを何度か間違えると、ポータルは10分間ログインを受け付けません。
- **別の端末がポータルを使用中と表示される:** 約2分待ってから、もう一度試してください。
- **ゾーンや部屋を変更できない:** ゾーンと部屋はメインの運転に従うため、冷房か暖房が運転中である必要が
  あります。

そのほかの問題は、[Issue を作成](https://github.com/LKay/ha-panasonic-iaq/issues)して Home Assistant の
ログを添えてください。パスワードやアドレスは削除してから投稿してください。

## 削除

**設定 > デバイスとサービス** で登録を削除し、Marketplace でダウンロードを削除（またはフォルダーを削除）
してから Home Assistant を再起動します。

## 開発への参加

不具合の報告、機器の報告、プルリクエストを歓迎します。

- 大きな変更は、先に Issue を作成して相談してください。
- 変更は小さくまとめてください。[AGENTS.md](AGENTS.md) のルールは人にも適用されます。
- コミットメッセージとプルリクエストのタイトルは
  [Conventional Commits](https://www.conventionalcommits.org/) の形式で書いてください。変更履歴はここから
  作られます。
- テストを追加・更新してください。自分のものではないコントローラーに、テストの命令を送らないでください。
- パスワード、アドレス、セッショントークン、ポータルの画面をそのまま保存したものは、コミットや投稿を
  しないでください。

## 開発

[uv](https://docs.astral.sh/uv/) が必要です（適切なバージョンの Python も自動でインストールされます）。
[Node.js](https://nodejs.org/) はエージェントのスキルを使う場合だけ必要です。

```bash
git clone https://github.com/LKay/ha-panasonic-iaq.git
cd ha-panasonic-iaq
uv sync
uv run ruff check
uv run ruff format --check
uv run pytest
```

テストは模擬ポータルを使って Home Assistant を動かすので、コントローラーは不要です。自分の
Home Assistant で試すには、`custom_components/panasonic_iaq` を `custom_components` フォルダーに
コピーして再起動してください。

コードは `custom_components/panasonic_iaq` にあります。`api.py` がポータルと通信し、`coordinator.py` が
定期的に状態を読み込みます。エンティティは種類ごとにファイルが分かれています。ポータルの仕組みは
[docs/portal.md](docs/portal.md)（英語）にまとめています。

翻訳は `translations/en.json` と `translations/ja.json` にあります。README を変更するときは、
[英語版](README.md)も一緒に更新してください。

### エージェントのスキル

コーディングエージェントは [AGENTS.md](AGENTS.md) に従います。スキルは `.agents/skills` にあり、
Claude Code 用に `.claude/skills` からリンクしています。`ha-integration-knowledge` はこのリポジトリの
ものです。そのほかは `skills-lock.json` に記載されていてコミットされません。次のコマンドで
インストールします。

```bash
npx skills install
```

リポジトリに独自のスキルを追加する場合は、同じ場所に置いて `.gitignore` に記載してください。

## ライセンス

[MIT](LICENSE)
