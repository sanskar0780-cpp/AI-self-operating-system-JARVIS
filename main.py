import asyncio
import datetime
import speech_recognition as sr
import smtplib
import os
import pytesseract
from dotenv import load_dotenv
import whisper
import AI_Assistant.utils.config as config
from AI_Assistant.memory.chat_history import ACTION_HISTORY
from automation.automations import autonomous_mode, execute_action, web_execute_action, web_autonomous_mode
from tools.tools import screenshot_capture, convert_to_wav, find_send_file

from runtime_state.runtime_state import (
    JARVIS_STATE,
    set_task,
    set_focus,
    complete_task,
    fail_task
)

from AI_operations.ai_models import ask_ai, decide_action, vision_ai

from edge_tts_voice import speak, voice_model_select, speak_async
import json
from telethon import TelegramClient, events
from playwright.async_api import async_playwright

from os import environ
environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
import pygame

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
load_dotenv()

speech_to_text_model = whisper.load_model("small")

browser_context = None
page = None
playwright_instance = None

if os.path.exists("action_history.json"):
    with open("action_history.json", "r") as f:
        ACTION_HISTORY = json.load(f)

if os.path.exists("chat_history.json"):
    with open("chat_history.json", "r") as f:
        CHAT_HISTORY = json.load(f)

if os.path.exists("memory.json"):
    with open("memory.json", "r") as f:
        memory = json.load(f)
else:
    memory = {
        "user": {
            "name": "",
            "interests": []
        },
        "habits": []
    }

micInput_status = False #Keeping the track if mic is on or not

Telegram_api = int(os.getenv("tele_api_id"))
Telegram_api_hash = os.getenv("tele_api_hash")
Telegram_chat_id = int(os.getenv("tele_chat_id"))


# def speak(msg):
#     engine = pyttsx3.init()
#     if not msg:
#         return
#
#     engine.stop()
#     msg = str(msg)
#
#     if len(msg) > 500:
#         msg = msg[:500]
#     print(msg)
#     rate = engine.getProperty('rate')
#     engine.setProperty('rate', rate+10)
#
#     engine.say(msg)
#     engine.runAndWait()

async def speech_to_text(file_path):
    try:
        print("Input file:", file_path)

        wav_path = await asyncio.to_thread(convert_to_wav, file_path)
        print("Converted to:", wav_path)

        result = await asyncio.to_thread(speech_to_text_model.transcribe, wav_path)

        text = result.get("text", "").strip().lower()
        print("Output:", text)

        if os.path.exists(file_path):
            os.remove(file_path)

        if os.path.exists(wav_path):
            os.remove(wav_path)

        return text

    except Exception as e:
        print("STT Error:", e)
        return ""

def micInput():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("Listening...")
        r.pause_threshold = 1
        audio = r.listen(source)
    try:
        print("Processing...")
        query = r.recognize_google(audio, language="en-IN")
        print("You:", query)
    except Exception as e:
        print(e)
        speak("say that again please...")
        return ""
    return query

async def init_browser():
    global browser_context, page, playwright_instance

    if browser_context is not None:
        return  # already initialized

    profile_path = os.path.join(os.getcwd(), "browser_data")

    playwright_instance = await async_playwright().start()

    browser_context = await playwright_instance.chromium.launch_persistent_context(
        user_data_dir=profile_path,
        executable_path=r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
        headless=False
    )

    page = await browser_context.new_page()

async def close_browser():
    global browser_context, playwright_instance

    if browser_context:
        await browser_context.close()
        browser_context = None

    if playwright_instance:
        await playwright_instance.stop()
        playwright_instance = None

def send_mail():

    global subject_of_mail, body_of_mail
    speak("Do you want to generate the mail or send it yourself?")

    if micInput_status:

        generate_or_write = micInput().lower()
        if 'generate' in generate_or_write or 'generation' in generate_or_write:

                speak("Enter the subject : ")
                subject_of_mail = micInput()

                speak("What do you want to generate?")
                prompt = micInput()
                body_of_mail = ask_ai(prompt, 'mail')
        elif 'myself' in generate_or_write or 'own' in generate_or_write:
            speak("Enter the subject : ")
            subject_of_mail = micInput()

            speak("Body of the Mail : ")
            body_of_mail = micInput()

    elif not micInput_status:
        generate_or_write = input()
        if 'generate' in generate_or_write or 'generation' in generate_or_write:
            speak("Enter the subject : ")
            subject_of_mail = input()

            speak("What do you want to generate?")
            prompt = input()
            body_of_mail = ask_ai(prompt, 'mail')
        elif 'myself' in generate_or_write or 'own' in generate_or_write:
            speak("Enter the subject : ")
            subject_of_mail = input()

            speak("Body of the Mail : ")
            body_of_mail = input()


    password = os.getenv("e_password")
    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls()
    server.login("burrito0770@gmail.com", password)

    message = f"Subject: {subject_of_mail}\n\n {body_of_mail}"
    server.sendmail("burrito0770@gmail.com", "sanskar0780@gmail.com", message.encode('utf-8'))
    speak("Email sent to the user")
    server.close()

