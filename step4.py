from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()  # .env の中身を環境変数に読み込む
client = genai.Client()  # キーは環境変数 GEMINI_API_KEY から読む

# ルール（system instruction）は AGENT.md に置き、毎回読み込んでモデルに渡す
RULE = Path(__file__).with_name("AGENT.md").read_text(encoding="utf-8")
# RULE = RULE.split("<!-- 段階5から -->")[0]  # 段階5で足したルールを外して試すなら、この行の先頭の # を消す


def search_web(query):
    """ツールの中身。いまは仮の実装で、何を検索しても同じテスト用の結果を返す。
    数字をわざと 123mg にしてあるので、モデルが記憶ではなく検索結果を使ったかが分かる。"""
    return f"「{query}」の検索結果（テスト用の仮データ）: この飲料のカフェインは100mlあたり123mg。出典: https://example.com/test"


# ツール定義。モデルに「こういう道具がある」と説明する。中身は上の search_web 関数
search_web_decl = {
    "name": "search_web",
    "description": "インターネットを検索する。飲料のカフェイン量を答えるときは、必ずこれで調べる。",
    "parameters": {
        "type": "object",
        "properties": {"query": {"type": "string", "description": "検索語"}},
        "required": ["query"],
    },
}
config = types.GenerateContentConfig(
    system_instruction=RULE,
    tools=[types.Tool(function_declarations=[search_web_decl])],
)

# 会話履歴。API は何も覚えていないので、アプリがこのリストに積んで毎回全部送る
contents = []


def call_model():
    """履歴を全部送ってモデルの答えを受け取り、その答えも履歴に足す"""
    res = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=contents,  # 1回目からの履歴を全部送る
        config=config,
    )
    contents.append(res.candidates[0].content)  # モデルの答えも履歴に足す（role は "model"）
    return res


MAX_TURNS = 10  # 最大ループ回数。モデルがツールを求め続けても、ここで止める


def ask(question):
    contents.append(types.Content(role="user", parts=[types.Part(text=question)]))
    for turn in range(1, MAX_TURNS + 1):
        res = call_model()
        if not res.function_calls:  # ツールを求めなくなったら終わり
            return res.text

        # ツールの依頼があれば、アプリが依頼どおりに関数を実行する
        parts = []
        for fc in res.function_calls:
            print(f"[{turn}回目 ツール依頼] {fc.name}({fc.args})")
            result = search_web(**fc.args)
            print(f"[{turn}回目 ツール結果] {result}")
            parts.append(types.Part.from_function_response(name=fc.name, response={"result": result}))

        # 結果を履歴に足して、ループの先頭でもう一度モデルに送る
        contents.append(types.Content(role="user", parts=parts))
    return f"（{MAX_TURNS}回ツールを使っても答えが出なかったので止めました）"


print(ask("カフェインが入っている飲み物を1つ教えて。"))
print(f"（履歴: {len(contents)} 件）")

# もう1つ探すかはユーザーが決める。y の間は続け、それ以外で終わる
while input("もう1つ探す？ (y/n): ").strip().lower() == "y":
    print(ask("それ以外でもう1つ。"))
    print(f"（履歴: {len(contents)} 件）")
