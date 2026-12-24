
import time
import numpy as np
import sounddevice as sd

from scipy.io.wavfile import write

from app.voice.interrupt_handler import InterruptHandler


def speak_with_interruption(audio_file: str):

    handler = InterruptHandler()

    monitor_thread = handler.start()

    time.sleep(0.3)

    print("🔊 AI is speaking. You can interrupt anytime.")

    try:
        import soundfile as sf

        audio, sample_rate = sf.read(
            audio_file,
            dtype="float32"
        )

        sd.play(audio, sample_rate)

        while True:

            stream = sd.get_stream()

            if stream is None or not stream.active:
                break

            if handler.interrupted.is_set():

                print("⛔ Stopping AI speech...")
                sd.stop()

                print("🎤 Listening to your complete question...")

                # Wait until the user finishes speaking.
                monitor_thread.join()

                break

            time.sleep(0.05)

    finally:

        if not handler.interrupted.is_set():
            handler.stop()
            sd.stop()
            monitor_thread.join()

    if handler.interrupted.is_set() and handler.captured_audio:

        captured = np.concatenate(
            handler.captured_audio,
            axis=0
        )

        captured = captured.reshape(-1)

        write(
            "interrupted_question.wav",
            16000,
            captured.astype(np.int16)
        )

        print("✅ Question saved as interrupted_question.wav")

    else:
        print("✅ AI finished speaking.")
