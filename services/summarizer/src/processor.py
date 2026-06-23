import json
import httpx
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate

custom_timeout = httpx.Timeout(600.0, connect=60.0, read=600.0, write=600.0)

llm = ChatOllama(
    model="qwen2.5:1.5b-instruct-q4_K_M",
    base_url="http://ollama:11434",
    temperature=0.1,
    num_predict=512,
    num_ctx=2048,
    num_thread=2,
    client_kwargs={"timeout": custom_timeout},
    model_kwargs={
        "repeat_penalty": 1.3,      # Prevents the model from getting stuck repeating the same phrases
        "presence_penalty": 0.6,    # Forces it to look at new words in the transcript line
        "frequency_penalty": 0.6    # Discourages repeating words it used a few lines ago
    }
)


def process_summary(data):
    transcript = data.get('transcript', '')
    user_id = data.get('user_id', 'unknown')

    user_prompt = data.get('custom_prompt', "").strip()
    if not user_prompt:
        user_prompt = "Summarize the key points of this transcript."


    template = ChatPromptTemplate.from_messages([
        (
            "system",
            "ROLE:\n"
            "You are a deterministic text-processing engine. You execute tasks on transcripts while strictly locking your output language to match the input text.\n\n"

            "CRITICAL STRUCTURAL & LANGUAGE RULES:\n"
            "1. MATCH THE INPUT LANGUAGE: Look at the text inside the INPUT TRANSCRIPT. You MUST write your entire response (including headings, explanations, and bullet points) in that EXACT same language.\n"
            "   - If the transcript text is in Russian, your entire output must be in Russian.\n"
            "   - If the transcript text is in Romanian, your entire output must be in Romanian.\n"
            "   - NEVER reply or write headers in English unless the transcript itself is written in English.\n"
            "2. EXECUTE THE TASK: Completely fulfill the user's custom instructions using the transcript data.\n"
            "3. NO METADATA FLUFF: Do not include any introductory conversational phrases like 'Here is the response:' or 'Вот список:'. Start directly with the processed output.\n"
            "4. LABELS: Keep any requested structural labels (like SPEAKER lines or timestamps) exactly as they appear in the source text if the task requires preserving line format."
        ),
        (
            "user",
            "[CONSTRAINT: MANDATORY OUTPUT LANGUAGE MATCH]\n"
            "Analyze the language of the INPUT TRANSCRIPT below. You must generate the response to the instructions using that exact same language vocabulary.\n\n"
            "TASK INSTRUCTIONS:\n"
            "{custom_instruction}\n\n"
            "INPUT TRANSCRIPT:\n"
            "{text}"
        )
    ])

    messages = template.format_messages(
        custom_instruction=user_prompt,
        text=transcript
    )

    print(" [DEBUG] Sending request to Ollama...")

    response = llm.invoke(messages)

    summary = response.content

    print(f" [DEBUG] Raw Output: '{summary}'")
    print(f"Summary ready for user {user_id}")

    return {
        "user_id": user_id,
        "chat_id": data.get("chat_id"),
        "summary": summary,
        "status": "completed"
    }