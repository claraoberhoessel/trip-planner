import json
import os
from flask import render_template, request, session, redirect, url_for, jsonify, flash
from flask_login import login_required, current_user
from services.recommender import get_recommendations
from services.itinerary_builder import build_itinerary
from services.route_planner import build_route
from app.extensions import db
from app.models.saved_trip import SavedTrip
from . import main_bp

TOTAL_QUESTIONS = 13


def _load_destinations():
    path = os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "destinations.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@main_bp.route("/")
def landing():
    return render_template("landing.html")


@main_bp.route("/quiz")
def quiz():
    step = int(request.args.get("step", 1))
    if step < 1 or step > TOTAL_QUESTIONS:
        return redirect(url_for("main.quiz", step=1))
    return render_template("quiz.html", step=step, total=TOTAL_QUESTIONS)


@main_bp.route("/quiz/submit", methods=["POST"])
def quiz_submit():
    step = int(request.form.get("step", 1))
    answers = session.get("answers", {})

    if step == 1:
        answers["origin"] = request.form.get("origin", "").strip()
    elif step == 2:
        answers["days"] = int(request.form.get("days", 7))
    elif step == 3:
        answers["budget"] = int(request.form.get("budget", 1500))
    elif step == 4:
        answers["travellers"] = int(request.form.get("travellers", 1))
        answers["group_type"] = request.form.get("group_type", "solo")
    elif step == 5:
        answers["travel_style"] = request.form.getlist("travel_style")
    elif step == 6:
        answers["pace"] = request.form.get("pace", "balanced")
    elif step == 7:
        answers["food"] = request.form.getlist("food")
    elif step == 8:
        answers["accommodation"] = request.form.get("accommodation", "hotel")
    elif step == 9:
        answers["interests"] = request.form.getlist("interests")
    elif step == 10:
        answers["month"] = int(request.form.get("month", 6))
    elif step == 11:
        answers["climate"] = request.form.getlist("climate")
    elif step == 12:
        answers["vibe"] = request.form.getlist("vibe")
    elif step == 13:
        answers["transport"] = request.form.getlist("transport")

    session["answers"] = answers

    if step >= TOTAL_QUESTIONS:
        return redirect(url_for("main.results"))
    return redirect(url_for("main.quiz", step=step + 1))


@main_bp.route("/results")
def results():
    answers = session.get("answers", {})
    if not answers:
        return redirect(url_for("main.quiz", step=1))
    data = get_recommendations(answers)
    return render_template("results.html", **data)


@main_bp.route("/itinerary/<dest_id>")
def itinerary(dest_id):
    answers = session.get("answers", {})
    if not answers:
        return redirect(url_for("main.quiz", step=1))

    all_dests = _load_destinations()
    dest_map = {d["id"]: d for d in all_dests}

    if dest_id not in dest_map:
        return redirect(url_for("main.results"))

    primary = dest_map[dest_id]
    trip_mode = answers.get("trip_mode", "single")

    if trip_mode == "hopping":
        route = build_route(primary, all_dests, answers)
    else:
        days = answers.get("days", 7)
        route = [{**primary, "nights": days}]

    itinerary_data = build_itinerary(answers, route)

    is_saved = False
    if current_user.is_authenticated:
        is_saved = SavedTrip.query.filter_by(
            user_id=current_user.id, destination_id=dest_id
        ).first() is not None

    return render_template("itinerary.html", dest_id=dest_id, is_saved=is_saved, **itinerary_data)


@main_bp.route("/itinerary/<dest_id>/save", methods=["POST"])
@login_required
def save_trip(dest_id):
    answers = session.get("answers", {})
    all_dests = _load_destinations()
    dest_map = {d["id"]: d for d in all_dests}

    if dest_id not in dest_map or not answers:
        flash("Couldn't save — please complete the quiz first.", "error")
        return redirect(url_for("main.results"))

    existing = SavedTrip.query.filter_by(user_id=current_user.id, destination_id=dest_id).first()
    if not existing:
        dest = dest_map[dest_id]
        trip = SavedTrip(
            user_id=current_user.id,
            destination_id=dest_id,
            destination_name=f"{dest['name']}, {dest['country']}",
            answers_json=json.dumps(answers),
        )
        db.session.add(trip)
        db.session.commit()
        flash("Trip saved! View it anytime in My Trips.", "success")

    return redirect(url_for("main.itinerary", dest_id=dest_id))


@main_bp.route("/itinerary/<dest_id>/unsave", methods=["POST"])
@login_required
def unsave_trip(dest_id):
    trip = SavedTrip.query.filter_by(user_id=current_user.id, destination_id=dest_id).first()
    if trip:
        db.session.delete(trip)
        db.session.commit()
        flash("Trip removed from your saved trips.", "info")
    return redirect(url_for("main.itinerary", dest_id=dest_id))


@main_bp.route("/trips")
@login_required
def trips():
    saved = SavedTrip.query.filter_by(user_id=current_user.id).order_by(SavedTrip.saved_at.desc()).all()
    has_session = bool(session.get("answers"))
    return render_template("trips.html", saved_trips=saved, has_session=has_session)


@main_bp.route("/api/destinations/search")
def search_destinations():
    q = request.args.get("q", "").lower()
    dests = _load_destinations()
    matches = [
        {"id": d["id"], "name": d["name"], "country": d["country"]}
        for d in dests
        if q in d["name"].lower() or q in d["country"].lower()
    ]
    return jsonify(matches[:8])
