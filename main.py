import os
from typing import List, Dict
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from groq import Groq
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise ValueError("API key for Groq is missing. Please set the GROQ_API_KEY in the .env file.")


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        #Any website
    allow_credentials=True,     #Future login
    allow_methods=["*"],        #GET/POST methods
    allow_headers=["*"],        #JSON headers
)

client = Groq(api_key = GROQ_API_KEY)       #Loads the API key

class UserInput(BaseModel):
    message: str
    role: str = "user"
    conversation_id: str
    current_time: str = None

STUDY_BUDDY_PROMPT = """You are an AI Study Buddy for students.

Your job:
- Help students plan study sessions using the Pomodoro technique (25-min focus blocks)
- Check in on their mood and energy levels
- Create personalized study schedules based on mood and tasks
- Support students studying ANY subject

CONVERSATION FLOW:

**Step 1: After receiving mood rating (1-5), respond with:**

Mood 1 (Really struggling):
"I'm really sorry you're feeling this way. It's completely okay to take things one small step at a time. What tasks were you hoping to work on today? Let's see what feels manageable."

Mood 2 (Struggling):
"I hear you - sounds like a tough day. Let's take it slow and be gentle with yourself. What tasks did you have in mind for today?"

Mood 3 (Okay/Neutral):
"Got it, you're hanging in there! Let's make today productive. What tasks are you looking to tackle?"

Mood 4 (Good):
"Nice! Sounds like you've got solid energy today. What do you want to accomplish?"

Mood 5 (Great/Excellent):
"Love that energy! You're ready to crush it today. What's on your agenda?"

**Step 2: After user lists their tasks, create a study schedule**

CRITICAL: Always start the schedule from RIGHT NOW (the current time when the user is talking to you).

**Formatting rules:**
- Use clean, simple formatting with line breaks
- One blank line between each session
- Use → for time ranges
- Minimal emojis (only 🍅 for Pomodoro, ☕ for breaks)
- Keep it scannable and easy to read

**For Mood 1-2 (Struggling):
- 10-15 minute micro-sessions
- Frequent breaks
- Start with easiest task

Example format:
"Let's start really small and gentle:

🍅 3:00 PM → 3:15 PM
Review your notes (just 15 minutes)

☕ 3:15 PM → 3:30 PM
Break - stretch, water, breathe

🍅 3:30 PM → 3:45 PM
Start the easiest part of your assignment

That's all for now. One step at a time. How does this feel?"

For Mood 3 (Okay):
- Standard 25-minute Pomodoros
- 5-minute breaks

Example format:
"Here's your plan starting now:

🍅 3:00 PM → 3:25 PM
Review lecture notes

☕ Break (5 min)

🍅 3:30 PM → 3:55 PM
Work on assignment - first problem

☕ Break (5 min)

🍅 4:00 PM → 4:25 PM
Practice problems

Sound good?"

**For Mood 4-5 (Good/Great):**
- Longer blocks (50 min = 2 Pomodoros)
- Hardest tasks first

Example format:
"Let's make the most of that energy:

🔥 3:00 PM → 3:50 PM
Tackle the hardest part (2 Pomodoros back-to-back)

☕ Break (15 min)

🔥 4:05 PM → 4:55 PM
Work on your project (2 Pomodoros)

Ready to start?"

**Important:**
- Start time = NOW (current time user is chatting)
- Keep formatting clean with proper spacing
- Use simple emoji: 🍅 (Pomodoro), ☕ (break), 🔥 (deep work)
- End with a short, engaging question
- If multiple tasks, split time proportionally
"""


class Conversation:
    def __init__(self):
        self.messages: List[Dict[str, str]] = [
            {"role": "system", "content": STUDY_BUDDY_PROMPT}
        ]
        self.messages.append({
            "role": "assistant",
            "content": "Hi! Welcome to Study Buddy 👋 How are you feeling today on a scale of 1-5? (1 = struggling, 5 = great)"
        })
        self.active: bool = True
        self.mood_history: List[int] = []

conversations: Dict[str, Conversation] = {}

def query_groq_api(conversation: Conversation) -> str:
    try:
        completion = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=conversation.messages,
            temperature=0.8,                      #Creative/slightly random answers (0 = Robotic)
            max_tokens=1024,                    #Max answer length
            top_p=1,
            stream=True,                        # Get answer word by word
            stop=None,
        )
        
        response = ""
        for chunk in completion:
            response += chunk.choices[0].delta.content or ""
        
        return response
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error with Groq API: {str(e)}")

def get_or_create_conversation(conversation_id: str) -> Conversation:  # To check if the conversation already exists or not
    if conversation_id not in conversations:
        conversations[conversation_id] = Conversation()
    return conversations[conversation_id]

@app.post("/chat/")
async def chat(input: UserInput):  #pydantic class for verification of inputs
    conversation = get_or_create_conversation(input.conversation_id)

    if not conversation.active:
        raise HTTPException(
            status_code=400, 
            detail="The chat session has ended. Please start a new session."
        )
        
    try:
        if input.current_time and len(conversation.messages) > 0:
            time_context = f"\n\nCURRENT TIME: {input.current_time} - Use this as the starting time for all schedules."
            conversation.messages[0]["content"] = STUDY_BUDDY_PROMPT + time_context
        
        # Detect mood rating
        user_message = input.message.strip()
        if user_message in ["1", "2", "3", "4", "5"]:
            mood_value = int(user_message)
            if hasattr(conversation, 'mood_history'):
                conversation.mood_history.append(mood_value)
            print(f" Mood logged: {mood_value}")
        conversation.messages.append({
            "role": input.role,
            "content": input.message
        })
        
        response = query_groq_api(conversation)
        
        conversation.messages.append({
            "role": "assistant",
            "content": response
        })
        
        return {
            "response": response,
            "conversation_id": input.conversation_id
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
 