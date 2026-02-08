import os
import time
import json
import queue
import threading
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

# from TTS.api import TTS
import os

# tts = TTS(model_name="tts_models/en/vctk/vits")
# tts.tts_to_file(
#     text="This looks like Sarah, your daughter.",
#     file_path="out.wav"
# )

import requests

resp = requests.post(
    "http://localhost:11434/api/generate",
    json={
        "model": "llama3:8b",
        "prompt": prompt,
        "stream": False
    }
)
text = resp.json()["response"]


import requests
from openai import OpenAI

# -----------------------------
# Config
# -----------------------------
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
TTS_MODEL = os.getenv("OPENAI_TTS_MODEL", "gpt-4o-mini-tts")  # or tts-1
TTS_VOICE = os.getenv("OPENAI_TTS_VOICE", "alloy")

MAPS_PROVIDER = os.getenv("MAPS_PROVIDER", "google")  # or "mapbox"
GOOGLE_MAPS_KEY = os.getenv("GOOGLE_MAPS_KEY", "")
HOME_ADDRESS = os.getenv("HOME_ADDRESS", "1600 Amphitheatre Parkway, Mountain View, CA")

# Routine reminders (simple demo)
# Use 24h time "HH:MM". Add/remove as you wish.
ROUTINES = [
    {"time": "09:00", "message": "It may be time for your morning medication."},
    {"time": "13:00", "message": "It may be time for lunch and some water."},
    {"time": "20:00", "message": "It may be time to wind down for the evening."},
]

# Narration rate-limit: don't call LLM more often than this unless user asks.
NARRATE_MIN_SECONDS = 12

# -----------------------------
# Modes + Events
# -----------------------------
class Mode(str, Enum):
    BASE = "BASE"
    DIRECTION = "DIRECTION"
    NARRATE = "NARRATE"

@dataclass
class Event:
    type: str
    payload: Dict[str, Any] = field(default_factory=dict)
    ts: float = field(default_factory=lambda: time.time())

@dataclass
class NavState:
    active: bool = False
    destination: str = ""
    steps: List[str] = field(default_factory=list)
    step_index: int = 0
    last_spoken_ts: float = 0.0

@dataclass
class AgentState:
    mode: Mode = Mode.BASE
    last_narrate_ts: float = 0.0
    nav: NavState = field(default_factory=NavState)
    last_routine_fired: Dict[str, str] = field(default_factory=dict)  # date -> last HH:MM fired

# -----------------------------
# Scene state (replace with your actual CV outputs)
# -----------------------------
def get_scene_state() -> Dict[str, Any]:
    """
    Replace this with your real-time outputs from YOLO + face recognition.
    Keep it compact and stable (no raw images; just structured facts).
    """
    # Example stub:
    return {
        "people": [
            # {"name":"Sarah", "relationship":"daughter", "confidence":0.82},
        ],
        "objects": [
            # {"label":"cell phone", "confidence":0.66},
            # {"label":"bottle", "confidence":0.72},
        ],
        "action_cues": [
            # e.g. from pose/object heuristics later:
            # {"label":"likely_drinking", "confidence":0.61}
        ],
        "location": {
            # If you have a phone feeding GPS, fill these:
            "lat": None,
            "lon": None,
            "accuracy_m": None,
        },
        "timestamp": time.time(),
    }

def summarize_scene(scene: Dict[str, Any], recent_events: List[Event]) -> str:
    people = scene.get("people", [])
    objects = scene.get("objects", [])
    cues = scene.get("action_cues", [])

    ptxt = ", ".join([f'{p["name"]} ({p.get("relationship","")})' for p in people]) if people else "no known people detected"
    otxt = ", ".join([o["label"] for o in objects]) if objects else "no notable objects detected"
    ctxt = ", ".join([c["label"] for c in cues]) if cues else "no action cues"

    # include only a few recent events
    ev = recent_events[-6:]
    etxt = "; ".join([f"{e.type}" for e in ev]) if ev else "none"

    return (
        f"People: {ptxt}\n"
        f"Objects: {otxt}\n"
        f"Action cues: {ctxt}\n"
        f"Recent events: {etxt}\n"
    )

# -----------------------------
# OpenAI: text + TTS
# -----------------------------
client = OpenAI()

