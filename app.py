import streamlit as st
import streamlit.components.v1 as components
import speech_recognition as sr
from argostranslate import translate as argtranslate
import pronouncing
import os, io, tempfile, re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

st.set_page_config(page_title="LangConverter", page_icon="🎙️", layout="wide")

# ---------- Language data ----------
LANGUAGES = {
    "English":    {"stt": "en-US", "tts": "en"},
    "Hindi":      {"stt": "hi-IN", "tts": "hi"},
    "Spanish":    {"stt": "es-ES", "tts": "es"},
    "French":     {"stt": "fr-FR", "tts": "fr"},
    "German":     {"stt": "de-DE", "tts": "de"},
    "Japanese":   {"stt": "ja-JP", "tts": "ja"},
    "Korean":     {"stt": "ko-KR", "tts": "ko"},
    "Chinese":    {"stt": "zh-CN", "tts": "zh-CN"},
    "Portuguese": {"stt": "pt-BR", "tts": "pt"},
    "Arabic":     {"stt": "ar-SA", "tts": "ar"},
    "Russian":    {"stt": "ru-RU", "tts": "ru"},
    "Italian":    {"stt": "it-IT", "tts": "it"},
    "Turkish":    {"stt": "tr-TR", "tts": "tr"},
    "Bengali":    {"stt": "bn-IN", "tts": "bn"},
    "Tamil":      {"stt": "ta-IN", "tts": "ta"},
    "Telugu":     {"stt": "te-IN", "tts": "te"},
    "Marathi":    {"stt": "mr-IN", "tts": "mr"},
    "Gujarati":   {"stt": "gu-IN", "tts": "gu"},
}

TRANSLATOR_CODES = {
    "English":"en","Hindi":"hi","Spanish":"es","French":"fr","German":"de",
    "Japanese":"ja","Korean":"ko","Chinese":"zh-CN","Portuguese":"pt","Arabic":"ar",
    "Russian":"ru","Italian":"it","Turkish":"tr","Bengali":"bn","Tamil":"ta",
    "Telugu":"te","Marathi":"mr","Gujarati":"gu",
}

LANG_FLAGS = {
    "English":"🇬🇧","Hindi":"🇮🇳","Spanish":"🇪🇸","French":"🇫🇷","German":"🇩🇪",
    "Japanese":"🇯🇵","Korean":"🇰🇷","Chinese":"🇨🇳","Portuguese":"🇧🇷","Arabic":"🇸🇦",
    "Russian":"🇷🇺","Italian":"🇮🇹","Turkish":"🇹🇷","Bengali":"🇧🇩","Tamil":"🇮🇳",
    "Telugu":"🇮🇳","Marathi":"🇮🇳","Gujarati":"🇮🇳",
}

VOWELS = {"AA","AE","AH","AO","AW","AY","EH","ER","EY","IH","IY","OW","OY","UH","UW"}

# ─────────────────────────────────────────────
#  Cached resource loaders
# ─────────────────────────────────────────────

@st.cache_resource(show_spinner=False)
def get_recognizer():
    return sr.Recognizer()

@st.cache_resource(show_spinner=False)
def get_installed_languages():
    return argtranslate.get_installed_languages()

@st.cache_resource(show_spinner=False)
def get_translation_fn(src_code: str, tgt_code: str):
    src_code = src_code.split("-")[0]
    tgt_code = tgt_code.split("-")[0]
    installed = get_installed_languages()
    src_lang = next((l for l in installed if l.code == src_code), None)
    tgt_lang = next((l for l in installed if l.code == tgt_code), None)
    if not src_lang or not tgt_lang:
        return None
    translation = src_lang.get_translation(tgt_lang)
    return translation.translate if translation else None

@st.cache_resource(show_spinner=False)
def get_pyttsx3_engine():
    """Cached offline TTS engine — avoids slow re-init on every call."""
    import pyttsx3
    engine = pyttsx3.init()
    engine.setProperty("rate", 150)
    return engine

# ─────────────────────────────────────────────
#  STT
# ─────────────────────────────────────────────

from pydub import AudioSegment

def transcribe_audio(audio_bytes, lang_code, use_google=True):
    """
    use_google=True  → Google Web Speech API  (online, highly accurate, multi-language)
    use_google=False → CMU Sphinx              (offline, English-optimised)
    """
    r = get_recognizer()
    try:
        audio_segment = AudioSegment.from_file(io.BytesIO(audio_bytes))
        wav_buf = io.BytesIO()
        audio_segment.export(wav_buf, format="wav")
        wav_buf.seek(0)
        wav_bytes = wav_buf.read()
    except Exception as e:
        return f"ERROR: Could not convert audio: {e}"

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        f.write(wav_bytes)
        path = f.name
    try:
        with sr.AudioFile(path) as src:
            r.adjust_for_ambient_noise(src, duration=0.3)
            audio = r.record(src)
        if use_google:
            return r.recognize_google(audio, language=lang_code)
        else:
            return r.recognize_sphinx(audio)
    except sr.UnknownValueError:
        return None
    except Exception as e:
        return f"ERROR: {e}"
    finally:
        os.unlink(path)

