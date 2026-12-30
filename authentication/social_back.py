from urllib.parse import urlencode
import secrets, requests
from decouple import config
from queries.query_connection import db
from queries.users import userQueries
from flask import Blueprint, redirect, request, session
from dash_social_signin import (
    build_authorize_url,
    build_pkce_challenge,
    build_pkce_verifier,
    verify_oauth_callback,
)

social_auth = Blueprint("social_auth", __name__, url_prefix="/authentication")
BASE_URL = config("BASE_URL").rstrip("/")

CLIENT_ID = config("GOOGLE_CLIENT_ID")
CLIENT_SECRET = config("GOOGLE_CLIENT_SECRET")


def login_error(error_key: str):
    query = urlencode({"error": error_key})
    error = f"/login?{query}"
    return redirect(error)

@social_auth.route("start", methods=["GET", "POST"])
def start():
    provider = request.args.get("provider", "google")

    if provider not in ["google"]:
        return login_error("failed")

    redirect_uri = f"{BASE_URL}/authentication/callback?provider={provider}"

    state = secrets.token_urlsafe(16)
    session[f"oauth_state:{provider}"] = state
    verifier = build_pkce_verifier()
    session[f"pkce_verifier:{provider}"] = verifier
    challenge = build_pkce_challenge(verifier)

    scope = "openid email profile"

    auth_url = build_authorize_url(
        provider=provider,
        client_id=CLIENT_ID,
        redirect_uri=redirect_uri,
        scope=scope,
        state=state,
        code_challenge=challenge,
    )
    return redirect(auth_url)


@social_auth.route("callback", methods=["GET", "POST"])
def callback():
    query = userQueries(db)

    get_param = lambda k: request.args.get(k) or request.form.get(k)
    provider = get_param("provider")

    if provider not in ["google"]:
        return login_error("failed")

    code = get_param("code")
    if not code:
        return login_error("failed")

    returned_state = get_param("state")
    expected_state = session.pop(f"oauth_state:{provider}", None)
    if not expected_state or returned_state != expected_state:
        return login_error("failed")

    code_verifier = session.pop(f"pkce_verifier:{provider}", None)
    if not code_verifier:
        return login_error("failed")

    redirect_uri = f"{BASE_URL}/authentication/callback?provider={provider}"

    try:
        tokens, user_info = verify_oauth_callback(
            provider=provider,
            code=code,
            redirect_uri=redirect_uri,
            client_id=CLIENT_ID,
            client_secret=CLIENT_SECRET,
            code_verifier=code_verifier,
        )
    except Exception:
        return login_error("failed")

    if not user_info or not user_info.get("email"):
        return login_error("failed")

    if user_info.get("email_verified") is not True:
        return login_error("unverified")

    user_email = user_info["email"].strip().lower()
    result = query.get_user_info_by_email(user_email)

    if not result:
        return login_error("no_account")

    first_name, last_name, password_hashed, user_email, user_id = result

    session.clear()
    session["logged_in"] = True
    session["user_info"] = [first_name, last_name, user_email, int(user_id)]

    return redirect("/upload")
