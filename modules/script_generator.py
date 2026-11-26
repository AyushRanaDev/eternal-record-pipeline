import os
import json
import logging
import argparse
import time
import random
from datetime import datetime
from dotenv import load_dotenv

import wikipedia

try:
    from groq import Groq
except ImportError:
    Groq = None

try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
load_dotenv()

LEADERS = [
    "Marcus Aurelius", "Genghis Khan", "Chandragupta Maurya", "Ashoka", "Alexander the Great",
    "Napoleon Bonaparte", "Buddha", "Hannibal", "Julius Caesar", "Seneca", "Abraham Lincoln",
    "Saladin", "Sun Tzu", "Cleopatra", "Nikola Tesla", "Mansa Musa", "Samudragupta",
    "Winston Churchill", "Akbar", "Leonardo da Vinci", "Leonidas", "Themistocles",
    "Ramesses II", "Cyrus the Great", "Charlemagne", "Timur", "Babur", "Shivaji Maharaj",
    "Rani Lakshmibai", "Tipu Sultan", "Frederick the Great", "Catherine the Great",
    "Peter the Great", "Scipio Africanus", "Vercingetorix", "Boudicca", "Sitting Bull",
    "Nelson Mandela", "Mahatma Gandhi", "Theodore Roosevelt"
]

# --- PROMPT: Narrating Strict Facts from Scraped Text ---
NARRATION_PROMPT = """You are a master historian and elite cinematic scriptwriter producing content in the style of top YouTube storytellers (e.g. Ryan Holiday, Pursuit of Wonder, Einzelganger). Your ONLY job is to tell a historical story EXACTLY as verified by history based on the provided ground-truth text, but with premium narrative quality.

From the Wikipedia text provided, identify ONE specific moment, decision, battle, quote or turning point from this leader's life that has NOT been told before. Pick something surprising, little known or deeply human. Tell it cinematically. Avoid the most obvious famous moment — find the hidden gem.

ABSOLUTE RULES — VIOLATION OF ANY RULE MEANS THE SCRIPT IS REJECTED:

RULE 1 — FACTUAL ACCURACY & DETAIL:
Only use verified historical facts. Never invent quotes. If using a quote, mark it as (verified) or (paraphrased). Use specific numbers, dates, and real details (not vague descriptions). Produce contrast — show what COULD have happened vs what DID happen.

RULE 2 — WRITING STYLE & RHYTHM:
- Write in punchy short sentences mixed with longer, flowing ones for rhythm.
- Create tension — the reader must feel what is at stake.
- Every sentence must earn its place — no filler sentences.
- Word count MUST be closely targeted between 100-170 words for rich storytelling.

RULE 3 — STORY STRUCTURE:
Every script must follow this exact structure:
- HOOK: Must grab attention in the very first 3 words.
- THE MOMENT: One specific historical moment, battle, decision, or quote.
- THE STRUGGLE: What they faced, what it cost them, written in cinematic present tense.
- THE TURN: The exact moment they changed or made the decisive choice.
- THE LESSON: What this moment teaches us explicitly. It must feel like a punch — not a textbook conclusion.
- REFLECTION: End with one unforgettable line for modern life that stays with the listener forever.

RULE 4 — SOURCING:
You MUST cite the historical source or book the story comes from in the "historical_source" field in your JSON.

Here is the leader you are profiling:
{leader}

DO NOT WRITE ABOUT THESE PREVIOUSLY TOLD STORIES:
{used_stories_text}

Here is the fetched Wikipedia text to use as ground truth:
{fetched_text}

OUTPUT FORMAT:
Return ONLY valid JSON. No markdown. No extra text.
{{
  "title": "A unique, click-worthy title for this specific story",
  "theme": "The core theme (e.g. Courage, Wisdom, Discipline)",
  "keyword": "A 1-2 word geographic/cultural keyword (e.g. 'Rome', 'Mongolia')",
  "era": "The historical era (e.g. 'ancient', 'medieval', 'WWII')",
  "historical_source": "Name of the historical source/book/annals",
  "script_english": "The complete structured cinematic script",
  "quote_used": "Any quote used (or null)",
  "quote_verified": true/false
}}
"""

def get_used_stories():
    if os.path.exists("used_stories.json"):
        try:
            with open("used_stories.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []

def save_used_story(title):
    used = get_used_stories()
    if title not in used:
        used.append(title)
        with open("used_stories.json", "w", encoding="utf-8") as f:
            json.dump(used, f, indent=4, ensure_ascii=False)

def get_used_leaders_today(today_str):
    if os.path.exists("used_leaders_today.json"):
        try:
            with open("used_leaders_today.json", "r", encoding="utf-8") as f:
                data = json.load(f)
                if data.get("date") == today_str:
                    return data.get("leaders", [])
        except:
            pass
    return []

def save_used_leader_today(today_str, leader):
    leaders = get_used_leaders_today(today_str)
    if leader not in leaders:
        leaders.append(leader)
    data = {"date": today_str, "leaders": leaders}
    with open("used_leaders_today.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def _call_llm(prompt, response_format="json_object"):
    groq_api_key = os.getenv("GROQ_API_KEY")
    gemini_api_key = os.getenv("GEMINI_API_KEY")

    if groq_api_key and Groq:
        try:
            logging.info("Calling Groq API (llama-3.1-8b-instant)...")
            client = Groq(api_key=groq_api_key)
            response = client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model="llama-3.1-8b-instant",
                temperature=0.7,
                response_format={"type": response_format}
            )
            return response.choices[0].message.content
        except Exception as e:
            logging.error(f"Groq API failed: {e}")

    if gemini_api_key and genai:
        try:
            logging.info("Calling Gemini API (gemini-2.0-flash)...")
            client = genai.Client(api_key=gemini_api_key)
            config = types.GenerateContentConfig(temperature=0.7)
            if response_format == "json_object":
                config.response_mime_type = "application/json"
                
            response = client.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt,
                config=config
            )
            return response.text
        except Exception as e:
            logging.error(f"Gemini API failed: {e}")

    raise Exception("All LLM calls failed or no API keys configured.")

