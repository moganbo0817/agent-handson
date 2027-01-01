# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## このリポジトリについて

フレームワークなしで、LLM の API だけを使って小さなエージェントを自作するハンズオン。LLM は無料枠のある Gemini API（Python の `google-genai` パッケージ、`client.models.generate_content`）を使う。引き継ぎメモは Claude API 前提だが、無料で使うために Gemini に切り替えた。目的は完成品ではなく仕組みの理解。経緯と開始時点のサンプルコードは `agent-handoff.md` にある（作業前に読むこと）。

2026-12-30 にそれまでのコードを破棄し、細かい段階に分けてやり直している。各段階は `stepN.py` として別ファイルにし、前の段階との差分だけを足す。ビルド、リント、テストの仕組みはまだない。ユーザーとのやりとりは日本語で行う。

実行（PowerShell）: `.\.venv\Scripts\Activate.ps1` → `python stepN.py`

## 最終的に作りたいもの

日本で販売されているカフェイン入り飲料を探して登録していくエージェント。

- 登録済みの飲料一覧を渡すと、まだ登録されていない飲料をインターネットで検索して見つけ、飲料名と 100ml あたりのカフェイン量（出典付き）を返す
- 重複の防止は LLM 任せにせず、コードで登録済み一覧と突き合わせる（表記ゆれも考慮）。重複ならツール結果で選び直させる
- カフェイン量は LLM の知識から作らせない。検索で見つけた出典の値を使う
- Gemini 組み込みの Google 検索（grounding）は、このキーの無料枠では 429 になり使えなかった（2026-12-30 確認）。検索は自前のツールとして外部の検索 API を呼ぶ

## 進め方（ユーザーとの合意事項）

- 一度に全部作らない。1 ステップずつ実装し、ユーザーが実行して確認してから次へ進む
- 理解が目的なので、エージェントのループやツール実行は自前で書く。エージェントフレームワークや SDK のツールランナーで置き換えない
- 段階（stepN.py の N と一致させる）:
  1. ✅ API を 1 回呼んで返事を表示する（ツールなし）
  2. ✅ ルールを `AGENT.md` に置き、読み込んで `system_instruction` に渡す
  3. ✅ 履歴（`contents`）をアプリが持ち、続けるかをユーザーが `y/n` で選ぶ
  4. ✅ ツール定義を渡し、依頼された関数を実行して結果を返す。ツールを求めなくなるまでループする（`MAX_TURNS` で上限）。`search_web` はまだ仮実装
  5. ✅ `search_web` を Tavily（`tavily-python`）の検索に置き換える。`AGENT.md` の `<!-- 段階5から -->` 以降に出典と公式サイト優先のルールを足した。step2〜4 には、その部分を切り取って試すためのコメント行がある
  6. 登録済みの飲料一覧を渡し、重複をコードで確認して選び直させる
  7. 質問と期待する答えのセット（最終的に 20 件ほど）をまとめて流して評価する
  8. 余力があれば検索ツールを MCP サーバーとして切り出す
- 後で TypeScript + AI SDK 版も検討している

## アーキテクチャ（step4.py の形）

エージェント = LLM + ツール + ループ。

- `contents`（Claude 版の `messages` にあたる）はアプリ側が持つ会話履歴。API は状態を持たないので、system プロンプト、ツール定義、履歴全体を毎回渡す
- ループ: `generate_content` を呼び、`res.candidates[0].content`（role は `model`）をそのまま `contents` に追加する（思考の署名を保つため、作り直さない）。`res.function_calls` が空ならテキストを表示して終了。それ以外は各関数呼び出しをアプリが実行し、`types.Part.from_function_response` をまとめて 1 つの `user` の Content で返す
- 最大ループ回数（現在 10）で暴走を止める
- モデル: `gemini-3.5-flash-lite`（無料枠あり。約 1.6 秒で応答）。`gemini-3.8-flash` は無料枠だと簡単な質問でも 1〜3 分以上待たされた（通信ではなくサーバーの応答待ち）ので使わない。Google は Interactions API を新しい推奨にしているが、履歴を自分で持つ形を学ぶため `generate_content` を使う

## 制約

- API キーは `.env` の `GEMINI_API_KEY` と `TAVILY_API_KEY` に置き、各スクリプトの先頭で `load_dotenv()` して読む（要 `python-dotenv`）。`.env` は `.gitignore` 済み。キーをコード、md、Git に書かない
- `docs/` には架空の規程だけを置き、実在の社内文書は入れない
- ファイルを読むツールは、読める範囲をコードで `docs/` 内に限定する（パストラバーサルを防ぐ）。守る必要があることはプロンプトではなく権限やコードで守る
- 無料枠では送った内容がサービス改善に使われうるので、架空のデータしか送らない
- API でエラーが出たら公式ドキュメントで仕様を確認する: https://ai.google.dev/gemini-api/docs/function-calling
