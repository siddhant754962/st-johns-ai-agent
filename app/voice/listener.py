
import time
import numpy as np
from scipy.io.wavfile import write

from app.voice.interrupt_handler import InterruptHandler


def listen_for_question(output_file="interrupted_question.wav"):

    handler = InterruptHandler()

    print("\n🎤 Listening for your question...")
    print("Speak whenever you are ready.")

    monitor_thread = handler.start()

    try:
        # Wait until the VAD detects speech.
        while not handler.interrupted.is_set():
            time.sleep(0.05)

        # Wait until the user finishes speaking.
        monitor_thread.join()

        if not handler.captured_audio:
            print("No speech captured.")
            return False

        audio = np.concatenate(
            handler.captured_audio,
            axis=0
        ).reshape(-1)

        write(
            output_file,
            16000,
            audio.astype(np.int16)
        )

        print("✅ Question recorded!")
        print(f"Saved as: {output_file}")

        return True

    except KeyboardInterrupt:
        handler.stop()
        monitor_thread.join(timeout=2)
        print("\nListening cancelled.")
        return False
