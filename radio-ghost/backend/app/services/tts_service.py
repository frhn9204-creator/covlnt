import httpx
from typing import Optional, Dict, List
from fastapi import HTTPException
import subprocess
import os
import uuid

class TTSService:
    def __init__(self):
        self.piper_path = "piper"  # Assumes piper is in PATH
        self.models_dir = os.path.expanduser("~/.local/share/piper")
        self.output_dir = "backend/assets/audio"
        os.makedirs(self.output_dir, exist_ok=True)

    async def check_tts_available(self) -> bool:
        """Check if Piper TTS is available"""
        try:
            result = subprocess.run(["piper", "--help"], capture_output=True, text=True)
            return result.returncode == 0
        except FileNotFoundError:
            return False

    async def get_available_voices(self) -> List[Dict]:
        """Get list of available Piper voices"""
        # This would typically scan the models directory
        return [
            {"id": "en_US-lessac-medium", "name": "Lessac (US English)", "language": "en_US"},
            {"id": "en_US-amy-medium", "name": "Amy (US English)", "language": "en_US"},
            {"id": "en_GB-alba-medium", "name": "Alba (UK English)", "language": "en_GB"},
            {"id": "en_GB-jenny_dioco-medium", "name": "Jenny Dioco (UK English)", "language": "en_GB"},
        ]

    async def generate_speech(self, text: str, voice: str = "en_US-lessac-medium", 
                             speed: float = 1.0) -> Optional[str]:
        """Generate speech audio file using Piper TTS"""
        try:
            # Check if model exists
            model_path = os.path.join(self.models_dir, f"{voice}.onnx")
            if not os.path.exists(model_path):
                # Try to find model
                for root, dirs, files in os.walk(self.models_dir):
                    for file in files:
                        if voice in file and file.endswith(".onnx"):
                            model_path = os.path.join(root, file)
                            break
                
                if not os.path.exists(model_path):
                    return None

            output_file = os.path.join(self.output_dir, f"tts_{uuid.uuid4().hex}.wav")
            
            # Generate with Piper
            cmd = [
                "piper",
                "--model", model_path,
                "--output_file", output_file,
                "--length_scale", str(1.0 / speed)  # Piper uses inverse of speed
            ]
            
            process = subprocess.run(
                cmd,
                input=text,
                text=True,
                capture_output=True,
                timeout=30
            )
            
            if process.returncode == 0 and os.path.exists(output_file):
                return output_file
            return None
            
        except Exception as e:
            print(f"TTS generation error: {e}")
            return None

    async def generate_segment_audio(self, text: str, voice: str = "en_US-lessac-medium",
                                    speed: float = 1.0) -> Optional[bytes]:
        """Generate audio bytes directly for streaming"""
        file_path = await self.generate_speech(text, voice, speed)
        if file_path and os.path.exists(file_path):
            with open(file_path, "rb") as f:
                return f.read()
        return None

    def cleanup_old_files(self, max_age_hours: int = 24):
        """Clean up old audio files"""
        import time
        current_time = time.time()
        for file in os.listdir(self.output_dir):
            file_path = os.path.join(self.output_dir, file)
            if os.path.isfile(file_path):
                file_age = current_time - os.path.getmtime(file_path)
                if file_age > max_age_hours * 3600:
                    os.remove(file_path)