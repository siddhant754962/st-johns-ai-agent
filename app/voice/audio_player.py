
import sounddevice as sd
import soundfile as sf


def play_audio(file_path: str):
    audio, sample_rate = sf.read(
        file_path,
        dtype="float32"
    )

    print("🔊 AI is speaking...")

    sd.play(audio, sample_rate)
    sd.wait()

    print("✅ Playback completed!")


def stop_audio():
    sd.stop()
    print("⏹️ AI speech interrupted!")