def call_chatgpt_narration(scene_summary: str, mode: Mode) -> str:
    """
    Uses the Responses API to generate calm, concise narration.
    Responses API is recommended for new projects. :contentReference[oaicite:2]{index=2}
    """
    system = (
        "You are a calm assistive companion for someone with memory impairment. "
        "Be reassuring, brief (1-3 sentences), and avoid medical claims. "
        "If uncertain, say so."
    )

    prompt = (
        f"Current mode: {mode.value}\n"
        f"Scene summary:\n{scene_summary}\n\n"
        "Task: Provide a short, helpful description of the environment and what is happening. "
        "If there is a relevant gentle reminder (routine/safety), include it."
    )

    resp = client.responses.create(
        model=OPENAI_MODEL,
        input=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
    )
    return resp.output_text.strip()

def call_chatgpt_intent(user_text: str) -> Dict[str, Any]:
    """
    Very small intent parser: returns JSON-like dict.
    You can later swap this to Structured Outputs, but keep it simple for now.
    """
    system = (
        "You are an intent router for a multimodal assistive app. "
        "Return ONLY valid JSON with keys: action, destination (optional), mode (optional). "
        "Valid actions: 'narrate', 'navigate', 'stop_navigation', 'base_mode'. "
        "If user asks to go home, set action='navigate' and destination='home'."
    )
    resp = client.responses.create(
        model=OPENAI_MODEL,
        input=[
            {"role": "system", "content": system},
            {"role": "user", "content": user_text},
        ],
    )
    text = resp.output_text.strip()
    try:
        return json.loads(text)
    except Exception:
        # fallback: best-effort simple rules
        t = user_text.lower()
        if "home" in t or "go back" in t:
            return {"action": "navigate", "destination": "home", "mode": "DIRECTION"}
        if "describe" in t or "what do you see" in t:
            return {"action": "narrate", "mode": "NARRATE"}
        return {"action": "base_mode", "mode": "BASE"}

def tts_speak_to_file(text: str, out_path: str = "output.mp3") -> str:
    """
    Uses OpenAI Audio speech endpoint to generate an mp3 file. :contentReference[oaicite:3]{index=3}
    """
    audio = client.audio.speech.create(
        model=TTS_MODEL,
        voice=TTS_VOICE,
        input=text,
        format="mp3",
    )
    with open(out_path, "wb") as f:
        f.write(audio.read())
    return out_path

# -----------------------------
# Navigation (simple Google Directions)
# -----------------------------
def get_google_directions_steps(origin: Tuple[float, float], destination: str) -> List[str]:
    """
    Minimal Google Directions API call. You need GOOGLE_MAPS_KEY set.
    Returns a list of human-readable steps.
    """
    if not GOOGLE_MAPS_KEY:
        return ["[Maps not configured] Set GOOGLE_MAPS_KEY to enable routing."]

    lat, lon = origin
    url = "https://maps.googleapis.com/maps/api/directions/json"
    params = {
        "origin": f"{lat},{lon}",
        "destination": HOME_ADDRESS if destination == "home" else destination,
        "key": GOOGLE_MAPS_KEY,
        "mode": "walking",
    }
    r = requests.get(url, params=params, timeout=10)
    data = r.json()

    routes = data.get("routes", [])
    if not routes:
        return ["I couldn't find a route right now."]

    legs = routes[0].get("legs", [])
    if not legs:
        return ["I couldn't parse route steps."]
    steps = legs[0].get("steps", [])

    # steps contain HTML instructions; strip super simply (good enough for hackathon)
    out = []
    for s in steps[:12]:
        instr = s.get("html_instructions", "")
        instr = instr.replace("<b>", "").replace("</b>", "").replace("&nbsp;", " ")
        # remove other tags quickly
        while "<" in instr and ">" in instr:
            a = instr.find("<")
            b = instr.find(">", a)
            if b == -1:
                break
            instr = instr[:a] + instr[b+1:]
        dist = s.get("distance", {}).get("text", "")
        out.append(f"{instr} ({dist})".strip())
    return out if out else ["I couldn't parse route steps."]

# -----------------------------
# Routine scheduler
# -----------------------------
def hhmm_now_local() -> Tuple[str, str]:
    lt = time.localtime()
    return time.strftime("%Y-%m-%d", lt), time.strftime("%H:%M", lt)

def check_routines(state: AgentState, event_q: "queue.Queue[Event]"):
    today, hhmm = hhmm_now_local()
    last_fired = state.last_routine_fired.get(today)

    for r in ROUTINES:
        if r["time"] == hhmm and last_fired != hhmm:
            state.last_routine_fired[today] = hhmm
            event_q.put(Event(type="REMINDER_DUE", payload={"message": r["message"]}))

