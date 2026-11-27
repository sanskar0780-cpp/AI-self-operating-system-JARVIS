import uiautomation as auto
import psutil

def get_process_info():
    focused_control = auto.GetFocusedControl()

    if not focused_control:
        return None

    process_id = focused_control.ProcessId

    try:
        process = psutil.Process(process_id)
        process_name = process.name()
    except Exception:
        process_name = None

    top_level = focused_control.GetTopLevelControl()

    return {
        "process_id": process_id,
        "process_exe_name": process_name,
        "window_name": top_level.Name,
        "focused_control": focused_control.Name,
        "control_type": focused_control.ControlTypeName,
        "automation_id": focused_control.AutomationId,
        "class_name": focused_control.ClassName
    }