def send_mail_tele(subject, body):
    password = os.getenv("e_password")
    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls()
    server.login("burrito0770@gmail.com", password)

    message = f"Subject: {subject} \n\n {body}"
    server.sendmail("burrito0770@gmail.com", "sanskar0780@gmail.com", message.encode('utf-8'))
    print("email sent to the user")
    server.close()

def greeting():
    hour = datetime.datetime.now().hour
    if 6 <= hour < 12:
        speak("good morning!")
    elif 12 <= hour < 16:
        speak("Good Afternoon!")
    elif 16 <= hour < 22:
        speak("Good Evening! ")
    else:
        speak("Working overtime?")

async def inputmtd_mic():
    global CHAT_HISTORY
    while True:
        query = micInput().lower()

        if 'exit' in query or 'change input' in query:
            break

        elif 'email' in query or 'mail' in query:
            send_mail()
            continue


        elif 'search' in query or 'google' in query or 'youtube' in query:
            await init_browser()
            speak("Entering web mode")
            await web_autonomous_mode(query)
            continue

        elif 'auto' in query or 'do it yourself' in query:
            speak("Entering Auto pilot")
            await autonomous_mode(query)
            continue

        elif 'change language' in query:
            speak("Which model you want english or hindi")
            select_voice = input().lower()
            voice_model_select(select_voice)
            continue

        CHAT_HISTORY.append({
            "role": "user",
            "content": query
        })

        reply = ask_ai(query, 'talk')
        print("AI: ", end="")
        await speak_async(reply)
        CHAT_HISTORY.append({
            "role": "assistant",
            "content" : reply
        })
        CHAT_HISTORY = CHAT_HISTORY[-20:]
        with open("chat_history.json", "w") as f:
            json.dump(CHAT_HISTORY, f)

async def inputmtd_text():
    global CHAT_HISTORY
    while True:
        query = input("You: ")

        if 'exit' in query.lower():
            break

        elif 'email' in query or 'mail' in query:
            send_mail()
            continue

        elif 'auto' in query or 'do it yourself' in query:
            speak("Entering Auto pilot")
            await autonomous_mode(query)
            continue

        elif 'search' in query or 'google' in query or 'youtube' in query:
            await init_browser()
            speak("Entering web mode")
            await web_autonomous_mode(query)
            continue

        elif 'change language' in query:
            speak("Which model you want english or hindi")
            select_voice = input().lower()
            voice_model_select(select_voice)
            continue

        CHAT_HISTORY.append({
            "role": "user",
            "content": query
        })

        reply = ask_ai(query, 'talk')
        print("AI: ",end="")
        await speak_async(reply)

        CHAT_HISTORY.append({
            "role": "assistant",
            "content" : reply
        })
        CHAT_HISTORY = CHAT_HISTORY[-20:]
        with open("chat_history.json", "w") as f:
            json.dump(CHAT_HISTORY, f)

async def handle_command(msg, event):
    if "auto" in msg:
        result = await autonomous_mode(msg)
        return result

    elif "my name is" in msg:
        return {"status": "save_name", "name" : msg}

    elif "send file" in msg:
        filename = ask_ai(msg,"filename")
        print("filename:", repr(filename))
        return {"status" : "send_file", "file" : filename}

    elif "screenshot" in msg or "screenshot?" in msg:
        path = screenshot_capture()
        return {"status" : "done", "file" : path}

    elif "exit" in msg or "quit" in msg:
        return {"status" : "exit"}

    elif "email" in msg:
        return {"status" : "email", "content": msg}

    return {"status" : "fail", "error" : "Unknown commmand"}