# -----------------------------
# Orchestrator loop
# -----------------------------
def orchestrator_loop():
    state = AgentState()
    event_q: "queue.Queue[Event]" = queue.Queue()
    recent_events: List[Event] = []

    print("Orchestrator running.")
    print("Type commands like: 'describe', 'take me home', 'stop navigation', 'base mode'. Ctrl+C to exit.\n")

    # background thread for reading user commands (simulates voice STT later)
    def input_thread():
        while True:
            try:
                txt = input("> ").strip()
            except EOFError:
                break
            if not txt:
                continue
            event_q.put(Event(type="USER_TEXT", payload={"text": txt}))

    threading.Thread(target=input_thread, daemon=True).start()

    while True:
        # 1) Update perception state
        scene = get_scene_state()

        # 2) Time-based routines
        check_routines(state, event_q)

        # 3) Handle events
        try:
            ev = event_q.get(timeout=0.25)
            recent_events.append(ev)
            recent_events[:] = recent_events[-50:]  # keep last 50
        except queue.Empty:
            ev = None

        if ev:
            if ev.type == "USER_TEXT":
                user_text = ev.payload["text"]
                intent = call_chatgpt_intent(user_text)

                action = intent.get("action")
                mode = intent.get("mode")
                if mode in ("BASE", "DIRECTION", "NARRATE"):
                    state.mode = Mode(mode)

                if action == "narrate":
                    event_q.put(Event(type="NARRATE_REQUEST"))
                elif action == "navigate":
                    dest = intent.get("destination", "home")
                    event_q.put(Event(type="NAV_START", payload={"destination": dest}))
                elif action == "stop_navigation":
                    event_q.put(Event(type="NAV_STOP"))
                elif action == "base_mode":
                    state.mode = Mode.BASE

            elif ev.type == "REMINDER_DUE":
                msg = ev.payload["message"]
                # Use LLM to soften wording or just speak it directly
                print(f"[routine] {msg}")
                # Optional TTS:
                # tts_speak_to_file(msg, "routine.mp3")

            elif ev.type == "NAV_START":
                state.mode = Mode.DIRECTION
                state.nav.active = True
                state.nav.destination = ev.payload.get("destination", "home")
                state.nav.step_index = 0
                state.nav.steps = []
                print(f"[nav] starting navigation to {state.nav.destination}")

            elif ev.type == "NAV_STOP":
                state.nav = NavState()
                state.mode = Mode.BASE
                print("[nav] stopped.")

            elif ev.type == "NARRATE_REQUEST":
                # rate-limit narration
                now = time.time()
                if now - state.last_narrate_ts >= NARRATE_MIN_SECONDS:
                    summary = summarize_scene(scene, recent_events)
                    text = call_chatgpt_narration(summary, state.mode)
                    state.last_narrate_ts = now
                    print(f"[narration] {text}")
                    # Optional TTS:
                    # out = tts_speak_to_file(text, "narration.mp3")
                    # print(f"[tts] wrote {out}")

        # 4) Navigation tick (periodic)
        if state.mode == Mode.DIRECTION and state.nav.active:
            lat = scene["location"].get("lat")
            lon = scene["location"].get("lon")
            if lat is None or lon is None:
                # In hackathon demos, you can simulate GPS or hardcode an origin.
                # For real, you’d read GPS from phone and fill scene["location"].
                pass
            else:
                # fetch steps if we don't have them yet
                if not state.nav.steps:
                    steps = get_google_directions_steps((lat, lon), state.nav.destination)
                    state.nav.steps = steps
                    state.nav.step_index = 0

                # speak next step occasionally
                now = time.time()
                if state.nav.step_index < len(state.nav.steps) and (now - state.nav.last_spoken_ts) > 10:
                    step = state.nav.steps[state.nav.step_index]
                    state.nav.step_index += 1
                    state.nav.last_spoken_ts = now
                    print(f"[nav step] {step}")
                    # Optional TTS:
                    # tts_speak_to_file(step, "nav.mp3")

        # 5) Base mode periodic narration (optional)
        # If you want "always-on" narration, keep it very sparse.
        # if state.mode == Mode.BASE:
        #     pass

if __name__ == "__main__":
    orchestrator_loop()
