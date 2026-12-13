from flask import (
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    make_response,
)
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import or_
from flask import abort, current_app
from pathlib import Path
from uuid import uuid4
from werkzeug.utils import secure_filename
import os
from app import db
from app.users import user_bp
from app.users.forms import ProfileForm, RegistrationForm
from app.users.models import User
from app.posts.models import Comment, Post
from app.posts.forms import DeletePostForm
from app.notifications import notify_user


@user_bp.route("/hi/<name>")
def greetings(name):
    age = request.args.get("age", default="", type=str)

    return render_template(
        "users/hi.html",
        name=name.upper(),
        age=age,
        title="Привітання",
    )


@user_bp.route("/admin/shortcut")
def admin():
    return redirect(
        url_for("users.greetings", name="ADMINISTRATOR", age=45)
    )

@user_bp.route("/register", methods=["GET", "POST"])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            email=form.email.data,
        )
        user.is_admin = user.username in {
            name.strip() for name in os.environ.get("ADMIN_USERNAMES", "").split(",") if name.strip()
        }
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        session["username"] = user.username
        flash("Реєстрація успішна. Ви увійшли в систему.", "success")
        return redirect(url_for("users.account"))

    return render_template(
        "users/register.html",
        form=form,
        title="Реєстрація",
    )


@user_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = db.session.scalar(
            db.select(User).where(User.username == username)
        )

        if user is not None and user.check_password(password):
            login_user(user)
            session["username"] = user.username
            flash("Ви успішно увійшли в систему.", "success")
            return redirect(url_for("users.account"))

        flash("Неправильне ім'я користувача або пароль.", "error")
        return redirect(url_for("users.login"))

    return render_template(
        "users/login.html",
        title="Вхід",
    )


@user_bp.route("/account")
@login_required
def account():
    return render_template(
        "users/account.html",
        username=current_user.username,
        title="Обліковий запис",
    )


@user_bp.route("/all")
def all_users():
    query = request.args.get("q", "").strip()
    stmt = db.select(User).order_by(User.username)
    if query:
        stmt = stmt.where(or_(User.username.ilike(f"%{query}%"), User.bio.ilike(f"%{query}%")))
    users = db.paginate(stmt, page=request.args.get("page", 1, type=int), per_page=10, error_out=False)
    return render_template(
        "users/all_users.html",
        users=users,
        title="Користувачі",
    )


@user_bp.route("/<int:user_id>")
def public_profile(user_id):
    user = db.get_or_404(User, user_id)
    posts = db.paginate(db.select(Post).where(
        Post.author_id == user.id, Post.is_active.is_(True),
    ).order_by(Post.posted.desc()), page=request.args.get("page", 1, type=int), per_page=10, error_out=False)
    return render_template("users/public_profile.html", profile_user=user, posts=posts, title=user.username)


@user_bp.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        duplicate_name = db.session.scalar(db.select(User.id).where(
            User.username == form.username.data.strip(), User.id != current_user.id
        ))
        if duplicate_name is not None:
            form.username.errors.append("Це ім’я користувача вже зайняте.")
            return render_template("users/edit_profile.html", form=form, title="Редагувати профіль")
        current_user.username = form.username.data.strip()
        current_user.bio = form.bio.data.strip()
        current_user.email_notifications = form.email_notifications.data
        image = form.avatar.data
        if image and image.filename:
            filename = secure_filename(image.filename)
            extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
            if extension not in {"png", "jpg", "jpeg", "webp"}:
                form.avatar.errors.append("Дозволені PNG, JPG, JPEG та WEBP.")
                return render_template("users/edit_profile.html", form=form, title="Редагувати профіль")
            upload_dir = Path(current_app.config.get(
                "AVATAR_UPLOAD_FOLDER",
                Path(current_app.root_path) / "static" / "uploads",
            ))
            upload_dir.mkdir(parents=True, exist_ok=True)
            stored_name = f"{uuid4().hex}.{extension}"
            image.save(upload_dir / stored_name)
            old_avatar = current_user.avatar
            current_user.avatar = f"uploads/{stored_name}"
            if old_avatar and old_avatar.startswith("uploads/"):
                old_path = (upload_dir / old_avatar.removeprefix("uploads/")).resolve()
                if old_path.parent == upload_dir.resolve() and old_path.is_file():
                    old_path.unlink()
        db.session.commit()
        session["username"] = current_user.username
        flash("Профіль оновлено.", "success")
        return redirect(url_for("users.public_profile", user_id=current_user.id))
    return render_template("users/edit_profile.html", form=form, title="Редагувати профіль")


@user_bp.route("/<int:user_id>/follow", methods=["POST"])
@login_required
def toggle_follow(user_id):
    target = db.get_or_404(User, user_id)
    if target.id == current_user.id:
        abort(400)
    if not DeletePostForm().validate_on_submit():
        abort(400)
    if target in current_user.following:
        current_user.following.remove(target)
    else:
        current_user.following.append(target)
    db.session.commit()
    if target in current_user.following:
        notify_user(target, "Новий підписник", f"{current_user.username} підписався(лася) на ваш профіль.")
    return redirect(request.referrer or url_for("users.public_profile", user_id=target.id))


def require_admin():
    if not current_user.is_authenticated or not current_user.is_admin:
        abort(403)


