"""
main.py (V2.3 - Fixed Imports & Skip Logic)
"""
import sys
import os
import time
import config # This line fixes the NameError

def run_step(step_name, func):
    print(f"\n{'='*55}")
    print(f"  {step_name}")
    print(f"{'='*55}")
    start = time.time()
    try:
        func()
        elapsed = round(time.time() - start, 1)
        print(f"  ✓ Completed in {elapsed}s")
    except Exception as e:
        print(f"  ✗ FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

def main():
    print("\n")
    print("  ██╗   ██╗██╗███████╗██╗██╗   ██╗██╗     ███████╗")
    print("  ██║   ██║██║██╔════╝██║██║   ██║██║     ██╔════╝")
    print("  ██║   ██║██║███████╗██║██║   ██║██║     █████╗  ")
    print("  ╚██╗ ██╔╝██║╚════██║██║╚██╗ ██╔╝██║     ██╔══╝  ")
    print("   ╚████╔╝ ██║███████║██║ ╚████╔╝ ███████╗███████╗")
    print("    ╚═══╝  ╚═╝╚══════╝╚═╝  ╚═══╝  ╚══════╝╚══════╝")
    print("\n  Retrieval Sweep v2 — Oakville, Ontario")
    # Updated to reflect your 2.5 model upgrade
    print(f"  Models: {config.GPT_MODEL} + {config.GEMINI_MODEL} | Queries: 27\n")

    # Validate environment
    missing = []
    for name, val in [
        ("OPENAI_API_KEY", config.OPENAI_API_KEY),
        ("GEMINI_API_KEY", config.GEMINI_API_KEY),
        ("GOOGLE_PLACES_API_KEY", config.GOOGLE_PLACES_API_KEY)
    ]:
        if not val:
            missing.append(name)
    if missing:
        print(f"  ✗ Missing environment variables: {', '.join(missing)}")
        sys.exit(1)
    print("  ✓ All API keys present\n")

    from entity_dictionary import build_entity_dictionary
    from query_runner import run_queries
    from response_parser import parse_responses
    from output_builder import build_outputs

    # STEP 1: SKIP IF DATA EXISTS
    if os.path.exists(config.ENTITIES_OUTPUT_FILE):
        print(f"  ℹ {config.ENTITIES_OUTPUT_FILE} found. Skipping Google Places API call.")
    else:
        run_step("Step 1: Build Entity Dictionary", build_entity_dictionary)

    # STEP 2 BYPASS: Check for raw_responses.json
    if os.path.exists(config.RAW_RESPONSES_FILE):
        print(f"  ℹ {config.RAW_RESPONSES_FILE} found. Skipping Query Sweep.")
    else:
        run_step("Step 2: Run Query Sweep", run_queries)

    # Always run Step 3 and 4 to ensure CSVs are fresh
    run_step("Step 3: Parse Responses", parse_responses)
    run_step("Step 4: Build Output Files", build_outputs)

    print(f"\n{'='*55}")
    print("  SWEEP COMPLETE. Check your CSV files for results.")
    print(f"{'='*55}\n")

if __name__ == "__main__":
    main()