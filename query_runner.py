"""
query_runner.py
Executes queries against GPT and Gemini using the new google-genai SDK.
"""
import os
import json
import time
from datetime import datetime, timezone
from openai import OpenAI
from google import genai
from google.genai import types
import config

def run_queries():
    if not config.OPENAI_API_KEY or not config.GEMINI_API_KEY:
        raise ValueError("API keys are required.")

    # Initialize Clients
    openai_client = OpenAI(api_key=config.OPENAI_API_KEY)
    gemini_client = genai.Client(api_key=config.GEMINI_API_KEY)

    # Load Queries
    with open(config.QUERY_CLUSTER_FILE, 'r', encoding='utf-8') as f:
        cluster_data = json.load(f)

    # Flatten queries - Mapped to your specific JSON keys
    queries = []
    for bucket in cluster_data.get("buckets", []):
        b_id = bucket.get("bucket_id", "unknown") 
        b_name = bucket.get("bucket_name", "Unknown Bucket")
        
        for q in bucket.get("queries", []):
            queries.append({
                "id": q["id"],
                "bucket_id": b_id,
                "bucket_name": b_name,
                "text": q["text"]
            })

    responses_dict = {}

    print(f"  -> Starting sweep for {len(queries)} queries...")

    for query in queries:
        qid = query["id"]
        qtext = query["text"]
        
        # --- GPT-4o ---
        try:
            response = openai_client.chat.completions.create(
                model=config.GPT_MODEL,
                messages=[
                    {"role": "system", "content": config.SYSTEM_PROMPT},
                    {"role": "user", "content": qtext}
                ],
                temperature=config.TEMPERATURE,
                max_tokens=config.MAX_TOKENS
            )
            responses_dict[f"{qid}_gpt"] = response.choices[0].message.content
        except Exception as e:
            print(f"  [!] GPT Error on {qid}: {e}")
            responses_dict[f"{qid}_gpt"] = ""

        time.sleep(config.DELAY_BETWEEN_CALLS_SECONDS)

        # --- Gemini Call ---
        try:
            response = gemini_client.models.generate_content(
                model=config.GEMINI_MODEL,
                contents=qtext,
                config=types.GenerateContentConfig(
                    system_instruction=config.SYSTEM_PROMPT,
                    temperature=config.TEMPERATURE,
                    max_output_tokens=config.MAX_TOKENS,
                )
            )
            responses_dict[f"{qid}_gemini"] = response.text
        except Exception as e:
            print(f"  [!] Gemini Error on {qid}: {e}")
            responses_dict[f"{qid}_gemini"] = response.text or ""
            
        time.sleep(config.DELAY_BETWEEN_CALLS_SECONDS)
        print(f"  ✓ {qid} complete")

    # Save Output
    output_data = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_queries": len(queries),
        "responses": responses_dict,
        "queries": queries # Important: keeps the bucket info for the parser
    }

    with open(config.RAW_RESPONSES_FILE, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
        
    print(f"  -> Run complete. Saved to {config.RAW_RESPONSES_FILE}")

if __name__ == "__main__":
    run_queries()