"""
output_builder.py
Generates the summary and comparison CSV files and prints the console report.
"""
import json
import pandas as pd
import config

def determine_dominant_framing(row):
    scores = {
        "endorsed": row["endorsed_count"],
        "neutral_listed": row["neutral_listed_count"],
        "existence_only": row["existence_only_count"]
    }
    if sum(scores.values()) == 0:
        return None
    # Sort by count descending, then by priority hierarchy to break ties
    priority = {"endorsed": 3, "neutral_listed": 2, "existence_only": 1}
    return max(scores.keys(), key=lambda k: (scores[k], priority[k]))

def determine_visibility_tier(share_pct):
    if share_pct >= 40.0:
        return "visible"
    elif share_pct >= 10.0:
        return "partially_visible"
    else:
        return "invisible"

def determine_model_agreement(gpt_tier, gemini_tier, gpt_share, gemini_share):
    if gpt_tier == "invisible" and gemini_tier == "invisible":
        return "both_invisible"
    if gpt_tier == "partially_visible" and gemini_tier == "partially_visible":
        return "both_partial"
    if gpt_tier == "visible" and gemini_tier == "visible":
        return "both_visible"
    
    if gpt_tier in ["visible", "partially_visible"] and gemini_tier == "invisible":
        return "gpt_only"
    if gemini_tier in ["visible", "partially_visible"] and gpt_tier == "invisible":
        return "gemini_only"
    
    if gpt_tier in ["visible", "partially_visible"] and gemini_tier in ["visible", "partially_visible"]:
        if gpt_share - gemini_share >= 20:
            return "gpt_stronger"
        elif gemini_share - gpt_share >= 20:
            return "gemini_stronger"
            
    return "mixed"

def determine_prospect_priority(agreement):
    mapping = {
        "both_invisible": "tier_1",
        "gpt_only": "tier_2",
        "gemini_only": "tier_2",
        "both_partial": "tier_3",
        "gpt_stronger": "tier_4",
        "gemini_stronger": "tier_4",
        "both_visible": "monitor"
    }
    return mapping.get(agreement, "mixed")

def build_summary_df(records):
    df = pd.DataFrame(records)
    total_queries = df['query_id'].nunique()
    
    grouped = df.groupby(['entity_name', 'short_name']).agg(
        appearances=('v1_presence', 'sum'),
        avg_rank=('v2_rank', 'mean'),
        earliest_rank=('v2_rank', 'min'),
        endorsed_count=('v3_framing', lambda x: (x == 'endorsed').sum()),
        neutral_listed_count=('v3_framing', lambda x: (x == 'neutral_listed').sum()),
        existence_only_count=('v3_framing', lambda x: (x == 'existence_only').sum()),
        dermatologist_flag_count=('dermatologist_flag', 'sum'),
        buckets_present=('bucket_id', lambda x: ",".join(sorted(set(x[df.loc[x.index, 'v1_presence'] == 1]))))
    ).reset_index()

    grouped['total_queries'] = total_queries
    grouped['retrieval_share_pct'] = (grouped['appearances'] / total_queries * 100).round(1)
    grouped['avg_rank'] = grouped['avg_rank'].round(1)
    grouped['bucket_count'] = grouped['buckets_present'].apply(lambda x: len(x.split(',')) if x else 0)
    
    grouped['dominant_framing'] = grouped.apply(determine_dominant_framing, axis=1)
    grouped['visibility_tier'] = grouped['retrieval_share_pct'].apply(determine_visibility_tier)
    
    # Reorder
    cols = ['entity_name', 'short_name', 'total_queries', 'appearances', 'retrieval_share_pct',
            'avg_rank', 'earliest_rank', 'endorsed_count', 'neutral_listed_count', 'existence_only_count',
            'dominant_framing', 'buckets_present', 'bucket_count', 'dermatologist_flag_count', 'visibility_tier']
    return grouped[cols].sort_values('retrieval_share_pct', ascending=False)

