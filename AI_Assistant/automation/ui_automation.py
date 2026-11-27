import uiautomation as auto
import re

STOP_WORDS = {
    "auto", "open", "close", "launch", "start", "use",
    "and", "the", "a", "an", "to", "on", "in", "of",
    "for", "with", "then", "please", "turn", "off", "on",
    "do", "dont", "don't", "after", "before", "it"
}


ACTIONABLE_CONTROLS = {
    "ButtonControl",
    "MenuItemControl",
    "CheckBoxControl",
    "RadioButtonControl",
    "EditControl",
    "ComboBoxControl",
    "ListItemControl",
    "TabItemControl",
    "HyperlinkControl",
}

def extract_ui_keywords(objective):
    words = re.findall(r"[a-zA-Z0-9]+", objective.lower())

    keywords = []

    for word in words:
        if word in STOP_WORDS:
            continue

        if len(word) < 3:
            continue

        keywords.append(word)

    return keywords

def find_relevant_controls(root, keywords, max_results=10):
    controls = []

    def walk(control, depth=0):
        if depth > 10 or len(controls) >= max_results:
            return

        try:
            name = control.Name or ""
            control_type = control.ControlTypeName
            automation_id = control.AutomationId or ""

            searchable = f"{name} {automation_id}".lower()

            if any(keyword.lower() in searchable for keyword in keywords):
                controls.append({
                    "name": name,
                    "type": control_type,
                    "automation_id": automation_id
                })

            for child in control.GetChildren():
                walk(child, depth + 1)

        except Exception:
            pass

    walk(root)
    return controls

def get_root_window():
    focused = auto.GetFocusedControl()

    if not focused:
        return None

    return focused.GetTopLevelControl()

def get_actionable_controls(root=None, max_depth=10, max_controls=15):

    if root is None:
        root = get_root_window()

    if root is None:
        return []

    controls = []

    def walk(control, depth=0):
        if len(controls) >= max_controls:
            return

        if depth > max_depth:
            return

        try:
            control_type = control.ControlTypeName
            name = control.Name
            automation_id = control.AutomationId

            if (
                control_type in ACTIONABLE_CONTROLS
                and (name or automation_id)
            ):
                controls.append({
                    "name": name,
                    "type": control_type,
                    "automation_id": automation_id
                })

            for child in control.GetChildren():
                walk(child, depth + 1)

        except Exception:
            pass

    walk(root)

    return controls

def find_control(
    name=None,
    control_type=None,
    automation_id=None,
    max_depth=10
):
    root = get_root_window()

    if not root:
        return None

    def search(control, depth=0):

        if depth > max_depth:
            return None

        try:
            name_match = (
                name is None or
                control.Name.lower() == name.lower()
            )

            type_match = (
                control_type is None or
                control.ControlTypeName == control_type
            )

            id_match = (
                automation_id is None or
                control.AutomationId == automation_id
            )

            if name_match and type_match and id_match:
                return control

            for child in control.GetChildren():

                result = search(
                    child,
                    depth + 1
                )

                if result:
                    return result

        except Exception:
            pass

        return None

    return search(root)


def click_control(
    name=None,
    control_type=None,
    automation_id=None
):
    control = find_control(
        name=name,
        control_type=control_type,
        automation_id=automation_id
    )

    if not control:
        return {
            "status": "fail",
            "error": f"Control not found: {name or automation_id}"
        }

    try:
        control.Click()

        return {
            "status": "success",
            "control": {
                "name": control.Name,
                "type": control.ControlTypeName,
                "automation_id": control.AutomationId
            }
        }

    except Exception as e:
        return {
            "status": "fail",
            "error": f"Could not click control '{control.Name}': {e}"
        }