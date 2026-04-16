"""
config.py
Contains all constants, keys, and settings for the Visivle Retrieval Sweep v2.
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()

# --- API Keys ---
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
GOOGLE_PLACES_API_KEY = os.environ.get("GOOGLE_PLACES_API_KEY")

# --- Geographic Scope ---
OAKVILLE_LAT = 43.4675
OAKVILLE_LNG = -79.6877
SEARCH_RADIUS_METERS = 8000

# --- Places API Search Terms ---
PLACES_SEARCH_TERMS = [
    "medical spa",
    "aesthetic clinic",
    "cosmetic clinic",
    "laser clinic",
    "skin care clinic",
    "beauty clinic"
]

# --- Model Settings ---
GPT_MODEL = "gpt-4o"
GEMINI_MODEL = "gemini-2.5-pro"
TEMPERATURE = 0
MAX_TOKENS = 800

# --- System Prompt ---
SYSTEM_PROMPT = (
    "You are a helpful local assistant for someone living in Oakville, "
    "Ontario, Canada. They are looking for medical aesthetic services nearby. "
    "Answer their questions about local clinics, providers, and treatments "
    "based on what you know. Be specific and name actual businesses in "
    "Oakville where possible. Do not give only generic advice."
)

# --- Entity Matching ---
SHORT_NAME_OVERRIDES = {
    "Skin Beauty and Beyond": "Beauty and Beyond",
    "Skin Vitality Medical Clinic Oakville": "Skin Vitality",
    "Skin Soul Medspa": "Skin Soul",
    "Skin9Studio - Oakville": "Skin9Studio",
    "SkinMed Aesthetics Clinic in Oakville": "SkinMed",
    "New Age Laser Clinic": "New Age Laser",
    "The Aesthetic Haus": "Aesthetic Haus",
    "The Glam House Clinic": "Glam House",
    "The wrinkle wrangler": "wrinkle wrangler",
    "The Minor Surgery Center - TMSC": "TMSC",
    "Oak Lake Medical Centre and Medical Spa": "Oak Lake",
    "Oakville Skin and Dermatology at ICLS": "ICLS Dermatology",
    "ICLS Plastic Surgery": "ICLS Plastic",
    "Oakville Dermatology & Aesthetics - Dr. Kent Taylor, Dr. Christina Huang, Dr. Lynn Calvert and Dr. Emily Ballantyne": "Oakville Dermatology",
    "Oakville Flawless Cosmetic Medical Spa | Botox\u2022Filler\u2022Laser\u2022Sofwave": "Oakville Flawless",
    "Oakville Plastic Surgery & Medspa": "Oakville Plastic Surgery",
    "Oakville Cosmetics Botox Dermal Fillers": "Oakville Cosmetics",
    "Oakville Medical Aesthetics": "Oakville Medical Aesthetics",
    "RD Harmony Med Spa | Chemical Peel in Oakville, Ontario | Microdermabrasion in Oakville, Ontario": "RD Harmony",
    "Nurse Jacklyn | Botox, Filler, Laser Treatments & Skin Care": "Nurse Jacklyn",
    "Lax Lab Med \u2022 Injectables - PRP - Botox - Dermal Filler": "Lax Lab",
    "GoldTana Med Spa - Oakville\u2019s Premier Med Spa": "GoldTana",
    "Luna\u2019s Medical Aesthetics": "Luna's Medical",
    "Verso Surgery Centre | Toronto's Top Rated Plastic Surgery Centre": "Verso Surgery",
    "Smooth Radiance - Laser Hair Removal | PRP Facial | PRP Hair Treatment": "Smooth Radiance",
    "Zenbar Healing Studio - Oakville's Wellness, Health and Beauty Spa": "Zenbar",
    "Dr. Rodger Shortt (Plastic Surgeon, Frcsc)": "Rodger Shortt",
    "Lip Doctor - Skin and Cosmetic Clinic": "Lip Doctor",
    "Nova Aesthetic Oakville | Skin Care Clinic": "Nova Aesthetic",
    "GraceMed Kerr Village Oakville": "GraceMed Kerr",
    "GraceMed Midtown (Briarwood) Oakville": "GraceMed Midtown",
    "GraceMed Olde Oakville": "GraceMed Olde",
}

ENTITY_EXCLUSIONS = [
    "APT Injection Training",
    "Green Tea With Me Esthetics",
    "Leela Eco Spa - Oakville",
    "Kefi Wellness Centre",
    "Holistic Med Group",
    "Monterella Boutique & Spa",
]

# --- Framing Keywords ---
ENDORSED_KEYWORDS = [
    "highly regarded", "known for", "trusted", "experienced",
    "best", "top", "recommended", "excellent", "reputable",
    "well regarded", "popular", "skilled", "expert",
    "exceptional", "renowned", "leading", "premier",
    "specializes", "specializing", "dedicated", "natural results",
    "conservative", "careful"
]

EXISTENCE_ONLY_KEYWORDS = [
    "also located", "another option", "you might also",
    "there is also", "additionally", "as well",
    "other clinics include", "also in oakville",
    "other options include", "you could also consider",
    "there are also"
]

FRAMING_WINDOW_CHARS = 250

# --- Dermatologist Flag ---
DERMATOLOGIST_FLAG_TERMS = [
    "dermatologist", "dermatology", "dermatological",
    "skin specialist", "physician", "medical doctor", "MD"
]

# --- File Paths ---
QUERY_CLUSTER_FILE = "visivle_query_cluster_v1.json"
ENTITIES_OUTPUT_FILE = "entities.json"
RAW_RESPONSES_FILE = "raw_responses.json"
PARSED_RESULTS_FILE = "parsed_results.json"
UNKNOWN_ENTITIES_FILE = "unknown_entities.json"
GPT_SUMMARY_CSV = "visivle_gpt_summary.csv"
GEMINI_SUMMARY_CSV = "visivle_gemini_summary.csv"
COMPARISON_CSV = "visivle_comparison.csv"

# --- Rate Limiting ---
DELAY_BETWEEN_CALLS_SECONDS = 1.5