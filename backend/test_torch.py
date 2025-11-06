import torch
import whisper

print("✅ PyTorch version:", torch.__version__)
print("✅ CUDA available:", torch.cuda.is_available())
print("✅ Whisper import successful")

# Test Whisper model loading
try:
    model = whisper.load_model("base")
    print("✅ Whisper model loaded successfully")
except Exception as e:
    print("❌ Whisper model error:", str(e))
