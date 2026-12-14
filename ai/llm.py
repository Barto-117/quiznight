import logging
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai.errors import ClientError, ServerError
from ollama import chat

TEMPORARY_CODES = {429, 500, 502, 503, 504}

MODELS = {
    "simple": "gemini-3.5-flash-lite",
    "generate": "gemini-3.5-flash",
}

logging.basicConfig(level=logging.INFO)

load_dotenv()
gemini_client = genai.Client()

def ask_gemini(prompt, model):
    response = gemini_client.models.generate_content(model=model, contents=prompt)
    return response

def ask_ollama(prompt):
    response = chat(model="llama3.2:3b", messages=[{"role": "user", "content": prompt}], options={"num_ctx": 2048})
    return response.message.content

def is_temporary(error):
    return error.code in TEMPORARY_CODES

def ask(prompt, task):
    if os.getenv("LLM_BACKEND") == "ollama":
        return ask_ollama(prompt)
    if task not in MODELS:
        raise ValueError(f"Unknown task '{task}'. Use one of: {list(MODELS)}")
    model = MODELS[task]
    for attempt in range(5):
        try:
            response = ask_gemini(prompt, model)
            logging.info(f"Usage Metadata: {response.usage_metadata.prompt_token_count}")
            return response.text
        except (ClientError, ServerError) as e:
            if is_temporary(e):
                logging.warning(f"Temporary error ({e.code}): worth retrying")
                if attempt < 4:
                    time.sleep(2**attempt)
                continue
            logging.error(f"Permanent error ({e.code}): fix the request")
            raise
    logging.warning("Gemini unavailable: switched to ollama")
    return ask_ollama(prompt)