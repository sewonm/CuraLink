"""
Routine management module for Scenario 3.

Handles:
- Adaptive routines (extracted from conversation)
- Manual routines (caregiver-entered)
- Routine scheduling and reminders
"""

import json
import time
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum
from dataclasses import dataclass, asdict
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RoutineStatus(str, Enum):
    PENDING = "pending"      # Waiting for caregiver approval
    APPROVED = "approved"    # Approved and active
    REJECTED = "rejected"    # Rejected by caregiver
    COMPLETED = "completed"  # One-time routine completed
    DISABLED = "disabled"    # Temporarily disabled


class RoutineFrequency(str, Enum):
    ONCE = "once"           # One-time
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    CUSTOM = "custom"       # Custom schedule (cron-like)


class RoutineSource(str, Enum):
    CONVERSATION = "conversation"  # Extracted from conversation
    MANUAL = "manual"              # Manually entered by caregiver


@dataclass
class Routine:
    """Routine representation."""
    id: str
    user_id: str
    task: str
    frequency: RoutineFrequency
    time_of_day: str  # "morning", "afternoon", "evening", or "HH:MM"
    status: RoutineStatus
    source: RoutineSource

    # Optional fields
    original_text: Optional[str] = None  # For conversation-based
    notes: Optional[str] = None
    created_at: float = 0.0
    approved_at: Optional[float] = None
    approved_by: Optional[str] = None
    last_reminded_at: Optional[float] = None

    def __post_init__(self):
        if self.created_at == 0.0:
            self.created_at = time.time()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Routine':
        """Create from dictionary."""
        # Handle enum conversions
        if isinstance(data.get('frequency'), str):
            data['frequency'] = RoutineFrequency(data['frequency'])
        if isinstance(data.get('status'), str):
            data['status'] = RoutineStatus(data['status'])
        if isinstance(data.get('source'), str):
            data['source'] = RoutineSource(data['source'])
        return cls(**data)


