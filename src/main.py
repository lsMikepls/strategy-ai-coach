from src.engine import analyze_strategy_text

sample_plan = """
Our goal is to become the leading sustainable coffee roaster in Seattle.
Pillar 1: Sourcing. Deliverable: Signed contracts with 3 fair-trade farms.
Pillar 2: Distribution. We need to get into 50 local grocery stores by December.
Pillar 3: Brand. Build a website.
"""

if __name__ == "__main__":
    print("--- Starting AI Strategy Analysis ---")
    result = analyze_strategy_text(sample_plan)
    print(result)