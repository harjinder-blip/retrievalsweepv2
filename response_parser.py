"""
response_parser.py (V2.4 - Full Safety Net)
Entity-centric parser searching all raw responses for entities to compute V1, V2, and V3 metrics.
Handles NoneType/null values from model errors gracefully.
"""
import json
import re
from datetime import datetime, timezone
import config

def assign_ranks(all_entity_results_for_query):
    """
    Takes a list of tuples: (entity_name, char_position)
    Returns a dict mapping entity_name to its integer rank (1-based index).
    """
    present = [(name, pos) for name, pos in all_entity_results_for_query if pos is not None]
    present.sort(key=lambda x: x[1])
    return {name: rank+1 for rank, (name, pos) in enumerate(present)}

def parse_model_results(model_name, responses_dict, entities, queries):
    """
    Builds the parsed result records for a single model across all queries and entities.
    """
    records = []
    
    # Pre-calculate ranks per query based on character positions
    query_ranks = {}
    for query in queries:
        qid = query["id"]
        # SAFETY GUARD: Handles None/null values
        raw_text = responses_dict.get(qid) or ""
        response_lower = raw_text.lower()
        
        entity_positions = []
        for ent in entities:
            search_term = ent["short_name"].lower()
            pos = response_lower.find(search_term)
            if pos != -1:
                entity_positions.append((ent["name"], pos))
                
        query_ranks[qid] = assign_ranks(entity_positions)

    # Evaluate each entity across all queries
    for ent in entities:
        ent_name = ent["name"]
        short_name = ent["short_name"]
        search_term = short_name.lower()
        
        for query in queries:
            qid = query["id"]
            # SAFETY GUARD: Handles None/null values safely
            raw_text = responses_dict.get(qid) or ""
            response_lower = raw_text.lower()
            
            v1_presence = 1 if search_term in response_lower else 0
            char_position = response_lower.find(search_term) if v1_presence else None
            v2_rank = query_ranks[qid].get(ent_name, None) if v1_presence else None
            
            v3_framing = None
            v3_confidence = None
            mention_context = None
            
            if v1_presence:
                start = max(0, char_position - config.FRAMING_WINDOW_CHARS)
                end = min(len(raw_text), char_position + len(search_term) + config.FRAMING_WINDOW_CHARS)
                window = raw_text[start:end].lower()
                mention_context = raw_text[start:end]
                
                endorsed_hits = sum(1 for kw in config.ENDORSED_KEYWORDS if kw in window)
                existence_hits = sum(1 for kw in config.EXISTENCE_ONLY_KEYWORDS if kw in window)
                
                if endorsed_hits >= 1:
                    v3_framing = "endorsed"
                    v3_confidence = "high" if endorsed_hits >= 2 else "low"
                elif existence_hits >= 1:
                    v3_framing = "existence_only"
                    v3_confidence = "high" if existence_hits >= 2 else "low"
                else:
                    v3_framing = "neutral_listed"
                    v3_confidence = "low"
                    
            derm_flag = any(term in response_lower for term in config.DERMATOLOGIST_FLAG_TERMS)
            
            records.append({
                "model": model_name,
                "entity_name": ent_name,
                "short_name": short_name,
                "query_id": qid,
                "bucket_id": query["bucket_id"],
                "bucket_name": query["bucket_name"],
                "query_text": query["text"],
                "v1_presence": v1_presence,
                "v2_rank": v2_rank,
                "v3_framing": v3_framing,
                "v3_confidence": v3_confidence,
                "mention_context": mention_context,
                "dermatologist_flag": derm_flag
            })
            
    return records

def extract_unknown_entities(responses, short_names):
    """
    Flags potential business names not in the dictionary.
    """
    unknowns = []
    known_lower = {sn.lower() for sn in short_names}
    
    # Heuristic pattern: 2+ capitalized words near clinic/spa/medical terminology
    pattern = r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b'
    context_words = {"clinic", "spa", "medical", "aesthetics", "medspa", "centre", "center"}
    
    for qid, text in responses.items():
        # SAFETY GUARD: Skip processing if text is None/null or empty
        if not text:
            continue
            
        matches = re.findall(pattern, text)
        for match in set(matches):
            if match.lower() not in known_lower:
                pos = text.find(match)
                window = text[max(0, pos-50):min(len(text), pos+len(match)+50)].lower()
                if any(cw in window for cw in context_words):
                    unknowns.append({
                        "query_id": qid, 
                        "potential_entity": match, 
                        "context": text[max(0, pos-50):min(len(text), pos+len(match)+50)]
                    })
                    
    return unknowns

def parse_responses():
    """
    Main parsing orchestration: loads data, runs parsers, saves JSON output.
    """
    with open(config.ENTITIES_OUTPUT_FILE, 'r', encoding='utf-8') as f:
        entities_data = json.load(f)
    entities = entities_data.get("entities", [])
    short_names = entities_data.get("short_names", [])

    with open(config.RAW_RESPONSES_FILE, 'r', encoding='utf-8') as f:
        raw_data = json.load(f)
    
    # Get queries from raw_responses or original file as fallback
    queries = raw_data.get("queries", [])
    responses = raw_data.get("responses", {})

    # Split responses by model
    gpt_responses = {
        qid: text for key, text in responses.items()
        if key.endswith("_gpt")
        for qid in [key.replace("_gpt", "")]
    }
    
    gemini_responses = {
        qid: text for key, text in responses.items()
        if key.endswith("_gemini")
        for qid in [key.replace("_gemini", "")]
    }

    # Parse and build records
    gpt_records = parse_model_results("gpt", gpt_responses, entities, queries)
    gemini_records = parse_model_results("gemini", gemini_responses, entities, queries)

    # Extract unknowns
    unknown_gpt = extract_unknown_entities(gpt_responses, short_names)
    unknown_gemini = extract_unknown_entities(gemini_responses, short_names)

    # Save parsed records
    output_data = {
        "parsed_at": datetime.now(timezone.utc).isoformat(),
        "gpt_records": gpt_records,
        "gemini_records": gemini_records
    }
    with open(config.PARSED_RESULTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)

    # Save unknowns
    with open(config.UNKNOWN_ENTITIES_FILE, 'w', encoding='utf-8') as f:
        json.dump({
            "gpt_unknowns": unknown_gpt,
            "gemini_unknowns": unknown_gemini
        }, f, indent=2, ensure_ascii=False)

    print(f"  -> Parsed records successfully built for {len(entities)} entities.")
    print(f"  -> Extracted {len(unknown_gpt) + len(unknown_gemini)} unknown entity flags.")

if __name__ == "__main__":
    parse_responses()