import openai
import json
import os
from dotenv import load_dotenv

load_dotenv()
client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def _call(system_prompt, user_content):
    """Single reusable API call that returns a parsed JSON dict."""
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        response_format={"type": "json_object"},
    )
    return json.loads(response.choices[0].message.content)


def analyze_strategy_text(text):
    """
    Multi-step extraction pipeline:
      Step 1 — Extract strategic intent + pillar names (skeleton)
      Step 2 — For each pillar, extract its tactics and success indicators
      Step 3 — Extract the RACI accountability map
      Step 4 — Merge into final nested JSON
    """

    # --- Step 1: Skeleton ---
    skeleton = _call(
        system_prompt="""
        You are extracting the high-level skeleton of a strategic plan.
        Return JSON with exactly two keys:
        - "strategic_intent": a single string — the organization's overarching goal or updated vision.
        - "pillar_names": a list of strings — the main strategic pillars or focus areas (usually 3-5).
        Return ONLY valid JSON. Do not include tactics, indicators, or RACI.
        """,
        user_content=text,
    )

    strategic_intent = skeleton.get("strategic_intent", "")
    pillar_names = skeleton.get("pillar_names", [])

    # --- Step 2: Per-pillar tactics and success indicators ---
    pillars = []
    for pillar_name in pillar_names:
        pillar_data = _call(
            system_prompt=f"""
            You are extracting detailed content from a strategic plan for ONE specific pillar.
            The pillar is: "{pillar_name}"

            Search the entire document for content related to this pillar and return JSON with:
            - "name": the pillar name (exactly as given above)
            - "tactics": a list of specific action items, projects, or implementation steps tied to this pillar
            - "success_indicators": a list of measurable metrics or KPIs tied to this pillar

            If a tactic or indicator could belong to multiple pillars, include it where it fits best.
            Return ONLY valid JSON.
            """,
            user_content=text,
        )
        pillars.append({
            "name": pillar_name,
            "tactics": pillar_data.get("tactics", []),
            "success_indicators": pillar_data.get("success_indicators", []),
        })

    # --- Step 3: RACI accountability map ---
    raci = _call(
        system_prompt=f"""
        You are extracting the accountability/RACI section from a strategic plan.
        The confirmed pillar names are: {json.dumps(pillar_names)}

        Return JSON with a single key "accountability_map" whose value is a dictionary.
        Each key is a pillar name (match as closely as possible to the list above).
        Each value is a dict with keys: "Responsible", "Accountable", "Consulted", "Informed"
        — each containing a list of role/person strings.

        Return ONLY valid JSON.
        """,
        user_content=text,
    )

    # --- Step 4: Merge ---
    return {
        "strategic_intent": strategic_intent,
        "pillars": pillars,
        "accountability_map": raci.get("accountability_map", {}),
    }
