from openai import OpenAI
from groq import Groq
import os
from dotenv import load_dotenv
import base64

INTERRUPT = False

load_dotenv()

ai_client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key = os.getenv("superman_api")
)

ai_client2 = Groq(
    api_key= os.getenv("groq_api")
)

def encode_image(path):
    with open(path, "rb") as img:
        return base64.b64encode(img.read()).decode("utf-8")