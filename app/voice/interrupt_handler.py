
import queue
import threading
from collections import deque

import sounddevice as sd
import webrtcvad


class InterruptHandler:

    def __init__(self, sample_rate=16000):
        self.sample_rate = sample_rate
        self.vad = webrtcvad.Vad(2)

        self.audio_queue = queue.Queue()
        self.interrupted = threading.Event()

        self.running = False
        self.speech_frames = 0
        self.silence_frames = 0

        self.required_frames = 5
        self.silence_limit = 20

        self.pre_roll = deque(maxlen=5)
        self.captured_audio = []

    def callback(self, indata, frames, time_info, status):
        if status:
            print("Microphone:", status)

        self.audio_queue.put(indata.copy())

    def monitor(self):
        print("🎤 Listening for interruption...")

        self.running = True

        with sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="int16",
            blocksize=480,
            callback=self.callback
        ):

            while self.running:

                try:
                    audio = self.audio_queue.get(timeout=0.1)
                except queue.Empty:
                    continue

                audio_bytes = audio.tobytes()

                is_speech = self.vad.is_speech(
                    audio_bytes,
                    self.sample_rate
                )

                if not self.interrupted.is_set():

                    self.pre_roll.append(audio.copy())

                    if is_speech:
                        self.speech_frames += 1
                    else:
                        self.speech_frames = 0

                    if self.speech_frames >= self.required_frames:

                        print("⛔ Interruption detected!")

                        self.interrupted.set()
                        self.captured_audio.extend(self.pre_roll)

                else:

                    self.captured_audio.append(audio.copy())

                    if is_speech:
                        self.silence_frames = 0
                    else:
                        self.silence_frames += 1

                    if self.silence_frames >= self.silence_limit:
                        print("✅ Question captured!")
                        self.running = False

    def start(self):
        self.interrupted.clear()
        self.captured_audio.clear()

        thread = threading.Thread(
            target=self.monitor,
            daemon=True
        )

        thread.start()
        return thread

    def stop(self):
        self.running = False
