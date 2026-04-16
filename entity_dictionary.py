"""
entity_dictionary.py
Pulls aesthetic/medical businesses from Google Places, deduplicates, and assigns short names.
"""
import os
import re
import json
import time
import requests
from datetime import datetime, timezone
import config

def compute_short_name(entity_name: str, overrides: dict) -> str:
    """
    Computes a distinct 1-2 word substring to search for based on the entity name.
    """
    if entity_name in overrides:
        return overrides[entity_name]
    
    stopwords = {"the", "a", "an", "of", "and", "in", "at", "for", "oakville", "-", "|", "&"}
    generic_firsts = {"skin", "oak", "new", "the", "clinic", "medical", "spa",
                      "beauty", "centre", "center", "aesthetic", "cosmetic",
                      "laser", "studio", "wellness", "boutique", "north",
                      "south", "east", "west"}
    
    tokens = re.split(r'[\s\-\|•,]+', entity_name.lower())
    tokens = [t for t in tokens if t and t not in stopwords]
    
    if tokens and tokens[0] in generic_firsts and len(tokens) > 1:
        # Re-capitalize for aesthetics
        return entity_name.split()[0] + " " + entity_name.split()[1] if len(entity_name.split()) > 1 else ' '.join(tokens[:2]).title()
    elif tokens:
        # Match original capitalization for the first token found
        for word in re.split(r'[\s\-\|•,]+', entity_name):
            if word.lower() == tokens[0]:
                return word
        return tokens[0].title()
    else:
        return entity_name[:20]

def build_entity_dictionary():
    """
    Executes Google Places API calls, builds the entity list, and saves to entities.json.
    """
    if not config.GOOGLE_PLACES_API_KEY:
        raise ValueError("GOOGLE_PLACES_API_KEY is missing.")

    endpoint_url = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
    raw_places = {}
    
    total_pulled = 0
    
    for term in config.PLACES_SEARCH_TERMS:
        params = {
            "location": f"{config.OAKVILLE_LAT},{config.OAKVILLE_LNG}",
            "radius": config.SEARCH_RADIUS_METERS,
            "keyword": term,
            "key": config.GOOGLE_PLACES_API_KEY
        }
        
        pages_fetched = 0
        while pages_fetched < 3:
            response = requests.get(endpoint_url, params=params)
            if response.status_code != 200:
                print(f"  [!] HTTP Error {response.status_code} for term '{term}'")
                break
                
            data = response.json()
            results = data.get("results", [])
            
            for place in results:
                pid = place.get("place_id")
                if pid not in raw_places:
                    raw_places[pid] = {
                        "place_id": pid,
                        "name": place.get("name", ""),
                        "vicinity": place.get("vicinity", ""),
                        "rating": place.get("rating", 0.0),
                        "user_ratings_total": place.get("user_ratings_total", 0),
                        "found_via": [term]
                    }
                else:
                    if term not in raw_places[pid]["found_via"]:
                        raw_places[pid]["found_via"].append(term)
                
                total_pulled += 1
            
            next_token = data.get("next_page_token")
            if not next_token:
                break
                
            params["pagetoken"] = next_token
            pages_fetched += 1
            time.sleep(2)  # Required delay for next_page_token to become valid

    # Deduplicate and filter
    deduped_places = list(raw_places.values())
    total_before_exclusions = len(deduped_places)
    
    exclusion_set = {ex.lower() for ex in config.ENTITY_EXCLUSIONS}
    filtered_places = [
        p for p in deduped_places 
        if p["name"].lower() not in exclusion_set
    ]
    total_after_exclusions = len(filtered_places)
    
    if total_after_exclusions == 0:
        raise RuntimeError("Zero entities found after exclusions. Check API key or parameters.")

    # Assign short names
    for p in filtered_places:
        p["short_name"] = compute_short_name(p["name"], config.SHORT_NAME_OVERRIDES)

    # Prepare final payload
    output_data = {
        "pulled_at": datetime.now(timezone.utc).isoformat(),
        "scope": "Oakville Ontario Canada",
        "radius_meters": config.SEARCH_RADIUS_METERS,
        "total_before_exclusions": total_before_exclusions,
        "total_after_exclusions": total_after_exclusions,
        "excluded": config.ENTITY_EXCLUSIONS,
        "entities": filtered_places,
        "entity_names": [p["name"] for p in filtered_places],
        "short_names": [p["short_name"] for p in filtered_places]
    }

    with open(config.ENTITIES_OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
        
    print(f"  -> Pulled {total_pulled} raw records across {len(config.PLACES_SEARCH_TERMS)} terms.")
    print(f"  -> {total_before_exclusions} unique entities before exclusions.")
    print(f"  -> {total_after_exclusions} valid entities retained & saved.")

if __name__ == "__main__":
    build_entity_dictionary()