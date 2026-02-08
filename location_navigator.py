"""
Location Navigation Module for Alzheimer's Assistant.

Uses OpenRouteService API (FREE) for turn-by-turn navigation to guide users home.
Supports continuous navigation mode until user reaches destination.

OpenRouteService provides 2,500 free requests/day - no credit card required!
Sign up at: https://openrouteservice.org/dev/#/signup
"""

import openrouteservice
import os
import json
import time
import subprocess
import platform
from pathlib import Path
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass
from datetime import datetime
import requests


@dataclass
class Location:
    """GPS coordinates."""
    latitude: float
    longitude: float
    timestamp: float = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = time.time()

    def to_dict(self):
        return {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "timestamp": self.timestamp
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            latitude=data["latitude"],
            longitude=data["longitude"],
            timestamp=data.get("timestamp", time.time())
        )

    def distance_to(self, other: 'Location') -> float:
        """Calculate distance in meters using Haversine formula."""
        from math import radians, sin, cos, sqrt, atan2

        R = 6371000  # Earth radius in meters

        lat1, lon1 = radians(self.latitude), radians(self.longitude)
        lat2, lon2 = radians(other.latitude), radians(other.longitude)

        dlat = lat2 - lat1
        dlon = lon2 - lon1

        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))

        return R * c


@dataclass
class NavigationStep:
    """Single navigation instruction."""
    instruction: str  # Instruction text from OpenRouteService
    distance: float  # Distance in meters
    duration: float  # Duration in seconds
    start_location: Location
    end_location: Location
    maneuver: Optional[str] = None  # e.g., "turn-left", "turn-right"

    def get_clean_instruction(self) -> str:
        """Get instruction text (already clean from ORS)."""
        return self.instruction

    def to_speech(self) -> str:
        """Convert to natural speech."""
        clean = self.get_clean_instruction()

        # Simplify for speech
        if self.distance < 50:
            distance_text = "immediately"
        elif self.distance < 100:
            distance_text = f"in {int(self.distance)} meters"
        elif self.distance < 1000:
            distance_text = f"in {int(self.distance/100)*100} meters"
        else:
            distance_text = f"in {self.distance/1000:.1f} kilometers"

        return f"{distance_text}, {clean}"


