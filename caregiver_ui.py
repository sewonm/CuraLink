"""
Caregiver web UI for Alzheimer's Assistant.

Provides:
- Manual routine entry
- Adaptive routine approval/rejection
- Face registration approval
- Activity logs
"""

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import uvicorn
import json
import os
from datetime import datetime
import shutil
import numpy as np

from routine_module import RoutineManager, RoutineStatus, RoutineFrequency, RoutineSource
from emotional_comfort import VoiceRecordingManager
from location_navigator import get_navigator

# Create FastAPI app
app = FastAPI(title="Alzheimer's Assistant - Caregiver Dashboard")

# Setup templates
templates_dir = Path("templates")
templates_dir.mkdir(exist_ok=True)
templates = Jinja2Templates(directory=str(templates_dir))

import numpy as np  # ADD at top

def delete_person_everywhere(name: str):
    """Delete person from meta.json AND embeddings.npz."""
    # 1) meta.json
    meta = load_face_database()
    if name in meta:
        del meta[name]
        save_face_database(meta)

    # 2) embeddings.npz
    emb_path = Path("face_db") / "embeddings.npz"
    if not emb_path.exists():
        return

    data = np.load(emb_path, allow_pickle=True)
    names = list(data["names"])
    embs = data["embs"]

    if name not in names:
        return

    # remove all occurrences (in case duplicates exist)
    keep_idx = [i for i, n in enumerate(names) if n != name]
    new_names = np.array([names[i] for i in keep_idx], dtype=object)
    new_embs = embs[keep_idx] if len(keep_idx) > 0 else np.zeros((0, embs.shape[1]), dtype=embs.dtype)

    # overwrite file
    np.savez(emb_path, names=new_names, embs=new_embs)


from types import SimpleNamespace

ROUTINE_DB_PATH = Path("routine_db") / "routines.json"


def _ns(obj):
    """Convert nested dicts into SimpleNamespace recursively."""
    if isinstance(obj, dict):
        return SimpleNamespace(**{k: _ns(v) for k, v in obj.items()})
    if isinstance(obj, list):
        return [_ns(x) for x in obj]
    return obj


def load_routines_from_json_file() -> list:
    """
    Failsafe loader: reads routine_db/routines.json directly and returns a list
    of routine-like objects compatible with templates (routine.task, etc.)
    """
    if not ROUTINE_DB_PATH.exists():
        return []

    with ROUTINE_DB_PATH.open("r", encoding="utf-8") as f:
        data = json.load(f)

    # Handle common shapes:
    # 1) {"routines": [ ... ]}
    # 2) [ ... ]
    # 3) {"<id>": { ... }, "<id2>": { ... }}
    if isinstance(data, dict) and "routines" in data and isinstance(data["routines"], list):
        items = data["routines"]
    elif isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        # dict keyed by id
        items = []
        for rid, r in data.items():
            if isinstance(r, dict):
                r = dict(r)
                r.setdefault("id", rid)
                items.append(r)
    else:
        items = []

    # Normalize fields so templates don't crash
    normalized = []
    for r in items:
        if not isinstance(r, dict):
            continue
        rr = dict(r)

        rr.setdefault("id", rr.get("routine_id") or rr.get("uuid") or "")
        rr.setdefault("task", rr.get("text") or rr.get("title") or "")
        rr.setdefault("original_text", rr.get("original_text") or rr.get("source_text"))
        rr.setdefault("notes", rr.get("notes"))
        rr.setdefault("time_of_day", rr.get("time_of_day") or rr.get("time") or "morning")

        # Ensure enums in templates: routine.source.value / routine.frequency.value
        # If your JSON stores them as strings, wrap them as objects with .value.
        src = rr.get("source") or rr.get("routine_source") or "conversation"
        freq = rr.get("frequency") or rr.get("routine_frequency") or "daily"

        # If they already look like {"value": "..."} keep them, else wrap.
        if isinstance(src, dict) and "value" in src:
            rr["source"] = src
        else:
            rr["source"] = {"value": str(src)}

        if isinstance(freq, dict) and "value" in freq:
            rr["frequency"] = freq
        else:
            rr["frequency"] = {"value": str(freq)}

        # Status for active/pending behavior
        rr.setdefault("status", {"value": rr.get("status") if isinstance(rr.get("status"), str) else "pending"})

        normalized.append(_ns(rr))

    return normalized


