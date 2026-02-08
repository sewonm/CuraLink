# Architecture Overview

## System Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        Camera Input Layer                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   Webcam     │  │  iPhone RTSP │  │  Video File  │          │
│  │   Source     │  │    Source    │  │    Source    │          │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘          │
│         │                  │                  │                   │
│         └──────────────────┴──────────────────┘                  │
│                            │                                      │
│                   ┌────────▼────────┐                            │
│                   │  CameraSource   │                            │
│                   │   (Abstract)    │                            │
│                   └────────┬────────┘                            │
│                            │                                      │
│              read() → (ok, frame, info)                          │
└─────────────────────────────┬───────────────────────────────────┘
                              │
                              │ Raw Frames + Metadata
                              │
┌─────────────────────────────▼───────────────────────────────────┐
│                      Vision Pipeline Layer                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌────────────────────────────────────────────────────────┐     │
│  │                    vision.py                            │     │
│  ├────────────────────────────────────────────────────────┤     │
│  │                                                          │     │
│  │  ┌──────────────┐              ┌──────────────┐        │     │
│  │  │   YOLOv8     │              │  InsightFace │        │     │
│  │  │    Object    │              │     Face     │        │     │
│  │  │  Detection   │              │ Recognition  │        │     │
│  │  └──────┬───────┘              └──────┬───────┘        │     │
│  │         │                              │                │     │
│  │         └──────────┬───────────────────┘                │     │
│  │                    │                                     │     │
│  │         ┌──────────▼──────────┐                         │     │
│  │         │  Local Face DB      │                         │     │
│  │         │  - meta.json        │                         │     │
│  │         │  - embeddings.npz   │                         │     │
│  │         └─────────────────────┘                         │     │
│  │                                                          │     │
│  └──────────────────────────┬───────────────────────────────┘     │
│                            │                                      │
│          Objects + Recognized Faces + Confidence                 │
└─────────────────────────────┬───────────────────────────────────┘
                              │
                              │ Scene Understanding
                              │
┌─────────────────────────────▼───────────────────────────────────┐
│                    Orchestration Layer (Future)                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌────────────────────────────────────────────────────────┐     │
│  │                 orchestrator.py                         │     │
│  ├────────────────────────────────────────────────────────┤     │
│  │                                                          │     │
│  │  ┌──────────────┐    ┌──────────────┐                  │     │
│  │  │  WorldState  │    │    Intent    │                  │     │
│  │  │   Builder    │    │    Router    │                  │     │
│  │  └──────┬───────┘    └──────┬───────┘                  │     │
│  │         │                    │                          │     │
│  │         └────────┬───────────┘                          │     │
│  │                  │                                       │     │
│  │       ┌──────────▼──────────┐                           │     │
│  │       │  Response Generator │                           │     │
│  │       │   (OpenAI GPT)      │                           │     │
│  │       └──────────┬──────────┘                           │     │
│  │                  │                                       │     │
│  │       ┌──────────▼──────────┐                           │     │
│  │       │   TTS (OpenAI)      │                           │     │
│  │       └─────────────────────┘                           │     │
│  │                                                          │     │
│  └──────────────────────────────────────────────────────────┘     │
│                                                                   │
└───────────────────────────────────────────────────────────────────┘
                              │
                              │ Audio Response
                              │
                              ▼
                       🔊 Speaker Output
```

## Data Flow

### 1. Camera Input Flow

```
iPhone RTSP App → Wi-Fi Network → RTSPSource
    ↓
Raw H.264 Stream
    ↓
OpenCV Decode (cv2.VideoCapture)
    ↓
BGR Frame (numpy array) + FrameInfo
    ↓
vision.py main loop
```

### 2. Frame Processing Flow

```
Frame (1280x720 BGR)
    │
    ├──→ YOLOv8 (960x960 resize) → Objects detected
    │       └─→ ["couch", "person", "cell phone", ...]
    │
    └──→ InsightFace (640x640 detect) → Faces detected
            └─→ Face embeddings (512-dim vectors)
                └─→ Cosine similarity vs DB
                    └─→ Matched names + relationships
```

### 3. Recognition Flow

```
Face Detected
    ↓
Extract 512-dim embedding
    ↓
L2 normalize
    ↓
Cosine similarity with all stored embeddings
    ↓
Best match score > threshold? ──YES──→ Return (name, relationship)
    │
    NO
    ↓
Return "Unknown"
```

## Module Responsibilities

### camera_source.py

**Purpose**: Abstract camera acquisition
**Responsibilities**:
- Open camera/stream/file
- Read frames consistently
- Handle reconnection
- Provide metadata
- Resource cleanup

**Key Classes**:
- `CameraSource`: Abstract base
- `WebcamSource`: Local camera
- `RTSPSource`: Network stream
- `VideoFileSource`: Recorded video

### vision.py

**Purpose**: Real-time vision processing
**Responsibilities**:
- Manage camera lifecycle
- Run YOLO object detection
- Run InsightFace recognition
- Manage face database
- Handle enrollment
- Display visualization

**Key Functions**:
- `main(camera_source)`: Main processing loop
- `load_db() / save_db()`: Face DB I/O
- `best_match()`: Face matching
- `find_existing_identity()`: Duplicate detection

### test_camera.py

**Purpose**: Diagnostic and testing
**Responsibilities**:
- Measure FPS
- Calculate latency
- Track frame drops
- Display metrics overlay
- Save screenshots

**Key Classes**:
- `PerformanceMonitor`: Metrics tracking
- `draw_stats_overlay()`: Visualization

### orchestrator.py (Existing, to be integrated)

**Purpose**: High-level AI orchestration
**Responsibilities**:
- Scene understanding
- Intent routing
- Response generation
- Routine management
- Navigation
- TTS output

**Current State**: Stub implementation, needs integration with vision.py

## Component Integration Status

| Component | Status | Priority |
|-----------|--------|----------|
| Camera Abstraction | ✅ Complete | - |
| Object Detection | ✅ Complete | - |
| Face Recognition | ✅ Complete | - |
| RTSP Support | ✅ Complete | - |
| Performance Monitoring | ✅ Complete | - |
| Vision → Orchestrator Bridge | ❌ TODO | **HIGH** |
| WorldState Schema | ❌ TODO | **HIGH** |
| Caregiver API | ❌ TODO | Medium |
| Face Encounter Logging | ❌ TODO | Medium |
| Voice Interface | ❌ TODO | Medium |
| Caregiver Web UI | ❌ TODO | Low |

## Network Architecture (iPhone Setup)

```
┌──────────────────┐
│     iPhone       │
│  ┌────────────┐  │
│  │ RTSP App   │  │
│  │ (Server)   │  │
│  └──────┬─────┘  │
│         │        │
│    Port 8554     │
└─────────┼────────┘
          │
          │ Wi-Fi
          │ (H.264 stream ~2-4 Mbps)
          │