class LocationNavigator:
    """Manages location tracking and navigation using OpenRouteService."""

    def __init__(self, config_dir: str = "location_config"):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(exist_ok=True)

        self.config_file = self.config_dir / "location.json"
        self.history_file = self.config_dir / "location_history.json"

        # Load OpenRouteService API key
        self.api_key = os.getenv("OPENROUTESERVICE_KEY")
        if not self.api_key:
            print("⚠️ WARNING: OPENROUTESERVICE_KEY not set in environment")
            print("   Set it in .env file or export OPENROUTESERVICE_KEY=your_key")
            print("   Get free key at: https://openrouteservice.org/dev/#/signup")
            self.ors = None
        else:
            try:
                self.ors = openrouteservice.Client(key=self.api_key)
                print("✓ OpenRouteService client initialized")
            except Exception as e:
                print(f"❌ Failed to initialize OpenRouteService: {e}")
                self.ors = None

        # Load saved locations
        self.home_location: Optional[Location] = None
        self.current_location: Optional[Location] = None
        self.load_config()

        # Navigation state
        self.navigation_active = False
        self.current_route: Optional[Dict] = None
        self.current_step_index = 0
        self.steps: List[NavigationStep] = []

        # Arrival threshold (meters)
        self.ARRIVAL_THRESHOLD = 20  # Within 20 meters = arrived
        self.STEP_THRESHOLD = 15  # Within 15 meters = move to next step

    def load_config(self):
        """Load saved locations."""
        if self.config_file.exists():
            with open(self.config_file, 'r') as f:
                config = json.load(f)
                if "home_location" in config and config["home_location"] is not None:
                    self.home_location = Location.from_dict(config["home_location"])
                if "current_location" in config and config["current_location"] is not None:
                    self.current_location = Location.from_dict(config["current_location"])

    def save_config(self):
        """Save locations."""
        config = {}
        if self.home_location:
            config["home_location"] = self.home_location.to_dict()
        if self.current_location:
            config["current_location"] = self.current_location.to_dict()

        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)

    def set_home_location(self, latitude: float, longitude: float):
        """Set home location."""
        self.home_location = Location(latitude=latitude, longitude=longitude)
        self.save_config()
        print(f"🏠 Home location set: {latitude}, {longitude}")

    def set_home_from_address(self, address: str) -> bool:
        """Set home location from address string using OpenRouteService geocoding."""
        if not self.ors:
            print("❌ OpenRouteService not configured")
            return False

        try:
            # Geocode address using OpenRouteService
            result = self.ors.pelias_search(text=address, size=1)

            if not result or 'features' not in result or len(result['features']) == 0:
                print(f"❌ Could not find address: {address}")
                return False

            # Extract coordinates (ORS returns [lon, lat])
            coords = result['features'][0]['geometry']['coordinates']
            longitude, latitude = coords[0], coords[1]

            self.set_home_location(latitude, longitude)

            # Get formatted address
            formatted_address = result['features'][0]['properties'].get('label', address)
            print(f"✅ Home set to: {formatted_address}")
            return True

        except Exception as e:
            print(f"❌ Error setting home address: {e}")
            import traceback
            traceback.print_exc()
            return False

    def update_current_location(self, latitude: float, longitude: float):
        """Update current location."""
        self.current_location = Location(latitude=latitude, longitude=longitude)
        self.save_config()
        self._save_location_history(self.current_location)

    def _save_location_history(self, location: Location):
        """Save location to history for tracking."""
        history = []
        if self.history_file.exists():
            with open(self.history_file, 'r') as f:
                history = json.load(f)

        history.append(location.to_dict())

        # Keep only last 1000 locations
        if len(history) > 1000:
            history = history[-1000:]

        with open(self.history_file, 'w') as f:
            json.dump(history, f)

    def get_current_location_from_ip(self) -> Optional[Location]:
        """Get approximate location from IP (fallback method)."""
        try:
            response = requests.get('https://ipapi.co/json/', timeout=5)
            if response.status_code == 200:
                data = response.json()
                lat = data.get('latitude')
                lon = data.get('longitude')
                if lat and lon:
                    return Location(latitude=lat, longitude=lon)
        except Exception as e:
            print(f"⚠️ Could not get location from IP: {e}")
        return None

    def is_lost(self, threshold_meters: float = 100) -> bool:
        """Check if user is far from home (potentially lost)."""
        if not self.home_location or not self.current_location:
            return False

        distance = self.current_location.distance_to(self.home_location)
        return distance > threshold_meters

    def get_distance_to_home(self) -> Optional[float]:
        """Get distance to home in meters."""
        if not self.home_location or not self.current_location:
            return None
        return self.current_location.distance_to(self.home_location)

    def start_navigation_home(self) -> bool:
        """Start navigation to home using OpenRouteService."""
        if not self.home_location:
            print("❌ Home location not set")
            return False

        if not self.current_location:
            print("❌ Current location not available")
            return False

        if not self.ors:
            print("❌ OpenRouteService not configured")
            return False

        try:
            # Get directions (ORS uses [lon, lat] order!)
            start_coords = [self.current_location.longitude, self.current_location.latitude]
            end_coords = [self.home_location.longitude, self.home_location.latitude]

            print(f"🗺️ Getting directions from {start_coords} to {end_coords}")

            # Request walking directions
            route = self.ors.directions(
                coordinates=[start_coords, end_coords],
                profile='foot-walking',  # Walking profile
                format='geojson',
                instructions=True,
                geometry=True,
                elevation=False
            )

            if not route or 'features' not in route or len(route['features']) == 0:
                print("❌ No route found")
                return False

            # Parse route
            self.current_route = route
            self.current_step_index = 0

            # Extract steps from ORS response
            feature = route['features'][0]
            segments = feature['properties']['segments']

            self.steps = []
            for segment in segments:
                for step in segment['steps']:
                    # Parse instruction
                    instruction = step['instruction']
                    distance = step['distance']  # meters
                    duration = step['duration']  # seconds

                    # Get step coordinates
                    way_points = step['way_points']
                    start_idx = way_points[0]
                    end_idx = way_points[1]

                    # Get coordinates from geometry
                    coords = feature['geometry']['coordinates']
                    start_coord = coords[start_idx]  # [lon, lat]
                    end_coord = coords[end_idx]

                    nav_step = NavigationStep(
                        instruction=instruction,
                        distance=distance,
                        duration=duration,
                        start_location=Location(
                            latitude=start_coord[1],
                            longitude=start_coord[0]
                        ),
                        end_location=Location(
                            latitude=end_coord[1],
                            longitude=end_coord[0]
                        ),
                        maneuver=step.get('type')
                    )
                    self.steps.append(nav_step)

            self.navigation_active = True

            # Get total distance and duration
            total_distance = feature['properties']['summary']['distance']  # meters
            total_duration = feature['properties']['summary']['duration']  # seconds

            # Format for display
            distance_text = f"{total_distance:.0f}m" if total_distance < 1000 else f"{total_distance/1000:.1f}km"
            duration_text = f"{int(total_duration/60)} min"

            print(f"✅ Navigation started: {distance_text}, {duration_text}")
            print(f"   Total steps: {len(self.steps)}")

            return True

        except Exception as e:
            print(f"❌ Error starting navigation: {e}")
            import traceback
            traceback.print_exc()
            return False

    def get_current_instruction(self) -> Optional[NavigationStep]:
        """Get current navigation instruction."""
        if not self.navigation_active or not self.steps:
            return None

        if self.current_step_index >= len(self.steps):
            return None

        return self.steps[self.current_step_index]

    def advance_to_next_step(self):
        """Move to next navigation step."""
        if self.current_step_index < len(self.steps) - 1:
            self.current_step_index += 1
            print(f"➡️ Advanced to step {self.current_step_index + 1}/{len(self.steps)}")

    def check_navigation_progress(self) -> Dict:
        """
        Check navigation progress based on current location.
        Returns dict with status and instructions.
        """
        if not self.navigation_active:
            return {"active": False}

        if not self.current_location:
            return {"active": True, "status": "waiting_for_location"}

        # Check if arrived at home
        distance_to_home = self.get_distance_to_home()
        if distance_to_home and distance_to_home < self.ARRIVAL_THRESHOLD:
            self.stop_navigation()
            return {
                "active": False,
                "status": "arrived",
                "message": "You have arrived home!"
            }

        # Check if need to advance to next step
        current_step = self.get_current_instruction()
        if current_step:
            distance_to_step_end = self.current_location.distance_to(current_step.end_location)

            if distance_to_step_end < self.STEP_THRESHOLD:
                self.advance_to_next_step()
                next_step = self.get_current_instruction()

                if next_step:
                    return {
                        "active": True,
                        "status": "continuing",
                        "instruction": next_step.to_speech(),
                        "step": self.current_step_index + 1,
                        "total_steps": len(self.steps),
                        "distance_remaining": distance_to_home
                    }
                else:
                    # Last step completed
                    return {
                        "active": True,
                        "status": "final_approach",
                        "instruction": f"You're almost there! Continue straight ahead for {int(distance_to_home)} meters.",
                        "distance_remaining": distance_to_home
                    }
            else:
                # Continue with current step
                return {
                    "active": True,
                    "status": "navigating",
                    "instruction": current_step.to_speech(),
                    "step": self.current_step_index + 1,
                    "total_steps": len(self.steps),
                    "distance_to_step": distance_to_step_end,
                    "distance_remaining": distance_to_home
                }

        return {"active": True, "status": "no_instructions"}

    def stop_navigation(self):
        """Stop navigation."""
        self.navigation_active = False
        self.current_route = None
        self.current_step_index = 0
        self.steps = []
        print("🛑 Navigation stopped")

    def get_navigation_summary(self) -> str:
        """Get human-readable navigation summary."""
        if not self.navigation_active:
            return "Navigation is not active"

        progress = self.check_navigation_progress()

        if progress["status"] == "arrived":
            return progress["message"]

        if "instruction" in progress:
            step_info = f"Step {progress['step']} of {progress['total_steps']}"
            dist_info = f"{int(progress['distance_remaining'])} meters to home"
            return f"{step_info}: {progress['instruction']}\n({dist_info})"

        return "Calculating route..."

    def speak_instruction(self, instruction: str):
        """
        Use system TTS to speak instruction.
        Works on macOS (say), Linux (espeak), Windows (PowerShell).
        """
        system = platform.system()

        try:
            if system == "Darwin":  # macOS
                # Use macOS 'say' command with natural voice
                subprocess.run(['say', '-v', 'Samantha', instruction], check=False)
            elif system == "Linux":
                # Use espeak on Linux
                subprocess.run(['espeak', instruction], check=False)
            elif system == "Windows":
                # Use PowerShell on Windows
                ps_command = f'Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak("{instruction}")'
                subprocess.run(['powershell', '-Command', ps_command], check=False)
        except Exception as e:
            print(f"⚠️ Could not speak instruction: {e}")

    def get_home_address(self) -> Optional[str]:
        """Get formatted address of home location using reverse geocoding."""
        if not self.home_location or not self.ors:
            return None

        try:
            # Reverse geocode (ORS uses [lon, lat] order!)
            result = self.ors.pelias_reverse(
                point=[self.home_location.longitude, self.home_location.latitude],
                size=1
            )

            if result and 'features' in result and len(result['features']) > 0:
                return result['features'][0]['properties'].get('label', None)
        except Exception as e:
            print(f"⚠️ Could not get home address: {e}")

        return None


