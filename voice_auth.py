import numpy as np
import sounddevice as sd
from scipy.io.wavfile import write
import librosa
import os

from resemblyzer.voice_encoder import VoiceEncoder
from resemblyzer.hparams import sampling_rate

encoder = VoiceEncoder()

def simple_preprocess_wav(file_path):
    wav, sr = librosa.load(file_path, sr=sampling_rate)
    return wav

def record_temp_voice(filename="temp.wav", seconds=3):
    print("🎙️ Speak now to authenticate...")
    recording = sd.rec(int(seconds * sampling_rate), samplerate=sampling_rate, channels=1, dtype='int16')
    sd.wait()
    write(filename, sampling_rate, recording)

def is_voice_match(reference_path="reference.wav", threshold=0.65):
    ref_wav = simple_preprocess_wav(reference_path)
    ref_embed = encoder.embed_utterance(ref_wav)

    record_temp_voice()
    temp_wav = simple_preprocess_wav("temp.wav")
    temp_embed = encoder.embed_utterance(temp_wav)

    similarity = np.dot(ref_embed, temp_embed)
    print(f"🔍 Similarity score: {similarity:.4f}")

    return similarity > threshold

if __name__ == "__main__":
    if is_voice_match():
        print("✅ Voice matched. Starting JARVIS...")
        os.system("python main.py")
    else:
        print("❌ Voice did not match. Access Denied.")
