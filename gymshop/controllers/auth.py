"""Login, registration and logout."""

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from ..exceptions import ValidationError
from ..helpers import is_safe_redirect, log_activity
from ..repositories import UserRepository
from ..services import captcha
from ..services.activity_logger import WARNING
from ..validators import FormValidator

auth = Blueprint("auth", __name__)


def render_form(template, errors=None, form=None, status=200):
    """Show the login / register form with a new CAPTCHA image."""
    captcha_image = None
    if current_app.config["CAPTCHA_ENABLED"]:
        captcha_image = captcha.new_challenge(session, current_app.config["SECRET_KEY"])
    return render_template(template, errors=errors or {}, form=form or {}, captcha_image=captcha_image), status


def check_captcha(validator):
    """Add an error to the form if the CAPTCHA answer is wrong (always checked, so it is used only once)."""
    if not current_app.config["CAPTCHA_ENABLED"]:
        return
    if not captcha.check_answer(session, current_app.config["SECRET_KEY"], request.form.get("captcha", "")):
        log_activity("CAPTCHA_FAILED", level=WARNING, path=request.path)
        validator.errors["captcha"] = "Codul din imagine nu este corect. Încearcă din nou."


@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    if request.method == "GET":
        return render_form("auth/login.html")

    form = request.form
    try:
        validator = (
            FormValidator(form).required("email", "Email").email("email", "Email").required("password", "Parolă")
        )
        check_captcha(validator)
        validator.validate()
    except ValidationError as error:
        return render_form("auth/login.html", error.errors, form, 422)

    user = UserRepository().get_by_email(form["email"])
    if user is None or not user.check_password(form["password"]):
        log_activity("LOGIN_FAILED", level=WARNING, email=form["email"])
        errors = {"email": "Adresa de email sau parola este incorectă."}
        return render_form("auth/login.html", errors, form, 422)

    login_user(user)
    log_activity("LOGIN", role=user.role.name)
    flash(f"Bine ai revenit, {user.full_name}!", "success")

    next_page = request.args.get("next", "")
    if is_safe_redirect(next_page):
        return redirect(next_page)
    return redirect(url_for("admin.dashboard" if user.is_admin else "main.home"))


@auth.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    if request.method == "GET":
        return render_form("auth/register.html")

    form = request.form
    repository = UserRepository()
    try:
        validator = (
            FormValidator(form)
            .required("full_name", "Nume complet")
            .min_length("full_name", "Nume complet", 3)
            .max_length("full_name", "Nume complet", 100)
            .required("email", "Email")
            .email("email", "Email")
            .max_length("email", "Email", 150)
            .required("password", "Parolă")
            .min_length("password", "Parolă", 8)
            .pattern(
                "password", r"(?=.*[A-Za-z])(?=.*\d).+", "Parola trebuie să conțină cel puțin o literă și o cifră."
            )
            .required("password_confirmation", "Confirmare parolă")
            .matches("password_confirmation", "password", "Confirmarea parolei")
        )
        if validator.is_valid() and repository.email_exists(form["email"]):
            validator.errors["email"] = "Există deja un cont cu această adresă de email."
        check_captcha(validator)
        validator.validate()
    except ValidationError as error:
        return render_form("auth/register.html", error.errors, form, 422)

    user = repository.create_customer(form["full_name"].strip(), form["email"], form["password"])
    login_user(user)
    log_activity("REGISTER", user_id=user.id)
    flash("Contul a fost creat. Bine ai venit în comunitatea GymShop!", "success")
    return redirect(url_for("main.home"))


@auth.route("/logout", methods=["POST"])
@login_required
def logout():
    log_activity("LOGOUT")
    logout_user()
    flash("Te-ai deconectat cu succes.", "success")
    return redirect(url_for("main.home"))