# Singleton instance
_navigator_instance: Optional[LocationNavigator] = None


def get_navigator() -> LocationNavigator:
    """Get singleton navigator instance."""
    global _navigator_instance
    if _navigator_instance is None:
        _navigator_instance = LocationNavigator()
    return _navigator_instance


if __name__ == "__main__":
    # Test navigation
    nav = get_navigator()

    print("="*60)
    print("Location Navigator Test (OpenRouteService)")
    print("="*60)

    # Test with sample locations
    # Example: Set home to San Francisco City Hall
    home_lat, home_lon = 37.7794, -122.4193
    nav.set_home_location(home_lat, home_lon)

    # Simulate being 500m away
    current_lat, current_lon = 37.7840, -122.4200
    nav.update_current_location(current_lat, current_lon)

    print(f"\nHome: {home_lat}, {home_lon}")
    print(f"Current: {current_lat}, {current_lon}")
    print(f"Distance to home: {nav.get_distance_to_home():.0f}m")
    print(f"Lost? {nav.is_lost()}")

    # Start navigation
    if nav.start_navigation_home():
        print("\n" + "="*60)
        print("NAVIGATION STARTED")
        print("="*60)

        # Show first few steps
        for i in range(min(3, len(nav.steps))):
            step = nav.steps[i]
            print(f"\nStep {i+1}: {step.to_speech()}")
