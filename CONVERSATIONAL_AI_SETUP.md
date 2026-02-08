# Conversational AI Setup Guide

## Overview

The new conversational system uses **OpenAI GPT-4** for natural conversation while routing to your 5 scenarios as function calls. This provides:

- **Natural conversation flow** - Not just command-based, can chat naturally
- **Context awareness** - Remembers the conversation
- **Smart scenario routing** - Automatically knows when to use vision, face recognition, etc.
- **Follow-up questions** - Can clarify and continue discussion

## Architecture

```
User speaks "kira, what's around me?"
    ↓
Voice Recognition (STT)
    ↓
Conversational Orchestrator (OpenAI)
    ↓
Function Call Detection → describe_environment()
    ↓
Vision System → Scene description
    ↓
OpenAI synthesizes natural response
    ↓
TTS speaks response
```

## Files Created

### 1. [conversational_orchestrator.py](conversational_orchestrator.py)
The brain of the system. Uses OpenAI function calling to route to scenarios.

**Key features:**
- Maintains conversation history (last 10 messages)
- Defines 4 functions for OpenAI:
  - `describe_environment()` - Scenario 1
  - `identify_person()` - Scenario 2
  - `get_location()` - Scenario 4
  - `provide_comfort()` - Scenario 5
- Automatically detects intent from natural language
- Synthesizes human-like responses

**System Prompt:**
```
You are Kira, a compassionate AI assistant helping a person with Alzheimer's disease.

Your primary goals:
1. Provide emotional support and comfort
2. Help orient the person to their environment
3. Identify people and objects around them
4. Answer questions about their location
5. Be patient, warm, and reassuring
```

### 2. [unified_vision_conversational.py](unified_vision_conversational.py)
Main application that integrates everything.

**Features:**
- Real-time video processing
- Voice interaction with wake word "kira"
- Natural conversation with OpenAI
- All 5 scenarios as function calls
- Background stress monitoring (Scenario 3)

## Setup Instructions

### 1. Install OpenAI Library
```bash
pip install openai
```

### 2. Set OpenAI API Key
```bash
export OPENAI_API_KEY="sk-..."
```

Or add to your `.zshrc` / `.bashrc`:
```bash
echo 'export OPENAI_API_KEY="sk-..."' >> ~/.zshrc
source ~/.zshrc
```

### 3. Run the System
```bash
python unified_vision_conversational.py --source webcam --index 0
```

## Usage Examples

### Basic Commands (like before)
```
You: "kira, what am I looking at?"
Kira: [Calls describe_environment()] "You're in a kitchen. I can see a table,
      some chairs, and a window. It looks like daytime."

You: "kira, who is this?"
Kira: [Calls identify_person()] "That's Sarah, your granddaughter. She visits
      you every week on Thursdays."

You: "kira, where am I?"
Kira: [Calls get_location()] "You're at home, in your living room. Everything
      is safe and familiar here."
```

### Natural Conversation (NEW!)
```
You: "kira, I'm feeling confused"
Kira: [Calls provide_comfort()] "It's completely okay to feel confused. You're
      safe at home, and I'm here to help. What would you like to know?"

You: "what's that thing over there?"
Kira: [Calls describe_environment()] "I can see several things around you.
      There's a TV on the wall, a couch you're sitting on, and a coffee table
      in front of you. Which one are you curious about?"

You: "the one on the wall"
Kira: "That's your television. You use it to watch your favorite shows."

You: "oh, thank you"
Kira: "You're very welcome! I'm always here if you need help with anything else."
```

### Follow-up Questions
```
You: "kira, where am I?"
Kira: [Calls get_location()] "You're at home, in your bedroom."

You: "is this my house?"
Kira: "Yes, this is your house. You've lived here for many years. You're safe
      and everything is familiar."

You: "okay, that makes me feel better"
Kira: "I'm glad you feel better. That's what I'm here for - to help you feel
      safe and comfortable."
```

## How OpenAI Function Calling Works

### 1. User Input
```python
orchestrator.process_user_input("what am I looking at?")
```

### 2. OpenAI Analyzes Intent
```json
{
  "role": "assistant",
  "function_call": {
    "name": "describe_environment",
    "arguments": "{}"
  }
}
```

### 3. Execute Function
```python
result = handle_describe_environment()
# Returns: "You're in a kitchen. There's a table and chairs..."
```

### 4. OpenAI Synthesizes Response
```json
{
  "role": "function",
  "name": "describe_environment",
  "content": "You're in a kitchen. There's a table and chairs..."
}
```

```json
{
  "role": "assistant",
  "content": "You're in a cozy kitchen right now. I can see a table with some
             chairs around it. Everything looks comfortable and familiar."
}
```