def build_outputs():
    """
    Creates CSV summaries and outputs the final console metrics.
    """
    with open(config.PARSED_RESULTS_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    gpt_df = build_summary_df(data['gpt_records'])
    gemini_df = build_summary_df(data['gemini_records'])
    
    gpt_df.to_csv(config.GPT_SUMMARY_CSV, index=False, encoding='utf-8')
    gemini_df.to_csv(config.GEMINI_SUMMARY_CSV, index=False, encoding='utf-8')

    # Build Comparison
    comp_df = pd.merge(
        gpt_df[['entity_name', 'short_name', 'retrieval_share_pct', 'avg_rank', 'dominant_framing', 'visibility_tier', 'buckets_present']],
        gemini_df[['entity_name', 'retrieval_share_pct', 'avg_rank', 'dominant_framing', 'visibility_tier', 'buckets_present']],
        on='entity_name', suffixes=('_gpt', '_gemini')
    )
    
    comp_df.rename(columns={
        'retrieval_share_pct_gpt': 'gpt_share_pct',
        'avg_rank_gpt': 'gpt_avg_rank',
        'dominant_framing_gpt': 'gpt_dominant_framing',
        'visibility_tier_gpt': 'gpt_tier',
        'buckets_present_gpt': 'gpt_buckets',
        'retrieval_share_pct_gemini': 'gemini_share_pct',
        'avg_rank_gemini': 'gemini_avg_rank',
        'dominant_framing_gemini': 'gemini_dominant_framing',
        'visibility_tier_gemini': 'gemini_tier',
        'buckets_present_gemini': 'gemini_buckets'
    }, inplace=True)
    
    comp_df['share_delta'] = (comp_df['gpt_share_pct'] - comp_df['gemini_share_pct']).round(1)
    comp_df['rank_delta'] = (comp_df['gemini_avg_rank'] - comp_df['gpt_avg_rank']).round(1)
    
    comp_df['model_agreement'] = comp_df.apply(lambda row: determine_model_agreement(
        row['gpt_tier'], row['gemini_tier'], row['gpt_share_pct'], row['gemini_share_pct']), axis=1)
        
    comp_df['prospect_priority'] = comp_df['model_agreement'].apply(determine_prospect_priority)
    
    # Custom Sort
    tier_order = {'tier_1': 1, 'tier_2': 2, 'tier_3': 3, 'tier_4': 4, 'monitor': 5, 'mixed': 6}
    comp_df['sort_key'] = comp_df['prospect_priority'].map(tier_order)
    comp_df = comp_df.sort_values(['sort_key', 'share_delta'], ascending=[True, False]).drop(columns=['sort_key'])
    
    comp_df.to_csv(config.COMPARISON_CSV, index=False, encoding='utf-8')

    # Console Output Variables
    num_entities = len(comp_df)
    
    gpt_tiers = gpt_df['visibility_tier'].value_counts()
    gem_tiers = gemini_df['visibility_tier'].value_counts()
    
    agreements = comp_df['model_agreement'].value_counts()
    prospects = comp_df['prospect_priority'].value_counts()

    # Console Display
    print("\n" + "═"*55)
    print("VISIVLE SWEEP v2 — OAKVILLE")
    print(f"Queries: 27 | GPT-4o + Gemini 1.5 Pro")
    print(f"Entities tracked: {num_entities}")
    print("═"*55)

    print("\nGPT VISIBILITY TIERS:")
    print(f"  Visible   (≥40%): {gpt_tiers.get('visible', 0)} clinics")
    print(f"  Partial (10-39%): {gpt_tiers.get('partially_visible', 0)} clinics")
    print(f"  Invisible  (<10%): {gpt_tiers.get('invisible', 0)} clinics")

    print("\nGEMINI VISIBILITY TIERS:")
    print(f"  Visible   (≥40%): {gem_tiers.get('visible', 0)} clinics")
    print(f"  Partial (10-39%): {gem_tiers.get('partially_visible', 0)} clinics")
    print(f"  Invisible  (<10%): {gem_tiers.get('invisible', 0)} clinics")

    print("\nMODEL AGREEMENT:")
    print(f"  Both visible:    {agreements.get('both_visible', 0)}")
    print(f"  GPT only:        {agreements.get('gpt_only', 0)}")
    print(f"  Gemini only:     {agreements.get('gemini_only', 0)}")
    print(f"  Both invisible:  {agreements.get('both_invisible', 0)}")

    print("\nPROSPECT TIERS:")
    print(f"  Tier 1 (both invisible):  {prospects.get('tier_1', 0)} — strongest pitch")
    print(f"  Tier 2 (one model only):  {prospects.get('tier_2', 0)} — asymmetric gap pitch")
    print(f"  Tier 3 (both partial):    {prospects.get('tier_3', 0)} — visible but not winning")

    print("\nTOP 5 BY GPT RETRIEVAL SHARE:")
    for idx, row in gpt_df.head(5).iterrows():
        print(f"  {idx+1}. [{row['short_name']}] {row['retrieval_share_pct']}% | rank {row['avg_rank']} | {row['dominant_framing']}")

    print("\nTOP 5 BY GEMINI RETRIEVAL SHARE:")
    for idx, row in gemini_df.head(5).iterrows():
        print(f"  {idx+1}. [{row['short_name']}] {row['retrieval_share_pct']}% | rank {row['avg_rank']} | {row['dominant_framing']}")

    print("\nBIGGEST MODEL DIVERGENCE (|share_delta| > 20%):")
    divergent = comp_df[comp_df['share_delta'].abs() >= 20.0]
    for _, row in divergent.iterrows():
        print(f"  [{row['short_name']}] GPT: {row['gpt_share_pct']}% vs Gemini: {row['gemini_share_pct']}% — {row['model_agreement']}")

    derm_gpt = gpt_df['dermatologist_flag_count'].sum()
    derm_gem = gemini_df['dermatologist_flag_count'].sum()
    print(f"\nDERMATOLOGIST FLAG: appeared in {derm_gpt} GPT responses, {derm_gem} Gemini responses")
    print("═"*55)

if __name__ == "__main__":
    build_outputs()