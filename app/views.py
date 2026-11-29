import logging
from pathlib import Path

from flask import (
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from app import main_bp
from app.forms import ContactForm


@main_bp.route("/")
def home():
    return render_template("homepage.html", title="Головна")


@main_bp.route("/resume")
def resume():
    return render_template("resume.html", title="Резюме")


@main_bp.route("/contacts")
def contacts():
    return redirect(url_for("main.contact"))

@main_bp.route("/contact", methods=["GET", "POST"])
def contact():
    log_dir = Path(current_app.root_path).parent / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    contact_logger = logging.getLogger("contact_form")
    if not contact_logger.handlers:
        handler = logging.FileHandler(log_dir / "contact.log", encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        contact_logger.addHandler(handler)
        contact_logger.setLevel(logging.INFO)

    form = ContactForm()

    if form.validate_on_submit():
        try:
            contact_logger.info(
                "Contact form submitted: name=%r email=%r subject=%r message=%r",
                form.name.data,
                form.email.data,
                form.subject.data,
                form.message.data,
            )

            flash(
                "Повідомлення успішно перевірено та записано в журнал.",
                "success",
            )

        except OSError:
            current_app.logger.exception("Не вдалося записати контактне повідомлення")
            flash(
                "Не вдалося зберегти повідомлення. Спробуйте ще раз.",
                "error",
            )

        return redirect(url_for("main.contact"))

    if request.method == "POST":
        flash(
            "Форма містить помилки. Перевірте поля нижче.",
            "error",
        )

    return render_template(
        "contacts.html",
        form=form,
        title="Контакти",
    )