@user_bp.route("/admin")
@login_required
def admin_dashboard():
    require_admin()
    return render_template("users/admin.html", users=db.session.scalars(db.select(User).order_by(User.id)).all(),
                           posts=db.session.scalars(db.select(Post).order_by(Post.posted.desc())).all(),
                           comments=db.session.scalars(db.select(Comment).order_by(Comment.created_at.desc())).all(), title="Адміністрування")


@user_bp.route("/admin/users/<int:user_id>/toggle", methods=["POST"])
@login_required
def toggle_admin(user_id):
    require_admin()
    if not DeletePostForm().validate_on_submit():
        abort(400)
    target = db.get_or_404(User, user_id)
    if target.id == current_user.id:
        abort(400)
    target.is_admin = not target.is_admin
    db.session.commit()
    return redirect(url_for("users.admin_dashboard"))


@user_bp.route("/admin/users/<int:user_id>/delete", methods=["POST"])
@login_required
def admin_delete_user(user_id):
    require_admin()
    if not DeletePostForm().validate_on_submit():
        abort(400)
    target = db.get_or_404(User, user_id)
    if target.id == current_user.id:
        abort(400)
    db.session.execute(db.delete(Comment).where(Comment.user_id == target.id))
    from app.posts.models import Like
    from app.users.models import follows
    db.session.execute(db.delete(Like).where(Like.user_id == target.id))
    db.session.execute(db.delete(follows).where((follows.c.follower_id == target.id) | (follows.c.followed_id == target.id)))
    for post in db.session.scalars(db.select(Post).where(Post.author_id == target.id)).all():
        db.session.delete(post)
    db.session.delete(target)
    db.session.commit()
    return redirect(url_for("users.admin_dashboard"))


@user_bp.route("/profile")
@login_required
def profile():
    username = current_user.username
    theme = request.cookies.get("theme", "light")

    # Приховуємо службову cookie session, щоб не показувати в таблиці підписані дані Flask-сесії.
    cookies = {
        key: value
        for key, value in request.cookies.items()
        if key not in {"session"}
    }

    return render_template(
        "users/profile.html",
        username=username,
        theme=theme,
        cookies=cookies,
        title="Профіль",
    )


@user_bp.route("/logout", methods=["POST"])
def logout():
    logout_user()
    session.pop("username", None)
    flash("Ви вийшли із системи.", "info")
    return redirect(url_for("users.login"))

@user_bp.route("/profile/cookies/add", methods=["POST"])
def add_cookie():
    if not session.get("username"):
        flash("Спочатку увійдіть у систему.", "warning")
        return redirect(url_for("users.login"))

    key = request.form.get("key", "").strip()
    value = request.form.get("value", "").strip()
    max_age_raw = request.form.get("max_age", "").strip()

    if not key or not value:
        flash("Ключ і значення cookie обов'язкові.", "error")
        return redirect(url_for("users.profile"))

    # Не дозволяємо перезаписувати службові cookies застосунку.
    if key in {"session", "theme"}:
        flash("Цей ключ зарезервований для застосунку.", "error")
        return redirect(url_for("users.profile"))

    try:
        max_age = int(max_age_raw)
        if max_age <= 0:
            raise ValueError
    except ValueError:
        flash("Термін дії має бути додатним цілим числом секунд.", "error")
        return redirect(url_for("users.profile"))

    response = make_response(redirect(url_for("users.profile")))
    response.set_cookie(
        key,
        value,
        max_age=max_age,
        httponly=True,
        samesite="Lax",
    )

    flash(f"Cookie «{key}» успішно додано.", "success")
    return response


@user_bp.route("/profile/cookies/delete", methods=["POST"])
def delete_cookie():
    if not session.get("username"):
        flash("Спочатку увійдіть у систему.", "warning")
        return redirect(url_for("users.login"))

    key = request.form.get("key", "").strip()

    if not key:
        flash("Укажіть ключ cookie для видалення.", "error")
        return redirect(url_for("users.profile"))

    if key in {"session", "theme"}:
        flash("Цей ключ зарезервований для застосунку.", "error")
        return redirect(url_for("users.profile"))

    response = make_response(redirect(url_for("users.profile")))

    if key in request.cookies:
        response.delete_cookie(key)
        flash(f"Cookie «{key}» видалено.", "success")
    else:
        flash(f"Cookie «{key}» не знайдено.", "warning")

    return response


@user_bp.route("/profile/cookies/delete-all", methods=["POST"])
def delete_all_cookies():
    if not session.get("username"):
        flash("Спочатку увійдіть у систему.", "warning")
        return redirect(url_for("users.login"))

    response = make_response(redirect(url_for("users.profile")))

    # Видаляємо cookies, створені для лабораторної.
    # Службову cookie session зберігаємо, щоб не втратити авторизацію.
    for key in request.cookies:
        if key not in {"session", "theme"}:
            response.delete_cookie(key)

    flash("Користувацькі cookies видалено.", "success")
    return response

@user_bp.route("/profile/theme/<theme>", methods=["POST"])
def set_theme(theme):
    if not session.get("username"):
        flash("Спочатку увійдіть у систему.", "warning")
        return redirect(url_for("users.login"))

    if theme not in {"light", "dark"}:
        flash("Невідома кольорова схема.", "error")
        return redirect(url_for("users.profile"))

    response = make_response(redirect(url_for("users.profile")))

    response.set_cookie(
        "theme",
        theme,
        max_age=60 * 60 * 24 * 30,
        httponly=True,
        samesite="Lax",
    )

    flash("Кольорову схему змінено.", "success")
    return response
