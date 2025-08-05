import tkinter as tk
from tkinter import messagebox, scrolledtext
from PIL import Image, ImageTk
import threading
import datetime
import webbrowser
import os
import json
import requests
import pyttsx3
import speech_recognition as sr
import pywhatkit
import queue
import time


# Set your Gemini API key here
GEMINI_API_KEY = 'AIzaSyA_LZhp28XNsCMAU_uyuAmAAtQct2QIKfQ'  # Replace with your actual key
GEMINI_API_URL = f'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}'


USER_DB = "users.json"
BG_IMAGE_PATH = "background.jpg"
BOT_AVATAR_PATH = "bot.png"


def load_users():
    if not os.path.exists(USER_DB):
        return {}
    with open(USER_DB, "r") as f:
        try:
            return json.load(f)
        except:
            return {}


def save_users(users):
    with open(USER_DB, "w") as f:
        json.dump(users, f)


def recognize_speech():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        try:
            r.adjust_for_ambient_noise(source)
            audio = r.listen(source, timeout=5, phrase_time_limit=5)
            return r.recognize_google(audio)
        except sr.UnknownValueError:
            return "Could not understand audio"
        except sr.WaitTimeoutError:
            return ""
        except Exception:
            return "Microphone error"


def call_gemini_api(prompt):
    if GEMINI_API_KEY == 'YOUR_GEMINI_API_KEY':
        return "API_KEY_ERROR: Please replace with your valid Gemini API key."
    try:
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        response = requests.post(GEMINI_API_URL, json=payload)
        response.raise_for_status()
        data = response.json()
        text = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", None)
        )
        if text:
            return text
        if "error" in data:
            return f"API error: {data['error'].get('message', 'unknown error')}"
        return "Sorry, I could not get a response."
    except Exception as e:
        return f"Request error: {str(e)}"


class JarvisApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Jarvis AI Assistant")
        self.geometry("900x650")
        self.state("zoomed")
        self.configure(bg="#181940")

        self.users = load_users()
        self.recognizer = sr.Recognizer()

        # Initialize persistent pyttsx3 engine and speech queue
        self.tts_engine = pyttsx3.init()
        self.tts_queue = queue.Queue()
        self.tts_active = True
        self.tts_thread = threading.Thread(target=self._tts_loop, daemon=True)
        self.tts_thread.start()

        # Load images if available
        try:
            self.bg_image_raw = Image.open(BG_IMAGE_PATH)
            self.bot_avatar_raw = Image.open(BOT_AVATAR_PATH)
        except FileNotFoundError:
            self.bg_image_raw = None
            self.bot_avatar_raw = None

        self.canvas = tk.Canvas(self, bg="#181940")
        self.canvas.pack(fill="both", expand=True)

        self.login_frame = tk.Frame(self.canvas, bg="#222222", bd=5)
        self.login_frame.place(relx=0.5, rely=0.5, anchor="center")
        self.init_login_ui()

    def _tts_loop(self):
        while self.tts_active:
            try:
                text = self.tts_queue.get(timeout=0.1)
            except queue.Empty:
                continue
            if text == "__STOP__":
                self.tts_engine.stop()
                self.tts_queue.task_done()
                continue
            self.tts_engine.say(text)
            self.tts_engine.runAndWait()
            self.tts_queue.task_done()

    def speak(self, text):
        # Stop any ongoing speech before speaking new text (with a tiny delay)
        self.stop_speaking()
        time.sleep(0.1)
        self.tts_queue.put(text)

    def stop_speaking(self):
        self.tts_queue.put("__STOP__")

    def clear_frame(self, frame):
        for widget in frame.winfo_children():
            widget.destroy()

    def init_login_ui(self):
        self.clear_frame(self.login_frame)
        tk.Label(
            self.login_frame,
            text="Jarvis Login",
            font=("Arial Black", 24, "bold"),
            fg="white",
            bg="#222222",
        ).grid(row=0, column=0, columnspan=2, pady=10)
        tk.Label(
            self.login_frame, text="Username:", fg="white", bg="#222222", font=("Arial", 12)
        ).grid(row=1, column=0, sticky="w", padx=10)
        self.username_entry = tk.Entry(self.login_frame, font=("Consolas", 12))
        self.username_entry.grid(row=1, column=1, padx=10, pady=5)
        tk.Label(
            self.login_frame, text="Password:", fg="white", bg="#222222", font=("Arial", 12)
        ).grid(row=2, column=0, sticky="w", padx=10)
        self.password_entry = tk.Entry(self.login_frame, show="*", font=("Consolas", 12))
        self.password_entry.grid(row=2, column=1, padx=10, pady=5)
        tk.Button(
            self.login_frame,
            text="Login",
            command=self.login,
            font=("Arial Black", 12),
            fg="#fff",
            bg="#05a",
            padx=10,
        ).grid(row=3, column=0, pady=10, padx=10)
        tk.Button(
            self.login_frame,
            text="Signup",
            command=self.init_signup_ui,
            font=("Arial Black", 12),
            fg="#fff",
            bg="#a50",
            padx=10,
        ).grid(row=3, column=1, pady=10, padx=10)
        self.speak("Please login or sign up to continue.")

    def init_signup_ui(self):
        self.clear_frame(self.login_frame)
        tk.Label(
            self.login_frame,
            text="Jarvis Signup",
            font=("Arial Black", 24, "bold"),
            fg="white",
            bg="#222222",
        ).grid(row=0, column=0, columnspan=2, pady=10)
        tk.Label(
            self.login_frame, text="New Username:", fg="white", bg="#222222", font=("Arial", 12)
        ).grid(row=1, column=0, sticky="w", padx=10)
        self.new_username_entry = tk.Entry(self.login_frame, font=("Consolas", 12))
        self.new_username_entry.grid(row=1, column=1, padx=10, pady=5)
        tk.Label(
            self.login_frame, text="New Password:", fg="white", bg="#222222", font=("Arial", 12)
        ).grid(row=2, column=0, sticky="w", padx=10)
        self.new_password_entry = tk.Entry(self.login_frame, show="*", font=("Consolas", 12))
        self.new_password_entry.grid(row=2, column=1, padx=10, pady=5)
        tk.Button(
            self.login_frame,
            text="Register",
            command=self.signup,
            font=("Arial Black", 12),
            fg="#fff",
            bg="#05a",
            padx=10,
        ).grid(row=3, column=0, pady=10, padx=10)
        tk.Button(
            self.login_frame,
            text="Back to Login",
            command=self.init_login_ui,
            font=("Arial Black", 12),
            fg="#fff",
            bg="#a50",
            padx=10,
        ).grid(row=3, column=1, pady=10, padx=10)
        self.speak("Please enter a new username and password to register.")

    def login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        if not username or not password:
            messagebox.showerror("Error", "Enter both username and password")
            return
        if username in self.users and self.users[username] == password:
            messagebox.showinfo("Success", f"Logged in as {username}")
            self.speak(f"Hello {username}, welcome back. How can I help you today?")
            self.login_frame.place_forget()
            self.init_chat_ui()
        else:
            messagebox.showerror("Login Failed", "Username or password incorrect")
            self.speak("Login failed. Please check your credentials.")

    def signup(self):
        username = self.new_username_entry.get().strip()
        password = self.new_password_entry.get().strip()
        if not username or not password:
            messagebox.showerror("Error", "Enter both username and password")
            return
        if len(password) < 6:
            messagebox.showerror("Error", "Password must be at least 6 characters")
            return
        if username in self.users:
            messagebox.showerror("Error", "Username already exists")
            return
        self.users[username] = password
        save_users(self.users)
        messagebox.showinfo("Success", "User registered successfully")
        self.speak("User registered successfully. You can now log in.")
        self.init_login_ui()

    def init_chat_ui(self):
        self.chat_frame = tk.Frame(self.canvas, bg="#121212")
        self.chat_frame.place(relwidth=0.95, relheight=0.95, relx=0.5, rely=0.5, anchor="center")

        if hasattr(self, "bot_avatar_raw") and self.bot_avatar_raw:
            avatar = self.bot_avatar_raw.resize((60, 60))
            self.bot_avatar = ImageTk.PhotoImage(avatar)
            self.avatar_label = tk.Label(self.chat_frame, image=self.bot_avatar, bg="#121212")
            self.avatar_label.pack(pady=10)
        else:
            self.avatar_label = None

        self.chat_text = scrolledtext.ScrolledText(
            self.chat_frame, bg="#202020", fg="white", font=("Consolas", 12), state="disabled", padx=10, pady=10
        )
        self.chat_text.place(relwidth=0.98, relheight=0.8, relx=0.01, rely=0.01)

        self.msg_entry = tk.Entry(
            self.chat_frame, font=("Consolas", 14), bg="#2c2c2c", fg="white", insertbackground="white"
        )
        self.msg_entry.place(relwidth=0.77, relheight=0.08, rely=0.85, relx=0.01)
        self.msg_entry.bind("<Return>", self.on_enter_pressed)

        self.send_button = tk.Button(
            self.chat_frame,
            text="Send",
            command=self.on_send_button,
            fg="#fff",
            bg="#05a",
            font=("Arial Black", 12, "bold"),
        )
        self.send_button.place(relwidth=0.1, relheight=0.08, rely=0.85, relx=0.79)

        self.voice_button = tk.Button(
            self.chat_frame,
            text="🎙️",
            command=self.voice_recognition_thread,
            fg="#fff",
            bg="#a50",
            font=("Arial Black", 12, "bold"),
        )
        self.voice_button.place(relwidth=0.08, relheight=0.08, rely=0.85, relx=0.9)

        self.update_chat("Jarvis is online. How can I help you?", from_bot=True)

    def on_enter_pressed(self, event):
        self.on_send_button()

    def on_send_button(self):
        # Stop current speech when sending a new message
        self.stop_speaking()

        user_msg = self.msg_entry.get().strip()
        if user_msg:
            self.update_chat(user_msg, from_bot=False)
            self.msg_entry.delete(0, tk.END)
            threading.Thread(target=self.process_command, args=(user_msg,), daemon=True).start()

    def update_chat(self, content, from_bot=False):
        self.chat_text.config(state="normal")
        prefix = "Jarvis: " if from_bot else "You: "
        self.chat_text.insert(tk.END, prefix + content + "\n")
        self.chat_text.config(state="disabled")
        self.chat_text.see(tk.END)

    def voice_recognition_thread(self):
        self.update_chat("Listening...", from_bot=True)
        threading.Thread(target=self.voice_recognition, daemon=True).start()

    def voice_recognition(self):
        text = recognize_speech()
        if text in ["Could not understand audio", "Microphone error"]:
            self.update_chat(text, from_bot=True)
            self.speak(text)
        else:
            self.update_chat(text, from_bot=False)
            self.process_command(text)

    def process_command(self, command):
        command = command.lower()
        response = ""

        # Stop speaking command
        if "stop" in command or command == "stop speaking":
            self.stop_speaking()
            self.update_chat("Speech stopped.", from_bot=True)
            return

        # Greetings and conversational responses
        if any(g in command for g in ["hi", "hello", "hey"]):
            response = "Hello! How can I help you today?"
        elif "how are you" in command:
            response = "I'm doing well, thanks for asking! I'm ready to assist you."
        elif "what are you doing" in command:
            response = "I'm here waiting for your instructions!"
        elif "i am fine" in command:
            response = "Great to hear! How can I assist you?"
        # Time, Date, Web
        elif "time" in command:
            now = datetime.datetime.now().strftime("%H:%M")
            response = f"The time is {now}."
        elif "date" in command:
            today = datetime.date.today().strftime("%B %d, %Y")
            response = f"Today's date is {today}."
        elif "open youtube" in command:
            webbrowser.open("https://www.youtube.com")
            response = "Opening YouTube."
        elif "open google" in command:
            webbrowser.open("https://www.google.com")
            response = "Opening Google."
        elif "open instagram" in command:
            webbrowser.open("https://www.instagram.com")
            response = "Opening Instagram."
        # Play song
        elif command.startswith("play "):
            song = command.replace("play ", "")
            response = f"Playing {song} on YouTube."
            self.speak(response)
            pywhatkit.playonyt(song)
            return
        # Screenshot
        elif "take a screenshot" in command or "screenshot" in command:
            import pyautogui
            img = pyautogui.screenshot()
            filename = f"screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            img.save(filename)
            response = f"Screenshot saved as {filename}."
        # Take note
        elif command.startswith("take a note"):
            note = command.replace("take a note", "").strip()
            if note:
                with open("notes.txt", "a") as f:
                    f.write(note + "\n")
                response = "Note taken."
            else:
                response = "Please specify the note after the command."
        # Exit
        elif "exit" in command or "bye" in command:
            response = "Goodbye! Have a nice day."
            self.update_chat(response, from_bot=True)
            self.speak(response)
            self.quit()
            return
        else:
            # Fallback to Gemini API for other queries
            response = call_gemini_api(command)

        self.update_chat(response, from_bot=True)
        self.speak(response)


if __name__ == "__main__":
    app = JarvisApp()
    app.mainloop()
