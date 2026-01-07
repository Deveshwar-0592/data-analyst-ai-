# app.py
from flask import Flask, request, jsonify, session
import os
import db
import gemini_client 
import ml_engine

app = Flask(__name__, static_folder='static', static_url_path='')
app.secret_key = os.getenv("APP_SECRET_KEY", "default_secret_key")

AVAILABLE_FUNCTIONS = {
    "get_table_schema": db.get_table_schema,
    "get_all_tables": db.get_all_tables,
    "count_rows": db.count_rows,
    "get_column_names": db.get_column_names,
    "fetch_data": db.fetch_data,
    "insert_data": db.insert_data,
    "get_row_by_id": db.get_row_by_id,
    "get_data_with_limit": db.get_data_with_limit,
    "get_data_with_offset": db.get_data_with_offset,
    "get_recent_rows": db.get_recent_rows,
    "get_rows_by_condition": db.get_rows_by_condition,
    "get_distinct_values": db.get_distinct_values,
    "get_min_max": db.get_min_max,
    "get_average": db.get_average,
    "get_sum": db.get_sum,
    "get_median": db.get_median,
    "get_mode": db.get_mode,
    "get_standard_deviation": db.get_standard_deviation,
    "get_variance": db.get_variance,
    "get_correlation": db.get_correlation,
    "get_percentiles": db.get_percentiles,
    "get_pivot_data": db.get_pivot_data,
    "check_data_quality": db.check_data_quality,
    "get_windowed_stats": db.get_windowed_stats,
    "get_primary_key": db.get_primary_key,
    "get_foreign_keys": db.get_foreign_keys,
    "get_indexes": db.get_indexes,
    "get_table_info": db.get_table_info,
    "get_database_size": db.get_database_size,
    "get_data_summary": db.get_data_summary,
    "vacuum_database": db.vacuum_database,
    "backup_database": db.backup_database,
    "detect_multivariate_anomalies": ml_engine.detect_multivariate_anomalies,
    "forecast_time_series": ml_engine.forecast_time_series,
    "segment_data": ml_engine.segment_data,
    "extract_keywords": ml_engine.extract_keywords,
    "generate_sql_for_query": gemini_client.generate_sql_for_query,
    "generate_chart": gemini_client.generate_chart,
}

def update_memory(user_text, ai_response):
    h = session.get('history', [])
    h.append({"role": "user", "content": user_text})
    h.append({"role": "assistant", "content": str(ai_response)})
    session['history'] = h[-20:]

@app.route("/")
def index():
    return app.send_static_file('index.html')

@app.route("/api/prompt", methods=["POST"])
def handle_prompt():
    user_input = request.json.get("prompt")
    chat_history = session.get('history', [])
    ai_response = gemini_client.get_ai_plan(user_input, chat_history)
    plan = ai_response.get("plan", [])
    execution_results = {}
    final_response = {}

    try:
        for i, step in enumerate(plan):
            function_name = step.get("function")
            params = step.get("params", {})
            resolved_params = {}

            for key, value in params.items():
                if isinstance(value, str) and value.startswith("step_"):
                    try:
                        idx = int(value.split("_")[1])
                        if idx in execution_results:
                            resolved_params[key] = execution_results[idx]
                        else:
                            return jsonify({"error": f"Missing dependency: {value}"}), 500
                    except:
                        resolved_params[key] = value
                else:
                    resolved_params[key] = value

            if function_name in ["generate_sql_for_query", "generate_chart"] and "user_prompt" not in resolved_params:
                resolved_params["user_prompt"] = user_input

            if function_name == "format_message":
                template = resolved_params.get("template", "")
                v = resolved_params.get("value", "")
                final_response["message"] = template.replace("{value}", str(v))
                continue

            if function_name in AVAILABLE_FUNCTIONS:
                try:
                    func = AVAILABLE_FUNCTIONS[function_name]
                    try:
                        result = func(**resolved_params)
                    except Exception as e:
                        return jsonify({"error": str(e)}), 500

                    execution_results[i] = result
                except Exception as e:
                    return jsonify({"error": f"Step {i} failed in {function_name}: {str(e)}"}), 500

                if function_name == "generate_chart":
                    final_response["chart"] = result
                elif isinstance(result, list):
                    final_response["data"] = result
                elif isinstance(result, dict) and "message" in result:
                    final_response["message"] = result["message"]

        update_memory(user_input, final_response.get("message", "done"))
        return jsonify(final_response)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True, port=5000)
