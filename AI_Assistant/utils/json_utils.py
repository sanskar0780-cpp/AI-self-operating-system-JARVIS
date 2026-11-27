import re
import json

def extract_json(text):
    try:
        text = clean_json(text)

        # Extract JSON block
        match = re.search(r'(\[.*\]|\{.*\})', text, re.DOTALL)
        if not match:
            return None

        parsed = json.loads(match.group())

        if isinstance(parsed, dict):
            return [parsed]

        return parsed

    except Exception as e:
        print("JSON parse error:", e)
        return None

def clean_json(text):
    text = text.replace("{{", "{").replace("}}", "}")
    return text
