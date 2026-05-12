import json
import os
from flask import Flask, render_template, request, session, redirect, url_for, jsonify
from services.recommender import get_recommendations
from services.itinerary_builder import build_itinerary
from services.route_planner import build_route

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "trip-planner-dev-key-2024")

TOTAL_QUESTIONS = 10


def _load_destinations():
    path = os.path.join(os.path.dirname(__file__), "data", "destinations.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/quiz")
def quiz():
    step = int(request.args.get("step", 1))
    if step < 1 or step > TOTAL_QUESTIONS:
        return redirect(url_for("quiz", step=1))
    return render_template("quiz.html", step=step, total=TOTAL_QUESTIONS)


@app.route("/quiz/submit", methods=["POST"])
def quiz_submit():
    """Save one quiz step answer to session and advance."""
    step = int(request.form.get("step", 1))
    answers = session.get("answers", {})

    # Parse each step's payload
    if step == 1:
        answers["origin"] = request.form.get("origin", "").strip()
    elif step == 2:
        answers["days"] = int(request.form.get("days", 7))
        # Derive month from today for season scoring (simplified)
        from datetime import date
        answers["month"] = date.today().month
    elif step == 3:
        answers["budget"] = int(request.form.get("budget", 1500))
    elif step == 4:
        answers["travellers"] = int(request.form.get("travellers", 1))
        answers["group_type"] = request.form.get("group_type", "solo")
    elif step == 5:
        answers["travel_style"] = request.form.get("travel_style", "city")
    elif step == 6:
        answers["pace"] = request.form.get("pace", "balanced")
    elif step == 7:
        answers["food"] = request.form.getlist("food")
    elif step == 8:
        answers["accommodation"] = request.form.get("accommodation", "hotel")
    elif step == 9:
        answers["interests"] = request.form.getlist("interests")
    elif step == 10:
        answers["trip_mode"] = request.form.get("trip_mode", "single")

    session["answers"] = answers

    if step >= TOTAL_QUESTIONS:
        return redirect(url_for("results"))
    return redirect(url_for("quiz", step=step + 1))


@app.route("/results")
def results():
    answers = session.get("answers", {})
    if not answers:
        return redirect(url_for("quiz", step=1))
    data = get_recommendations(answers)
    return render_template("results.html", **data)


@app.route("/itinerary/<dest_id>")
def itinerary(dest_id):
    answers = session.get("answers", {})
    if not answers:
        return redirect(url_for("quiz", step=1))

    all_dests = _load_destinations()
    dest_map = {d["id"]: d for d in all_dests}

    if dest_id not in dest_map:
        return redirect(url_for("results"))

    primary = dest_map[dest_id]
    trip_mode = answers.get("trip_mode", "single")

    if trip_mode == "hopping":
        route = build_route(primary, all_dests, answers)
    else:
        days = answers.get("days", 7)
        route = [{**primary, "nights": days}]

    itinerary_data = build_itinerary(answers, route)
    return render_template("itinerary.html", **itinerary_data)


@app.route("/api/destinations/search")
def search_destinations():
    """Autocomplete endpoint for origin city search."""
    q = request.args.get("q", "").lower()
    dests = _load_destinations()
    matches = [
        {"id": d["id"], "name": d["name"], "country": d["country"]}
        for d in dests
        if q in d["name"].lower() or q in d["country"].lower()
    ]
    return jsonify(matches[:8])


if __name__ == "__main__":
    app.run(debug=True)
