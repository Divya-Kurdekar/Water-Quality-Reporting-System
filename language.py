
from flask import Blueprint, session, redirect, url_for, request, flash
from translations import TRANSLATIONS

language_bp = Blueprint("language", __name__)

SUPPORTED_LANGUAGES = {
    "en": "English",
    "kn": "ಕನ್ನಡ"
}


def translate(key):
    language = session.get("language", "en")

    selected = TRANSLATIONS.get(language, TRANSLATIONS["en"])

    return selected.get(
        key,
        TRANSLATIONS["en"].get(key, key)
    )


@language_bp.route("/set-language/<language>")
def set_language(language):

    if language not in SUPPORTED_LANGUAGES:
        flash("Language not supported.", "error")
        return redirect(request.referrer or url_for("home"))

    session["language"] = language

    return redirect(request.referrer or url_for("home"))


@language_bp.app_context_processor
def inject_language():
    return {
        "t": translate,
        "supported_languages": SUPPORTED_LANGUAGES,
        "current_language": session.get("language", "en")
    }