┌─────────▼────────┐
│   Wi-Fi Router   │
│  192.168.1.1     │
└─────────┬────────┘
          │
          │ Wi-Fi / Ethernet
          │
┌─────────▼────────┐
│  Desktop/Laptop  │
│  Python Pipeline │
│ ┌──────────────┐ │
│ │ RTSPSource   │ │
│ │ cv2.VideoC.. │ │
│ └──────────────┘ │
│                  │
│  Vision Pipeline │
└──────────────────┘
```

## State Management

### Current State (Local)

```
face_db/
├── meta.json              # {name: {relationship, updated_at}}
└── embeddings.npz         # {names: [...], embs: [...]}
```

### Future State (Database)

```sql
-- Users (patients)
users (id, name, home_address, created_at)

-- Caregivers
caregivers (id, name, email, user_id)

-- Face profiles
face_profiles (id, user_id, name, relationship, notes, approved_by, approved_at)

-- Face embeddings (multiple per person)
face_embeddings (id, profile_id, embedding[512], quality, created_at)

-- Face encounters (audit log)
face_encounters (id, user_id, profile_id nullable, confidence, timestamp, image_path)

-- Routine candidates (from conversation)
routine_candidates (id, user_id, description, suggested_schedule, status, created_at)

-- Approved routines
routines (id, user_id, type, schedule_cron, message, enabled, created_at)

-- Event log (everything the system does)
events_log (id, user_id, event_type, payload, timestamp)
```

## API Design (Future)

### Vision → Backend

```
POST /api/v1/perception/frame
{
  "timestamp": "2026-02-07T10:30:00Z",
  "objects": [
    {"label": "couch", "confidence": 0.82},
    {"label": "cell phone", "confidence": 0.67}
  ],
  "faces": [
    {
      "bbox": [100, 100, 200, 250],
      "embedding": [...],  // 512 floats
      "matched_profile_id": "uuid-or-null",
      "confidence": 0.85
    }
  ]
}

Response:
{
  "world_state": {
    "place": "living_room",
    "time_of_day": "morning",
    "people_present": ["Sarah (granddaughter)"],
    "objects_notable": ["couch", "cell phone"]
  },
  "actions": [
    {"type": "narrate", "text": "You're in your living room with Sarah."}
  ]
}
```

### Caregiver → Backend

```
POST /api/v1/faces/register
{
  "face_encounter_id": "uuid",
  "name": "Sarah",
  "relationship": "granddaughter",
  "notes": "Usually visits in afternoons"
}

GET /api/v1/faces/unknown
Response:
[
  {
    "encounter_id": "uuid",
    "timestamp": "2026-02-07T10:30:00Z",
    "image_url": "/encounters/uuid.jpg",
    "suggested_name": null
  }
]
```

## Error Handling Strategy

### Camera Level
- **Transient failures**: Retry with backoff
- **Permanent failures**: Log and notify
- **Network loss**: Auto-reconnect indefinitely

### Vision Level
- **Model load failure**: Fail fast, clear error
- **Detection failure**: Log warning, continue
- **Database corruption**: Backup and recover

### Orchestrator Level
- **API timeout**: Use last known state
- **LLM failure**: Fall back to templates
- **TTS failure**: Show text instead

## Performance Targets

| Metric | Target | Critical |
|--------|--------|----------|
| Camera FPS | 30 | 15 |
| Vision Processing FPS | 20 | 10 |
| Face Recognition Latency | <100ms | <500ms |
| RTSP Latency | <200ms | <500ms |
| End-to-end Response | <2s | <5s |

## Security Considerations

### Current Implementation
- ✅ Local processing (no video upload)
- ✅ Local storage (face embeddings on device)
- ⚠️ No encryption at rest
- ⚠️ RTSP stream unencrypted (local network only)

### Production Requirements
- 🔒 Encrypt face_db/ with patient password
- 🔒 HTTPS for all API calls
- 🔒 Encrypt RTSP stream (RTSPS)
- 🔒 Audit log all access to patient data
- 🔒 Caregiver authentication (OAuth2)
- 🔒 GDPR compliance (right to deletion)

## Scalability Path

### Phase 1: Single Patient, Local (Current)
- Desktop + iPhone
- Local processing
- File-based storage

### Phase 2: Single Patient, Hybrid
- Tablet runs vision locally
- Cloud backend for caregiver UI
- Edge computing for privacy

### Phase 3: Multi-patient, Cloud
- Facility-wide deployment
- Central management
- Per-patient edge devices

---

**Document Version**: 1.0
**Last Updated**: 2026-02-07
**Next Review**: After orchestrator integration
