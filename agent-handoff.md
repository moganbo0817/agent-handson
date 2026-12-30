# AIエージェント自作ハンズオン 引き継ぎメモ

2026-12-28にClaudeのチャットで話した内容の要約。Claude Codeはこれを読んで、続きから手伝ってほしい。

## 目的

ライブラリを使わず、LLMのAPIだけで小さなエージェントを自作し、仕組みを手で理解する。

- 言語: Python（後でTypeScript + AI SDKも検討）
- LLM: Claude API（`anthropic` パッケージ）
- 完成品よりも理解が目的。一度に全部作らず、1ステップずつ動かして確認しながら進める

## 理解済みのこと

- エージェント = LLM + ツール + ループ
- LLMは毎回まっさら。ルール、履歴、資料、ツール定義は毎回アプリが渡す
- ツールはLLMが指名し、アプリが実行して結果を返す
- ループはLLMがツールを求めなくなったら終わる。答えの良し悪しは別に検査が必要
- お作法のmdは毎回渡す。スキルは必要なときだけ読む手順書
- RAGは関連する文章を検索して渡すこと。学習ではない
- MCPはツールをアプリにつなぐ規約。A2Aはエージェント同士をつなぐ規約
- 破られて困ることはmdではなく、権限やコードで守る

## 進め方

1. 下のサンプルを動かす（`search_docs` は仮のまま）
2. `messages` を毎回表示し、履歴が積み上がる様子を見る
3. `search_docs` を `docs/` フォルダのmdファイルの検索に替える。まずは単純なキーワード検索でよい
4. 答え方のルールを `AGENT.md` に切り出し、`system` に渡す
5. 質問と期待する答えを数件から用意し、まとめて流して結果を見る（最終的に20件ほど）
6. 余力があれば、`search_docs` をMCPサーバーとして切り出す

今回の目標は3まで。

## 開始時点のサンプル（未実行）

```python
import anthropic

client = anthropic.Anthropic()  # キーは環境変数 ANTHROPIC_API_KEY から読む


def search_docs(query):
    return f"「{query}」の結果：経費の締切は毎月25日"  # 仮の実装


tools = [{
    "name": "search_docs",
    "description": "社内規程を検索する。社内ルールの質問では必ず使う。",
    "input_schema": {
        "type": "object",
        "properties": {"query": {"type": "string", "description": "検索語"}},
        "required": ["query"],
    },
}]
messages = [{"role": "user", "content": "経費の締切はいつ？"}]

for _ in range(10):  # 最大ループ回数
    res = client.messages.create(
        model="claude-sonnet-5-6",
        max_tokens=4096,
        system="あなたは社内ヘルプ担当。検索結果にないことは「不明」と答える。",
        tools=tools,
        messages=messages,
    )
    messages.append({"role": "assistant", "content": res.content})
    if res.stop_reason != "tool_use":
        print("".join(b.text for b in res.content if b.type == "text"))
        break
    messages.append({"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": b.id,
         "content": search_docs(**b.input)}
        for b in res.content if b.type == "tool_use"
    ]})
```

## 注意

- APIキーはコード、md、Gitに書かない。`.env` を使う場合は `.gitignore` に入れる
- `docs/` には架空の規程を使い、実際の社内文書は入れない
- ファイルを読むツールは、読める範囲を `docs/` の中に限定する
- APIの仕様は変わるので、エラーが出たら公式ドキュメントを確認する
  https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview
