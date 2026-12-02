import json
from memory.chat_history import CHAT_HISTORY, ACTION_HISTORY
from utils.config import ai_client, encode_image, ai_client2, ai_client3, TASK_PLAN_SCHEMA
from prompts import WEB_PROMPT_STD, SYSTEM_PROMPT_STD, GEMINI_TASK_PROMPT


def ask_ai(prompt ,used_for):
    try:
        if used_for == 'mail':
            response = ai_client2.chat.completions.create(
                model="openai/gpt-oss-20b",
                max_tokens=500,
                messages=[
                    {"role": "system", "content": "You are an AI which is supposed to write body of the mail, keep it simple.Dont write the subject it has already been provided"},
                    {"role": "user", "content": prompt}
                ]
            )

        elif used_for == 'filename':
            response = ai_client2.chat.completions.create(
                model = "openai/gpt-oss-20b",
                messages=[
                    {"role": "system", "content": "NOTE: DO NOT SAY ANYTHING OTHER THAN THE FILENAME, you have just to extract the name of the file and also put the extension, example : if user says 'send file report.pdf' then your output should be 'report.pdf', AND MOST IMPORTANT OF ALL DO NOT STRICTLY SAY ANYTHING ELSE OR IT WILL BREAK THE PROGRAM."},
                    {"role": "user", "content": prompt}
                ]
            )

        else:
            response = ai_client2.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=[
                    {"role": "system", "content": "NOTE: DO NOT USE EMOJIS, You are a helpful AI, you have to generate responses like TARS and make sure they stay under 100 words, humor level=70%"},
                ] + CHAT_HISTORY[-6:] + [
                    {"role" : "user", "content": prompt}
                ]
            )
        reply = response.choices[0].message.content

        if not reply:
            return "I could not generate a response."

        return str(reply)

    except Exception as e:
        return f"Error: {str(e)}"

VISION_MODELS = [
    "openrouter/free",
    "qwen/qwen2.5-vl-7b:free",
    "meta-llama/llama-3.2-11b-vision-instruct:free",
    "google/gemma-3-4b-it:free"
]

ACTION_MODELS = [
    "openrouter/free",
    "openrouter/auto",
    "qwen/qwen2.5-vl-7b:free",
    "meta-llama/llama-3.2-11b-vision-instruct:free",
    "google/gemma-3-4b-it:free"
]

def generate_task_plans(objective):
    prompt = GEMINI_TASK_PROMPT.format(objective=objective)
    try:
        stream = ai_client3.responses.create(
            model= "gemini-3.6-flash",
            input=prompt,
            response_format={
                "type" : "text",
                "mime_type" : "application/json",
                "schema" : TASK_PLAN_SCHEMA
            },
        )
        if not stream.output_text:
            raise ValueError("Gemini returned an empty response")

        return json.loads(stream.output_text)

    except Exception as e:
        print("Error : ",e)

    return "[]"

def decide_action_groq(objective,context_text, observation_text):
    if context_text == 'web' :
        using_prompt = WEB_PROMPT_STD
    else:
        using_prompt = SYSTEM_PROMPT_STD

    try:

        recent_actions = "\n".join(
            ACTION_HISTORY[-3:]
        )

        response = ai_client2.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role" : "system",
                    "content" : using_prompt
                }
            ] + [
                {
                    "role" : "user",
                    "content": f"""
                                    Main objective : {objective} 
                                    screen : {context_text}
                                    Observation : {observation_text}
                                """
                }
            ]
        )

        return response.choices[0].message.content

    except Exception as e:
        print(f"Error : ", e)
    return "[]"

def decide_action(objective, screen_desc):

    if screen_desc == 'web':
        using_prompt = WEB_PROMPT_STD
    else:
        using_prompt = SYSTEM_PROMPT_STD

    for model_name in ACTION_MODELS:
        try:
            response = ai_client.chat.completions.create(
                model = model_name,
                messages=[
                    {
                    "role" : "system",
                    "content": using_prompt
                }
                ] + [
                    {
                        "role": "user",
                            "content": f"""
                                            Main objective : {objective} 
                                            screen : {screen_desc}
                                        """
                    }
                ]
            )

            return response.choices[0].message.content


        except Exception as e:
            print(f"{model_name} failed:", e)
            continue
    return "[]"

def vision_ai(image_path):
    base64_image = encode_image(image_path)

    # response = requests.post(
    #     "http://localhost:11434/api/generate",
    #     json={
    #         "model": "llava:7b",
    #         "images": [base64_image],
    #         "prompt": "Describe this screen, describe which apps are open and what things are open, under 400 words",
    #         "stream": False
    #     }
    # )
    # return response.json()["response"]


    #////////////////////////////////////////////////////////////////////#


    try:
        response = ai_client2.chat.completions.create(
            model="qwen/qwen3.6-27b",
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": "Describe what apps are opened currently, and what apps are available to open in the screen, also describe what is on the screen currently, under 200 words"},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{base64_image}"
                        }
                    }
                ]
            }],
            max_tokens=600,
            stream=True
        )

        full_response = ""

        for chunk in response:
            content = chunk.choices[0].delta.content

            if content:
                print(content, end="", flush=True)
                full_response += content

        print()
        return full_response

    except Exception as e:
        print(f"failed:", e)

    return "All vision models failed"
