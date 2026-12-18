"""Play guitar chords with hand gestures captured by a webcam."""

from pathlib import Path
import sys
import time

import cv2
import mediapipe as mp
import pygame


CHORD_NAMES = {
    0: "F",
    1: "G",
    2: "Am",
    3: "Bm",
    4: "C",
    5: "D",
}
SOUNDS_DIR = Path(__file__).resolve().parent / "sounds"


def open_camera():
    """Return the first camera that opens and provides a frame."""
    backends = (
        [("DirectShow", cv2.CAP_DSHOW), ("default", cv2.CAP_ANY)]
        if sys.platform == "win32"
        else [("default", cv2.CAP_ANY)]
    )

    for index in (0, 1, 2):
        for backend_name, backend in backends:
            cap = None
            try:
                cap = cv2.VideoCapture(index, backend)
                if cap.isOpened():
                    success, frame = cap.read()
                    if success and frame is not None:
                        print(f"Using webcam {index} ({backend_name} backend).")
                        return cap, frame
            except cv2.error:
                pass

            # Close each failed device before probing the next one.
            if cap is not None:
                cap.release()

    return None, None


def count_fingers(hand_landmarks, hand_type):
    """Count raised fingers using the hand landmarks from MediaPipe Hands."""
    tips = [4, 8, 12, 16, 20]
    fingers = []

    # The image is mirrored before detection, so thumb direction depends on hand.
    if hand_type == "Right":
        fingers.append(
            hand_landmarks.landmark[tips[0]].x
            < hand_landmarks.landmark[tips[0] - 1].x
        )
    else:
        fingers.append(
            hand_landmarks.landmark[tips[0]].x
            > hand_landmarks.landmark[tips[0] - 1].x
        )

    for tip in tips[1:]:
        fingers.append(
            hand_landmarks.landmark[tip].y
            < hand_landmarks.landmark[tip - 2].y
        )

    return sum(fingers)


def main():
    # MediaPipe 0.10.21 provides this legacy Solutions API used by the app.
    if not hasattr(mp, "solutions"):
        raise SystemExit(
            "This app needs MediaPipe's legacy Solutions API. Activate the project "
            "environment and run: python -m pip install -r requirements.txt"
        )

    mp_hands = mp.solutions.hands
    mp_draw = mp.solutions.drawing_utils
    hands = mp_hands.Hands(max_num_hands=2, min_detection_confidence=0.7)
    cap = None

    try:
        pygame.init()
        pygame.mixer.init()

        missing_sounds = [
            str(SOUNDS_DIR / f"{name}.mp3")
            for name in CHORD_NAMES.values()
            if not (SOUNDS_DIR / f"{name}.mp3").is_file()
        ]
        if missing_sounds:
            raise FileNotFoundError(
                "Missing chord audio files:\n" + "\n".join(missing_sounds)
            )

        chords = {
            fingers: pygame.mixer.Sound(str(SOUNDS_DIR / f"{name}.mp3"))
            for fingers, name in CHORD_NAMES.items()
        }

        cap, first_frame = open_camera()
        if cap is None:
            print(
                "No working webcam found at camera indices 0, 1, or 2. "
                "Connect or enable a webcam, then run app.py again."
            )
            return

        current_chord = 0
        last_strum_y = None
        last_strum_time = 0.0

        while True:
            if first_frame is not None:
                img, first_frame = first_frame, None
            else:
                success, img = cap.read()
                if not success or img is None:
                    print("Webcam frame could not be read; stopping.")
                    break

            img = cv2.flip(img, 1)
            results = hands.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))

            if results.multi_hand_landmarks and results.multi_handedness:
                for hand_landmarks, handedness in zip(
                    results.multi_hand_landmarks, results.multi_handedness
                ):
                    hand_type = handedness.classification[0].label
                    mp_draw.draw_landmarks(
                        img, hand_landmarks, mp_hands.HAND_CONNECTIONS
                    )

                    if hand_type == "Left":
                        current_chord = count_fingers(hand_landmarks, hand_type)
                        cv2.putText(
                            img,
                            f"Chord: {CHORD_NAMES[current_chord]} ({current_chord})",
                            (10, 50),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            1,
                            (0, 255, 0),
                            2,
                        )
                    else:
                        y = hand_landmarks.landmark[0].y
                        if last_strum_y is not None:
                            speed = abs(y - last_strum_y)
                            now = time.monotonic()
                            if speed > 0.03 and now - last_strum_time > 0.5:
                                last_strum_time = now
                                pygame.mixer.stop()
                                chords[current_chord].play()
                                cv2.putText(
                                    img,
                                    "Strum!",
                                    (400, 50),
                                    cv2.FONT_HERSHEY_SIMPLEX,
                                    1.2,
                                    (0, 0, 255),
                                    3,
                                )
                        last_strum_y = y

            cv2.imshow("Air Guitar", img)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        if cap is not None:
            cap.release()
        cv2.destroyAllWindows()
        hands.close()
        pygame.quit()


if __name__ == "__main__":
    main()
