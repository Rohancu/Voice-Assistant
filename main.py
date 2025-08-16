import os
import webbrowser
import queue
import json
import torch
import sys
import threading
import sounddevice as sd
import pyttsx3
from datetime import datetime
import psutil
import requests
import datetime
import subprocess
import speech_recognition as sr
from transformers import AutoModelForCausalLM, AutoTokenizer
from vosk import Model, KaldiRecognizer


# Text-to-speech init
engine = pyttsx3.init()
engine.setProperty('rate', 150)

def speak(text):
        print("Assistant:", text)
        engine.say(text)
        engine.runAndWait()

def take_command():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("🎙️ Listening for your command...")
        recognizer.adjust_for_ambient_noise(source, duration=1)
        audio = recognizer.listen(source, timeout=5, phrase_time_limit=8)

    try:
        command = recognizer.recognize_google(audio, language='en-US')
        print("You said:", command)
        return command.lower()
    except sr.UnknownValueError:
        speak("Sorry, I did not catch that.")
        return ""
    except sr.RequestError:
        speak("Could not request results from Google.")
        return ""

# Free AI reply: DialoGPT
tokenizer = AutoTokenizer.from_pretrained("microsoft/DialoGPT-small")
model = AutoModelForCausalLM.from_pretrained("microsoft/DialoGPT-small")
chat_history_ids = None

def ask_local_ai(prompt):
    global chat_history_ids
    input_ids = tokenizer.encode(prompt + tokenizer.eos_token, return_tensors='pt')
    bot_input_ids = torch.cat([chat_history_ids, input_ids], dim=-1) if chat_history_ids is not None else input_ids
    chat_history_ids = model.generate(bot_input_ids, max_length=1000, pad_token_id=tokenizer.eos_token_id)
    reply = tokenizer.decode(chat_history_ids[:, bot_input_ids.shape[-1]:][0], skip_special_tokens=True)
    return reply

def get_weather(city="Ludhiana"):
    try:
        api_key = "YOUR_OPENWEATHER_API_KEY"  # 🔑 Replace with your API key
        url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
        response = requests.get(url)
        data = response.json()
        if data["cod"] == 200:
            temp = data["main"]["temp"]
            desc = data["weather"][0]["description"]
            return f"The current temperature in {city} is {temp}°C with {desc}."
        else:
            return "Sorry, I couldn't fetch the weather right now."
    except Exception as e:
        return "Weather API error."

def get_battery_status():
    battery = psutil.sensors_battery()
    if battery:
        percent = battery.percent
        plugged = battery.power_plugged
        status = "charging" if plugged else "not charging"
        return f"Battery is at {percent}% and is {status}."
    else:
        return "Battery info not available."

def get_system_info():
    cpu = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory().percent
    return f"CPU usage is at {cpu}%, and memory usage is at {memory}%."

def handle_dynamic_command(command):
    command = command.lower()
    
    if command in ['stop', 'shutdown', 'exit', 'jerry stop', 'jerry stop', 'quit']:
        speak("Shutting down. Goodbye!")
        sys.exit(0)
        
    elif command in ['are you awake', 'are you online', 'are you there', 'jerry are you awake']:
        speak("Yes, I'm awake and listening.")
        
    # ✅ How are you?
    elif 'how are you' in command:
        speak("I'm functioning at full capacity. Thanks for asking!")

    # 🕒 Time check
    elif 'time' in command:
        now = datetime.now().strftime("%I:%M %p")
        speak(f"The current time is {now}")

    # 📅 Date check
    elif 'date' in command:
        today = datetime.now().strftime("%A, %d %B %Y")
        speak(f"Today is {today}")
        
    elif 'battery' in command:
        speak(get_battery_status())

    elif 'system' in command or 'cpu' in command or 'ram' in command:
        speak(get_system_info())

    elif 'weather' in command:
        speak(get_weather())
        
    elif 'write' in command and 'code' in command:
        if 'python' in command:
            write_code('python')
        elif 'html' in command:
            write_code('html')
        elif 'javascript' in command or 'js' in command:
            write_code('javascript')
        else:
            speak("Please tell me the programming language.")

    elif 'open' in command:
        app = command.replace('open', '').strip()
        speak(f"Opening {app}")
        open_application(app)

    elif 'close' in command:
        app = command.replace('close', '').strip()
        speak(f"Closing {app}")
        close_application(app)

    elif 'search' in command:
        query = command.replace('search', '').strip()
        speak(f"Searching {query}")
        webbrowser.open(f"https://www.google.com/search?q={query}")

    elif 'delete all files in folder' in command or 'empty folder' in command:
        speak("Please say the folder path you want to empty.")
        folder_path = take_command().replace("slash", "\\").replace("backslash", "\\")
        try:
            if not os.path.exists(folder_path):
                speak("That folder path doesn't exist.")
            else:
                file_list = os.listdir(folder_path)
                if not file_list:
                    speak("The folder is already empty.")
                    return
                for filename in file_list:
                    file_path = os.path.join(folder_path, filename)
                    try:
                        if os.path.isfile(file_path):
                            os.remove(file_path)
                        elif os.path.isdir(file_path):
                            import shutil
                            shutil.rmtree(file_path)
                    except Exception as e:
                        print(f"Failed to delete {file_path}: {e}")
                speak("All files and folders have been deleted from the folder.")
                os.system(f'explorer "{folder_path}"')
        except Exception as e:
            speak("Something went wrong while deleting the files.")
            print("Folder delete error:", e)

    else:
        speak("Let me think...")
        reply = ask_local_ai(command)
        speak(reply)
        
