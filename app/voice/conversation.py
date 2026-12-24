
import os
import time

from dotenv import load_dotenv

from app.voice.listener import listen_for_question
from app.voice.response_pipeline import listen_and_process

load_dotenv()


def run_continuous_conversation():

    print("\n===================================")
    print("  ST. JOHN'S SCHOOL AI RECEPTIONIST")
    print("===================================")

    print("\n🎧 Voice receptionist is ready!")

    session_id = "school_voice_user"

    while True:

        print("\n🎤 Waiting for parent's question...")

        captured = listen_for_question()

        if not captured:
            print("Listening stopped.")
            break

        print("\n🤖 Processing your question...")

        result = listen_and_process(session_id)

        if result is False:
            print("\n👋 Thank you for contacting St. John's School!")
            break

        if result is None:
            print("\nPlease try asking again.")
            continue

        print("\n✅ Response completed.")

        time.sleep(0.5)


if __name__ == "__main__":

    if not os.getenv("ELEVENLABS_API_KEY"):
        raise ValueError("ELEVENLABS_API_KEY missing in .env")

    run_continuous_conversation()
