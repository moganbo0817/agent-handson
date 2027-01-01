from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()  # .env の中身を環境変数に読み込む
client = genai.Client()  # キーは環境変数 GEMINI_API_KEY から読む

# ルール（system instruction）は AGENT.md に置き、毎回読み込んでモデルに渡す
RULE = Path(__file__).with_name("AGENT.md").read_text(encoding="utf-8")
# RULE = RULE.split("<!-- 段階5から -->")[0]  # 段階5で足したルールを外して試すなら、この行の先頭の # を消す

res = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="カフェインが入っている飲み物を1つ教えて。",
    config=types.GenerateContentConfig(system_instruction=RULE),
)
print(res.text)