def get_routine_manager() -> RoutineManager:
    rm = RoutineManager()
    # Optional debug
    db_path = getattr(rm.db, "db_path", None) or getattr(rm.db, "path", None) or getattr(rm.db, "file_path", None)
    if db_path:
        print(f"📌 [Caregiver UI] RoutineManager DB: {db_path}")
    print(f"📌 [Caregiver UI] Failsafe JSON path: {ROUTINE_DB_PATH.resolve()}")
    return rm


def get_pending_routines_safe(user_id: str):
    """
    First try RoutineManager (preferred).
    If it returns empty, also load from routine_db/routines.json directly.
    """
    rm = get_routine_manager()

    # If DB supports reload, do it
    if hasattr(rm.db, "reload") and callable(getattr(rm.db, "reload")):
        try:
            rm.db.reload()
        except Exception:
            pass

    routines = rm.get_pending_routines(user_id)

    if routines:
        return routines

    # Failsafe read from JSON (shows what's already in the file)
    all_r = load_routines_from_json_file()

    # Filter "pending-ish"
    pending = []
    for r in all_r:
        status_val = getattr(getattr(r, "status", SimpleNamespace(value="pending")), "value", "pending")
        if str(status_val).lower() in ("pending", "proposed", "awaiting_approval"):
            pending.append(r)

    return pending


def get_active_routines_safe(user_id: str):
    rm = get_routine_manager()

    if hasattr(rm.db, "reload") and callable(getattr(rm.db, "reload")):
        try:
            rm.db.reload()
        except Exception:
            pass

    routines = rm.get_active_routines(user_id)
    if routines:
        return routines

    all_r = load_routines_from_json_file()

    active = []
    for r in all_r:
        status_val = getattr(getattr(r, "status", SimpleNamespace(value="approved")), "value", "approved")
        if str(status_val).lower() in ("approved", "active"):
            active.append(r)

    return active


# Initialize voice manager (this one is fine to keep global)
voice_manager = VoiceRecordingManager()

# Mock user and caregiver IDs (replace with real auth later)
DEFAULT_USER_ID = "user_patient"
DEFAULT_CAREGIVER_ID = "caregiver_admin"

# Face database paths
FACE_DB_DIR = Path("face_db")
FACE_META_PATH = FACE_DB_DIR / "meta.json"


def load_face_database():
    """Load face database metadata."""
    if not os.path.exists(FACE_META_PATH):
        return {}
    with open(FACE_META_PATH, "r") as f:
        return json.load(f)


