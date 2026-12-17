from functools import wraps

from bson import ObjectId
from bson.errors import InvalidId
from flask import (
    Blueprint,
    abort,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask_jwt_extended import get_jwt_identity, jwt_required, verify_jwt_in_request
from flask_jwt_extended.exceptions import JWTExtendedException
from jwt.exceptions import PyJWTError

from db import get_db, get_groups
from routes.helpers import (
    get_user_or_401,
    required_level_for_problem,
)
from routes.problems import ensure_progress, get_problem_detail
from services.gamification import can_access_difficulty


pages = Blueprint("pages", __name__)
THEME_COLOR = "#4F46E5"
BACKGROUND_COLOR = "#F6F7FB"


# Public pages ignore invalid tokens; protected pages redirect when verification fails.
def _optional_page_identity():
    try:
        verify_jwt_in_request(optional=True)
    except (JWTExtendedException, PyJWTError):
        return None
    return get_jwt_identity()


def page_login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        try:
            verify_jwt_in_request()
        except (JWTExtendedException, PyJWTError):
            return redirect(url_for("pages.login_page", next=request.path))
        return view(*args, **kwargs)

    return wrapped


@pages.get("/")
def home():
    return render_template("base.html", current_user=_optional_page_identity())


@pages.get("/login")
def login_page():
    return render_template("login.html", current_user=None)


@pages.get("/register")
def register_page():
    return render_template("register.html", current_user=_optional_page_identity())


@pages.get("/health")
def health():
    return jsonify(status="ok")


@pages.get("/manifest.json")
def web_manifest():
    response = jsonify(
        {
            "name": "Verdict",
            "short_name": "Verdict",
            "start_url": "/problems",
            "scope": "/",
            "display": "standalone",
            "background_color": BACKGROUND_COLOR,
            "theme_color": THEME_COLOR,
            "icons": [
                {
                    "src": "/static/icons/icon-192.png",
                    "sizes": "192x192",
                    "type": "image/png",
                    "purpose": "any maskable",
                },
                {
                    "src": "/static/icons/icon-512.png",
                    "sizes": "512x512",
                    "type": "image/png",
                    "purpose": "any maskable",
                },
            ],
        }
    )
    response.mimetype = "application/manifest+json"
    return response


@pages.get("/sw.js")
def service_worker():
    response = send_from_directory(
        current_app.static_folder,
        "sw.js",
        mimetype="application/javascript",
    )
    response.headers["Cache-Control"] = "no-cache"
    return response


@pages.get("/offline")
def offline_page():
    return render_template("offline.html")


@pages.get("/problems")
@page_login_required
def problem_list_page():
    return render_template(
        "problems.html",
        current_user=get_jwt_identity(),
        active_nav="problems",
    )


@pages.get("/profile")
@page_login_required
def profile_page():
    return render_template(
        "profile.html",
        current_user=get_jwt_identity(),
        active_nav="profile",
    )


@pages.get("/leaderboard")
@page_login_required
def leaderboard_page():
    return render_template(
        "leaderboard.html",
        current_user=get_jwt_identity(),
        active_nav="leaderboard",
    )


@pages.get("/groups")
@page_login_required
def groups_page():
    return render_template(
        "groups.html",
        current_user=get_jwt_identity(),
        active_nav="groups",
    )


@pages.get("/groups/<group_id>")
@page_login_required
def group_detail_page(group_id):
    try:
        parsed_id = ObjectId(group_id)
    except (InvalidId, TypeError):
        abort(404)

    database = get_db()
    user, error = get_user_or_401(database)
    if error is not None:
        abort(404)
    group = get_groups().find_one({"_id": parsed_id, "members": user["_id"]})
    if group is None:
        abort(404)

    members = group.get("members", [])
    page_group = {
        "id": str(group["_id"]),
        "name": group["name"],
        "invite_code": group["invite_code"],
        "member_count": len(members),
        "is_owner": bool(members) and members[0] == user["_id"],
    }
    return render_template(
        "group_detail.html",
        current_user=get_jwt_identity(),
        active_nav="groups",
        group=page_group,
    )


@pages.get("/problems/<slug>")
@page_login_required
def problem_detail_page(slug):
    database = get_db()
    problem_record = database["problems"].find_one({"slug": slug})
    if problem_record is None:
        return "Problem not found.", 404

    user, error = get_user_or_401(database)
    if error is not None:
        return error
    if not can_access_difficulty(user, problem_record["difficulty"]):
        locked_problem = {
            "slug": problem_record["slug"],
            "title": problem_record["title"],
            "difficulty": problem_record["difficulty"],
        }
        return (
            render_template(
                "problem_detail.html",
                current_user=get_jwt_identity(),
                active_nav="problems",
                problem=locked_problem,
                locked=True,
                required_level=required_level_for_problem(problem_record),
            ),
            403,
        )

    ensure_progress(database, user, problem_record)
    problem = get_problem_detail(slug)
    return render_template(
        "problem_detail.html",
        current_user=get_jwt_identity(),
        active_nav="problems",
        problem=problem,
        locked=False,
    )
