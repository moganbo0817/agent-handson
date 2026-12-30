from dotenv import load_dotenv
from google import genai

load_dotenv()  # .env の中身を環境変数に読み込む
client = genai.Client()  # キーは環境変数 GEMINI_API_KEY から読む

res = client.models.generate_content(
    model="gemini-3.8-flash",
    contents="経費の締切はいつ？",
)
print(res.text)
