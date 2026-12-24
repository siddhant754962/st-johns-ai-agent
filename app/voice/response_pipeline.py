
import os

from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs

from app.agents.graph import ask_receptionist
from app.voice.voice_controller import speak_with_interruption

load_dotenv()

api_key = os.getenv("ELEVENLABS_API_KEY")

if not api_key:
    raise ValueError("ELEVENLABS_API_KEY missing in .env")

client = ElevenLabs(api_key=api_key)

VOICE_ID = "2lLgWMtK52t50e2eLKAk"


def listen_and_process(session_id="school_voice_user"):

    audio_file = "interrupted_question.wav"

    if not os.path.exists(audio_file):
        print("No captured question found.")
        return None

    print("\n🔄 Converting speech to text...")

    try:
        with open(audio_file, "rb") as file:
            transcription = client.speech_to_text.convert(
                file=file,
                model_id="scribe_v2"
            )

        question = transcription.text.strip()

        if not question:
            print("No speech detected. Please try again.")
            return None

        print("\n🎤 Parent:", question)

        if question.lower() in [
            "exit", "quit", "goodbye", "stop"
        ]:
            return False

        print("\n🤖 Generating school-related answer...")

        answer = ask_receptionist(
            question,
            session_id=session_id
        )

        print("\n🤖 AI:", answer)

        print("\n🔊 Generating voice response...")

        audio = client.text_to_speech.convert(
            text=answer,
            voice_id=VOICE_ID,
            model_id="eleven_flash_v2_5",
            output_format="mp3_44100_128"
        )

        output_file = "assistant_response.mp3"

        with open(output_file, "wb") as file:
            for chunk in audio:
                file.write(chunk)

        print("✅ Voice response generated!")

        # Play AI response with interruption support.
        speak_with_interruption(output_file)

        return True

    except Exception as error:
        print(f"Voice pipeline error: {error}")
        return None


if __name__ == "__main__":

    print("\n🎧 St. John's School Voice Pipeline")

    listen_and_process()
