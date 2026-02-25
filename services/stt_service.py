import os
from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs

class STTService:
    def __init__(self):
        self.api_key = None
        self.client = None

    def _get_client(self):
        # Hot-reload the .env file directly during runtime
        load_dotenv(".env", override=True)
        current_key = os.getenv("ELEVENLABS_API_KEY")
        
        if not current_key:
            return None
            
        # Reinitialize if key changed or client doesn't exist
        if self.api_key != current_key or self.client is None:
            self.api_key = current_key
            self.client = ElevenLabs(api_key=self.api_key)
            
        return self.client

    def transcribe(self, audio_file_path: str) -> str:
        """
        Sends an audio file to ElevenLabs STT API (Scribe v2) and returns the transcribed text.
        """
        client = self._get_client()
        if not client:
            print("WARNING: ELEVENLABS_API_KEY not found. STT will not work.")
            return ""
            
        try:
            with open(audio_file_path, "rb") as audio_file:
                # Using the default model "scribe_v1" for STT
                transcription = self.client.speech_to_text.convert(
                    file=audio_file,
                    model_id="scribe_v1" # This is the current ElevenLabs STT model ID
                )
                return transcription.text
        except Exception as e:
            print(f"Error in STT transcription: {e}")
            import traceback
            traceback.print_exc()
            with open(os.path.join(os.path.dirname(__file__), "..", "stt_error_web.log"), "w") as f:
                traceback.print_exc(file=f)
            return ""