# ─────────────────────────────────────────────
#  Translation  (always offline — argostranslate)
# ─────────────────────────────────────────────

def translate_text(text, src_code, tgt_code):
    if src_code == tgt_code:
        return text
    translate_fn = get_translation_fn(src_code, tgt_code)
    if translate_fn is None:
        # Fallback to Google Translate for unsupported argos packs
        try:
            from deep_translator import GoogleTranslator
            sc = src_code if src_code == "zh-CN" else src_code.split("-")[0]
            tc = tgt_code if tgt_code == "zh-CN" else tgt_code.split("-")[0]
            return GoogleTranslator(source=sc, target=tc).translate(text)
        except Exception as e:
            sc = src_code.split("-")[0]
            tc = tgt_code.split("-")[0]
            return f"[Translation failed: {e}]"
    try:
        return translate_fn(text)
    except Exception as e:
        return f"[Translation failed: {e}]"

def translate_all_parallel(text, src_code, targets):
    """All target languages translated simultaneously via thread pool."""
    results = {}

    def _translate_one(lang):
        tgt_code = TRANSLATOR_CODES.get(lang, "en")
        return lang, translate_text(text, src_code, tgt_code)

    with ThreadPoolExecutor(max_workers=min(len(targets), 6)) as executor:
        futures = {executor.submit(_translate_one, lang): lang for lang in targets}
        for future in as_completed(futures):
            lang, translated = future.result()
            results[lang] = translated

    return {lang: results[lang] for lang in targets if lang in results}

# ─────────────────────────────────────────────
#  TTS — Online (gTTS) and Offline (pyttsx3)
# ─────────────────────────────────────────────

def make_tts_online(text, lang_code):
    """
    gTTS — Google Text-to-Speech.
    Fast, natural voice, supports all languages. Requires internet.
    Returns (mp3_bytes, 'audio/mp3') or (None, None).
    """
    try:
        from gtts import gTTS
        gtts_code = lang_code.split("-")[0]
        buf = io.BytesIO()
        gTTS(text=text, lang=gtts_code, slow=False).write_to_fp(buf)
        buf.seek(0)
        return buf.read(), "audio/mp3"
    except Exception as e:
        st.warning(f"Online TTS (gTTS) failed: {e}")
        return None, None

def make_tts_offline(text, lang_code):
    """
    pyttsx3 — fully offline system TTS.
    No internet required. Voice quality depends on installed system voices.
    Returns (wav_bytes, 'audio/wav') or (None, None).
    """
    try:
        engine = get_pyttsx3_engine()
        voices = engine.getProperty("voices")
        matched = next(
            (v for v in voices
             if lang_code.lower() in (v.languages[0].decode().lower() if v.languages else "")),
            None
        )
        if matched:
            engine.setProperty("voice", matched.id)
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = f.name
        engine.save_to_file(text, path)
        engine.runAndWait()
        with open(path, "rb") as f:
            audio = f.read()
        os.unlink(path)
        return audio, "audio/wav"
    except Exception as e:
        st.warning(f"Offline TTS (pyttsx3) failed: {e}")
        return None, None

def make_tts(text, lang_code, use_online_tts=True):
    """Dispatch to online (gTTS) or offline (pyttsx3) based on user preference."""
    if use_online_tts:
        return make_tts_online(text, lang_code)
    else:
        return make_tts_offline(text, lang_code)

# ─────────────────────────────────────────────
#  Phonetics
# ─────────────────────────────────────────────

@st.cache_data(show_spinner=False)
def analyze_word(word):
    w = word.lower().strip(".,!?;:'\"")
    phones_list = pronouncing.phones_for_word(w)
    if not phones_list:
        return None
    phones = phones_list[0]
    phonemes = phones.split()
    base = [re.sub(r'\d', '', p) for p in phonemes]
    return {
        "phones": phones,
        "phonemes": phonemes,
        "base": base,
        "stress": pronouncing.stresses(phones),
        "syllables": pronouncing.syllable_count(phones),
        "rhyming_part": pronouncing.rhyming_part(phones),
        "rhymes": pronouncing.rhymes(w)[:8],
        "alt_count": len(phones_list),
    }

@st.cache_data(show_spinner=False)
def analyze_sentence(text):
    words = re.findall(r"[a-zA-Z]+", text)
    results, not_found, all_phones, total_syl = {}, [], [], 0
    for w in words:
        a = analyze_word(w)
        if a:
            results[w] = a
            all_phones.extend(a["base"])
            total_syl += a["syllables"]
        else:
            not_found.append(w)
    return {
        "analyses": results,
        "not_found": not_found,
        "phoneme_freq": Counter(all_phones).most_common(10),
        "total_words": len(words),
        "found": len(results),
        "total_syllables": total_syl,
        "unique_phonemes": len(set(all_phones)),
    }

# ─────────────────────────────────────────────
#  Live side-by-side translation
# ─────────────────────────────────────────────

live_translator = components.declare_component(
    "live_translator",
    path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "live_component"),
)

