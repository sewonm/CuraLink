# Face Enrollment from Dashboard - Guide

## What I Added

Complete face enrollment system with photo storage and dashboard integration.

## Features

### 1. Dashboard Shows Photos ✅
- Registered people appear with circular profile photos
- Placeholder avatar if no photo
- Shows name and relationship
- Grid layout (responsive)

### 2. Add Person with Photo ✅
- Upload photo from dashboard
- Automatic face detection
- Face embedding enrollment
- One-click process

### 3. Face Recognition Ready ✅
- When person walks into frame
- System recognizes them automatically
- Shows name and relationship overlay

## How to Use

### Add New Person

1. **Open Dashboard**
   ```
   http://localhost:8000
   ```

2. **Click "+ Add Person"** button

3. **Fill Form**:
   - Name: "John Smith"
   - Relationship: "Son"
   - Notes: "Visits on weekends"
   - Photo: Upload clear face photo

4. **Click "Add Person & Enroll Face"**

Result:
- Photo saved to `face_db/photos/John Smith.jpg`
- Face embedding added to `face_db/embeddings.npz`
- Metadata saved to `face_db/meta.json`
- Person appears on dashboard with photo

### View People

Dashboard shows grid of registered people:
```
┌──────────┬──────────┬──────────┐
│   📷     │   📷     │   👤     │
│  John    │  Sarah   │  Mike    │
│  Son     │ Daughter │ Friend   │
│  [Edit]  │  [Edit]  │  [Edit]  │
└──────────┴──────────┴──────────┘
```

### Recognition in Action

When John walks into camera frame:
```
┌─────────────────────┐
│                     │
│  John Smith (Son)   │◄── Overlay appears
│                     │
└─────────────────────┘
```

## Technical Details

### Face Enrollment Process

1. **Photo Upload**
   ```
   POST /people/create
   - name, relationship, notes, photo
   ```

2. **Face Detection**
   ```python
   face_app = FaceAnalysis()
   faces = face_app.get(img)
   # Validates: exactly 1 face
   ```

3. **Embedding Extraction**
   ```python
   embedding = face.normed_embedding
   # 512-dimensional vector
   ```

4. **Storage**
   ```
   face_db/
   ├── photos/
   │   ├── John Smith.jpg
   │   └── Sarah Jones.jpg
   ├── embeddings.npz
   └── meta.json
   ```

### Files Structure

**face_db/meta.json**:
```json
{
  "John Smith": {
    "relationship": "Son",
    "notes": "Visits on weekends",
    "updated_at": 1707331234.567,
    "photo": "photos/John Smith.jpg"
  }
}
```

**face_db/embeddings.npz**:
```python
{
  "names": ["John Smith", "Sarah Jones"],
  "embs": [[0.123, ...], [0.456, ...]]  # 512-dim vectors
}
```

## Photo Requirements

✅ Good photos:
- Clear, well-lit face
- Person facing camera
- Only ONE face visible
- No sunglasses/masks
- High resolution

❌ Bad photos:
- Multiple faces
- Side profile
- Blurry/dark
- Obscured face
- Too far away

## Routes Added

| Route | Method | Purpose |
|-------|--------|---------|
| `/people/new` | GET | Show add person form |
| `/people/create` | POST | Create person + enroll face |
| `/face_photos/{name}` | GET | Serve person's photo |
| `/people/delete/{name}` | POST | Delete person + photo + embedding |

## Testing

1. **Start UI**:
   ```bash
   python caregiver_ui.py
   ```

2. **Add yourself**:
   - Go to http://localhost:8000
   - Click "+ Add Person"
   - Upload your photo
   - Fill in details
   - Submit

3. **Start vision system**:
   ```bash
   python unified_vision_conversational.py --source webcam --index 0
   ```

4. **Walk into frame**:
   - Your name should appear!
   - With relationship label

## Troubleshooting

### "No face detected"
- Photo must have clear, visible face
- Try better lighting
- Face camera directly

### "Multiple faces detected"
- Only ONE face per photo
- Crop photo to show one person

### Photo not showing on dashboard
- Check `face_db/photos/` directory exists
- Verify photo was saved
- Refresh browser

### Face not recognized in video
- Check embedding was saved: `face_db/embeddings.npz`
- Try re-enrolling with better photo
- Adjust similarity threshold (default: 0.40)

## Result

Complete face enrollment system:
✅ Upload photos from dashboard
✅ Automatic face detection  
✅ Photos displayed on dashboard
✅ Real-time recognition in video
✅ Full CRUD (add/edit/delete)

