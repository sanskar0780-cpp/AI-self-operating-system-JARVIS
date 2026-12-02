from openai import OpenAI
from google import genai
from groq import Groq
import os
from dotenv import load_dotenv
import base64
from pydantic import BaseModel

INTERRUPT = False

load_dotenv()

ai_client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key = os.getenv("superman_api")
)

ai_client2 = Groq(
    api_key= os.getenv("groq_api")
)

ai_client3 = genai.Client(
    api_key= os.getenv("gemini_api")
)

TASK_PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "objective": {
            "type": "string"
        },
        "plan_status": {
            "type": "string",
            "enum": ["ready", "needs_clarification"]
        },
        "clarification_question": {
            "type": "string"
        },
        "steps": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "goal": {"type": "string"},
                    "target_app": {"type": "string"},
                    "depends_on": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "verification": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "kind": {
                                    "type": "string",
                                    "enum": [
                                        "window_title_contains",
                                        "visible_text_contains",
                                        "url_contains",
                                        "process_running"
                                    ]
                                },
                                "expected": {"type": "string"}
                            },
                            "required": ["kind", "expected"]
                        }
                    },
                    "requires_approval": {"type": "boolean"},
                    "approval_reason": {"type": "string"}
                },
                "required": [
                    "id",
                    "goal",
                    "target_app",
                    "depends_on",
                    "verification",
                    "requires_approval",
                    "approval_reason"
                ]
            }
        }
    },
    "required": [
        "objective",
        "plan_status",
        "clarification_question",
        "steps"
    ]
}

def encode_image(path):
    with open(path, "rb") as img:
        return base64.b64encode(img.read()).decode("utf-8")