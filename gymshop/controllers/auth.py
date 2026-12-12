"""Login, registration and logout."""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from ..exceptions import ValidationError
from ..helpers import is_safe_redirect, log_activity
from ..repositories import UserRepository
from ..services.activity_logger import WARNING
from ..validators import FormValidator

auth = Blueprint("auth", __name__)


@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    if request.method == "GET":
        return render_template("auth/login.html", errors={}, form={})

    form = request.form
    try:
        FormValidator(form).required("email", "Email").email("email", "Email").required("password", "Parolă").validate()
    except ValidationError as error:
        return render_template("auth/login.html", errors=error.errors, form=form), 422

    user = UserRepository().get_by_email(form["email"])
    if user is None or not user.check_password(form["password"]):
        log_activity("LOGIN_FAILED", level=WARNING, email=form["email"])
        errors = {"email": "Adresa de email sau parola este incorectă."}
        return render_template("auth/login.html", errors=errors, form=form), 422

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
        return render_template("auth/register.html", errors={}, form={})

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
            .pattern("password", r"(?=.*[A-Za-z])(?=.*\d).+", "Parola trebuie să conțină cel puțin o literă și o cifră.")
            .required("password_confirmation", "Confirmare parolă")
            .matches("password_confirmation", "password", "Confirmarea parolei")
        )
        if validator.is_valid() and repository.email_exists(form["email"]):
            validator.errors["email"] = "Există deja un cont cu această adresă de email."
        validator.validate()
    except ValidationError as error:
        return render_template("auth/register.html", errors=error.errors, form=form), 422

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
