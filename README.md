# 🎙️ LangConverter

> **Speech · Translation · Phonetics** — A multilingual voice and text processing app built with Streamlit.

**🔗 [Live demo](https://langconvereter-kuvxixzjsucwxzhk9jjbbi.streamlit.app/)**

---

## Overview

LangConverter (formerly VoiceBridge) is a Streamlit-based web application that bridges languages through three core capabilities:

- **Speech-to-Text** — Record from your microphone or upload an audio file and transcribe it in any supported language.
- **Translation** — Translate transcribed or typed text into multiple target languages simultaneously, with optional text-to-speech audio output.
- **Phonetic Analysis** — Break down words and sentences into phonemes, syllable counts, stress patterns, and rhyme sets using the CMU Pronouncing Dictionary.

---

## Features

### ⚡ Live
- Speak and see your words and their translation side by side as you talk
- Pick the spoken language under **Source** in the sidebar, then the target language in the tab
- Needs Chrome or Edge, a microphone and internet (browser speech recognition)
- The browser allows the microphone only on `localhost` or over HTTPS

### 📝 Input & Transcription
- Live microphone recording via the browser
- Audio file upload (WAV, MP3, OGG, FLAC, M4A)
- Manual text input and in-app editing
- Choice of **Google Speech Recognition** (online) or **CMU Sphinx** (offline)
- Automatic audio format conversion via `pydub`

### 🌍 Translation
- Simultaneous translation into multiple target languages
- Supports **18 languages** including Indian regional languages (Hindi, Marathi, Tamil, Telugu, Bengali, Gujarati)
- Optional **TTS audio generation** for source and all translated outputs
- Per-language audio playback and download

### 🔊 Phonetics
- **Single word lookup** — phonemes, syllable count, stress pattern, rhymes, pronunciation count
- **Sentence analysis** — dictionary coverage, total syllables, unique phonemes, top phoneme frequency
- Color-coded phoneme badges (vowels vs. consonants)
- Word-by-word expandable breakdown

---

## Supported Languages

| Language   | Flag | Language   | Flag |
|------------|------|------------|------|
| English    | 🇬🇧  | Arabic     | 🇸🇦  |
| Hindi      | 🇮🇳  | Russian    | 🇷🇺  |
| Spanish    | 🇪🇸  | Italian    | 🇮🇹  |
| French     | 🇫🇷  | Turkish    | 🇹🇷  |
| German     | 🇩🇪  | Bengali    | 🇧🇩  |
| Japanese   | 🇯🇵  | Tamil      | 🇮🇳  |
| Korean     | 🇰🇷  | Telugu     | 🇮🇳  |
| Chinese    | 🇨🇳  | Marathi    | 🇮🇳  |
| Portuguese | 🇧🇷  | Gujarati   | 🇮🇳  |

---

## Installation

### Prerequisites

- Python 3.8+
- `ffmpeg` (required by `pydub` for audio conversion)
- `portaudio` (required by `pyaudio` for microphone access)
- Internet connection (for Google STT and translation)

### 1. Clone the Repository

```bash
git clone https://github.com/gsanika/langconverter.git
cd langconverter
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
source venv/bin/activate        # macOS/Linux
venv\Scripts\activate           # Windows
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install System Dependencies

**Ubuntu/Debian:**
```bash
sudo apt install ffmpeg portaudio19-dev
```

**macOS (Homebrew):**
```bash
brew install ffmpeg portaudio
```

**Windows:**
- `ffmpeg`: Download from [ffmpeg.org](https://ffmpeg.org/download.html) and add to PATH.
- `portaudio`: Install via the [unofficial binary](https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio) or use `pipwin install pyaudio`.

---

## Requirements

Your `requirements.txt`:

```
streamlit>=1.32.0
SpeechRecognition>=3.10.0
pocketsphinx>=5.0.3
gTTS>=2.5.0
deep-translator>=1.11.4
pronouncing>=0.2.0
pyaudio>=0.2.13
streamlit-audiorecorder>=0.0.4
```

> **Note:** `pyaudio` requires `portaudio` to be installed at the OS level before `pip install` will succeed (see Prerequisites below).

---

## Running the App

```bash
streamlit run app.py
```

The app will open at `http://localhost:8501` in your browser.

---

## Usage

### Transcribe Audio
1. Open the **Input & Transcribe** tab.
2. Either record from your microphone or upload an audio file.
3. Select your source language in the sidebar.
4. Click **Transcribe** — the transcript appears in the editable text area below.

### Translate
1. Select one or more target languages in the sidebar.
2. Navigate to the **Translate** tab.
3. Click **Translate** — results appear with optional audio players and download buttons.

### Phonetics
1. Load text via the Input tab (or type directly).
2. Open the **Phonetics** tab.
3. Use **Single Word Lookup** for quick word analysis, or view the full **Sentence Analysis** automatically generated from your loaded text.

---

## Project Structure

```
langconverter/
├── app.py              # Main Streamlit application
├── requirements.txt    # Python dependencies
└── README.md           # This file
```

---

## Dependencies

| Package | Version | Purpose |
|---|---|---|
| `streamlit` | ≥ 1.32.0 | Web UI framework |
| `SpeechRecognition` | ≥ 3.10.0 | STT via Google or CMU Sphinx |
| `pocketsphinx` | ≥ 5.0.3 | Offline STT engine (Sphinx backend) |
| `gTTS` | ≥ 2.5.0 | Google Text-to-Speech |
| `deep-translator` | ≥ 1.11.4 | Translation via Google Translate |
| `pronouncing` | ≥ 0.2.0 | CMU Pronouncing Dictionary wrapper |
| `pyaudio` | ≥ 0.2.13 | Microphone audio capture |
| `streamlit-audiorecorder` | ≥ 0.0.4 | In-browser audio recording widget |

---

## Limitations

- **Phonetic analysis** only works for English words (CMU Pronouncing Dictionary).
- **Google STT and translation** require an active internet connection.
- **Sphinx (offline)** mode has lower accuracy and supports English only.
- TTS quality depends on `gTTS` support for the target language.

---

## License

This project is open source. See `LICENSE` for details.

---

## Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you'd like to change.

