# このプロジェクトの GitHub 運用

- このプロジェクトの GitHub 操作には TW 専用アカウント `laxidattr-code` だけを使う。ほかのアカウントで代行しない。
- コミットの作成前に、リポジトリローカルの `user.name` が `laxidattr-code`、`user.email` が `366806046+laxidattr-code@users.noreply.github.com` であることを確かめる。Git のグローバル設定は変更しない。
- リポジトリの作成・プッシュ等の前に、`gh api user --jq .login` が `laxidattr-code` を返すことと、送信先のリポジトリを確認する。認証アカウントが違う、または送信先が未設定の場合は、GitHub に書き込まずユーザーに知らせる。
- 既存のコミットには旧アカウントの著者情報が含まれる。専用アカウントとの紐づきを避ける場合は、既存履歴をそのまま公開しない。
- このファイルや `.env`、リポジトリに、GitHub のトークン・パスワードを書かない。認証情報は GitHub CLI の認証ストアで管理する。
