import re

PDF_VIEWERS = {
    "msedge.exe",
    "chrome.exe",
    "brave.exe",
    "acrord32.exe",
    "acrobat.exe",
    "foxitreader.exe",
}

def verify_pdf_open(filename, app, window, focused, control_type):
    app = (app or "").lower()
    window = normalize(window)
    focused = normalize(focused)
    control_type = (control_type or "").lower()

    if app not in PDF_VIEWERS:
        return False

    if normalize(filename) not in window:
        return False

    document_active = (
        control_type == "documentcontrol"
        or "pdf document" in focused
    )

    return document_active

def normalize(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def verify_task(task: str, observation: dict):
    task_lower = task.lower()

    if observation.get("status") != "success":
        return False

    data = observation.get("observation", {})

    app = (data.get("application") or "").lower()
    window = (data.get("window") or "").lower()
    focused = (data.get("focused_control") or "").lower()
    control_type = (data.get("control_type") or "").lower()

    print(f"[VERIFIER] Checking: {task} | App: {app} | Window: {window}")

    #1. Browser Google search verification
    search_match = re.search(
        r'\bsearch(?:\s+google)?\s+for\s+["“](.+?)["”]',
        task_lower
    )

    # Fall back to unquoted query
    if not search_match:
        search_match = re.search(
            r"\bsearch(?:\s+google)?\s+for\s+(.+?)\s*$",
            task_lower
        )

    if search_match:
        query = normalize(search_match.group(1))
        normalized_window = normalize(window)

        requested_browser = next(
            (
                browser for browser in
                ["brave", "chrome", "edge", "firefox"]
                if browser in task_lower
            ),
            None
        )

        expected_app = {
            "brave": "brave.exe",
            "chrome": "chrome.exe",
            "edge": "msedge.exe",
            "firefox": "firefox.exe"
        }.get(requested_browser)

        browser_correct = (
            expected_app in app if expected_app else
            any(x in app for x in [
                "brave.exe", "chrome.exe",
                "msedge.exe", "firefox.exe"
            ])
        )

        search_complete = (
            query in normalized_window
            and "google search" in normalized_window
        )

        print(
            f"[VERIFIER] Browser={browser_correct}, "
            f"Search={search_complete}, Query={query}"
        )

        if browser_correct and search_complete:
            print("[VERIFIER] SUCCESS: Google search completed")
            return True

        return False

    # 2. Application launch verification
    app_match = re.search(
        r"\bopen\s+(?:the\s+)?(brave|notepad)\b",
        task_lower
    )

    if app_match:
        target = app_match.group(1)

        signatures = {
            "brave": ("brave.exe", "brave"),
            "notepad": ("notepad.exe", "notepad")
        }

        process, title = signatures[target]

        if process in app and title in window:
            print(f"[VERIFIER] SUCCESS: {target} opened")
            return True

        return False

    # 3. File opening verification
    if "find" in task_lower or "open" in task_lower:
        match = re.search(
            r"([\w().-]+\.pdf)\b",
            task_lower
        )

        if match:
            filename = match.group(1)

            verified = verify_pdf_open(
                filename=filename,
                app=app,
                window=window,
                focused=focused,
                control_type=control_type
            )

            if verified:
                print(f"[VERIFIER] SUCCESS: {filename} opened")
                return True

            print(
                f"[VERIFIER] PDF not verified: {filename} | "
                f"App={app} | Window={window} | "
                f"Focused={focused} | Type={control_type}"
            )
            return False

    return None
