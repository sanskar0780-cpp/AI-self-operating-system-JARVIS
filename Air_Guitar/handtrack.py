import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import math
import pygame
import time
import os

from sympy import sturm
from sympy.codegen.cnodes import sizeof
from win32cryptcon import szOID_PKIX_POLICY_QUALIFIER_USERNOTICE

pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=256)

base_options = python.BaseOptions(model_asset_path='hand_landmarker.task')
options = vision.HandLandmarkerOptions(
    base_options = base_options,
    num_hands=2
)


detector = vision.HandLandmarker.create_from_options(options)

capture = cv2.VideoCapture(0)

width = 1280
height = 720

capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

chord_y_location = 275
chord_center = [(125, chord_y_location), (250, chord_y_location), (375, chord_y_location), (500, chord_y_location),
                (125, chord_y_location + 120), (250, chord_y_location + 120), (375, chord_y_location + 120), (500, chord_y_location + 120)
            ]

active_chord = None
active_string = None
last_string = None
last_fret = None
active_fret = None
actv_frt = None
last_play_time = 0
COOLDOWN = 0.3

string_colors = [(255,100,100), (100,255,100), (100,100,255), (255,255,100), (255,100,255), (100,255,255)]

string_locations = [150, 200, 250, 300, 350, 400]
fret_x = [700, 804, 908, 1012, 1116, 1220]
fret_x_invis = [752, 856, 960, 1064, 1168]

chord_names = ['C', 'A', 'F', 'Em', 'Am', 'G', 'Dm', 'E7']

sound_mapping = {
    'C' : ['empty.wav', 'A3.wav', 'D2.wav', 'G0.wav', 'B1.wav', 'El0.wav'],
    'A' : ['empty.wav', 'A0.wav', 'D2.wav', 'G2.wav', 'B2.wav', 'El0.wav'],
    'F' : ['Eh1.wav', 'A3.wav', 'D3.wav', 'G2.wav', 'B1.wav', 'El1.wav'],
    'Em' : ['Eh0.wav', 'A2.wav', 'D2.wav', 'G0.wav', 'B0.wav', 'El0.wav'],
    'Am' : ['empty.wav', 'A0.wav', 'D2.wav', 'G2.wav', 'B1.wav', 'El0.wav'],
    'Dm' : ['empty.wav', 'empty.wav', 'D1.wav', 'G2.wav', 'B3.wav', 'El1.wav'],
    'G' : ['Eh3.wav', 'A2.wav', 'D1.wav', 'G0.wav', 'B0.wav', 'El3.wav'], #WEEEEEEEE DO NOTTTTT HAVE A D0 ADD IT !!!!!!!!!!!!!!!
    'E7' : ['Eh0.wav', 'A2.wav', 'D1.wav', 'G1.wav', 'B0.wav', 'El0.wav']
}

fret_sound_mapping = {
    0 : ['Eh1.wav', 'Eh2.wav', 'Eh3.wav', 'Eh4.wav', 'Eh5.wav'],
    1 : ['A1.wav', 'A2.wav', 'A3.wav', 'A4.wav', 'A5.wav'],
    2 : ['D1.wav', 'D2.wav', 'D3.wav', 'D4.wav', 'D5.wav'],
    3 : ['G1.wav', 'G2.wav', 'G3.wav', 'G4.wav', 'G5.wav'],
    4 : ['B1.wav', 'B2.wav', 'B3.wav', 'B4.wav', 'B5.wav'],
    5 : ['El1.wav', 'El2.wav', 'El3.wav', 'El4.wav', 'El5.wav']
}

strum_patterns = ['DDD_DDD']

current_strum_pattern_idx = 0
strum_sound_mapping = {}

for chord in chord_names:
    for pattern in strum_patterns:
        key = f"{chord}_{pattern}"
        file_path = os.path.join('guitar_strum', f"{key}.wav")
        strum_sound_mapping[key] = pygame.mixer.Sound(file_path)

sound_folder = "guitar_notes"

fret_sounds = {}
for fret, filenames in fret_sound_mapping.items():
    fret_sounds[fret] = []
    for filename in filenames:
        file_path = os.path.join(sound_folder, filename)
        fret_sounds[fret].append(pygame.mixer.Sound(file_path))

chord_sounds = {}
for chord, filenames in sound_mapping.items():
    chord_sounds[chord] = []
    for filename in filenames:
        file_path = os.path.join(sound_folder, filename)
        chord_sounds[chord].append(pygame.mixer.Sound(file_path))


