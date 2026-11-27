import cv2
import pytesseract
import pyautogui
import os
import subprocess

ASSETS_PATH = os.path.join(os.getcwd(), "assets")

def find_image_center(image_name):
    image_path = os.path.join(ASSETS_PATH, image_name)

    if not os.path.exists(image_path):
        print(f"Image file missing: {image_path}")
        return None

    try:
        location = pyautogui.locateCenterOnScreen(image_path, confidence=0.8, grayscale=True)
        return location
    except Exception as e:
        print("Image detection Error ", e)
        return None


def screenshot_capture():
    path = os.path.join(os.getcwd(), "screen_img.png")
    screenshot = pyautogui.screenshot()
    screenshot.save(path)
    return path


def find_text_onscr(image_path, target_text):
    img = cv2.imread(image_path)

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)

    data = pytesseract.image_to_data(thresh, output_type=pytesseract.Output.DICT)
    candidates = []

    target_text = target_text.lower().strip()

    screen_h, screen_w = img.shape[:2]
    center_x = screen_w //2
    center_y = screen_h //2

    print(pyautogui.size())
    print(img.shape)

    for i, word in enumerate(data["text"]):
        word = word.strip().lower()
        if not word:
            continue
        try:
            conf = int(data["conf"][i])
        except:
            conf = 0

        if conf < 70:
            continue

        if target_text in word or word in target_text:
            x = data["left"][i]
            y = data["top"][i]
            w = data["width"][i]
            h = data["height"][i]

            #debugging stuff

            cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 2)

            cv2.putText(
                img,
                data["text"][i],
                (x, y - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 0, 255),
                1
            )

            cv2.imwrite("ocr_debug.png", img)

            #till here

            cx = (x + w //2) / 2
            cy = (y + h //2) / 2

            candidates.append((cx, cy))

    # print("OCR words : " , data["text"])
    if not candidates:
        print(f"X : Text not found {target_text}")
        return None

    def distance(pos):
        return ((pos[0] - center_x) ** 2+(pos[1] - center_y)**2)**0.5
    return min(candidates, key=distance)

def convert_to_wav(input_path):
    base = os.path.splitext(input_path)[0]
    output_path = base + ".wav"

    subprocess.run([
        "ffmpeg",
        "-y",                # overwrite
        "-i", input_path,
        "-ar", "16000",
        "-ac", "1",
        output_path
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    return output_path

def find_send_file(filename):
    filename = filename.lower()
    base_paths = [
        os.path.join(os.path.expanduser("~"), "Desktop"),
        os.path.join(os.path.expanduser("~"), "Downloads"),
        os.path.join(os.path.expanduser("~"), "Documents"),

        #ONEDRIVE locations too cuh
        os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop"),
        os.path.join(os.path.expanduser("~"), "OneDrive", "Documents"),
    ]

    for base in base_paths:
        for root, dirs, files in os.walk(base):
            for file in files:
                if filename in file.lower():
                    return os.path.join(root, file)
    return None