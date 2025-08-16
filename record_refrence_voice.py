# record_voice.py
import sounddevice as sd
from scipy.io.wavfile import write

fs = 16000  # Sample rate
seconds = 3  # Duration of recording

print("Recording...")
recording = sd.rec(int(seconds * fs), samplerate=fs, channels=1, dtype='int16')
sd.wait()
write("reference.wav", fs, recording)
print("Recording saved as my_voice.wav")