if not capture.isOpened():
    print("Can't open camera")
    exit()

while True:
    ret, frame = capture.read()
    if not ret:
        print("Can't access frame")
        break
    frame = cv2.flip(frame, 1)

    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

    result = detector.detect(mp_image)

    cv2.putText(frame, "AIR GUITAR", (30, 45), cv2.FONT_HERSHEY_COMPLEX, 1, (0, 0, 0), 2)

    #------------Buttons Setup-------#
    strum_btn_x, strum_btn_y = 950, 550
    preset_btn_x, preset_btn_y = 170, 130
    cv2.circle(frame, (preset_btn_x, preset_btn_y), 50, (176, 204, 53), 5)
    cv2.putText(frame, "Preset", (preset_btn_x - 22, preset_btn_y + 4), cv2.FONT_ITALIC, 0.5, (0,0,0), 1, 1)
    cv2.circle(frame, (strum_btn_x, strum_btn_y), 50, (176, 204, 53), 5)
    cv2.putText(frame, "Strum", (strum_btn_x - 22, strum_btn_y + 4), cv2.FONT_ITALIC, 0.5, (0, 0, 0), 1, 1)

    cv2.putText(frame, f"current pattern : {strum_patterns[current_strum_pattern_idx]}", (800, 60), cv2.FONT_ITALIC, 0.7, (0, 0, 0), 2, 1)

    #------------CHORD SETUP---------------#
    glow_colors = [(100, 200, 255), (200, 100, 255), (255, 200, 100), (100, 255, 200),
                   (100, 200, 255), (200, 100, 255), (255, 200, 100), (100, 255, 200)]
    for k, (cx, cy) in enumerate(chord_center):

        cv2.circle(frame, (cx,cy), 50, glow_colors[k], 3)

        cv2.putText(frame, f"{chord_names[k]}", (cx - 10, cy + 10), cv2.FONT_HERSHEY_DUPLEX, 1, (0, 0, 0), 2,2)

    #--------------STRING SETUP-----------#
    for i, string_y in enumerate(string_locations):

        if active_string == i:
            color = (0, 255, 255)
            thickness = 6
        else:
            color = string_colors[i]
            thickness = 2

        cv2.line(frame, (fret_x[0], string_y), (fret_x[5], string_y), color, thickness)
        cv2.circle(frame, (fret_x[0], string_y), 3, (168, 14, 199), 3)
        cv2.circle(frame, (fret_x[5], string_y), 3, (168, 14, 199), 3)

    for fr_x, fret_put_x in enumerate(fret_x):
        cv2.line(frame, (fret_put_x, string_locations[0]), (fret_put_x, string_locations[5]), (0, 0, 0), 2)

    if result.hand_landmarks:
        for i, hand_landmarks in enumerate(result.hand_landmarks):

            lm = hand_landmarks
            h, w, _ = frame.shape

            wrist_x = int(lm[0].x * width)

            #right side check
            if wrist_x > width / 2:
                # for point in hand_landmarks:
                #     cx, cy = int(point.x * w), int(point.y * h)
                #     cv2.circle(frame, (cx, cy), 5, (255, 0, 255), -1)

                cv2.circle(frame, (int(lm[8].x * width), int(lm[8].y * height)), 5, (255, 0, 255), -1)
                cv2.circle(frame, (int(lm[4].x * width), int(lm[4].y * height)), 5, (255, 0, 255), -1)

                index_y = int(lm[8].y * height)
                index_x = int(lm[8].x * width)
                active_string = None
                active_fret = None

                for j, string_y in enumerate(string_locations):
                    if abs(index_y - string_y) < 20:
                        active_string = j
                        cv2.putText(frame, f"str {j + 1}", (650, string_y), cv2.FONT_ITALIC, 1, (0, 0, 0), 2, 2)
                        break

                for actv_frt, fret_put_x in enumerate(fret_x_invis):
                    if (abs(index_x - fret_put_x) < 40) and abs(index_y - 275) < 150:
                        active_fret = actv_frt
                        cv2.putText(frame, f"fret {actv_frt + 1}", (fret_put_x - 15, 40), cv2.FONT_ITALIC, 1, (0, 0, 0), 2, 2)

                distance = math.sqrt((lm[4].x - lm[8].x) ** 2 + (lm[4].y - lm[8].y) ** 2)
                current_time = time.time()

                strum_button_dist = math.sqrt((index_x - 950)**2 + (index_y - 550)**2)

                if strum_button_dist < 50:
                    cv2.circle(frame, (strum_btn_x, strum_btn_y), 50, (81, 224, 200), 7, 1)
                    if (current_time - last_play_time) > COOLDOWN and active_chord  and distance < 0.05:
                        pattern = strum_patterns[current_strum_pattern_idx]
                        key = f"{active_chord}_{pattern}"
                        sound = strum_sound_mapping.get(key)
                        sound.play()
                        last_play_time = current_time

                elif distance < 0.05 and active_chord is None and active_fret is not None and active_string is not None:
                    if active_fret != last_fret or active_string != last_string:
                        sound = fret_sounds[active_string][active_fret]
                        sound.play()
                        last_play_time = current_time
                        last_string = active_string
                        last_fret = active_fret
                        cv2.putText(frame, f"{active_fret} str{active_fret + 1}!", (800, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)

                    elif (current_time - last_play_time) > COOLDOWN:
                        sound = fret_sounds[active_string][active_fret]
                        sound.play()
                        last_play_time = current_time
                        cv2.putText(frame, f"{active_fret} str{active_fret + 1}!", (800, 100), cv2.FONT_HERSHEY_SIMPLEX,1.2, (0, 255, 0), 3)
                    else:
                        remaining = COOLDOWN - (current_time - last_play_time)
                        cv2.putText(frame, f"{active_fret} str{remaining:.1f}s", (800, 100), cv2.FONT_HERSHEY_SIMPLEX,1.2, (0, 255, 0), 3)

                elif distance < 0.05 and active_chord and active_string is not None:

                    if active_string != last_string:
                        sound = chord_sounds[active_chord][active_string]
                        sound.play()
                        last_play_time = current_time
                        last_string = active_string
                        cv2.putText(frame, f"{active_chord} str{active_string + 1}!", (700, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
                    elif (current_time - last_play_time) > COOLDOWN:
                        sound = chord_sounds[active_chord][active_string]
                        sound.play()
                        last_play_time = current_time
                        cv2.putText(frame, f"{active_chord} str{active_string + 1}!", (700, 100), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
                    else:
                        remaining = COOLDOWN - (current_time - last_play_time)
                        cv2.putText(frame, f"str{active_string + 1}: {remaining:.1f}s", (700, 100),cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)


            #left side for chord
            elif wrist_x < width / 2:

                current_time = time.time()

                chord_press_x = lm[8].x * width
                chord_press_y = lm[8].y * height

                for s, point in enumerate(hand_landmarks):
                    if s % 2 == 0:
                        lcx, lcy = int(point.x * w), int(point.y * h)
                        cv2.circle(frame, (lcx, lcy), 5, (255, 255, 0), -1)

                preset_button_distance = math.sqrt((chord_press_x - preset_btn_x)**2 + (chord_press_y - preset_btn_y)**2)
                distance = math.sqrt((lm[4].x - lm[8].x) ** 2 + (lm[4].y - lm[8].y) ** 2)

                if preset_button_distance < 50:
                    cv2.circle(frame, (preset_btn_x, preset_btn_y), 50, (191, 152, 23), 7, 1)

                    if distance < 0.05 and (current_time - last_play_time) > COOLDOWN:
                        last_play_time = current_time
                        current_strum_pattern_idx += 1
                        if current_strum_pattern_idx == len(strum_patterns) :
                            current_strum_pattern_idx = 0


                if active_chord:
                    k = chord_names.index(active_chord)
                    ox, oy = chord_center[k]

                    for glow_layer in range(5):
                        radius = 25 + glow_layer * 6
                        alpha = 255 - glow_layer * 14
                        glow_color2 = (0, 255, 255) if glow_layer % 2 == 0 else(255, 255, 0)
                        cv2.circle(frame, (ox, oy), int(radius), glow_color2, 2)

                active_chord = None

                for k, (cx, cy) in enumerate(chord_center):
                    chord_dist = math.sqrt((chord_press_x - cx)**2 + (chord_press_y - cy)**2)

                    if chord_dist < 50:
                        cv2.circle(frame, (cx, cy), 50, (0, 65, 255), 4, 2)
                        cv2.putText(frame, f"CHORD: {chord_names[k]}", (50, 450), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
                        active_chord = chord_names[k]
                        break




    cv2.imshow("live video", frame)
    if cv2.waitKey(1) & 0xff == ord('q'):
        break

capture.release()
cv2.destroyAllWindows()
