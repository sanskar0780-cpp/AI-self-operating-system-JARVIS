import uiautomation as auto


def print_tree(control, depth=0, max_depth=5):

    if depth > max_depth:
        return

    try:
        print(
            "  " * depth +
            f"{control.ControlTypeName} | "
            f"Name='{control.Name}' | "
            f"AutomationId='{control.AutomationId}' | "
            f"Class='{control.ClassName}'"
        )

        children = control.GetChildren()

        for child in children:
            print_tree(
                child,
                depth + 1,
                max_depth
            )

    except Exception as e:
        print(
            "  " * depth +
            f"[ERROR] {e}"
        )


def inspect_focused_window():

    focused = auto.GetFocusedControl()

    if not focused:
        print("No focused control")
        return

    print("\nFOCUSED CONTROL")
    print("----------------")
    print(
        f"Type: {focused.ControlTypeName}\n"
        f"Name: {focused.Name}\n"
        f"Class: {focused.ClassName}\n"
        f"AutomationId: {focused.AutomationId}"
    )

    print("\nTOP LEVEL")
    print("----------------")

    top = focused.GetTopLevelControl()

    print(
        f"Type: {top.ControlTypeName}\n"
        f"Name: {top.Name}\n"
        f"Class: {top.ClassName}\n"
        f"AutomationId: {top.AutomationId}"
    )

    print("\nTREE")
    print("----------------")

    print_tree(top, max_depth=5)