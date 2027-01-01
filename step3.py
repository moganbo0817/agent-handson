from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()  # .env の中身を環境変数に読み込む
client = genai.Client()  # キーは環境変数 GEMINI_API_KEY から読む

# ルール（system instruction）は AGENT.md に置き、毎回読み込んでモデルに渡す
RULE = Path(__file__).with_name("AGENT.md").read_text(encoding="utf-8")
# RULE = RULE.split("<!-- 段階5から -->")[0]  # 段階5で足したルールを外して試すなら、この行の先頭の # を消す
config = types.GenerateContentConfig(system_instruction=RULE)

# 会話履歴。API は何も覚えていないので、アプリがこのリストに積んで毎回全部送る
contents = []


def ask(question):
    contents.append(types.Content(role="user", parts=[types.Part(text=question)]))
    res = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=contents,  # 1回目からの履歴を全部送る
        config=config,
    )
    contents.append(res.candidates[0].content)  # モデルの答えも履歴に足す（role は "model"）
    return res.text


print(ask("カフェインが入っている飲み物を1つ教えて。"))
print(f"（履歴: {len(contents)} 件）")

# もう1つ探すかはユーザーが決める。y の間は続け、それ以外で終わる
while input("もう1つ探す？ (y/n): ").strip().lower() == "y":
    print(ask("それ以外でもう1つ。"))
    print(f"（履歴: {len(contents)} 件）")
