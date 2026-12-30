# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## このリポジトリについて

フレームワークなしで、LLM の API だけを使って小さなエージェントを自作するハンズオン。LLM は無料枠のある Gemini API（Python の `google-genai` パッケージ、`client.models.generate_content`）を使う。引き継ぎメモは Claude API 前提だが、無料で使うために Gemini に切り替えた。目的は完成品ではなく仕組みの理解。経緯と開始時点のサンプルコードは `agent-handoff.md` にある（作業前に読むこと）。

2026-12-30 にそれまでのコードを破棄し、細かい段階に分けてやり直している。各段階は `stepN.py` として別ファイルにし、前の段階との差分だけを足す。ビルド、リント、テストの仕組みはまだない。ユーザーとのやりとりは日本語で行う。

実行（PowerShell）: `.\.venv\Scripts\Activate.ps1` → `python stepN.py`

## 進め方（ユーザーとの合意事項）

- 一度に全部作らない。1 ステップずつ実装し、ユーザーが実行して確認してから次へ進む
- 理解が目的なので、エージェントのループやツール実行は自前で書く。エージェントフレームワークや SDK のツールランナーで置き換えない
- 段階（細かく分けた版）:
  1. API を 1 回呼んで返事を表示する（ツールなし）
  2. `system_instruction` でルールを渡す
  3. 履歴を自分で持ち、2 往復の会話をする
  4. ツール定義を渡し、モデルが関数呼び出しを返すのを見る（まだ実行しない）
  5. 関数を実行して結果を返し、最終回答を得る
  6. ループにして、毎回 `contents` を表示する（引き継ぎメモのサンプル相当）
  7. `search_docs` を `docs/` 内の md ファイルの単純なキーワード検索に置き換える
  8. 回答ルールを `AGENT.md` に切り出し、`system` に渡す
  9. 質問と期待する答えのセット（最終的に 20 件ほど）をまとめて流して評価する
  10. 余力があれば `search_docs` を MCP サーバーとして切り出す
- 後で TypeScript + AI SDK 版も検討している

## アーキテクチャ（段階 6 で目指す形）

エージェント = LLM + ツール + ループ。

- `contents`（Claude 版の `messages` にあたる）はアプリ側が持つ会話履歴。API は状態を持たないので、system プロンプト、ツール定義、履歴全体を毎回渡す
- ループ: `generate_content` を呼び、`res.candidates[0].content`（role は `model`）をそのまま `contents` に追加する（思考の署名を保つため、作り直さない）。`res.function_calls` が空ならテキストを表示して終了。それ以外は各関数呼び出しをアプリが実行し、`types.Part.from_function_response` をまとめて 1 つの `user` の Content で返す
- 最大ループ回数（現在 10）で暴走を止める
- モデル: `gemini-3.5-flash-lite`（無料枠あり。約 1.6 秒で応答）。`gemini-3.8-flash` は無料枠だと簡単な質問でも 1〜3 分以上待たされた（通信ではなくサーバーの応答待ち）ので使わない。Google は Interactions API を新しい推奨にしているが、履歴を自分で持つ形を学ぶため `generate_content` を使う

## 制約

- API キーは `.env` の `GEMINI_API_KEY` に置き、各スクリプトの先頭で `load_dotenv()` して読む（要 `python-dotenv`）。`.env` は `.gitignore` 済み。キーをコード、md、Git に書かない
- `docs/` には架空の規程だけを置き、実在の社内文書は入れない
- ファイルを読むツールは、読める範囲をコードで `docs/` 内に限定する（パストラバーサルを防ぐ）。守る必要があることはプロンプトではなく権限やコードで守る
- 無料枠では送った内容がサービス改善に使われうるので、架空のデータしか送らない
- API でエラーが出たら公式ドキュメントで仕様を確認する: https://ai.google.dev/gemini-api/docs/function-calling
