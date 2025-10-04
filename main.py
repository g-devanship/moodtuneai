#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🎶 Mood & Music Weather Bot
A Japanese voice-based chatbot that recommends music based on mood and weather
"""

import os
import sys
import speech_recognition as sr
import requests
from gtts import gTTS
from dotenv import load_dotenv
import google.generativeai as genai
import platform
import subprocess

# Load environment variables from .env file
load_dotenv()

# ============================================================
# CONFIGURATION
# ============================================================
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")
DEFAULT_CITY = "Tokyo"

# Validate API keys
if not GEMINI_API_KEY:
    print("❌ Error: GEMINI_API_KEY not found in .env file")
    sys.exit(1)

if not WEATHER_API_KEY:
    print("❌ Error: WEATHER_API_KEY not found in .env file")
    sys.exit(1)

# Configure Gemini
genai.configure(api_key=GEMINI_API_KEY)

# Get available models
def get_available_model():
    """
    Get the first available Gemini model that supports generateContent
    """
    try:
        print("🔍 利用可能なモデルを検索中...")
        available_models = []
        for model in genai.list_models():
            if 'generateContent' in model.supported_generation_methods:
                available_models.append(model.name)
                print(f"   ✓ {model.name}")
        
        if available_models:
            # Prefer newer models in order of preference
            preferred_models = [
                'gemini-2.5-flash',
                'gemini-2.5-pro', 
                'gemini-2.0-flash',
                'gemini-flash-latest',
                'gemini-pro-latest',
                'gemini-pro'
            ]
            
            for preferred in preferred_models:
                for model in available_models:
                    if preferred in model and 'tts' not in model and 'thinking' not in model and 'image' not in model:
                        print(f"✅ 使用モデル: {model}")
                        return model
            
            # Otherwise use first available that's not specialized
            for model in available_models:
                if 'tts' not in model and 'thinking' not in model and 'image' not in model:
                    print(f"✅ 使用モデル: {model}")
                    return model
            
            # Last resort: use any model
            print(f"✅ 使用モデル: {available_models[0]}")
            return available_models[0]
        else:
            print("❌ 利用可能なモデルが見つかりません")
            return None
    except Exception as e:
        print(f"⚠️  モデル検索エラー: {e}")
        # Fallback to latest model names
        return "models/gemini-pro-latest"

GEMINI_MODEL = get_available_model()
if not GEMINI_MODEL:
    print("❌ Geminiモデルが利用できません")
    sys.exit(1)


# ============================================================
# FUNCTION 1: Japanese Voice Input
# ============================================================
def get_voice_input():
    """
    Capture Japanese voice input and convert to text
    Returns: recognized text string or None
    """
    recognizer = sr.Recognizer()
    
    print("\n🎤 音声入力を開始します...")
    print("📢 あなたの気分を日本語で話してください...")
    
    try:
        # Use microphone as source
        with sr.Microphone() as source:
            # Adjust for ambient noise
            print("⏳ 環境音を調整中...")
            recognizer.adjust_for_ambient_noise(source, duration=1)
            
            print("✅ 準備完了！話してください:")
            # Listen for audio input
            audio = recognizer.listen(source, timeout=10, phrase_time_limit=10)
            
            print("🔄 音声を認識中...")
            # Recognize speech using Google Speech Recognition (Japanese)
            text = recognizer.recognize_google(audio, language="ja-JP")
            
            print(f"✅ 認識されたテキスト: {text}")
            return text
            
    except sr.WaitTimeoutError:
        print("⏰ タイムアウト: 音声が検出されませんでした")
        return None
    except sr.UnknownValueError:
        print("❌ 音声を認識できませんでした")
        return None
    except sr.RequestError as e:
        print(f"❌ 音声認識サービスエラー: {e}")
        return None
    except Exception as e:
        print(f"❌ エラーが発生しました: {e}")
        return None


# ============================================================
# FUNCTION 2: Get Weather Data
# ============================================================
def get_weather(city=DEFAULT_CITY):
    """
    Fetch current weather data from OpenWeatherMap API
    Args:
        city: City name (default: Tokyo)
    Returns:
        dict with weather_description and temperature or None
    """
    print(f"\n🌤️  {city}の天気情報を取得中...")
    
    base_url = "http://api.openweathermap.org/data/2.5/weather"
    params = {
        "q": city,
        "appid": WEATHER_API_KEY,
        "units": "metric",  # Celsius
        "lang": "ja"  # Japanese descriptions
    }
    
    try:
        response = requests.get(base_url, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        weather_info = {
            "description": data["weather"][0]["description"],
            "temperature": round(data["main"]["temp"], 1)
        }
        
        print(f"✅ 天気: {weather_info['description']}, 気温: {weather_info['temperature']}°C")
        return weather_info
        
    except requests.exceptions.RequestException as e:
        print(f"❌ 天気情報の取得に失敗しました: {e}")
        return None
    except KeyError as e:
        print(f"❌ 天気データの解析エラー: {e}")
        return None


# ============================================================
# FUNCTION 3: Generate AI Playlist Recommendations
# ============================================================
def generate_playlist_recommendation(user_mood, weather_description, temperature):
    """
    Use Google Gemini AI to generate music playlist recommendations
    Args:
        user_mood: User's mood text
        weather_description: Weather description
        temperature: Temperature in Celsius
    Returns:
        AI-generated recommendation text or None
    """
    print("\n🤖 AI音楽レコメンドを生成中...")
    
    # Create the prompt
    prompt = f"""