@st.fragment
def live_view(src_name):
    """Browser does speech-to-text; each phrase comes here to be translated."""
    tgt_name = st.selectbox(
        "Translate into",
        [l for l in LANGUAGES if l != src_name],
        format_func=lambda x: f"{LANG_FLAGS.get(x,'')} {x}",
        key="live_target",
    )
    src_code, tgt_code = TRANSLATOR_CODES[src_name], TRANSLATOR_CODES[tgt_name]

    request = st.session_state.get("live")
    result = None
    if request and request["src"] == src_code and request["tgt"] == tgt_code:
        result = {
            "req": request["req"],
            "tgt": tgt_code,
            "items": [
                {"id": i["id"], "out": translate_text(i["text"], src_code, tgt_code)}
                for i in request["items"]
            ],
        }

    live_translator(
        key="live",
        default=None,
        stt_code=LANGUAGES[src_name]["stt"],
        src_code=src_code,
        tgt_code=tgt_code,
        tts_code=LANGUAGES[tgt_name]["tts"],
        src_name=f"{LANG_FLAGS.get(src_name,'')} {src_name}",
        tgt_name=f"{LANG_FLAGS.get(tgt_name,'')} {tgt_name}",
        result=result,
    )

# ─────────────────────────────────────────────
#  CSS
# ─────────────────────────────────────────────

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;600;700;900&family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&family=IBM+Plex+Mono:wght@300;400;500&display=swap');
    :root {
        --bg-base: #f5f0e8; --bg-surface: #ede8dc; --bg-elevated: #ffffff; --bg-hover: #e8e2d4;
        --accent-1: #2d6a4f; --accent-2: #c0392b; --accent-3: #e07b39; --accent-gold: #b08d57;
        --text-primary: #1c1a16; --text-secondary: #4a4435; --text-muted: #9e9480;
        --border: rgba(28,26,22,0.12); --border-accent: rgba(45,106,79,0.35);
        --radius: 12px; --radius-sm: 7px;
        --font-display: 'Playfair Display', serif;
        --font-body: 'Libre Baskerville', serif;
        --font-mono: 'IBM Plex Mono', monospace;
    }
    html, body, .stApp { background-color: var(--bg-base) !important; color: var(--text-primary); font-family: var(--font-body); }
    .stApp::before { content:''; position:fixed; inset:0; background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='300' height='300'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='300' height='300' filter='url(%23n)' opacity='0.04'/%3E%3C/svg%3E"); pointer-events:none; z-index:0; opacity:0.6; }
    [data-testid="stSidebar"] { background: var(--bg-surface) !important; border-right: 1px solid var(--border) !important; }
    [data-testid="stSidebar"] .stMarkdown h3 { font-family:var(--font-display); font-size:0.65rem; font-weight:700; letter-spacing:0.2em; text-transform:uppercase; color:var(--accent-gold); margin:1.5rem 0 0.5rem; border-bottom:1px solid var(--border); padding-bottom:0.4rem; }
    [data-testid="stSidebar"] label { color:var(--text-secondary) !important; font-family:var(--font-body) !important; font-size:0.8rem !important; }
    .vb-header { padding:2.2rem 0 1.4rem; text-align:center; position:relative; border-bottom:2px solid var(--accent-gold); margin-bottom:0.5rem; }
    .vb-header-glow { position:absolute; top:0; left:50%; transform:translateX(-50%); width:500px; height:180px; background:radial-gradient(ellipse, rgba(176,141,87,0.12) 0%, transparent 70%); pointer-events:none; }
    .vb-logo { display:inline-flex; align-items:center; gap:0.5rem; font-family:var(--font-display); font-size:2.6rem; font-weight:900; color:var(--text-primary); letter-spacing:-0.01em; line-height:1; }
    .vb-tagline { margin-top:0.45rem; font-size:0.7rem; font-family:var(--font-mono); color:var(--text-muted); letter-spacing:0.25em; text-transform:uppercase; }
    .vb-dots { display:inline-flex; gap:0.4rem; margin:0 0.5rem; vertical-align:middle; }
    .vb-dot { width:4px; height:4px; border-radius:50%; display:inline-block; }
    .vb-dot-1 { background:var(--accent-1); } .vb-dot-2 { background:var(--accent-gold); } .vb-dot-3 { background:var(--accent-2); }
    .card { background:var(--bg-surface); border:1px solid var(--border); border-radius:var(--radius); padding:1.25rem 1.4rem; margin-bottom:1rem; transition:border-color 0.2s; }
    .card:hover { border-color:rgba(124,106,247,0.25); }
    .card-accent { background:linear-gradient(135deg,rgba(124,106,247,0.08),rgba(78,205,196,0.05)); border-color:var(--border-accent); }
    .card-label { font-family:var(--font-mono); font-size:0.65rem; letter-spacing:0.15em; text-transform:uppercase; color:var(--accent-1); margin-bottom:0.6rem; display:block; }
    .stat-row { display:flex; gap:0.75rem; flex-wrap:wrap; margin:0.75rem 0; }
    .stat-chip { background:var(--bg-elevated); border:1px solid var(--border); border-radius:100px; padding:0.35rem 0.9rem; font-family:var(--font-mono); font-size:0.72rem; color:var(--text-secondary); display:inline-flex; align-items:center; gap:0.4rem; }
    .stat-chip strong { color:var(--text-primary); font-weight:500; }
    .stat-chip .dot { width:6px; height:6px; border-radius:50%; background:var(--accent-2); }
    .phoneme { font-family:var(--font-mono); background:rgba(124,106,247,0.15); color:var(--accent-1); border:1px solid rgba(124,106,247,0.3); padding:3px 8px; border-radius:6px; font-size:0.72rem; margin:2px; display:inline-block; letter-spacing:0.03em; transition:background 0.15s; }
    .phoneme:hover { background:rgba(124,106,247,0.28); }
    .phoneme-vowel { background:rgba(247,164,106,0.15); color:var(--accent-3); border-color:rgba(247,164,106,0.3); }
    .phoneme-vowel:hover { background:rgba(247,164,106,0.28); }
    .rhyme { display:inline-block; background:rgba(78,205,196,0.1); border:1px solid rgba(78,205,196,0.25); color:var(--accent-2); border-radius:100px; padding:3px 10px; font-size:0.7rem; font-family:var(--font-mono); margin:2px; transition:background 0.15s; }
    .rhyme:hover { background:rgba(78,205,196,0.22); }
    .section-heading { font-family:var(--font-display); font-size:0.65rem; font-weight:700; letter-spacing:0.18em; text-transform:uppercase; color:var(--text-muted); margin:1.4rem 0 0.6rem; display:flex; align-items:center; gap:0.5rem; }
    .section-heading::after { content:''; flex:1; height:1px; background:var(--border); }
    .word-block { background:var(--bg-elevated); border:1px solid var(--border); border-radius:var(--radius-sm); padding:0.85rem 1rem; margin-bottom:0.5rem; transition:border-color 0.2s,transform 0.15s; }
    .word-block:hover { border-color:rgba(124,106,247,0.35); transform:translateX(3px); }
    .word-block-title { font-family:var(--font-display); font-size:1rem; font-weight:700; color:var(--text-primary); margin-bottom:0.35rem; }
    .word-meta { font-family:var(--font-mono); font-size:0.68rem; color:var(--text-muted); margin-bottom:0.4rem; }
    .trans-card { background:var(--bg-elevated); border:1px solid var(--border); border-radius:var(--radius); padding:1rem 1.2rem; margin-bottom:0.6rem; transition:border-color 0.2s; }
    .trans-card:hover { border-color:rgba(78,205,196,0.3); }
    .trans-lang { font-family:var(--font-display); font-size:0.7rem; font-weight:700; letter-spacing:0.12em; text-transform:uppercase; color:var(--accent-2); margin-bottom:0.4rem; }
    .trans-text { font-size:0.92rem; line-height:1.65; color:var(--text-primary); }
    .stTabs [data-baseweb="tab-list"] { background:var(--bg-surface); border-bottom:1px solid var(--border); gap:0; padding:0 0.5rem; }
    .stTabs [data-baseweb="tab"] { font-family:var(--font-display); font-size:0.78rem; font-weight:600; letter-spacing:0.05em; color:var(--text-muted) !important; background:transparent !important; border:none !important; padding:0.9rem 1.2rem; border-bottom:2px solid transparent !important; transition:color 0.2s,border-color 0.2s; }
    .stTabs [aria-selected="true"] { color:var(--text-primary) !important; border-bottom-color:var(--accent-1) !important; }
    .stTabs [data-baseweb="tab-panel"] { padding-top:1.5rem; }
    .stTextInput input, .stTextArea textarea { background:var(--bg-elevated) !important; border:1px solid var(--border) !important; border-radius:var(--radius-sm) !important; color:var(--text-primary) !important; font-family:var(--font-body) !important; font-size:0.88rem !important; transition:border-color 0.2s !important; }
    .stTextInput input:focus, .stTextArea textarea:focus { border-color:var(--accent-1) !important; box-shadow:0 0 0 3px rgba(124,106,247,0.12) !important; }
    .stTextInput input::placeholder, .stTextArea textarea::placeholder { color:var(--text-muted) !important; }
    .stTextInput label, .stTextArea label { color:var(--text-secondary) !important; font-size:0.8rem !important; font-family:var(--font-body) !important; }
    .stButton > button { background:linear-gradient(135deg,var(--accent-1),#6358e8) !important; border:none !important; border-radius:var(--radius-sm) !important; color:#fff !important; font-family:var(--font-display) !important; font-size:0.8rem !important; font-weight:700 !important; letter-spacing:0.05em !important; padding:0.55rem 1.3rem !important; transition:opacity 0.2s,transform 0.15s,box-shadow 0.2s !important; box-shadow:0 4px 14px rgba(124,106,247,0.3) !important; }
    .stButton > button:hover { opacity:0.92 !important; transform:translateY(-1px) !important; box-shadow:0 6px 20px rgba(124,106,247,0.45) !important; }
    .stButton > button:active { transform:translateY(0) !important; }
    .stSelectbox > div > div, .stMultiSelect > div > div { background:var(--bg-elevated) !important; border:1px solid var(--border) !important; border-radius:var(--radius-sm) !important; color:var(--text-primary) !important; }
    .stSelectbox label, .stMultiSelect label { color:var(--text-secondary) !important; font-size:0.8rem !important; }
    .stRadio label { color:var(--text-secondary) !important; font-size:0.82rem !important; }
    .stRadio > div { gap:0.3rem !important; }
    .stCheckbox label { color:var(--text-secondary) !important; font-size:0.82rem !important; }
    [data-testid="stFileUploader"] { background:var(--bg-elevated) !important; border:2px dashed var(--border) !important; border-radius:var(--radius) !important; transition:border-color 0.2s !important; }
    [data-testid="stFileUploader"]:hover { border-color:var(--border-accent) !important; }
    [data-testid="metric-container"] { background:var(--bg-elevated) !important; border:1px solid var(--border) !important; border-radius:var(--radius-sm) !important; padding:1rem !important; }
    [data-testid="metric-container"] label { color:var(--text-muted) !important; font-family:var(--font-mono) !important; font-size:0.68rem !important; letter-spacing:0.1em !important; text-transform:uppercase !important; }
    [data-testid="metric-container"] [data-testid="stMetricValue"] { color:var(--text-primary) !important; font-family:var(--font-display) !important; font-size:1.6rem !important; font-weight:700 !important; }
    .streamlit-expanderHeader { background:var(--bg-elevated) !important; border:1px solid var(--border) !important; border-radius:var(--radius-sm) !important; color:var(--text-primary) !important; font-family:var(--font-display) !important; font-size:0.82rem !important; font-weight:600 !important; }
    .streamlit-expanderContent { background:var(--bg-elevated) !important; border:1px solid var(--border) !important; border-top:none !important; border-radius:0 0 var(--radius-sm) var(--radius-sm) !important; }
    .stSuccess { background:rgba(78,205,196,0.1) !important; border-left:3px solid var(--accent-2) !important; border-radius:var(--radius-sm) !important; }
    .stWarning { background:rgba(247,164,106,0.1) !important; border-left:3px solid var(--accent-3) !important; border-radius:var(--radius-sm) !important; }
    .stError   { background:rgba(247,100,100,0.1) !important; border-left:3px solid #f76464 !important; border-radius:var(--radius-sm) !important; }
    .stInfo    { background:rgba(124,106,247,0.1) !important; border-left:3px solid var(--accent-1) !important; border-radius:var(--radius-sm) !important; }
    ::-webkit-scrollbar { width:5px; height:5px; } ::-webkit-scrollbar-track { background:var(--bg-base); } ::-webkit-scrollbar-thumb { background:var(--bg-hover); border-radius:10px; } ::-webkit-scrollbar-thumb:hover { background:var(--text-muted); }
    hr { border-color:var(--border) !important; }
    .stSpinner > div { border-top-color:var(--accent-1) !important; }
    audio { border-radius:var(--radius-sm) !important; width:100%; }
    .stDownloadButton > button { background:var(--bg-elevated) !important; border:1px solid var(--border) !important; color:var(--text-secondary) !important; font-family:var(--font-display) !important; font-size:0.75rem !important; font-weight:600 !important; letter-spacing:0.04em !important; border-radius:var(--radius-sm) !important; padding:0.4rem 0.9rem !important; box-shadow:none !important; transition:border-color 0.2s,color 0.2s !important; }
    .stDownloadButton > button:hover { border-color:var(--accent-2) !important; color:var(--accent-2) !important; transform:none !important; box-shadow:none !important; }
    [data-testid="stProgress"] > div > div { background:linear-gradient(90deg,var(--accent-1),var(--accent-2)) !important; border-radius:100px !important; }
    [data-testid="stProgress"] > div { background:var(--bg-elevated) !important; border-radius:100px !important; }
    .source-block { background:linear-gradient(135deg,rgba(124,106,247,0.06),rgba(78,205,196,0.04)); border:1px solid rgba(124,106,247,0.2); border-radius:var(--radius); padding:1.1rem 1.3rem; font-size:1rem; line-height:1.7; color:var(--text-primary); margin-bottom:1rem; }
    #MainMenu, footer, header { visibility:hidden; }
    .block-container { padding-top:0 !important; max-width:1100px; }
</style>
""", unsafe_allow_html=True)

# ── Header ──
st.markdown("""
<div class="vb-header">
    <div class="vb-header-glow"></div>
    <div class="vb-logo">🎙 LangConverter</div>
    <div class="vb-tagline">
        <span class="vb-dots"><span class="vb-dot vb-dot-1"></span><span class="vb-dot vb-dot-2"></span><span class="vb-dot vb-dot-3"></span></span>
        Speech &nbsp;·&nbsp; Translation &nbsp;·&nbsp; Phonetics
        <span class="vb-dots"><span class="vb-dot vb-dot-3"></span><span class="vb-dot vb-dot-2"></span><span class="vb-dot vb-dot-1"></span></span>
    </div>
</div>
""", unsafe_allow_html=True)

# Session state
for k, v in {"text": "", "translations": {}, "tts_out": {}, "tts_fmt": {}, "analysis": None}.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ─────────────────────────────────────────────
#  Sidebar
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙ STT Engine")
    stt_choice = st.radio(
        "Speech-to-Text Engine",
        ["🌐 Google (Online — accurate)", "🔒 Sphinx (Offline — no internet)"],
        index=0
    )
    use_google_stt = "Google" in stt_choice

    st.markdown("### 🔊 TTS Engine")
    tts_choice = st.radio(
        "Text-to-Speech Engine",
        ["🌐 gTTS (Online — natural voice)", "🔒 pyttsx3 (Offline — system voice)"],
        index=0
    )
    use_online_tts = "gTTS" in tts_choice

    # Dynamic mode badge
    if use_google_stt and use_online_tts:
        badge, bc, bb, bt = "🌐 Full Online Mode", "rgba(45,106,175,0.12)", "rgba(45,106,175,0.3)", "#1a5276"
    elif not use_google_stt and not use_online_tts:
        badge, bc, bb, bt = "🔒 Full Offline Mode", "rgba(45,106,79,0.12)", "rgba(45,106,79,0.3)", "#2d6a4f"
    else:
        badge, bc, bb, bt = "⚡ Hybrid Mode", "rgba(176,141,87,0.12)", "rgba(176,141,87,0.3)", "#7d6027"

    st.markdown(
        f'<div style="text-align:center;margin:0.5rem 0">'
        f'<span style="display:inline-flex;align-items:center;gap:0.4rem;background:{bc};'
        f'border:1px solid {bb};border-radius:100px;padding:0.3rem 0.85rem;'
        f'font-family:var(--font-mono);font-size:0.68rem;color:{bt};font-weight:500">{badge}</span></div>',
        unsafe_allow_html=True
    )

    st.markdown("### 🌐 Languages")
    src_lang = st.selectbox("Source", list(LANGUAGES.keys()), format_func=lambda x: f"{LANG_FLAGS.get(x,'')} {x}")
    targets = st.multiselect(
        "Translate to",
        [l for l in LANGUAGES if l != src_lang],
        default=["Hindi", "Spanish", "French"],
        format_func=lambda x: f"{LANG_FLAGS.get(x,'')} {x}"
    )

    st.markdown("### 🎵 Audio")
    gen_audio = st.checkbox("Generate TTS audio", value=True)

    st.markdown("### 📦 Installed Language Packs")
    try:
        installed = argtranslate.get_installed_languages()
        if installed:
            for lang in installed:
                st.markdown(
                    f'<span class="stat-chip" style="margin:2px;display:inline-flex">'
                    f'<span class="dot"></span>{lang.name}</span>',
                    unsafe_allow_html=True
                )
        else:
            st.warning("No packs installed. Run download_langs.py first.")
    except Exception:
        st.warning("argostranslate not configured yet.")

    if st.session_state.text:
        wc = len(st.session_state.text.split())
        st.markdown("---")
        st.markdown(f'<div class="stat-chip"><span class="dot"></span> <strong>{wc}</strong> words loaded</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────
#  Tabs
# ─────────────────────────────────────────────
tab_live, tab1, tab2, tab3 = st.tabs(["  ⚡  Live  ", "  📝  Input & Transcribe  ", "  🌍  Translate  ", "  🔊  Phonetics  "])

# ═══════════ LIVE ═══════════
with tab_live:
    st.caption("Pick the language you speak under Source in the sidebar. Needs Chrome or Edge and internet for speech recognition.")
    live_view(src_lang)

# ═══════════ TAB 1 ═══════════
with tab1:
    col1, col2 = st.columns(2, gap="large")

    with col1:
        st.markdown('<div class="section-heading">🎤 Record from Microphone</div>', unsafe_allow_html=True)
        mic_audio = st.audio_input("Click the mic to record", label_visibility="collapsed")
        if mic_audio:
            mic_bytes = mic_audio.read()
            if st.button("⚡ Transcribe Recording", key="transcribe_mic"):
                engine_label = "Google" if use_google_stt else "Sphinx"
                with st.spinner(f"Transcribing via {engine_label}…"):
                    result = transcribe_audio(mic_bytes, LANGUAGES[src_lang]["stt"], use_google_stt)
                if result is None:
                    st.error("Could not understand the audio. Speak clearly and try again.")
                elif str(result).startswith("ERROR:"):
                    st.error(result)
                else:
                    st.session_state.text = result
                    st.session_state.translations = {}
                    st.session_state.tts_out = {}
                    st.session_state.tts_fmt = {}
                    st.session_state.analysis = None
                    st.success(f"✓ Transcription complete ({engine_label})")

        st.markdown('<div class="section-heading">📂 Upload Audio File</div>', unsafe_allow_html=True)
        uploaded = st.file_uploader(
            "Drop audio file (wav · mp3 · ogg · flac · m4a)",
            type=["wav", "mp3", "ogg", "flac", "m4a"],
            label_visibility="collapsed"
        )
        if uploaded:
            audio_bytes = uploaded.read()
            st.audio(audio_bytes, format=uploaded.type or "audio/wav")
            if st.button("⚡ Transcribe File", key="transcribe_file"):
                engine_label = "Google" if use_google_stt else "Sphinx"
                with st.spinner(f"Transcribing via {engine_label}…"):
                    result = transcribe_audio(audio_bytes, LANGUAGES[src_lang]["stt"], use_google_stt)
                if result is None:
                    st.error("Could not understand the audio. Try a clearer recording.")
                elif str(result).startswith("ERROR:"):
                    st.error(result)
                else:
                    st.session_state.text = result
                    st.session_state.translations = {}
                    st.session_state.tts_out = {}
                    st.session_state.tts_fmt = {}
                    st.session_state.analysis = None
                    st.success(f"✓ Transcription complete ({engine_label})")

    with col2:
        st.markdown('<div class="section-heading">✏️ Text Input</div>', unsafe_allow_html=True)
        typed = st.text_area("Type or paste your text here", height=120, label_visibility="collapsed",
                             placeholder="Type or paste text here…")
        if st.button("→ Use This Text"):
            if typed.strip():
                st.session_state.text = typed.strip()
                st.session_state.translations = {}
                st.session_state.tts_out = {}
                st.session_state.tts_fmt = {}
                st.session_state.analysis = None
                st.success("✓ Text loaded")
            else:
                st.warning("Please enter some text first.")

    st.markdown('<div class="section-heading">Current Transcript</div>', unsafe_allow_html=True)
    edited = st.text_area(
        "Editable transcript",
        value=st.session_state.text,
        height=100,
        label_visibility="collapsed",
        placeholder="Transcript will appear here after upload or input…"
    )
    if edited != st.session_state.text:
        st.session_state.text = edited
        st.session_state.analysis = None

    if st.session_state.text:
        wc = len(st.session_state.text.split())
        cc = len(st.session_state.text)
        st.markdown(
            f'<div class="stat-row">'
            f'<span class="stat-chip"><span class="dot"></span> <strong>{wc}</strong> words</span>'
            f'<span class="stat-chip"><span class="dot"></span> <strong>{cc}</strong> characters</span>'
            f'</div>',
            unsafe_allow_html=True
        )

# ═══════════ TAB 2 ═══════════
with tab2:
    if not st.session_state.text.strip():
        st.markdown('<div class="card"><span class="card-label">status</span>No text loaded yet — head to the Input tab to get started.</div>', unsafe_allow_html=True)
    elif not targets:
        st.warning("Select at least one target language in the sidebar.")
    else:
        st.markdown('<div class="section-heading">Source Text</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="source-block">{st.session_state.text}</div>', unsafe_allow_html=True)

        tts_label = "gTTS (online)" if use_online_tts else "pyttsx3 (offline)"
        st.info(f"ℹ️ Translation runs **offline** via Argos Translate. TTS uses **{tts_label}**.")

        if st.button(f"🌍 Translate into {len(targets)} language{'s' if len(targets)>1 else ''}"):
            src_code = TRANSLATOR_CODES.get(src_lang, "en")
            tts_out, tts_fmt = {}, {}

            if gen_audio:
                audio, fmt = make_tts(st.session_state.text, LANGUAGES[src_lang]["tts"], use_online_tts)
                if audio:
                    tts_out["__src"] = audio
                    tts_fmt["__src"] = fmt

            progress = st.progress(0)
            with st.spinner("Translating all languages in parallel…"):
                translations = translate_all_parallel(st.session_state.text, src_code, targets)

            for i, lang in enumerate(targets):
                progress.progress((i + 1) / len(targets), text=f"TTS {LANG_FLAGS.get(lang,'')} {lang}…")
                if gen_audio:
                    audio, fmt = make_tts(translations[lang], LANGUAGES[lang]["tts"], use_online_tts)
                    if audio:
                        tts_out[lang] = audio
                        tts_fmt[lang] = fmt

            progress.empty()
            st.session_state.translations = translations
            st.session_state.tts_out = tts_out
            st.session_state.tts_fmt = tts_fmt
            st.success(f"✓ Translated into {len(targets)} language{'s' if len(targets)>1 else ''}")

        if st.session_state.translations:
            st.markdown('<div class="section-heading">Translations</div>', unsafe_allow_html=True)

            if "__src" in st.session_state.tts_out:
                flag = LANG_FLAGS.get(src_lang, "")
                st.markdown(f'<div class="trans-lang">{flag} {src_lang} — Original</div>', unsafe_allow_html=True)
                fmt = st.session_state.tts_fmt.get("__src", "audio/wav")
                st.audio(st.session_state.tts_out["__src"], format=fmt)
                ext = "mp3" if "mp3" in fmt else "wav"
                st.download_button("↓ Audio", st.session_state.tts_out["__src"], f"{src_lang}.{ext}", key="dl_src")
                st.markdown("<hr>", unsafe_allow_html=True)

            for lang, text in st.session_state.translations.items():
                flag = LANG_FLAGS.get(lang, "")
                st.markdown(
                    f'<div class="trans-card">'
                    f'<div class="trans-lang">{flag} {lang}</div>'
                    f'<div class="trans-text">{text}</div>'
                    f'</div>',
                    unsafe_allow_html=True
                )
                if lang in st.session_state.tts_out:
                    fmt = st.session_state.tts_fmt.get(lang, "audio/wav")
                    st.audio(st.session_state.tts_out[lang], format=fmt)
                    ext = "mp3" if "mp3" in fmt else "wav"
                    st.download_button(f"↓ {lang} audio", st.session_state.tts_out[lang], f"{lang}.{ext}", key=f"dl_{lang}")

# ═══════════ TAB 3 ═══════════
with tab3:
    col_a, col_b = st.columns([1, 1], gap="large")

    with col_a:
        st.markdown('<div class="section-heading">Single Word Lookup</div>', unsafe_allow_html=True)
        word = st.text_input("", placeholder="e.g.  beautiful", label_visibility="collapsed")
        if word:
            res = analyze_word(word)
            if res is None:
                st.error(f'"{word}" not found in pronouncing dictionary.')
            else:
                st.markdown(
                    f'<div class="card card-accent">'
                    f'<span class="card-label">word</span>'
                    f'<div style="font-family:var(--font-display);font-size:1.5rem;font-weight:800;color:var(--text-primary);margin-bottom:0.3rem">{word}</div>'
                    f'<div class="stat-row">'
                    f'<span class="stat-chip"><span class="dot"></span> <strong>{res["syllables"]}</strong> syllables</span>'
                    f'<span class="stat-chip"><span class="dot"></span> stress: <strong>{res["stress"]}</strong></span>'
                    f'<span class="stat-chip"><span class="dot"></span> <strong>{res["alt_count"]}</strong> pronunciations</span>'
                    f'</div></div>',
                    unsafe_allow_html=True
                )
                st.markdown('<p style="font-family:var(--font-mono);font-size:0.65rem;letter-spacing:0.15em;text-transform:uppercase;color:var(--text-muted);margin:0.5rem 0 0.3rem">Phonemes</p>', unsafe_allow_html=True)
                phoneme_html = "".join([
                    f'<span class="phoneme {"phoneme-vowel" if re.sub(r"[0-9]","",p) in VOWELS else ""}">{p}</span>'
                    for p in res["phonemes"]
                ])
                st.markdown(f"<div>{phoneme_html}</div>", unsafe_allow_html=True)
                if res["rhymes"]:
                    st.markdown('<p style="font-family:var(--font-mono);font-size:0.65rem;letter-spacing:0.15em;text-transform:uppercase;color:var(--text-muted);margin:0.7rem 0 0.3rem">Rhymes</p>', unsafe_allow_html=True)
                    rhyme_html = "".join([f'<span class="rhyme">{r}</span>' for r in res["rhymes"][:6]])
                    st.markdown(f"<div>{rhyme_html}</div>", unsafe_allow_html=True)

    with col_b:
        st.markdown('<div class="section-heading">Sentence Analysis</div>', unsafe_allow_html=True)
        text = st.session_state.text
        if not text.strip():
            st.markdown('<div class="card"><span class="card-label">waiting</span>Load text in the Input tab to analyze pronunciation.</div>', unsafe_allow_html=True)
        else:
            if st.session_state.analysis is None:
                with st.spinner("Mapping to CMU Pronouncing Dictionary…"):
                    st.session_state.analysis = analyze_sentence(text)
            a = st.session_state.analysis

            col1, col2, col3 = st.columns(3)
            col1.metric("Total Words", a["total_words"])
            col2.metric("In Dictionary", a["found"])
            col3.metric("Syllables", a["total_syllables"])

            st.markdown(
                f'<div class="stat-row" style="margin-top:0.3rem">'
                f'<span class="stat-chip"><span class="dot"></span> <strong>{a["unique_phonemes"]}</strong> unique phonemes</span>'
                f'</div>',
                unsafe_allow_html=True
            )
            if a["not_found"]:
                st.warning(f"Not in dictionary: {', '.join(a['not_found'])}")
            if a["phoneme_freq"]:
                st.markdown('<div class="section-heading">Top Phonemes</div>', unsafe_allow_html=True)
                ph_html = "".join([
                    f'<span class="phoneme {"phoneme-vowel" if p in VOWELS else ""}">{p} <sup style="opacity:.6">{c}</sup></span>'
                    for p, c in a["phoneme_freq"][:8]
                ])
                st.markdown(f"<div>{ph_html}</div>", unsafe_allow_html=True)

    if st.session_state.analysis and st.session_state.analysis["analyses"]:
        st.markdown('<div class="section-heading">Word Details</div>', unsafe_allow_html=True)
        with st.expander("Expand word-by-word breakdown"):
            cols = st.columns(2)
            for i, (w, data) in enumerate(st.session_state.analysis["analyses"].items()):
                with cols[i % 2]:
                    phoneme_html = "".join([
                        f'<span class="phoneme {"phoneme-vowel" if re.sub(r"[0-9]","",p) in VOWELS else ""}">{p}</span>'
                        for p in data["phonemes"]
                    ])
                    rhyme_str = ", ".join(data["rhymes"][:3]) if data["rhymes"] else "—"
                    st.markdown(
                        f'<div class="word-block">'
                        f'<div class="word-block-title">{w}</div>'
                        f'<div class="word-meta">syllables: {data["syllables"]} · stress: {data["stress"]}</div>'
                        f'<div style="margin:0.3rem 0">{phoneme_html}</div>'
                        f'<div style="font-family:var(--font-mono);font-size:0.65rem;color:var(--text-muted);margin-top:0.3rem">rhymes: {rhyme_str}</div>'
                        f'</div>',
                        unsafe_allow_html=True
                    )
