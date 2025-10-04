# 🎶 Mood & Music Weather Bot

## Overview
**Mood & Music Weather Bot** is a Python-based chatbot that recommends music playlists based on your current mood and the local weather.  
The chatbot supports **Japanese voice input**, fetches **real-time weather** from OpenWeatherMap, generates playlist suggestions using **Google Gemini**, and responds via **Japanese Text-to-Speech**.

---

## Features
- Take **Japanese voice input** for the user’s mood
- Fetch **current weather and temperature**
- Generate **personalized music recommendations** with Gemini AI
- Respond in **natural Japanese** with voice output (gTTS)
- Works as a **standalone Python script** (no backend required)

---

## Tech Stack

| Function          | Library                     | Description |
|------------------|----------------------------|-------------|
| Voice input       | `speech_recognition`, `pyaudio` | Convert user’s Japanese speech to text |
| Weather data      | `requests`                  | Fetch from OpenWeatherMap |
| AI generation     | `google-generativeai`       | Use Gemini to generate playlist suggestions |
| Voice output      | `gTTS`                      | Convert AI text reply to Japanese audio |
| Env vars          | `python-dotenv`             | Store API keys safely |

---

## Installation

1. Clone or download this repository
2. Create a `.env` file in the root folder with your API keys:
