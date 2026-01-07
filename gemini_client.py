# gemini_client.py
import google.generativeai as genai
import os
import json
import random
import db

API_KEYS = [
    "YOUR_API_KEY"
]

def generate_with_key_rotation(prompt):
    for key in API_KEYS:
        genai.configure(api_key=key)
        model = genai.GenerativeModel("gemini-2.0-flash")
        try:
            return model.generate_content(prompt)
        except:
            continue
    raise Exception("All API keys failed")

def get_ai_plan(user_prompt, chat_history=[]):
    tables = db.get_all_tables()
    if not tables:
        return {"plan": [{"function": "format_message", "params": {"template": "Database empty"}}]}

    context = "\n".join(
        [f"- {row['name']}: {db.get_table_schema(row['name'])}" for row in tables]
    )

    prompt = f"""
    Produce JSON plan for query: {user_prompt}
    tables:
    {context}
    Return only JSON.
    """

    resp = generate_with_key_rotation(prompt)
    text = resp.text.strip()

    if "```" in text:
        text = text.split("```")[1].replace("json", "").strip()

    try:
        plan = json.loads(text)
    except:
        return {"plan": [{"function": "format_message", "params": {"template": "JSON parse error"}}]}

    for step in plan.get("plan", []):
        if "function" not in step:
            if "tool" in step:
                step["function"] = step["tool"]
            else:
                step["function"] = "format_message"

    return plan

def generate_sql_for_query(user_prompt, limit=100, **kwargs):
    tables = db.get_all_tables()
    table = tables[0]['name']
    schema = db.get_table_schema(table)
    prompt = f"Generate SQL for: {user_prompt}. Schema: {schema}. Limit {limit}. Return only SQL."

    try:
        r = generate_with_key_rotation(prompt).text
        cleaned = r.replace("```", "").lower().strip()
        if "select" not in cleaned:
            return f"SELECT * FROM {table} LIMIT {limit}"

        if "select" in cleaned:
            cleaned = cleaned[cleaned.index("select"):]
            return cleaned
    except:
        return f"SELECT * FROM {table} LIMIT {limit}"

def generate_chart(data, user_prompt, **kwargs):
    prompt = f"Make Chart.js config. Data sample: {str(data[:5])}"
    try:
        r = generate_with_key_rotation(prompt).text
        if "```" in r:
            r = r.split("```")[1].replace("json", "")
        return json.loads(r)
    except:
        return {"error": "chart fail"}