async def handler_common(text, event):

    text = text.lower().strip()

    if is_command(text):
        result = await handle_command(text, event)

        if not isinstance(result, dict):
            await event.reply(f"Invalid result: {result}")
            return

        if result["status"] == "fail":
            path = screenshot_capture()
            await event.reply(f"Failed: {result['error']}", file=open(path, "rb"))
            return {"result": "fail", "file": path}

        elif result["status"] == "done":
            if "file" in result:
                await event.reply(file=open(result["file"], "rb"))
            else:
                path = screenshot_capture()
                await event.reply(f"Done: {result['summary']}", file=open(path, "rb"))

        elif result["status"] == "save_name":
            global memory
            memory["user"]["name"] = result["name"]
            await event.reply(f"Name saved as {result["name"]}")

            with open("memory.json", "w") as f:
                json.dump(memory, f)

        elif result["status"] == "send_file":
            if "file" in result:
                path = find_send_file(result["file"])

                if path:
                    await event.reply("Sending file...")
                    await tg_client.send_file(Telegram_chat_id, path)
                else:
                    await event.reply(f"File not found: {result["file"]}")


        elif result["status"] == "exit":
            path = screenshot_capture()
            await event.reply("Shutting down...", file=open(path, "rb"))
            tg_client.disconnect()

        elif result["status"] == "email":
            await event.reply("Sending Email...")

            try:
                body = ask_ai(text, "mail")
                await asyncio.to_thread(send_mail_tele, "Auto Subject", body)

                path = screenshot_capture()
                with open(path, "rb") as f:
                    await event.reply("Email sent", file = f)
            except Exception as e:
                await event.reply(f"Error : {str(e)}")


    else:
        global CHAT_HISTORY
        CHAT_HISTORY.append({
            "role": "user",
            "content": text
        })
        reply = ask_ai(text, 'talk')
        await event.reply(reply)
        await speak_async(reply)

        CHAT_HISTORY.append({
            "role": "assistant",
            "content": reply
        })
        with open("chat_history.json", "w") as f:
            json.dump(CHAT_HISTORY[-20:], f)

    return

tg_client = TelegramClient("jarvis_session", Telegram_api, Telegram_api_hash)

first_message_tele = True

@tg_client.on(events.NewMessage)
async def handler(event):
    global first_message_tele

    if first_message_tele:
        await event.reply("Initialized telegram control")

    first_message_tele = False
    if event.chat_id != Telegram_chat_id:
        return

    if event.message.voice:
        file_path = await event.download_media()
        text = speech_to_text(file_path).lower()
    else:
        text = event.raw_text

    text_clean = text.strip().lower()
    if text_clean in ["exit", "quit"]:
        path = screenshot_capture()
        await event.reply("Shutting Down...", file=open(path, "rb"))
        await close_browser()
        tg_client.disconnect()
        return

    # CHECKING FOR ANY INTERRUPTS (BEST THING EVER FR)
    elif any(word in text for word in ["stop", "abort", "cancel"]):
        config.INTERRUPT = True

        # stop speech if running
        try:
            pygame.mixer.music.stop()
        except:
            pass

        await event.reply("Interrupt received. Stopping all tasks.")
        return

    # THIS IS VOICEEEEEEEEEEEEE ARHHAHAHAEEAEAEAEAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA

    if event.message.voice:
        file_path = await event.download_media()
        print("Voice msg downloaded")

        text = speech_to_text(file_path)
        await event.reply(f"You : {text}")

        if "screenshot" in text:
            path = screenshot_capture()
            with open(path, "rb") as f:
                await event.reply("Screenshot", file=f)
            return

        await handler_common(text, event)
        return

    msg = event.raw_text.lower()
    print("->", msg)

    if "screenshot" in msg:
        path = screenshot_capture()
        with open(path, "rb") as f:
            await event.reply("Screenshot", file=f)
        return

    #TEXXT COMMANFS AIEEHESHEH HERE!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!

    await handler_common(msg, event)


def is_command(msg):
    msg = msg.strip().lower()
    return any(cmd in msg for cmd in ["auto", "screenshot", "open", "click", "quit", "stop", "email", "send file", "my name is"])

if __name__ == "__main__":
    greeting()
    try:
        while True:
            choice = input("Enter 1 for mic input or 2 for text input or 3 for telegram control or 'q' to quit : ")
            if choice == '1':
                micInput_status = True
                asyncio.run(inputmtd_mic())
                break

            elif choice == '2':
                micInput_status = False
                asyncio.run(inputmtd_text())
                break

            elif choice == '3':
                print("Telegram tunnel linked")
                tg_client.start()
                tg_client.run_until_disconnected()
                break

            elif choice == 'q':
                break
    finally:
        asyncio.run(close_browser())