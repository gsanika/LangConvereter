# 🎙️ LangConverter

> **Speech · Translation · Phonetics** — A multilingual voice and text processing app built with Streamlit.

---

## Overview

LangConverter (formerly VoiceBridge) is a Streamlit-based web application that bridges languages through three core capabilities:

- **Speech-to-Text** — Record from your microphone or upload an audio file and transcribe it in any supported language.
- **Translation** — Translate transcribed or typed text into multiple target languages simultaneously, with optional text-to-speech audio output.
- **Phonetic Analysis** — Break down words and sentences into phonemes, syllable counts, stress patterns, and rhyme sets using the CMU Pronouncing Dictionary.

---

## Features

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
- Internet connection (for Google STT and translation)

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/langconverter.git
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

### 4. Install ffmpeg

**Ubuntu/Debian:**
```bash
sudo apt install ffmpeg
```

**macOS (Homebrew):**
```bash
brew install ffmpeg
```

**Windows:** Download from [ffmpeg.org](https://ffmpeg.org/download.html) and add to PATH.

---

## Requirements

Create a `requirements.txt` with the following:

```
streamlit
SpeechRecognition
gTTS
deep-translator
pronouncing
pydub
```

> **Note:** For offline STT with Sphinx, also install `pocketsphinx`.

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

| Package | Purpose |
|---|---|
| `streamlit` | Web UI framework |
| `SpeechRecognition` | STT via Google or Sphinx |
| `gTTS` | Google Text-to-Speech |
| `deep-translator` | Translation via Google Translate |
| `pronouncing` | CMU Pronouncing Dictionary wrapper |
| `pydub` | Audio format conversion |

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