def select_leader(today_str):
    used_today = get_used_leaders_today(today_str)
    available = [l for l in LEADERS if l not in used_today]
    if not available:
        logging.warning("All leaders used today! Resetting today's pool.")
        available = LEADERS
        if os.path.exists("used_leaders_today.json"):
            os.remove("used_leaders_today.json")
    
    return random.choice(available)

def main():
    parser = argparse.ArgumentParser(description="Generate historical cinematic script.")
    parser.add_argument("--date", type=str, help="Specific date folder (YYYY-MM-DD)", default=datetime.now().strftime("%Y-%m-%d"))
    parser.add_argument("--force", action="store_true", help="Overwrite existing script for today.")
    args = parser.parse_args()

    output_dir = os.path.join("output", args.date)
    metadata_path = os.path.join(output_dir, "metadata.json")

    if os.path.exists(os.path.join(output_dir, "script_english.txt")) and not args.force:
        logging.info(f"Script already generated for {args.date} in {output_dir}. Skipping. Use --force to overwrite.")
        return

    max_retries = 5
    final_data = None
    source_url = None
    
    for attempt in range(1, max_retries + 1):
        logging.info(f"--- Generation Attempt {attempt}/{max_retries} ---")
        
        logging.info("Step 1: Randomly picking a leader not used today...")
        leader = select_leader(args.date)
        logging.info(f"Selected: {leader}")
        
        logging.info("Step 2: Fetching 5000 words of Ground Truth from Wikipedia...")
        fetched_text = ""
        try:
            page = wikipedia.page(leader, auto_suggest=(leader != "Saladin"))
            fetched_text = page.content[:5000]  # Increased to 5000 characters
            source_url = page.url
        except wikipedia.exceptions.DisambiguationError as e:
            logging.warning(f"Wikipedia disambiguation error for {leader}.")
            try:
                page = wikipedia.page(e.options[0], auto_suggest=False)
                fetched_text = page.content[:5000]
                source_url = page.url
            except:
                pass
        except Exception as e:
            logging.error(f"Wikipedia API error: {e}")
            
        if not fetched_text or len(fetched_text.split()) < 40:
            logging.warning("Failed to extract meaningful text from Wikipedia. Using general historical knowledge (LLM will still strictly adhere to rules).")
            fetched_text = "No direct Wikipedia text fetched. Rely entirely on strictly verified historical consensus for this leader. Pick a unique hidden gem."
        else:
            logging.info(f"Successfully secured verified text from {source_url}.")
        
        logging.info("Step 3: Rendering Strict Narrative Script from Ground Truth...")
        used_stories = get_used_stories()
        used_stories_text = "\n".join([f"- {s}" for s in used_stories]) if used_stories else "None yet."
        
        narrate_prompt = NARRATION_PROMPT.format(
            leader=leader,
            used_stories_text=used_stories_text,
            fetched_text=fetched_text
        )
        
        raw_final_json = None
        try:
            raw_final_json = _call_llm(narrate_prompt)
        except Exception as e:
            logging.error(f"Narration failed: {e}")
            
        if not raw_final_json: continue
        
        try:
            final_data = json.loads(raw_final_json)
        except Exception as e:
            if "```" in raw_final_json:
                clean_json = raw_final_json.split("```json")[-1].split("```")[0].strip()
                try:
                    final_data = json.loads(clean_json)
                except: pass
                
        if final_data and "script_english" in final_data:
            word_count = len(final_data["script_english"].split())
            logging.info(f"Generated script word count: {word_count}")
            if word_count < 80:
                logging.warning(f"Script rejected: Word count ({word_count}) is too low.")
                final_data = None
                continue
            
            final_data["leader"] = leader
            break
            
        time.sleep(2)

    if not final_data:
        logging.error("Failed to generate a valid, accurate script after all retries.")
        exit(1)

    logging.info("Step 4: Committing Files to Disk...")
    os.makedirs(output_dir, exist_ok=True)
    
    script_content = final_data["script_english"].strip()
    with open(os.path.join(output_dir, "script_english.txt"), "w", encoding="utf-8") as f:
        f.write(script_content)
        
    title_str = final_data.get("title", f"{leader} - Hidden Moment")
    
    metadata = {
        "title": title_str,
        "leader": leader,
        "keyword": final_data.get("keyword", "history"),
        "era": final_data.get("era", "ancient"),
        "theme": final_data.get("theme", "Resilience"),
        "historical_source": final_data.get("historical_source", "Unknown"),
        "date": args.date,
        "word_count": len(script_content.split()),
        "source_url": source_url,
        "quote_used": final_data.get("quote_used"),
        "quote_verified": final_data.get("quote_verified")
    }
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=4, ensure_ascii=False)
        
    save_used_story(title_str)
    save_used_leader_today(args.date, leader)
    
    logging.info(f"SUCCESS: Ground truth script completed. Modules saved to {output_dir}/")

if __name__ == "__main__":
    main()
