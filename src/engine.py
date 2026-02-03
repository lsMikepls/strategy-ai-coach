import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def analyze_strategy_text(plan_text):
    """
    Takes a raw string of a strategic plan and returns 
    a structured Horizon-style overview.
    """
    
    system_instruction = """
    You are the Horizon Strategy AI Coach. 
    Analyze the provided strategic plan text and return a structured summary with these exact headings:
    
    1. NORTH STAR: The ultimate goal of the organization.
    2. STRATEGIC PILLARS: List the 3-5 main categories of work.
    3. KEY DELIVERABLES: List specific tangible outputs mentioned.
    4. GAPS: Identify any goals that are missing clear owners or deadlines.
    
    Tone: Professional, empathetic, and facilitative.
    """

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": f"Here is the strategy plan text: {plan_text}"}
            ],
            temperature=0.3
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"An error occurred: {e}"