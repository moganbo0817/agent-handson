from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from tavily import TavilyClient

load_dotenv()  # .env の中身を環境変数に読み込む
client = genai.Client()  # キーは環境変数 GEMINI_API_KEY から読む

# ルール（system instruction）は AGENT.md に置き、毎回読み込んでモデルに渡す
RULE = Path(__file__).with_name("AGENT.md").read_text(encoding="utf-8")

tavily = TavilyClient()  # キーは環境変数 TAVILY_API_KEY から読む


def search_web(query):
    """ツールの中身。Tavily でインターネットを検索し、上位の結果を返す"""
    res = tavily.search(query, max_results=5)
    # モデルに渡すのは、タイトル、URL、本文の抜粋だけにする（長すぎると無駄が多い）
    return [
        {"title": r["title"], "url": r["url"], "content": r["content"][:500]}
        for r in res["results"]
    ]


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
            for r in result:
                print(f"[{turn}回目 ツール結果] {r['title']} - {r['url']}")
            parts.append(types.Part.from_function_response(name=fc.name, response={"results": result}))

        # 結果を履歴に足して、ループの先頭でもう一度モデルに送る
        contents.append(types.Content(role="user", parts=parts))
    return f"（{MAX_TURNS}回ツールを使っても答えが出なかったので止めました）"


print(ask("カフェインが入っている飲み物を1つ教えて。"))
print(f"（履歴: {len(contents)} 件）")

# もう1つ探すかはユーザーが決める。y の間は続け、それ以外で終わる
while input("もう1つ探す？ (y/n): ").strip().lower() == "y":
    print(ask("それ以外でもう1つ。"))
    print(f"（履歴: {len(contents)} 件）")
