# アバターシミュレーター 日本語版（非公式・オフライン版）

TalesWeaver アバターシミュレーター（TalesDB）の日本語ローカル版です。
元のデータをそのまま流用し、UIは日本語のみです。

## 対応状況

- ベンヤ（13）… 表示できます（全数監査で欠落ゼロ）
- イソレット（14）… 表示できます（全数監査で欠落ゼロ）
- リーチェ（17）… 表示できます（全数監査で欠落ゼロ）
- ボリス（1）… 表示できます（全数監査で欠落ゼロ）
- ルシアン（0）… 表示できます（全数監査で欠落ゼロ）
- マキシミン（2）… 表示できます（全数監査で欠落ゼロ）
- シベリン（3）… 表示できます（全数監査で欠落ゼロ）
- ジョシュア（4）… 表示できます（全数監査で欠落ゼロ）
- ランジエ（5）… 表示できます（全数監査で欠落ゼロ）
- イサック（6）… 表示できます（全数監査で欠落ゼロ）
- ミラ（7）… 表示できます（全数監査で欠落ゼロ）
- ティチエル（8）… 表示できます（全数監査で欠落ゼロ）
- イスピン（9）… 表示できます（全数監査で欠落ゼロ）
- ナヤトレイ（10）… 表示できます（全数監査で欠落ゼロ）
- アナイス（11）… 表示できます（全数監査で欠落ゼロ）
- クロエ（12）… 表示できます（全数監査で欠落ゼロ）
- ロアミニ（15）… 表示できます（全数監査で欠落ゼロ）
- ノクターン（16）… 表示できます（全数監査で欠落ゼロ）
- イェフネン（18）… 表示できます（全数監査で欠落ゼロ）
- 全19キャラ表示できます（変身マントも選択可能）
- キャラ変更は画面上部のドロップダウンメニュー（キャラクター名）で行います
- 「JSON保存」でアバター状態をJSONファイルに書き出し、「JSON読込」で再現できます（PNG保存・マイコーデも従来どおり）

アイテム名・ヘア名は日本語表示です。公式日本語名が確認できた97点は
「公式」バッジ付き、それ以外は韓国語からの翻訳で、ゲーム内表記と
異なる場合があります。辞書は `avatar-name-translations.json` です。

## ローカルで開く

`index.html` と同じ場所に `data/` フォルダがある状態で、
`index.html` を Chrome で開いてください。サーバー不要・完全オフラインです。
ZIPの中から直接開いたり、`index.html` だけを移動したりしないでください。

## GitHub Pages で公開する

このリポジトリのルートに `index.html` と `data/` がある状態で、
GitHub の Settings → Pages → Build and deployment で
「Deploy from a branch」、ブランチ `main` / フォルダ `/ (root)` を選ぶと、
`https://laxidattr-code.github.io/tw-avatar-offline/` で表示できます。

注意:
- リポジトリが private の場合、GitHub Free では Pages を使えません
  （public リポジトリが必要）。private のまま公開するには
  GitHub Pro 以上のプランが必要です。
- private リポジトリから公開しても、Pages サイト自体は
  URLを知っていれば誰でも開ける状態になります
  （サイト自体を非公開にするのは Enterprise Cloud の組織のみ）。
- `data/` は約330MB・約1.7万ファイルあります。git push する場合は
  時間がかかります。1ファイル100MB制限には触れません。

### ローカルから push する場合

```sh
git init
git add -A
git commit -m "Japanese avatar simulator: Boris/Benya/Isolet/Liche"
git branch -M main
git remote add origin https://github.com/laxidattr-code/tw-avatar-offline.git
git push -u origin main --force
```

既存リポジトリを置き換える場合は `--force` が必要です。
push 後、上記の Pages 設定を行ってください。

## データ追加手順

キャラ追加は、元のシミュレーターの Console に
`tools/*-oneshot-snippet.js` のような一発取得スニペットを1回貼り、
ダウンロードされた `*-anim.json.gz` / `*-tex-*.json.gz` を取り込みます。
取得時は間隔を空け、403が出たら即停止して数分待ってください
（idxの403は染色対象外としてスキップ）。

監査では、アイテム／ヘアのanimだけでなく、切り替え先データ
（weapon_body全キー、拡張衣装の髪なし版、目・リップ、変身マント、
足跡、汎用anim）と、既存animが参照するtex・染色用idxまで
全数列挙して欠落ゼロを確認してから、キャラを有効化してください。
tex/idxは base64 埋め込みJS形式（`data/tex/<id>.js` / `<id>.idx.js`）で
置く必要があります（Chrome file:// でのPNG保存・染色対応のため）。

## 注意

非公式のファンメイド・シミュレーターです。Nexon Koreaとは関係ありません。
画像の著作権はNexon Koreaに帰属します。データ出典: TalesDB
https://talesdb.xyz/simulator/avatar/