def save_face_database(meta):
    """Save face database metadata."""
    os.makedirs(FACE_DB_DIR, exist_ok=True)
    with open(FACE_META_PATH, "w") as f:
        json.dump(meta, f, indent=2)


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Main dashboard with real-time routine data."""
    routine_manager = get_routine_manager()

    # Get routines by status
    pending_routines = routine_manager.get_pending_routines(DEFAULT_USER_ID)
    active_routines = routine_manager.get_active_routines(DEFAULT_USER_ID)

    # Get all routines for total count
    all_routines = routine_manager.db.get_all_routines(user_id=DEFAULT_USER_ID)

    # Categorize active routines by time
    morning_routines = [r for r in active_routines if "morning" in r.time_of_day.lower()]
    afternoon_routines = [r for r in active_routines if "afternoon" in r.time_of_day.lower()]
    evening_routines = [r for r in active_routines if "evening" in r.time_of_day.lower() or "night" in r.time_of_day.lower()]

    # Get people data
    meta = load_face_database()
    people = []
    for name, data in meta.items():
        person = {
            "name": name,
            "relationship": data.get("relationship", "unknown"),
            "photo": data.get("photo", None),
            "has_photo": (FACE_DB_DIR / "photos" / f"{name}.jpg").exists()
        }
        people.append(person)

    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "pending_count": len(pending_routines),
            "active_count": len(active_routines),
            "total_count": len(all_routines),
            "pending_routines": pending_routines[:5],  # Show recent 5
            "active_routines": active_routines[:10],  # Show up to 10
            "morning_routines": morning_routines,
            "afternoon_routines": afternoon_routines,
            "evening_routines": evening_routines,
            "people": people,
            "people_count": len(people),
        }
    )


@app.get("/routines/pending", response_class=HTMLResponse)
async def pending_routines_page(request: Request):
    """Pending routines (adaptive, need approval)."""
    routine_manager = get_routine_manager()
    routines = routine_manager.get_pending_routines(DEFAULT_USER_ID)

    return templates.TemplateResponse(
        "pending_routines.html",
        {
            "request": request,
            "routines": routines,
        }
    )


@app.post("/routines/approve/{routine_id}")
async def approve_routine(routine_id: str):
    """Approve a pending routine."""
    routine_manager = get_routine_manager()
    routine_manager.approve_routine(routine_id, DEFAULT_CAREGIVER_ID)
    return RedirectResponse(url="/routines/pending", status_code=303)


@app.post("/routines/reject/{routine_id}")
async def reject_routine(routine_id: str):
    """Reject a pending routine."""
    routine_manager = get_routine_manager()
    routine_manager.reject_routine(routine_id, DEFAULT_CAREGIVER_ID)
    return RedirectResponse(url="/routines/pending", status_code=303)


@app.get("/routines/active", response_class=HTMLResponse)
async def active_routines_page(request: Request):
    """Active routines."""
    routine_manager = get_routine_manager()
    routines = routine_manager.get_active_routines(DEFAULT_USER_ID)

    return templates.TemplateResponse(
        "active_routines.html",
        {
            "request": request,
            "routines": routines,
        }
    )


@app.get("/routines/new", response_class=HTMLResponse)
async def new_routine_page(request: Request):
    """Manual routine entry form."""
    return templates.TemplateResponse(
        "new_routine.html",
        {
            "request": request,
            "frequencies": [f.value for f in RoutineFrequency],
        }
    )


@app.post("/routines/create")
async def create_routine(
    task: str = Form(...),
    frequency: str = Form(...),
    time_of_day: str = Form(...),
    notes: str = Form(""),
):
    """Create a new manual routine."""
    routine_manager = get_routine_manager()
    routine_manager.create_manual_routine(
        user_id=DEFAULT_USER_ID,
        task=task,
        frequency=frequency,
        time_of_day=time_of_day,
        caregiver_id=DEFAULT_CAREGIVER_ID,
        notes=notes
    )
    return RedirectResponse(url="/routines/active", status_code=303)


@app.post("/routines/toggle/{routine_id}")
async def toggle_routine(routine_id: str):
    """Enable/disable a routine."""
    routine_manager = get_routine_manager()
    routine = routine_manager.db.get_routine(routine_id)
    if routine:
        new_status = (
            RoutineStatus.DISABLED
            if routine.status == RoutineStatus.APPROVED
            else RoutineStatus.APPROVED
        )
        routine_manager.db.update_routine(routine_id, status=new_status)
    return RedirectResponse(url="/routines/active", status_code=303)


@app.post("/routines/delete/{routine_id}")
async def delete_routine(routine_id: str):
    """Delete a routine."""
    routine_manager = get_routine_manager()
    routine_manager.db.delete_routine(routine_id)
    return RedirectResponse(url="/routines/active", status_code=303)


@app.get("/people", response_class=HTMLResponse)
async def people_page(request: Request):
    """People management page."""
    meta = load_face_database()

    # Format people data
    people = []
    for name, data in meta.items():
        person = {
            "name": name,
            "relationship": data.get("relationship", "unknown"),
            "notes": data.get("notes"),
            "updated_at": data.get("updated_at"),
            "updated_at_formatted": datetime.fromtimestamp(data.get("updated_at", 0)).strftime("%b %d, %Y") if data.get("updated_at") else None
        }
        people.append(person)

    # Sort by name
    people.sort(key=lambda x: x["name"])

    return templates.TemplateResponse(
        "people.html",
        {
            "request": request,
            "people": people,
        }
    )


@app.get("/people/new", response_class=HTMLResponse)
async def new_person_page(request: Request):
    """Add new person page."""
    return templates.TemplateResponse(
        "new_person.html",
        {
            "request": request,
        }
    )


@app.get("/people/edit/{name}", response_class=HTMLResponse)
async def edit_person_page(request: Request, name: str):
    """Edit person page."""
    meta = load_face_database()

    if name not in meta:
        return RedirectResponse(url="/people", status_code=303)

    person = {
        "name": name,
        "relationship": meta[name].get("relationship", ""),
        "notes": meta[name].get("notes"),
    }

    return templates.TemplateResponse(
        "edit_person.html",
        {
            "request": request,
            "person": person,
        }
    )


@app.post("/people/update/{name}")
async def update_person(
    name: str,
    relationship: str = Form(...),
    notes: str = Form(""),
):
    """Update person information."""
    meta = load_face_database()

    if name in meta:
        meta[name]["relationship"] = relationship
        meta[name]["notes"] = notes if notes else None
        meta[name]["updated_at"] = datetime.now().timestamp()
        save_face_database(meta)

    return RedirectResponse(url="/people", status_code=303)


@app.post("/people/delete/{name}")
async def delete_person(name: str):
    delete_person_everywhere(name)
    return RedirectResponse(url="/people", status_code=303)



@app.post("/people/create")
async def create_person(
    name: str = Form(...),
    relationship: str = Form(...),
    notes: str = Form(""),
    photo: UploadFile = File(...),
):
    """Create new person with photo and face enrollment."""
    import cv2
    from insightface.app import FaceAnalysis

    # Save photo
    photo_dir = FACE_DB_DIR / "photos"
    photo_dir.mkdir(exist_ok=True)
    photo_path = photo_dir / f"{name}.jpg"

    # Read and save photo
    contents = await photo.read()
    with open(photo_path, "wb") as f:
        f.write(contents)

    # Process face embedding
    try:
        # Load image
        img = cv2.imread(str(photo_path))
        if img is None:
            return {"error": "Could not read image"}

        # Initialize face analysis
        face_app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
        face_app.prepare(ctx_id=0, det_size=(640, 640))

        # Get face embeddings
        faces = face_app.get(img)

        if len(faces) == 0:
            return {"error": "No face detected in photo"}

        if len(faces) > 1:
            return {"error": "Multiple faces detected. Please upload a photo with only one face."}

        # Get embedding
        face = faces[0]
        embedding = face.normed_embedding.astype(np.float32)

        # Load existing embeddings
        embs_path = FACE_DB_DIR / "embeddings.npz"
        if embs_path.exists():
            data = np.load(embs_path, allow_pickle=True)
            names = list(data['names'])
            embs = data['embs']

            # Add new embedding
            names.append(name)
            embs = np.vstack([embs, embedding])
        else:
            names = [name]
            embs = embedding.reshape(1, -1)

        # Save embeddings
        np.savez(embs_path, names=np.array(names), embs=embs)

        # Update metadata
        meta = load_face_database()
        meta[name] = {
            "relationship": relationship,
            "notes": notes if notes else None,
            "updated_at": datetime.now().timestamp(),
            "photo": f"photos/{name}.jpg"
        }
        save_face_database(meta)

        return RedirectResponse(url="/people", status_code=303)

    except Exception as e:
        print(f"Error processing face: {e}")
        import traceback
        traceback.print_exc()
        return {"error": str(e)}


@app.get("/face_photos/{name}")
async def get_face_photo(name: str):
    """Serve face photo."""
    photo_path = FACE_DB_DIR / "photos" / f"{name}.jpg"
    if photo_path.exists():
        from fastapi.responses import FileResponse
        return FileResponse(photo_path)
    else:
        # Return placeholder
        from fastapi.responses import Response
        return Response(status_code=404)


@app.get("/voices", response_class=HTMLResponse)
async def voices_page(request: Request):
    """Voice recordings management page."""
    recordings = voice_manager.get_all_recordings()

    # Format recordings data
    recordings_data = []
    for rec in recordings:
        recordings_data.append({
            "id": rec.id,
            "person_name": rec.person_name,
            "message_type": rec.message_type,
            "file_path": rec.file_path,
            "duration_seconds": rec.duration_seconds,
            "text_content": rec.text_content,
            "recorded_at": rec.recorded_at,
            "recorded_at_formatted": datetime.fromtimestamp(rec.recorded_at).strftime("%b %d, %Y"),
        })

    # Sort by most recent
    recordings_data.sort(key=lambda x: x["recorded_at"], reverse=True)

    return templates.TemplateResponse(
        "voices.html",
        {
            "request": request,
            "recordings": recordings_data,
        }
    )


@app.get("/voices/new", response_class=HTMLResponse)
async def new_voice_page(request: Request):
    """Add new voice recording page."""
    return templates.TemplateResponse(
        "new_voice.html",
        {
            "request": request,
        }
    )


@app.post("/voices/upload")
async def upload_voice(
    person_name: str = Form(...),
    message_type: str = Form(...),
    text_content: str = Form(""),
    audio_file: UploadFile = File(...),
):
    """Upload a voice recording."""
    # Save audio file
    voice_dir = Path("voice_recordings")
    voice_dir.mkdir(exist_ok=True)

    # Generate unique filename
    timestamp = int(datetime.now().timestamp())
    file_ext = Path(audio_file.filename).suffix
    filename = f"{person_name.replace(' ', '_')}_{message_type}_{timestamp}{file_ext}"
    file_path = voice_dir / filename

    # Save uploaded file
    with file_path.open("wb") as buffer:
        shutil.copyfileobj(audio_file.file, buffer)

    # Get duration (estimate from file size if can't read audio)
    duration = 30.0  # Default estimate
    # TODO: Use audio library to get actual duration

    # Add to database
    voice_manager.add_recording(
        person_name=person_name,
        message_type=message_type,
        file_path=str(file_path),
        duration_seconds=duration,
        text_content=text_content if text_content else None,
    )

    return RedirectResponse(url="/voices", status_code=303)


@app.post("/voices/play/{recording_id}")
async def play_voice(recording_id: str):
    """Play a voice recording (download to play locally)."""
    recording = voice_manager.get_recording(recording_id)

    if recording and os.path.exists(recording.file_path):
        return FileResponse(
            recording.file_path,
            media_type="audio/mpeg",
            filename=Path(recording.file_path).name
        )

    return RedirectResponse(url="/voices", status_code=303)


@app.post("/voices/delete/{recording_id}")
async def delete_voice(recording_id: str):
    """Delete a voice recording."""
    voice_manager.delete_recording(recording_id)
    return RedirectResponse(url="/voices", status_code=303)


@app.get("/location", response_class=HTMLResponse)
async def location_page(request: Request):
    """Location settings page."""
    navigator = get_navigator()

    # Get home location info
    home_location = None
    home_address = None
    if navigator.home_location:
        home_location = {
            "latitude": navigator.home_location.latitude,
            "longitude": navigator.home_location.longitude
        }
        home_address = navigator.get_home_address()

    # Get current location info
    current_location = None
    distance_to_home = None
    if navigator.current_location:
        current_location = {
            "latitude": navigator.current_location.latitude,
            "longitude": navigator.current_location.longitude,
            "updated_at": datetime.fromtimestamp(navigator.current_location.timestamp).strftime("%b %d, %Y %I:%M %p")
        }
        if navigator.home_location:
            distance_to_home = int(navigator.get_distance_to_home())

    # Check if navigation is active
    navigation_active = navigator.navigation_active

    return templates.TemplateResponse(
        "location.html",
        {
            "request": request,
            "home_location": home_location,
            "home_address": home_address,
            "current_location": current_location,
            "distance_to_home": distance_to_home,
            "navigation_active": navigation_active,
        }
    )


@app.post("/location/set_home")
async def set_home_location(
    address: str = Form(None),
    latitude: float = Form(None),
    longitude: float = Form(None),
):
    """Set home location from address or coordinates."""
    navigator = get_navigator()

    # Handle empty strings as None
    if address and address.strip():
        # Set from address
        success = navigator.set_home_from_address(address.strip())
        if not success:
            return {"error": "Could not find address"}
    elif latitude is not None and longitude is not None:
        # Set from coordinates
        navigator.set_home_location(latitude, longitude)
    else:
        return {"error": "Please provide either address or coordinates"}

    return RedirectResponse(url="/location", status_code=303)


@app.post("/location/update_current")
async def update_current_location(
    address: str = Form(None),
    latitude: float = Form(None),
    longitude: float = Form(None),
):
    """Update current location (for testing)."""
    navigator = get_navigator()

    # Handle empty strings as None
    if address and address.strip():
        # Geocode address to get coordinates
        if not navigator.ors:
            return {"error": "OpenRouteService not available"}

        try:
            result = navigator.ors.pelias_search(text=address.strip(), size=1)
            if result and 'features' in result and len(result['features']) > 0:
                coords = result['features'][0]['geometry']['coordinates']
                longitude, latitude = coords[0], coords[1]
                navigator.update_current_location(latitude, longitude)
                print(f"📍 Current location set to: {address.strip()} ({latitude}, {longitude})")
            else:
                return {"error": "Could not find address"}
        except Exception as e:
            print(f"❌ Error geocoding address: {e}")
            return {"error": f"Geocoding failed: {e}"}
    elif latitude is not None and longitude is not None:
        # Set from coordinates
        navigator.update_current_location(latitude, longitude)
        print(f"📍 Current location set to: {latitude}, {longitude}")
    else:
        return {"error": "Please provide either address or coordinates"}

    return RedirectResponse(url="/location", status_code=303)
from fastapi import Body
from fastapi.responses import JSONResponse

@app.post("/location/update_current_gps")
async def update_current_location_gps(payload: dict = Body(...)):
    """
    Receives GPS updates from browser (navigator.geolocation).
    payload: { latitude: float, longitude: float }
    """
    navigator = get_navigator()

    try:
        lat = float(payload.get("latitude"))
        lon = float(payload.get("longitude"))
    except (TypeError, ValueError):
        return JSONResponse({"ok": False, "error": "Invalid latitude/longitude"}, status_code=400)

    navigator.update_current_location(lat, lon)
    print(f"📍 GPS location updated: {lat}, {lon}")
    return {"ok": True, "latitude": lat, "longitude": lon}




@app.post("/location/start_navigation")
async def start_navigation():
    """Start turn-by-turn navigation to home."""
    navigator = get_navigator()
    ok = navigator.start_navigation_home()
    if not ok:
        return JSONResponse(
            {"ok": False, "error": "Could not start navigation (home/current/ORS missing)"},
            status_code=400
        )
    return {"ok": True, "total_steps": len(navigator.steps)}


@app.post("/location/stop_navigation")
async def stop_navigation():
    """Stop navigation."""
    navigator = get_navigator()
    navigator.stop_navigation()
    return {"ok": True}


@app.get("/location/progress")
async def location_progress():
    """
    Returns navigation status + current instruction based on latest GPS location.
    Frontend will poll this.
    """
    navigator = get_navigator()
    return navigator.check_navigation_progress()

@app.post("/location/clear_home")
async def clear_home_location():
    """Clear home location."""
    navigator = get_navigator()
    navigator.home_location = None
    navigator.save_config()
    return RedirectResponse(url="/location", status_code=303)


def create_templates():
    """Create HTML templates."""
    # (unchanged; omitted here for brevity if you keep templates in /templates already)
    pass


if __name__ == "__main__":
    print("\n" + "="*60)
    print("Alzheimer's Assistant - Caregiver Dashboard")
    print("="*60 + "\n")
    print("Starting server at: http://localhost:8000")
    print("\nFeatures:")
    print("  • Dashboard: Overview and quick actions")
    print("  • Routines: Approve/reject and manage routines")
    print("  • People: Manage face recognition database\n")
    print("Press Ctrl+C to stop\n")

    uvicorn.run(app, host="0.0.0.0", port=8000)