### 5. Speak Response
```python
audio_path = scene_narrator.speak_narration(response)
play_audio(audio_path)
```

## Benefits Over Previous System

### Before (Intent-Based):
```
Keywords: ["what", "looking", "at"] → environment
Keywords: ["who", "this"] → face_recognition
```

**Limitations:**
- Only understands specific phrases
- No conversation context
- Can't handle follow-ups
- Robotic responses

### Now (Conversational AI):
```
Natural language → OpenAI understands intent → Function call → Natural response
```

**Advantages:**
- ✅ Understands many ways to ask the same thing
- ✅ Remembers conversation history
- ✅ Handles follow-up questions
- ✅ Provides warm, human-like responses
- ✅ Can clarify when unsure
- ✅ Emotional intelligence

## Conversation History

The system keeps the last 10 messages in context:

```python
conversation_history = [
    {"role": "system", "content": "You are Kira..."},
    {"role": "user", "content": "what am I looking at?"},
    {"role": "assistant", "function_call": {"name": "describe_environment"}},
    {"role": "function", "name": "describe_environment", "content": "You're in a kitchen..."},
    {"role": "assistant", "content": "You're in a cozy kitchen..."},
    {"role": "user", "content": "thank you"},
    {"role": "assistant", "content": "You're welcome! I'm here to help."},
]
```

This allows for:
- Follow-up questions
- Context-aware responses
- Natural conversation flow

## Keyboard Controls

While running:
- `q` - Quit
- `m` - Toggle minimal labels on/off
- `r` - Reset conversation history

## Cost Considerations

**Model:** `gpt-4o-mini` (fast and cheap)

**Typical costs:**
- Input: $0.15 per 1M tokens
- Output: $0.60 per 1M tokens

**Estimated usage:**
- ~100 tokens per conversation turn
- ~$0.0001 per interaction
- ~$0.01 for 100 interactions

**Very affordable for personal use!**

## Troubleshooting

### "OpenAI library not available"
```bash
pip install openai
```

### "OPENAI_API_KEY environment variable not set"
```bash
export OPENAI_API_KEY="sk-..."
```

### "TTS not available"
The system will still work, responses just won't be spoken. To enable TTS:
```bash
pip install openai  # Uses OpenAI TTS
# Or set up local TTS (Piper/Coqui)
```

### Function not being called
Check debug output:
```
🔧 DEBUG: OpenAI called function: describe_environment
🎯 Executing: describe_environment
✅ Result: You're in a kitchen...
```

If you don't see this, OpenAI didn't detect the intent. Try rephrasing.

### Response too slow
- Using `gpt-4o-mini` for speed
- Typical response time: 1-2 seconds
- If too slow, check internet connection

## Comparison Table

| Feature | Old System | New System |
|---------|-----------|------------|
| Natural language | ❌ Keywords only | ✅ Full natural language |
| Conversation memory | ❌ None | ✅ Last 10 messages |
| Follow-up questions | ❌ Can't handle | ✅ Fully supported |
| Response style | 🤖 Robotic | 👤 Human-like |
| Flexibility | ❌ Fixed phrases | ✅ Understands variations |
| Clarification | ❌ Can't ask | ✅ Can ask for clarity |
| Emotional tone | ❌ Neutral | ✅ Warm and supportive |

## Next Steps

1. **Test the system:**
   ```bash
   python unified_vision_conversational.py --source webcam --index 0
   ```

2. **Try various phrasings:**
   - "what's around me?"
   - "describe what you see"
   - "tell me about my surroundings"
   - All should trigger describe_environment()

3. **Have a conversation:**
   - Ask a question
   - Say thank you
   - Ask a follow-up
   - See how it maintains context

4. **Adjust the system prompt** in [conversational_orchestrator.py](conversational_orchestrator.py:47) to change Kira's personality

## Example Session

```
🎤 You: "kira, I don't remember where I am"
🤖 Kira: [Calls get_location()] "You're at home, in your living room.
         You're safe and comfortable here. Is there anything specific
         you'd like to know?"

🎤 You: "who lives here with me?"
🤖 Kira: "Let me look around and see if anyone is here with you right now."
         [Calls identify_person()] "I can see John, your husband. He's
         right here with you."

🎤 You: "oh good, I was worried"
🤖 Kira: "There's no need to worry. John is here, and you're both safe
         at home together. Everything is okay."

🎤 You: "thank you, that helps"
🤖 Kira: "I'm so glad I could help. Remember, I'm always here if you
         need anything. You're doing great."
```

This natural, warm conversation is now possible with the new system!