def write_code(language):
    code_templates = {
        "python": {
            "filename": "jerry_script.py",
            "code": 'print("Hello, this is a Python script generated by Jerry!")'
        },
        "html": {
            "filename": "jerry_page.html",
            "code": '''<!DOCTYPE html>
<html>
<head><title>Jerry's Page</title></head>
<body><h1>Hello from Jerry!</h1></body>
</html>'''
        },
        "javascript": {
            "filename": "jerry_script.js",
            "code": '''console.log("Hello from Jerry's JavaScript file!");'''
        }
    }

    lang = language.lower()
    if lang not in code_templates:
        speak(f"Sorry, I don't have a template for {lang} yet.")
        return

    filename = code_templates[lang]["filename"]
    code = code_templates[lang]["code"]

    with open(filename, "w") as f:
        f.write(code)
    speak(f"{lang.capitalize()} code has been written to {filename}.")
    os.system(f"code {filename}")


def open_application(app):
    try:
        app = app.lower()

        # Try to find app executable in PATH
        result = subprocess.run(["where", app], capture_output=True, text=True)
        if result.returncode == 0:
            os.system(f'start {app}')
            speak(f"Opening {app}")
        elif app == "whatsapp":
            # Special fallback for WhatsApp
            os.system("start whatsapp:")
            speak("Opening WhatsApp via URI scheme")
        else:
            speak(f"{app} not found. Trying generic start...")
            os.system(f'start {app}')
    except Exception as e:
        speak(f"Sorry, I couldn't open {app}.")
        print(f"[Error opening {app}]: {e}")

def close_application(app):
    try:
        app = app.lower().replace(" ", "")
        process_map = {
            "chrome": "chrome.exe",
            "notepad": "notepad.exe",
            "whatsapp": "Whatsapp.exe",
            "vlc": "vlc.exe",
            "spotify": "Spotify.exe",
            "edge": "msedge.exe",
            "explorer": "explorer.exe",
            "taskmanager": "Taskmgr.exe",
        }

        exe_name = process_map.get(app, f"{app}.exe")  # fallback to generic name
        os.system(f"taskkill /f /im {exe_name}")
        speak(f"Closing {app}")
    except Exception as e:
        speak(f"Sorry, I couldn't close {app}.")
        print(f"[Error closing {app}]: {e}")

def run_assistant():
    try:
        command = take_command()
        if command:
            speak(f"You said: {command}")
            handle_dynamic_command(command)
    except Exception as e:
        speak("Sorry, something went wrong.")
        print("Error:", e)

# Hotword Detection using Vosk
q = queue.Queue()

def audio_callback(indata, frames, time, status):
    q.put(bytes(indata))

def listen_for_hotword(hotwords=["jerry"]):
    speak("Hello! Jerry is online and listening.")
    model = Model("vosk-model-small-en-us-0.15")  # make sure this path is correct
    recognizer = KaldiRecognizer(model, 16000)

    with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype='int16',
                           channels=1, callback=audio_callback):
        speak(f"Assistant is listening. Say {' or '.join(hotwords)} to activate me.")
        print(f"🎙️ Listening for hotword(s): {hotwords}...")

        while True:
            data = q.get()
            if recognizer.AcceptWaveform(data):
                result = json.loads(recognizer.Result())
                spoken_text = result.get("text", "").lower()
                print(f"👂 Heard: {spoken_text}")

                if len(spoken_text) < 3:
                    continue  # ignore junk
                
                if "exit" in spoken_text or "shutdown" in spoken_text or "jerry stop" in spoken_text:
                    speak("Shutting down from hotword. Goodbye!")
                    break  # exits the while loop and stops assistant

                for hotword in hotwords:
                    if hotword in spoken_text:
                        speak(f"Yes, {hotword}?")  # Keep this
                        threading.Thread(target=run_assistant).start()
                        break

def get_weather(city="Ludhiana"):
    api_key = "61e15c1d7730e02e5a2bbc43b27e6442"
    url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
    try:
        response = requests.get(url)
        data = response.json()
        if data.get("main"):
            temp = data["main"]["temp"]
            description = data["weather"][0]["description"]
            return f"The weather in {city} is {description} with temperature around {temp}°C."
        else:
            return "Sorry, I couldn't get the weather info."
    except Exception as e:
        return "There was an error fetching the weather."

def greet_on_start():
    now = datetime.datetime.now()
    hour = now.hour
    if hour < 12:
        greet = "Good morning"
    elif hour < 17:
        greet = "Good afternoon"
    else:
        greet = "Good evening"

    date_time = now.strftime("%A, %d %B %Y, %I:%M %p")
    speak(f"{greet}, Rohan. Today is {date_time}.")
    weather_info = get_weather("Ludhiana")
    speak(weather_info)

# Start listening
if __name__ == "__main__":
    greet_on_start()
    listen_for_hotword(["jerry"])