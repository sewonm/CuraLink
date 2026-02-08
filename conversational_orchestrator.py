"""
Conversational Orchestrator for Kira Voice Assistant

Uses OpenAI for natural conversation while routing to specific scenarios
(Scenarios 1-5) as function calls when appropriate.

Adds:
- Face enrollment flow: gather name + relationship + short context summary
"""

import os
import logging
from typing import Optional, Dict, List, Callable, Any
from collections import deque

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv not required, can use system environment variables

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("OpenAI not available. Install with: pip install openai")


class ConversationalOrchestrator:
    """
    Natural conversation orchestrator using OpenAI.

    Routes to scenarios as function calls:
    - Scenario 1: describe_environment() - "What am I looking at?"
    - Scenario 2: identify_person() - "Who is this?"
    - Scenario 4: get_location() - "Where am I?"
    - Scenario 5: provide_comfort() - "I'm scared/confused"

    NEW:
    - Face enrollment: enroll_person(name, relationship, context)
    - Enrollment status: get_enrollment_status()
    """

    SYSTEM_PROMPT = """You are Kira, a compassionate AI assistant helping a person with Alzheimer's disease.

Your primary goals:
1. Provide emotional support and comfort
2. Help orient the person to their environment
3. Identify people and objects around them
4. Answer questions about their location
5. Guide them home safely if they are lost
6. Be patient, warm, and reassuring

When the user asks questions or seems confused, use the available functions to help them:
- describe_environment: When they ask what's around them or what they're looking at
- identify_person: When they ask who someone is or want to know about a person
- get_location: When they ask where they are or seem disoriented
- provide_comfort: When they express fear, confusion, or distress
- start_navigation_home: When they say they are lost, want to go home, or need help getting back
- get_navigation_status: When navigation is active, check progress and provide next instruction

IMPORTANT COMFORT BEHAVIOR:
When provide_comfort returns "[VOICE_MESSAGE_PLAYED]", this means a family voice recording has already been played.
In this case, you must respond with EXACTLY: "[VOICE_MESSAGE_PLAYED]" and nothing else.
Do not add any text, commentary, or explanation - the marker tells the system to skip text-to-speech entirely.

NEW FACE ENROLLMENT BEHAVIOR:
If the system does not recognize someone and the user provides a name or identity info, you should:
1) Ask for their relationship (if missing)
2) Ask for one short helpful detail (if missing), like: "Why are they here?" or "Anything important to remember?"
3) Call enroll_person with name, relationship, and a short context summary.

Keep responses short, warm, and clear. Use simple language. Always be supportive."""

    FUNCTIONS = [
        {
            "name": "describe_environment",
            "description": "Describe what's visible in the current environment using the camera. Use this when the user asks 'What am I looking at?', 'What's around me?', 'Describe the room', etc.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        },
        {
            "name": "identify_person",
            "description": "Identify a person visible in the camera view. Use when the user asks 'Who is this?', 'Who is that person?', 'Do I know them?', etc.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        },
        {
            "name": "get_location",
            "description": "Tell the user where they are based on visual cues. Use when they ask 'Where am I?', 'Am I home?', 'Where is this?', etc.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        },
        {
            "name": "provide_comfort",
            "description": "Provide emotional comfort, reassurance, and support. Use when the user expresses fear, confusion, anxiety, or distress.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        },

        # -----------------------------
        # Navigation functions
        # -----------------------------
        {
            "name": "start_navigation_home",
            "description": "Start turn-by-turn navigation to guide the user back home. Use when they say 'I'm lost', 'Take me home', 'I want to go back', 'Help me get home', or express being confused about their location.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        },
        {
            "name": "get_navigation_status",
            "description": "Get current navigation instruction and progress. Use this repeatedly during active navigation to provide the next turn-by-turn directions.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        },
        {
            "name": "stop_navigation",
            "description": "Stop active navigation. Use when user says 'stop navigation', 'cancel', or has arrived at destination.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        },

        # -----------------------------
        # NEW: face enrollment functions
        # -----------------------------
        {
            "name": "get_enrollment_status",
            "description": "Check if there's an unknown person currently visible or pending enrollment, and return what info is missing (name, relationship, context).",
            "parameters": {"type": "object", "properties": {}, "required": []}
        },
        {
            "name": "enroll_person",
            "description": "Enroll a new person's face into the face database using name + relationship + a short context summary.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Person's name"},
                    "relationship": {"type": "string", "description": "Relationship to the user (e.g., granddaughter, neighbor, caregiver)"},
                    "context": {"type": "string", "description": "Short helpful summary about the person / why they are here"}
                },
                "required": ["name", "relationship", "context"]
            }
        }
    ]

    def __init__(
        self,
        on_describe_environment: Optional[Callable[[], str]] = None,
        on_identify_person: Optional[Callable[[], str]] = None,
        on_get_location: Optional[Callable[[], str]] = None,
        on_provide_comfort: Optional[Callable[[], str]] = None,

        # Navigation callbacks
        on_start_navigation_home: Optional[Callable[[], str]] = None,
        on_get_navigation_status: Optional[Callable[[], str]] = None,
        on_stop_navigation: Optional[Callable[[], str]] = None,

        # NEW callbacks for enrollment
        on_get_enrollment_status: Optional[Callable[[], str]] = None,
        on_enroll_person: Optional[Callable[[str, str, str], str]] = None,

        max_history: int = 10
    ):
        if not OPENAI_AVAILABLE:
            raise RuntimeError("OpenAI library not available")

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY environment variable not set")

        self.client = OpenAI(api_key=api_key)
        self.conversation_history: deque = deque(maxlen=max_history)

        self.callbacks = {
            "describe_environment": on_describe_environment,
            "identify_person": on_identify_person,
            "get_location": on_get_location,
            "provide_comfort": on_provide_comfort,

            # Navigation
            "start_navigation_home": on_start_navigation_home,
            "get_navigation_status": on_get_navigation_status,
            "stop_navigation": on_stop_navigation,

            # NEW
            "get_enrollment_status": on_get_enrollment_status,
            "enroll_person": on_enroll_person,
        }

        self.conversation_history.append({
            "role": "system",
            "content": self.SYSTEM_PROMPT
        })

        logger.info("Conversational orchestrator initialized")

    def process_user_input(self, user_text: str) -> str:
        print(f"\n💬 User: {user_text}")

        self.conversation_history.append({
            "role": "user",
            "content": user_text
        })

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=list(self.conversation_history),
                functions=self.FUNCTIONS,
                function_call="auto",
                temperature=0.7,
                max_tokens=180
            )

            message = response.choices[0].message

            if message.function_call:
                function_name = message.function_call.name
                args = {}
                try:
                    if message.function_call.arguments:
                        args = __import__("json").loads(message.function_call.arguments)
                except Exception:
                    args = {}

                print(f"🔧 DEBUG: OpenAI called function: {function_name} args={args}")

                function_result = self._execute_function(function_name, args)

                # Add function call + result into history
                self.conversation_history.append({
                    "role": "assistant",
                    "content": None,
                    "function_call": {
                        "name": function_name,
                        "arguments": message.function_call.arguments or "{}"
                    }
                })
                self.conversation_history.append({
                    "role": "function",
                    "name": function_name,
                    "content": function_result
                })

                # Second pass to produce final user-facing response
                second_response = self.client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=list(self.conversation_history),
                    temperature=0.7,
                    max_tokens=180
                )
                final_message = second_response.choices[0].message.content

            else:
                final_message = message.content

            if final_message:
                self.conversation_history.append({
                    "role": "assistant",
                    "content": final_message
                })

            print(f"🤖 Kira: {final_message}")
            return final_message

        except Exception as e:
            logger.error(f"Error in conversation: {e}")
            return "I'm having trouble understanding right now. Could you repeat that?"

    def _execute_function(self, function_name: str, args: Dict[str, Any]) -> str:
        callback = self.callbacks.get(function_name)
        if not callback:
            logger.warning(f"No callback registered for function: {function_name}")
            return "I can't do that right now."

        try:
            print(f"🎯 Executing: {function_name}")

            # enroll_person takes args
            if function_name == "enroll_person":
                name = (args.get("name") or "").strip()
                relationship = (args.get("relationship") or "").strip()
                context = (args.get("context") or "").strip()
                if not name or not relationship or not context:
                    return "Missing enrollment info (need name, relationship, context)."
                result = callback(name, relationship, context)
            else:
                # all other callbacks are no-arg
                result = callback()

            print(f"✅ Result: {result[:120]}..." if isinstance(result, str) and len(result) > 120 else f"✅ Result: {result}")
            return result if isinstance(result, str) else str(result)

        except Exception as e:
            logger.error(f"Error executing {function_name}: {e}")
            return f"I had trouble with that. Error: {str(e)}"

    def reset_conversation(self):
        system_prompt = self.conversation_history[0]
        self.conversation_history.clear()
        self.conversation_history.append(system_prompt)
        logger.info("Conversation history reset")

    def get_conversation_summary(self) -> List[Dict]:
        return list(self.conversation_history)
