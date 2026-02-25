import os
import uuid
from pathlib import Path
import torch
from TTS.api import TTS

class TTSService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(TTSService, cls).__new__(cls)
            cls._instance.tts = None
            cls._instance.is_loaded = False
        return cls._instance

    def load_model(self):
        if self.is_loaded:
            return

        print("Loading Coqui XTTS-v2...")
        try:
            device = "cuda" if torch.cuda.is_available() else "cpu"
            # Loads XTTS v2 model from Coqui Hub
            self.tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)
            self.is_loaded = True
            print("XTTS-v2 loaded successfully.")
        except Exception as e:
            print(f"Failed to load XTTS-v2: {e}")

    def synthesize(self, text: str, language: str = "en") -> str:
        """
        Synthesizes speech from text and returns the file path.
        """
        self.load_model()
        if not self.is_loaded:
            return ""

        # Validate language code against XTTS supported languages
        # XTTS uses small variations, usually standard 2-letter codes work
        lang_map = {"en": "en", "hi": "hi", "ta": "ta", "ml": "ml"} # Malayalam might not be officially supported in some XTTS versions, fallback to en/hi if it fails or if xtts supports it (it doesn't officially support Malayalam out of the box in v2.0.2 but we'll try passing 'ml' or default to 'en/hi' if it raises an error)
        
        target_lang = lang_map.get(language, "en")
        
        # Some XTTS versions don't support Malayalam ('ml'). If it errors, we will fallback to a supported code.
        # But we pass the requested language first.
        
        # Audio directory
        base_dir = Path(__file__).resolve().parent.parent
        output_dir = base_dir / "media" / "audio_output"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        filename = f"{uuid.uuid4().hex}.wav"
        output_path = str(output_dir / filename)
        
        ref_audio_path = os.getenv("XTTS_REFERENCE_AUDIO", "reference_audio/reference.wav")
        ref_audio_absolute = str(base_dir / ref_audio_path)
        
        if not os.path.exists(ref_audio_absolute):
            print(f"WARNING: Reference audio {ref_audio_absolute} not found. Audio generation will fail.")
            # We would need some generic wav. Returning empty.
            return ""

        try:
            self.tts.tts_to_file(
                text=text,
                speaker_wav=ref_audio_absolute,
                language=target_lang,
                file_path=output_path
            )
            return f"/media/audio_output/{filename}"
        except Exception as e:
            print(f"Error synthesizing speech in {target_lang}: {e}")
            if target_lang != "en":
                print("Falling back to English TTS...")
                try:
                    self.tts.tts_to_file(
                        text=text,
                        speaker_wav=ref_audio_absolute,
                        language="en",
                        file_path=output_path
                    )
                    return f"/media/audio_output/{filename}"
                except Exception as ex:
                    print(f"Fallback generation also failed: {ex}")
            return ""
