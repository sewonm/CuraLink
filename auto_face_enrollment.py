"""
Automatic Face Enrollment Module

Intelligently enrolls new faces by:
1. Detecting unknown faces in frame
2. Listening to conversation for name/relationship/context
3. Prompting user if person leaves frame without identification
4. Auto-saving with extracted information (including context summary)
"""

import time
import re
import json
import numpy as np
from pathlib import Path
from typing import Optional, Tuple, Dict, List
from dataclasses import dataclass
from datetime import datetime
import cv2


@dataclass
class UnknownFace:
    """Represents an unknown face detected in frame."""
    embedding: np.ndarray
    first_seen: float
    last_seen: float
    frame_count: int
    best_frame: np.ndarray  # Best quality frame with this face
    bbox: Tuple[int, int, int, int]  # x1, y1, x2, y2


class AutoFaceEnrollment:
    """
    Automatically enrolls new faces from conversation.

    Workflow:
    1. Detect unknown face → Start listening
    2. Extract name/relationship/context from conversation
    3. If person leaves before identified → Prompt user
    4. Save face with extracted info + context summary
    """

    def __init__(self, face_db_dir: Path, tts_callback=None):
        self.face_db_dir = Path(face_db_dir)
        self.photos_dir = self.face_db_dir / "photos"
        self.photos_dir.mkdir(parents=True, exist_ok=True)

        self.tts_callback = tts_callback  # For speaking prompts

        # Track unknown faces
        self.unknown_faces: Dict[int, UnknownFace] = {}  # face_id -> UnknownFace
        self.next_face_id = 0

        # Pending enrollment (person left frame, waiting for info)
        self.pending_enrollment: Optional[Tuple[int, UnknownFace]] = None
        self.pending_prompt_time = 0
        self.prompt_cooldown = 10.0  # Don't prompt more than once per 10s

        # Conversation buffer for name extraction + context
        # CHANGED: keep longer buffer so you can capture relationship + context after name
        self.conversation_buffer: List[Tuple[str, float]] = []  # (text, timestamp)
        self.buffer_duration = 90.0  # was 30.0; keep last 90s of conversation

        # CHANGED: after we detect a NAME, we keep listening for a bit to capture relationship/context
        self.post_name_listen_window = 12.0  # seconds to wait for extra info after name is detected

        # Track last detected identity pieces (so your orchestrator can call enroll later)
        self.last_identity: Dict[str, Optional[str]] = {
            "name": None,
            "relationship": None,
            "context": None,
            "context_bullets": None,
            "detected_at": None,
        }

        # Name/relationship extraction patterns
        self.name_patterns = [
            r"(?:my name is|i'm|i am|this is|call me|they call me)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
            r"(?:i'm|i am)\s+([A-Z][a-z]+)",
        ]

        self.relationship_patterns = [
            r"(?:i'm|i am|i'm her|i'm his|i'm their|i'm the)\s+(son|daughter|grandson|granddaughter|husband|wife|brother|sister|friend|neighbor|caregiver|nurse|doctor)",
            r"(?:my|the)\s+(son|daughter|grandson|granddaughter|husband|wife|brother|sister|friend|neighbor|caregiver|nurse|doctor)",
            r"(?:i am your|i'm your)\s+(son|daughter|grandson|granddaughter|husband|wife|brother|sister|friend|neighbor|caregiver|nurse|doctor)",
        ]

        # CHANGED/ADDED: “context” patterns for quick facts (non-LLM heuristic)
        # We’ll try to extract short useful facts for notes (who, why here, what they’re doing, etc.)
        self.context_patterns = [
            r"(?:i(?:'m| am) here to|i came to|we came to)\s+(.+)",
            r"(?:we(?:'re| are) going to|we're heading to)\s+(.+)",
            r"(?:today|this morning|this afternoon|tonight)\s+(.+)",
            r"(?:remember|don’t forget|don't forget)\s+(.+)",
            r"(?:your|his|her)\s+(?:appointment|doctor|medicine|medication|birthday|family|house)\s+(.+)?",
            r"(?:i work at|i work for|i'm from|i am from|i live in|i live at)\s+(.+)",
        ]

    def process_frame_faces(
        self,
        known_faces: List[Tuple[str, str, float]],  # (name, relationship, confidence)
        all_detected_faces: List[Tuple[np.ndarray, Tuple[int, int, int, int]]],  # (embedding, bbox)
        frame: np.ndarray,
        known_embeddings: np.ndarray,
        known_names: List[str],
        similarity_threshold: float = 0.40
    ) -> List[int]:
        """
        Process faces in current frame.

        Returns list of unknown face IDs that are currently visible.
        """
        current_time = time.time()

        # Track which unknown faces are still in frame
        visible_unknown_ids = []

        # Check each detected face
        for embedding, bbox in all_detected_faces:
            # Check if this is a known face
            is_known = False
            if len(known_embeddings) > 0:
                similarities = np.dot(known_embeddings, embedding)
                max_sim = float(np.max(similarities))
                if max_sim >= similarity_threshold:
                    is_known = True

            if not is_known:
                # This is an unknown face
                face_id = self._match_or_create_unknown_face(
                    embedding, bbox, frame, current_time
                )
                visible_unknown_ids.append(face_id)

        # Update last_seen times
        for face_id in visible_unknown_ids:
            if face_id in self.unknown_faces:
                self.unknown_faces[face_id].last_seen = current_time
                self.unknown_faces[face_id].frame_count += 1

        # Check for faces that left the frame
        self._check_faces_left_frame(current_time, visible_unknown_ids)

        return visible_unknown_ids

    def _match_or_create_unknown_face(
        self,
        embedding: np.ndarray,
        bbox: Tuple[int, int, int, int],
        frame: np.ndarray,
        current_time: float
    ) -> int:
        """Match embedding to existing unknown face or create new one."""

        # Try to match with existing unknown faces
        for face_id, unknown in self.unknown_faces.items():
            similarity = float(np.dot(unknown.embedding, embedding))
            if similarity >= 0.60:  # Higher threshold for same unknown person
                # Update if better quality frame
                if self._is_better_frame(bbox, unknown.bbox, frame, unknown.best_frame):
                    unknown.best_frame = frame.copy()
                    unknown.bbox = bbox
                return face_id

        # New unknown face
        face_id = self.next_face_id
        self.next_face_id += 1

        self.unknown_faces[face_id] = UnknownFace(
            embedding=embedding,
            first_seen=current_time,
            last_seen=current_time,
            frame_count=1,
            best_frame=frame.copy(),
            bbox=bbox
        )

        print(f"\n👤 New unknown face detected (ID: {face_id})")
        return face_id

    def _is_better_frame(self, new_bbox, old_bbox, new_frame, old_frame) -> bool:
        """Check if new frame is better quality than old one."""
        # Simple heuristic: larger bbox = closer/better quality
        new_area = (new_bbox[2] - new_bbox[0]) * (new_bbox[3] - new_bbox[1])
        old_area = (old_bbox[2] - old_bbox[0]) * (old_bbox[3] - old_bbox[1])
        return new_area > old_area

    def _check_faces_left_frame(self, current_time: float, visible_ids: List[int]):
        """Check if any unknown faces left the frame."""
        left_frame_threshold = 3.0  # Person gone for 3 seconds

        for face_id, unknown in list(self.unknown_faces.items()):
            time_since_seen = current_time - unknown.last_seen

            if face_id not in visible_ids and time_since_seen > left_frame_threshold:
                # Person left frame
                duration = unknown.last_seen - unknown.first_seen

                # Only prompt if they were there for a reasonable time
                if duration >= 5.0 and unknown.frame_count >= 10:
                    print(f"\n👋 Unknown person (ID: {face_id}) left frame after {duration:.0f}s")
                    self._prompt_for_identity(face_id, unknown)

                # Remove from tracking
                del self.unknown_faces[face_id]

    def _prompt_for_identity(self, face_id: int, unknown: UnknownFace):
        """Prompt user to identify the person who left."""
        current_time = time.time()

        # Don't prompt too frequently
        if current_time - self.pending_prompt_time < self.prompt_cooldown:
            return

        self.pending_enrollment = (face_id, unknown)
        self.pending_prompt_time = current_time

        prompt = "I noticed someone was just here. Who was that person? Please tell me their name and relationship."
        print(f"\n🎤 PROMPT: {prompt}")

        if self.tts_callback:
            self.tts_callback(prompt)

    # ----------------------------
    # Conversation processing
    # ----------------------------
    def process_speech(self, text: str) -> Optional[Dict[str, str]]:
        """
        Process speech and extract name/relationship/context if present.

        Returns dict with keys that were found (name/relationship/context),
        or None if nothing relevant found.
        """
        current_time = time.time()

        # Add to conversation buffer
        self.conversation_buffer.append((text, current_time))

        # Clean old entries
        self.conversation_buffer = [
            (t, ts) for t, ts in self.conversation_buffer
            if current_time - ts < self.buffer_duration
        ]

        # Try to extract name and relationship from THIS utterance
        name = self._extract_name(text)
        relationship = self._extract_relationship(text)

        # CHANGED: if we detected name OR relationship, also try to build context
        # from the last ~N seconds of buffer.
        extracted_any = False
        result: Dict[str, str] = {}

        if name:
            extracted_any = True
            result["name"] = name

        if relationship:
            extracted_any = True
            result["relationship"] = relationship

        # Build context only when we have some identity signal (name/relationship),
        # or if text itself sounds like context.
        if extracted_any or self._looks_like_context(text):
            ctx_text, ctx_bullets = self._extract_context_from_buffer(
                focus_window_seconds=self.post_name_listen_window if name else 25.0
            )
            if ctx_text:
                result["context"] = ctx_text
            if ctx_bullets:
                # Store bullet-like lines as one string (easy to save)
                result["context_bullets"] = "\n".join([f"- {b}" for b in ctx_bullets])

        if extracted_any or ("context" in result) or ("context_bullets" in result):
            print(f"\n✅ Extracted from conversation:")
            if "name" in result:
                print(f"   Name: {result['name']}")
            if "relationship" in result:
                print(f"   Relationship: {result['relationship']}")
            if "context_bullets" in result:
                print("   Context:")
                for line in result["context_bullets"].splitlines():
                    print(f"     {line}")

            # Update last identity snapshot (used by orchestrator to enroll later)
            if "name" in result:
                self.last_identity["name"] = result["name"]
                self.last_identity["detected_at"] = current_time
            if "relationship" in result:
                self.last_identity["relationship"] = result["relationship"]
                self.last_identity["detected_at"] = current_time
            if "context" in result:
                self.last_identity["context"] = result["context"]
            if "context_bullets" in result:
                self.last_identity["context_bullets"] = result["context_bullets"]

            return result

        return None

    def _extract_name(self, text: str) -> Optional[str]:
        """Extract name from text using patterns."""
        for pattern in self.name_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                name = match.group(1).strip()
                name = " ".join(word.capitalize() for word in name.split())
                return name
        return None

    def _extract_relationship(self, text: str) -> Optional[str]:
        """Extract relationship from text using patterns."""
        for pattern in self.relationship_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                relationship = match.group(1).strip().lower()
                return relationship.capitalize()
        return None

    def _looks_like_context(self, text: str) -> bool:
        """Light heuristic: does this utterance likely contain useful context?"""
        t = text.lower()
        triggers = [
            "i'm here", "i am here", "i came", "we came", "we're going", "we are going",
            "today", "tonight", "this morning", "this afternoon", "appointment", "doctor",
            "medicine", "medication", "birthday", "remember", "don't forget", "dont forget",
            "i work", "i live", "i'm from", "i am from"
        ]
        return any(x in t for x in triggers)

    def _extract_context_from_buffer(self, focus_window_seconds: float = 25.0) -> Tuple[Optional[str], List[str]]:
        """
        Build a short, useful context summary from recent conversation snippets.

        Returns:
            (context_text, bullets)
        """
        now = time.time()

        # Prefer more recent snippets (last focus_window_seconds), but fall back to buffer_duration
        recent = [(t, ts) for (t, ts) in self.conversation_buffer if now - ts <= focus_window_seconds]
        if not recent:
            recent = list(self.conversation_buffer)

        # Concatenate for “notes”, but keep bullets too.
        texts = [t.strip() for (t, _) in recent if t and t.strip()]
        if not texts:
            return None, []

        # Remove obvious wake-words / filler if you have them (optional)
        # Keep it minimal so it doesn’t erase meaningful phrases.
        cleaned = []
        for t in texts:
            cleaned.append(t)

        # Extract bullet candidates with patterns + simple sentence splitting
        bullets: List[str] = []
        joined = " ".join(cleaned)

        # Pull “fact-like” fragments using regex patterns
        for pat in self.context_patterns:
            m = re.search(pat, joined, re.IGNORECASE)
            if m:
                frag = m.group(0).strip()
                frag = self._trim_context_fragment(frag)
                if frag and frag not in bullets:
                    bullets.append(frag)

        # Also pick a couple of the most “informative” recent utterances
        # (longer, non-trivial, not just name)
        informative = []
        for t in cleaned[-8:]:
            tl = t.lower()
            if len(t.strip()) < 12:
                continue
            if any(x in tl for x in ["my name is", "i'm", "i am", "this is", "call me", "they call me"]) and len(t.split()) <= 4:
                continue
            informative.append(t.strip())

        # Add up to 2 of those, newest-first
        for t in reversed(informative):
            if len(bullets) >= 4:
                break
            frag = self._trim_context_fragment(t)
            if frag and frag not in bullets:
                bullets.append(frag)

        # Limit bullets to top 4
        bullets = bullets[:4]

        # Context text for meta["notes"] (short)
        context_text = "; ".join(bullets) if bullets else None
        return context_text, bullets

    def _trim_context_fragment(self, s: str) -> str:
        """Trim and normalize a context fragment for storage."""
        s = s.strip().strip('"').strip("'")
        s = re.sub(r"\s+", " ", s)

        # Avoid super long fragments
        if len(s) > 160:
            s = s[:157].rstrip() + "..."

        return s

    # ----------------------------
    # Enrollment
    # ----------------------------
    def enroll_from_conversation(
        self,
        name: str,
        relationship: Optional[str],
        unknown_face_id: Optional[int] = None,
        context: Optional[str] = None,
        context_bullets: Optional[str] = None,
    ) -> bool:
        """
        Enroll a face using conversation-extracted information.

        If unknown_face_id is None, uses the most recent unknown face.

        CHANGED:
        - relationship can be None (we'll try to infer from buffer)
        - saves context + bullet summary into meta notes
        """
        # If relationship/context not provided, attempt to use last_identity snapshot / buffer
        if not relationship:
            relationship = self.last_identity.get("relationship") or self._infer_relationship_from_buffer()

        if not context and not context_bullets:
            ctx_text, bullets = self._extract_context_from_buffer(focus_window_seconds=35.0)
            context = ctx_text
            if bullets:
                context_bullets = "\n".join([f"- {b}" for b in bullets])

        if not relationship:
            relationship = "Known person"  # safe fallback

        # Get the face to enroll
        if unknown_face_id is not None:
            if unknown_face_id not in self.unknown_faces:
                print(f"❌ Unknown face ID {unknown_face_id} not found")
                return False
            unknown = self.unknown_faces[unknown_face_id]
            del self.unknown_faces[unknown_face_id]
        elif self.pending_enrollment:
            _, unknown = self.pending_enrollment
            self.pending_enrollment = None
        elif len(self.unknown_faces) > 0:
            # Use most recently seen unknown face
            face_id = max(self.unknown_faces.keys(), key=lambda fid: self.unknown_faces[fid].last_seen)
            unknown = self.unknown_faces[face_id]
            del self.unknown_faces[face_id]
        else:
            print("❌ No unknown faces to enroll")
            return False

        # Save photo
        safe_name = name.replace("/", "_").replace("\\", "_")
        photo_path = self.photos_dir / f"{safe_name}.jpg"
        x1, y1, x2, y2 = unknown.bbox
        face_crop = unknown.best_frame[y1:y2, x1:x2]

        if face_crop.size > 0:
            cv2.imwrite(str(photo_path), face_crop)
            print(f"📸 Saved photo: {photo_path}")

        # Save embedding (avoid duplicates by exact name match)
        embs_path = self.face_db_dir / "embeddings.npz"
        if embs_path.exists():
            data = np.load(embs_path, allow_pickle=True)
            names = list(data['names'])
            embs = data['embs']

            # If name already exists, overwrite its embedding (keeps DB clean)
            if name in names:
                idxs = [i for i, n in enumerate(names) if n == name]
                # overwrite first occurrence; if duplicates exist, remove extras
                keep = []
                for i, n in enumerate(names):
                    if n != name:
                        keep.append(i)
                # keep one slot for this name, append updated embedding at end
                new_names = [names[i] for i in keep] + [name]
                new_embs = embs[keep] if len(keep) > 0 else np.zeros((0, embs.shape[1]), dtype=embs.dtype)
                new_embs = np.vstack([new_embs, unknown.embedding.reshape(1, -1)])
                np.savez(embs_path, names=np.array(new_names, dtype=object), embs=new_embs)
            else:
                names.append(name)
                embs = np.vstack([embs, unknown.embedding.reshape(1, -1)])
                np.savez(embs_path, names=np.array(names, dtype=object), embs=embs)
        else:
            names = [name]
            embs = unknown.embedding.reshape(1, -1)
            np.savez(embs_path, names=np.array(names, dtype=object), embs=embs)

        # Save metadata
        meta_path = self.face_db_dir / "meta.json"
        if meta_path.exists():
            with open(meta_path) as f:
                meta = json.load(f)
        else:
            meta = {}

        # Build notes with context bullets if available
        notes_parts = ["Auto-enrolled from conversation"]
        if context:
            notes_parts.append(f"Context: {context}")
        if context_bullets:
            notes_parts.append("Conversation summary:\n" + context_bullets)

        meta[name] = {
            "relationship": relationship,
            "notes": "\n".join(notes_parts),
            "updated_at": datetime.now().timestamp(),
            "photo": f"photos/{safe_name}.jpg",
            "source": "auto_conversation"
        }

        with open(meta_path, "w") as f:
            json.dump(meta, f, indent=2)

        print(f"\n✅ Successfully enrolled {name} ({relationship})")
        if context_bullets:
            print("📝 Saved conversation summary:")
            for line in context_bullets.splitlines():
                print(f"   {line}")

        if self.tts_callback:
            self.tts_callback(f"Got it! I'll remember {name}.")

        return True

    def _infer_relationship_from_buffer(self) -> Optional[str]:
        """Try to infer relationship from recent conversation (buffer-wide)."""
        now = time.time()
        recent = [(t, ts) for (t, ts) in self.conversation_buffer if now - ts <= 60.0]
        joined = " ".join([t for (t, _) in recent]).strip()
        if not joined:
            return None
        return self._extract_relationship(joined)

    def get_active_unknown_count(self) -> int:
        """Get number of unknown faces currently being tracked."""
        return len(self.unknown_faces)

    def get_last_identity_snapshot(self) -> Dict[str, Optional[str]]:
        """
        Convenience for your orchestrator:
        returns last detected name/relationship/context extracted from speech.
        """
        return dict(self.last_identity)
