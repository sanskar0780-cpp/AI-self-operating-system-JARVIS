import uiautomation as auto

from AI_Assistant.runtime_state.runtime_process_info import get_process_info
from AI_Assistant.runtime_state.runtime_state import set_focus

from AI_Assistant.automation.ui_automation import find_relevant_controls, extract_ui_keywords


async def observe(objective=None):
    process_info = get_process_info()

    if not process_info:
        return {
            "status": "fail",
            "error": "Could not determine focused UI"
        }

    focused_control = auto.GetFocusedControl()

    if not focused_control:
        return {
            "status": "fail",
            "error": "Could not get focused control"
        }

    root = focused_control.GetTopLevelControl()

    # YAHA HAI SAB KUCH
    relevant_controls = []

    if objective:
        keywords = extract_ui_keywords(objective)
        relevant_controls = find_relevant_controls(
            root,
            keywords
        )

    observation = {
        "application": process_info.get("process_exe_name"),
        "window": process_info.get("window_name"),
        "focused_control": process_info.get("focused_control"),
        "control_type": process_info.get("control_type"),
        "automation_id": process_info.get("automation_id"),
        "class_name": process_info.get("class_name"),
        "relevant_controls": relevant_controls
    }

    set_focus(
        application=observation["application"],
        window=observation["window"],
        control=observation["focused_control"],
        control_type=observation["control_type"]
    )

    return {
        "status": "success",
        "observation": observation
    }