
JARVIS_STATE = {

    #Environment
    "focused_application" : None,
    "focused_window" : None,
    "focused_control": None,
    "control_type": None,

    #Current task
    "current_task" : None,
    "task_status" : "idle",

    #Last action
    "last_action" : None,
    "last_action_result" : None,
    "last_task_done" : None,

    "next_action" : None,

    #active document
    "active_document" : None,
    "active_file_path" : None,

    #browser details
    "browser_details" : {
        "name" : None,
        "url" : None,
        "title" : None
    },

    #Error
    "error" : None
}

def update_state(key, value):
    JARVIS_STATE[key] = value

def get_state(key):
    return JARVIS_STATE.get(key)

def set_focus(application, window=None, control=None, control_type=None):
    JARVIS_STATE["focused_application"] = application
    JARVIS_STATE["focused_window"] = window
    JARVIS_STATE["focused_control"] = control
    JARVIS_STATE["control_type"] = control_type

def set_task(task):
    JARVIS_STATE["current_task"] = task
    JARVIS_STATE["task_status"] = "running"

def set_last_action(last_action, result=None):
    JARVIS_STATE["last_action"] = last_action
    JARVIS_STATE["last_action_result"] = result

def complete_task(summary):
    JARVIS_STATE["task_status"] = "completed"
    JARVIS_STATE["last_task_done"] = summary

def fail_task(error):
    JARVIS_STATE["error"] = error
    JARVIS_STATE["task_status"] = "failed"

def get_runtime_context():
    return {
        "environment": {
            "application": JARVIS_STATE["focused_application"],
            "window": JARVIS_STATE["focused_window"],
        },

        "task": {
            "current": JARVIS_STATE["current_task"],
            "status": JARVIS_STATE["task_status"],
            "last_task_done": JARVIS_STATE["last_task_done"],
        },

        "last_action": {
            "action": JARVIS_STATE["last_action"],
            "result": JARVIS_STATE["last_action_result"],
        },
        #USE TS WHEN IT ACTUALLY WORKS
        # "document": {
        #     "name": JARVIS_STATE["active_document"],
        #     "path": JARVIS_STATE["active_file_path"],
        # },

        "browser": JARVIS_STATE["browser_details"],

        "error": JARVIS_STATE["error"]
    }