You are "MoodTunes AI," a friendly Japanese-speaking virtual music assistant.
Recommend 3–5 songs or playlist ideas that match the user's current mood and the local weather.

Input:
- Weather: {weather_description}
- Temperature: {temperature}°C
- Mood: {user_mood}

Respond naturally in Japanese, conversational and warm.
Mention both weather and emotion.
Use emojis 🎧🎵🎶 and friendly tone.
Format like:
「{weather_description}の天気で、{user_mood}な気分ですね。
こんな音楽はいかがですか？
1. ...
2. ...
3. ...
🎧 素敵な音楽で気分を楽しんでください！」
"""
    
    try:
        # Initialize Gemini model - use the available model found at startup
        model = genai.GenerativeModel(GEMINI_MODEL)
        
        # Generate content
        response = model.generate_content(prompt)
        
        recommendation = response.text
        print(f"\n✅ AI レコメンド:\n{recommendation}")
        
        return recommendation
        
    except Exception as e:
        print(f"❌ AI生成エラー: {e}")
        return None


# ============================================================
# FUNCTION 4: Text-to-Speech Output
# ============================================================
def speak_japanese(text, filename="response.mp3"):
    """
    Convert text to Japanese speech and play it
    Args:
        text: Text to convert to speech
        filename: Output audio filename
    """
    print(f"\n🔊 音声を生成中...")
    
    try:
        # Create gTTS object with Japanese language
        tts = gTTS(text=text, lang='ja', slow=False)
        
        # Save to file
        tts.save(filename)
        print(f"✅ 音声ファイル保存: {filename}")
        
        # Play the audio file based on OS
        print("▶️  音声を再生中...")
        play_audio(filename)
        
    except Exception as e:
        print(f"❌ 音声生成エラー: {e}")


def play_audio(filename):
    """
    Play audio file based on operating system
    Args:
        filename: Audio file to play
    """
    try:
        system = platform.system()
        
        if system == "Darwin":  # macOS
            subprocess.run(["afplay", filename], check=True)
        elif system == "Windows":
            os.startfile(filename)
        else:  # Linux
            subprocess.run(["mpg123", filename], check=True)
            
        print("✅ 音声再生完了")
        
    except subprocess.CalledProcessError:
        print(f"⚠️  音声再生エラー。手動で {filename} を再生してください")
    except Exception as e:
        print(f"⚠️  音声再生エラー: {e}")


# ============================================================
# MAIN FUNCTION
# ============================================================
def main():
    """
    Main function to orchestrate the Mood & Music Weather Bot
    """
    print("=" * 60)
    print("🎶 Mood & Music Weather Bot へようこそ！")
    print("=" * 60)
    
    # Step 1: Get voice input (user's mood)
    user_mood = get_voice_input()
    
    if not user_mood:
        print("\n⚠️  音声入力が取得できませんでした。")
        print("💡 代わりにテキスト入力を使用しますか？ (y/n): ", end="")
        choice = input().strip().lower()
        
        if choice == 'y':
            user_mood = input("🎭 あなたの気分を入力してください: ")
        else:
            print("👋 終了します。")
            return
    
    if not user_mood:
        print("❌ 気分の入力がありません。終了します。")
        return
    
    # Step 2: Get weather data
    weather_data = get_weather(DEFAULT_CITY)
    
    if not weather_data:
        print("⚠️  天気情報が取得できませんでした。デフォルト値を使用します。")
        weather_data = {
            "description": "晴れ",
            "temperature": 20.0
        }
    
    # Step 3: Generate AI recommendations
    recommendation = generate_playlist_recommendation(
        user_mood=user_mood,
        weather_description=weather_data["description"],
        temperature=weather_data["temperature"]
    )
    
    if not recommendation:
        print("❌ レコメンドの生成に失敗しました。")
        return
    
    # Step 4: Speak the recommendation
    speak_japanese(recommendation)
    
    print("\n" + "=" * 60)
    print("✅ すべての処理が完了しました！")
    print("🎧 素敵な音楽をお楽しみください！")
    print("=" * 60)


# ============================================================
# ENTRY POINT
# ============================================================
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 プログラムを終了します。")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 予期しないエラー: {e}")
        sys.exit(1)