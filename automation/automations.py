import asyncio
import pyautogui
import random
import json

from AI_Assistant.runtime_state.observe import observe
from AI_Assistant.utils.json_utils import clean_json, extract_json
from AI_Assistant.tools.tools import screenshot_capture, find_text_onscr, find_image_center
import AI_Assistant.utils.config as config
from AI_Assistant.AI_operations.ai_models import vision_ai, decide_action, decide_action_groq
from AI_Assistant.memory.chat_history import AUTONOMOUS_TASKS, ACTION_HISTORY
from AI_Assistant.runtime_state.runtime_process_info import get_process_info
from AI_Assistant.runtime_state.runtime_state import (
    JARVIS_STATE,
    set_task,
    set_focus,
    complete_task,
    fail_task,
    get_state,
    set_last_action,
    get_runtime_context
)

from AI_Assistant.automation.ui_automation import click_control

async def autonomous_mode(objective):
    config.INTERRUPT = False

    set_task(objective)

    while True:
        if config.INTERRUPT:
            print("Interrupted")
            config.INTERRUPT = False
            return {"status": "fail", "error": "Interrupted"}

        observation = await observe(objective)

        runtime_context = get_runtime_context()

        if observation["status"] == "fail":
            return observation

        print("\nOBSERVATION:")
        print(observation)

        # screen = await asyncio.to_thread(screenshot_capture)
        # screen_desc = await asyncio.to_thread(vision_ai, screen)



        context_text = json.dumps(
            runtime_context,
            indent=2
        )

        observation_text = json.dumps(
            observation["observation"],
            indent=2
        )

        print("\n CONTEXT:\n", runtime_context)

        action = decide_action_groq(objective, context_text, observation_text)

        action_key = json.dumps(action, sort_keys=True)

        if action_key in ACTION_HISTORY[-3:]:
            return {
                "status": "fail",
                "error": "Agent repeated the same action sequence without progress"
            }

        ACTION_HISTORY.append(action_key)

        with open("action_history.json", "w") as f:
            json.dump(ACTION_HISTORY[-20:], f, indent=2)

        print("\n ACTION:\n", action)
        await asyncio.sleep(0.5)
        result = await execute_action(action)

        if result["status"] == "fail":
            return result

        if result["status"] == "done":
            return result

async def execute_action(action):

    action = clean_json(action)
    actions = extract_json(action)

    if not actions:
        print("Invalid AI output:\n", action)
        return {"status": "fail", "error": "Invalid AI output"}

    for act in actions:

        if config.INTERRUPT:
            print("Interrupted!")
            config.INTERRUPT = False
            return {"status": "fail", "error": "Interrupted"}

        op = act.get("operation")

        await asyncio.sleep(0.5)

        if not op:
            return {"status": "fail", "error": "Missing operation key"}
        try:
            if op == "click":
                try:
                    x = float(act.get("x"))
                    y = float(act.get("y"))

                    if not (0 <= x <= 1 and 0 <= y <= 1):
                        return {"status": "fail", "error": "Invalid coordinates"}

                    screen_w, screen_h = pyautogui.size()
                    pyautogui.moveTo(x * screen_w, y * screen_h, duration=random.uniform(0.3, 1))
                    pyautogui.click()

                    set_last_action(
                        f"click: ({x:.2f}, {y:.2f})",
                        "success"
                    )

                except Exception as e:
                    print("Click error:", e)

            elif op == "write":

                content = act["content"]

                pyautogui.write(act["content"], interval=0.01)
                set_last_action(
                    f"write: {content}",
                    "success"
                )

            elif op == "press":
                keys = act.get("keys", [])

                if isinstance(keys, list):
                    if len(keys) > 1:
                        pyautogui.hotkey(*keys)
                    else:
                        pyautogui.press(keys[0])
                else:
                    pyautogui.press(keys)

                set_last_action(
                    f"press: {keys}",
                    "success"
                )

            elif op == "done":
                print("done :", act["summary"])
                complete_task(f"Last task done : {act['summary']}")
                return {
                    "status": "done",
                    "summary": act.get("summary", "Task completed")
                }

            elif op == "click_text":
                text = act.get("text")

                if isinstance(text, list):
                    text = " ".join(text)

                if not isinstance(text, str):
                    return {"status": "fail", "error": "Invalid text format"}

                screenshot_capture()
                await asyncio.sleep(0.3)
                pos = find_text_onscr("screen_img.png", text)

                if pos:
                    pyautogui.click(pos[0], pos[1])
                else:
                    print(f"X : Failed cuz of {text} not found")
                    return {"status": "fail", "error": f"Text '{text}' not found"}

            elif op == "click_image":
                screenshot_capture()
                image = act.get("image")
                pos = find_image_center(image)

                if pos:
                    pyautogui.click(pos)
                else:
                    return {"status": "fail", "error": f"Image '{image}' not found"}

            elif op == "click_control":
                name = act.get("name")
                control_type = act.get("control_type")
                automation_id = act.get("automation_id")

                result = click_control(
                    name = name,
                    control_type=control_type,
                    automation_id= automation_id
                )

                if result["status"] == "fail":
                    return result

                set_last_action(
                    f"click_control: {name}",
                    "success"
                )

                return {
                    "status": "continue",
                    "reason": "UI may have changed; observe again"
                }

            elif op == "wait":
                seconds = act.get("seconds", 1)
                print(f"Waiting {seconds} seconds")
                await asyncio.sleep(seconds)

        except Exception as e:
            print("Error cuz of ", str(e))
            return {"status": "fail", "error": str(e)}
    print("Continue")
    return {"status": "continue"}

async def web_execute_action(action):
    global page

    if page is None:
        return {"status": "fail", "error": "Browser not initialized"}

    actions = extract_json(clean_json(action))

    if not actions:
        return {"status": "fail", "error": "Invalid AI output"}

    for act in actions:
        if config.INTERRUPT:
            config.INTERRUPT = False
            return {"status": "fail", "error": "Interrupted"}

        op = act.get("operation")

        try:
            if op == "goto":
                await page.goto(act["url"])

            elif op == "click_css":
                await page.click(act["selector"])

            elif op == "type_css":
                await page.fill(act["selector"], act["content"])

            elif op == "press":
                await page.press(act["selector"], act["key"])

            elif op == "wait_for":
                await page.wait_for_selector(act["selector"], timeout=10000)

            elif op == "done":
                return {"status": "done", "summary": act.get("summary")}

        except Exception as e:
            print("Playwright error:", e)
            return {"status": "fail", "error": str(e)}

    return {"status": "fail", "error": "No completion"}

async def web_autonomous_mode(objective):

    config.INTERRUPT = False

    while True:
        if config.INTERRUPT:
            config.INTERRUPT = False
            print("Interrupted")
            return {"status" : "fail", "error": "Interrupted"}

        action = decide_action(objective, 'web')
        print("ACTION : \n", action)

        await asyncio.sleep(0.5)
        result = await web_execute_action(action)

        if result["status"] == "fail":
            return result
        if result["status"] == "done":
            return result