class RoutineDatabase:
    """Simple JSON-based routine storage."""

    def __init__(self, db_path: str = "routine_db/routines.json"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(exist_ok=True)
        self.routines: Dict[str, Routine] = {}
        self._load()

    def _load(self):
        """Load routines from disk."""
        if self.db_path.exists():
            try:
                with open(self.db_path, 'r') as f:
                    data = json.load(f)
                    self.routines = {
                        rid: Routine.from_dict(r) for rid, r in data.items()
                    }
                logger.info(f"Loaded {len(self.routines)} routines from {self.db_path}")
            except Exception as e:
                logger.error(f"Failed to load routines: {e}")
                self.routines = {}

    def _save(self):
        """Save routines to disk."""
        try:
            with open(self.db_path, 'w') as f:
                data = {rid: r.to_dict() for rid, r in self.routines.items()}
                json.dump(data, f, indent=2)
            logger.debug(f"Saved {len(self.routines)} routines to {self.db_path}")
        except Exception as e:
            logger.error(f"Failed to save routines: {e}")

    def add_routine(self, routine: Routine) -> str:
        """Add a routine."""
        self.routines[routine.id] = routine
        self._save()
        logger.info(f"Added routine: {routine.id} - {routine.task}")
        return routine.id

    def get_routine(self, routine_id: str) -> Optional[Routine]:
        """Get a routine by ID."""
        return self.routines.get(routine_id)

    def get_all_routines(self, user_id: Optional[str] = None, status: Optional[RoutineStatus] = None) -> List[Routine]:
        """Get all routines, optionally filtered."""
        results = list(self.routines.values())

        if user_id:
            results = [r for r in results if r.user_id == user_id]
        if status:
            results = [r for r in results if r.status == status]

        return results

    def update_routine(self, routine_id: str, **updates):
        """Update a routine."""
        if routine_id in self.routines:
            routine = self.routines[routine_id]
            for key, value in updates.items():
                if hasattr(routine, key):
                    setattr(routine, key, value)
            self._save()
            logger.info(f"Updated routine: {routine_id}")
        else:
            logger.warning(f"Routine not found: {routine_id}")

    def delete_routine(self, routine_id: str):
        """Delete a routine."""
        if routine_id in self.routines:
            del self.routines[routine_id]
            self._save()
            logger.info(f"Deleted routine: {routine_id}")


class RoutineManager:
    """
    High-level routine management.

    Handles:
    - Creating routines from conversation
    - Manual routine entry
    - Approval workflow
    - Scheduling and reminders
    """

    def __init__(self, db: Optional[RoutineDatabase] = None):
        self.db = db or RoutineDatabase()

    def create_adaptive_routine(
        self,
        user_id: str,
        task: str,
        frequency: str,
        time_of_day: str,
        original_text: str,
        notes: Optional[str] = None
    ) -> Routine:
        """
        Create adaptive routine from conversation.

        Status is PENDING by default (needs caregiver approval).
        """
        routine_id = f"routine_{uuid.uuid4().hex[:12]}"

        routine = Routine(
            id=routine_id,
            user_id=user_id,
            task=task,
            frequency=RoutineFrequency(frequency.lower()),
            time_of_day=time_of_day.lower(),
            status=RoutineStatus.PENDING,
            source=RoutineSource.CONVERSATION,
            original_text=original_text,
            notes=notes
        )

        self.db.add_routine(routine)
        logger.info(f"Created adaptive routine (PENDING approval): {task}")
        return routine

    def create_manual_routine(
        self,
        user_id: str,
        task: str,
        frequency: str,
        time_of_day: str,
        caregiver_id: str,
        notes: Optional[str] = None
    ) -> Routine:
        """
        Create manual routine (caregiver-entered).

        Status is APPROVED by default (no approval needed).
        """
        routine_id = f"routine_{uuid.uuid4().hex[:12]}"

        routine = Routine(
            id=routine_id,
            user_id=user_id,
            task=task,
            frequency=RoutineFrequency(frequency.lower()),
            time_of_day=time_of_day.lower(),
            status=RoutineStatus.APPROVED,  # Auto-approved
            source=RoutineSource.MANUAL,
            notes=notes,
            approved_at=time.time(),
            approved_by=caregiver_id
        )

        self.db.add_routine(routine)
        logger.info(f"Created manual routine (auto-approved): {task}")
        return routine

    def approve_routine(self, routine_id: str, caregiver_id: str) -> bool:
        """Approve a pending routine."""
        routine = self.db.get_routine(routine_id)

        if not routine:
            logger.warning(f"Routine not found: {routine_id}")
            return False

        if routine.status != RoutineStatus.PENDING:
            logger.warning(f"Routine not pending: {routine_id} (status: {routine.status})")
            return False

        self.db.update_routine(
            routine_id,
            status=RoutineStatus.APPROVED,
            approved_at=time.time(),
            approved_by=caregiver_id
        )

        logger.info(f"Approved routine: {routine.task} by {caregiver_id}")
        return True

    def reject_routine(self, routine_id: str, caregiver_id: str) -> bool:
        """Reject a pending routine."""
        routine = self.db.get_routine(routine_id)

        if not routine:
            logger.warning(f"Routine not found: {routine_id}")
            return False

        self.db.update_routine(
            routine_id,
            status=RoutineStatus.REJECTED,
            approved_by=caregiver_id
        )

        logger.info(f"Rejected routine: {routine.task} by {caregiver_id}")
        return True

    def get_pending_routines(self, user_id: Optional[str] = None) -> List[Routine]:
        """Get all routines pending approval."""
        return self.db.get_all_routines(user_id=user_id, status=RoutineStatus.PENDING)

    def get_active_routines(self, user_id: Optional[str] = None) -> List[Routine]:
        """Get all active (approved) routines."""
        return self.db.get_all_routines(user_id=user_id, status=RoutineStatus.APPROVED)

    def get_due_routines(self, user_id: Optional[str] = None) -> List[Routine]:
        """
        Get routines that are due for reminder.

        Checks current time against routine schedule.
        """
        now = datetime.now()
        current_hour = now.hour
        current_minute = now.minute
        current_time_str = f"{current_hour:02d}:{current_minute:02d}"

        # Determine time of day
        if 5 <= current_hour < 12:
            current_period = "morning"
        elif 12 <= current_hour < 17:
            current_period = "afternoon"
        elif 17 <= current_hour < 21:
            current_period = "evening"
        else:
            current_period = "night"

        active_routines = self.get_active_routines(user_id=user_id)
        due_routines = []

        for routine in active_routines:
            # Check if already reminded recently (within last hour)
            if routine.last_reminded_at:
                time_since_last = time.time() - routine.last_reminded_at
                if time_since_last < 3600:  # 1 hour cooldown
                    continue

            # Check if time matches
            is_due = False

            if ":" in routine.time_of_day:
                # Specific time (e.g., "08:00", "20:00")
                routine_time = routine.time_of_day
                # Allow 5-minute window
                if routine_time == current_time_str:
                    is_due = True
            else:
                # Period-based (e.g., "morning", "evening")
                if routine.time_of_day == current_period:
                    # Only trigger at start of period (first 15 minutes)
                    period_starts = {
                        "morning": 5,
                        "afternoon": 12,
                        "evening": 17,
                        "night": 21
                    }
                    period_start = period_starts.get(current_period, 0)
                    if current_hour == period_start and current_minute < 15:
                        is_due = True

            if is_due:
                due_routines.append(routine)

        return due_routines

    def mark_reminded(self, routine_id: str):
        """Mark routine as reminded."""
        self.db.update_routine(routine_id, last_reminded_at=time.time())


def format_routine_for_caregiver_ui(routine: Routine) -> Dict[str, Any]:
    """
    Format routine for caregiver UI display.

    Returns structured data suitable for web UI.
    """
    return {
        "id": routine.id,
        "task": routine.task,
        "frequency": routine.frequency.value,
        "time_of_day": routine.time_of_day,
        "status": routine.status.value,
        "source": routine.source.value,
        "original_text": routine.original_text,
        "notes": routine.notes,
        "created_at": datetime.fromtimestamp(routine.created_at).isoformat(),
        "approved_at": datetime.fromtimestamp(routine.approved_at).isoformat() if routine.approved_at else None,
        "approved_by": routine.approved_by,
        "last_reminded_at": datetime.fromtimestamp(routine.last_reminded_at).isoformat() if routine.last_reminded_at else None,
    }


def test_routine_system():
    """Test routine creation and management."""
    print("\n" + "="*60)
    print("Routine System Test")
    print("="*60 + "\n")

    # Create manager
    manager = RoutineManager()
    user_id = "user_123"
    caregiver_id = "caregiver_456"

    # Test 1: Create adaptive routine (from conversation)
    print("Test 1: Adaptive Routine (from conversation)")
    print("-" * 40)
    adaptive = manager.create_adaptive_routine(
        user_id=user_id,
        task="Water the plants",
        frequency="daily",
        time_of_day="morning",
        original_text="Don't forget, you water the plants every morning.",
        notes="Extracted from conversation with family member"
    )
    print(f"Created: {adaptive.task}")
    print(f"Status: {adaptive.status} (needs approval)\n")

    # Test 2: Create manual routine
    print("Test 2: Manual Routine (caregiver-entered)")
    print("-" * 40)
    manual = manager.create_manual_routine(
        user_id=user_id,
        task="Take evening medication",
        frequency="daily",
        time_of_day="20:00",
        caregiver_id=caregiver_id,
        notes="Prescribed by Dr. Smith"
    )
    print(f"Created: {manual.task}")
    print(f"Status: {manual.status} (auto-approved)\n")

    # Test 3: Get pending routines (for caregiver UI)
    print("Test 3: Pending Routines (for approval)")
    print("-" * 40)
    pending = manager.get_pending_routines(user_id=user_id)
    print(f"Found {len(pending)} pending routine(s):")
    for r in pending:
        print(f"  - {r.task} ({r.time_of_day})")
        print(f"    Original: \"{r.original_text}\"")
    print()

    # Test 4: Approve adaptive routine
    print("Test 4: Approve Adaptive Routine")
    print("-" * 40)
    success = manager.approve_routine(adaptive.id, caregiver_id)
    print(f"Approval: {'✓ Success' if success else '✗ Failed'}")
    print(f"New status: {manager.db.get_routine(adaptive.id).status}\n")

    # Test 5: Get active routines
    print("Test 5: Active Routines")
    print("-" * 40)
    active = manager.get_active_routines(user_id=user_id)
    print(f"Found {len(active)} active routine(s):")
    for r in active:
        print(f"  - {r.task} ({r.time_of_day}) - {r.source.value}")
    print()

    # Test 6: Format for UI
    print("Test 6: Format for Caregiver UI")
    print("-" * 40)
    ui_data = [format_routine_for_caregiver_ui(r) for r in active]
    print(json.dumps(ui_data, indent=2))
    print()

    print("="*60)
    print("Test Complete!")
    print("="*60 + "\n")


if __name__ == "__main__":
    test_routine_system()
