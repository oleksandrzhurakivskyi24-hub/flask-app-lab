from pathlib import Path
from uuid import uuid4

from flask import abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from app import db
from app.notifications import notify_user
from app.posts import post_bp
from app.posts.forms import CommentForm, DeletePostForm, PostForm
from app.posts.models import Comment, Like, Post, Tag
from app.posts.sanitizer import sanitize_html
from app.uploads import image_extension
from app.users.models import User, follows


def can_manage(item):
    return current_user.is_authenticated and (
        current_user.is_admin or item.author_id == current_user.id
    )


def allowed_html(value):
    return sanitize_html(value)


def populate_post(post, form):
    post.title = form.title.data.strip()
    post.content = allowed_html(form.content.data)
    post.is_active = form.enabled.data
    post.posted = form.publish_date.data
    post.category = form.category.data
    tag_ids = form.tags.data or []
    post.tags = db.session.scalars(db.select(Tag).where(Tag.id.in_(tag_ids))).all() if tag_ids else []


def save_post_image(file_storage):
    if not file_storage or not file_storage.filename:
        return None
    ext = image_extension(file_storage)
    if not ext:
        raise ValueError("Завантажте справжнє зображення PNG, JPG або WEBP.")
    folder = Path(current_app.config.get(
        "POST_UPLOAD_FOLDER",
        Path(current_app.root_path) / "posts" / "static" / "uploads",
    ))
    folder.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4().hex}.{ext}"
    file_storage.save(folder / filename)
    return f"uploads/{filename}"


def delete_post_image(relative_path):
    if not relative_path or not relative_path.startswith("uploads/"):
        return
    folder = Path(current_app.config.get(
        "POST_UPLOAD_FOLDER",
        Path(current_app.root_path) / "posts" / "static" / "uploads",
    )).resolve()
    path = (folder / relative_path.removeprefix("uploads/")).resolve()
    if path.parent == folder and path.is_file():
        path.unlink()


def page_posts(stmt):
    return db.paginate(stmt, page=request.args.get("page", 1, type=int), per_page=10, error_out=False)


@post_bp.route("", methods=["GET"])
def all_posts():
    query = request.args.get("q", "").strip()
    stmt = db.select(Post).where(Post.is_active.is_(True))
    if query:
        stmt = stmt.where(or_(Post.title.ilike(f"%{query}%"), Post.content.ilike(f"%{query}%")))
    if current_user.is_authenticated and request.args.get("feed") == "following":
        followed_ids = db.select(follows.c.followed_id).where(follows.c.follower_id == current_user.id)
        stmt = stmt.where(or_(Post.author_id == current_user.id, Post.author_id.in_(followed_ids)))
    stmt = stmt.order_by(Post.posted.desc())
    return render_template("posts/posts.html", posts=page_posts(stmt), title="Стрічка публікацій", query=query)


@post_bp.route("/create", methods=["GET", "POST"])
@login_required
def create_post():
    form = PostForm()
    form.author_id.choices = [(current_user.id, current_user.username)]
    form.tags.choices = [(tag.id, tag.name) for tag in db.session.scalars(db.select(Tag).order_by(Tag.name)).all()]
    if form.validate_on_submit():
        post = Post(author_id=current_user.id)
        populate_post(post, form)
        try:
            post.image = save_post_image(form.image.data)
        except (OSError, ValueError) as exc:
            flash(str(exc), "error")
        else:
            db.session.add(post)
            db.session.commit()
            flash("Публікацію створено.", "success")
            return redirect(url_for("posts.post_detail", post_id=post.id))
    elif request.method == "POST":
        flash("Не вдалося створити публікацію. Перевірте помилки у формі.", "error")
    return render_template("posts/add_post.html", form=form, title="Створити публікацію")


@post_bp.route("/<int:post_id>", methods=["GET"])
def post_detail(post_id):
    post = db.get_or_404(Post, post_id)
    if not post.is_active and not can_manage(post):
        abort(404)
    return render_template("posts/detail_post.html", post=post, safe_content=sanitize_html(post.content), title=post.title, comment_form=CommentForm())


@post_bp.route("/<int:post_id>/update", methods=["GET", "POST"])
@login_required
def update_post(post_id):
    post = db.get_or_404(Post, post_id)
    if not can_manage(post):
        abort(403)
    form = PostForm(obj=post)
    allowed_authors = {current_user.id}
    if current_user.is_admin:
        allowed_authors.add(post.author_id)
    form.author_id.choices = [(u.id, u.username) for u in db.session.scalars(db.select(User).where(User.id.in_(allowed_authors))).all()]
    form.tags.choices = [(tag.id, tag.name) for tag in db.session.scalars(db.select(Tag).order_by(Tag.name)).all()]
    if request.method == "GET":
        form.tags.data = [tag.id for tag in post.tags]
    if form.validate_on_submit():
        old_image = post.image
        populate_post(post, form)
        try:
            uploaded = save_post_image(form.image.data)
            if uploaded:
                post.image = uploaded
        except (OSError, ValueError) as exc:
            flash(str(exc), "error")
        else:
            db.session.commit()
            if uploaded and old_image != uploaded:
                delete_post_image(old_image)
            flash("Публікацію оновлено.", "success")
            return redirect(url_for("posts.post_detail", post_id=post.id))
    return render_template("posts/add_post.html", form=form, title="Редагувати публікацію", post=post)


@post_bp.route("/<int:post_id>/delete", methods=["GET", "POST"])
@login_required
def delete_post(post_id):
    post = db.get_or_404(Post, post_id)
    if not can_manage(post):
        abort(403)
    form = DeletePostForm()
    if form.validate_on_submit():
        image = post.image
        db.session.delete(post)
        db.session.commit()
        delete_post_image(image)
        flash("Публікацію видалено.", "success")
        return redirect(url_for("posts.all_posts"))
    return render_template("posts/delete_confirm.html", form=form, post=post, title="Підтвердити видалення")


@post_bp.route("/<int:post_id>/like", methods=["POST"])
@login_required
def toggle_like(post_id):
    if not DeletePostForm().validate_on_submit():
        abort(400)
    post = db.get_or_404(Post, post_id)
    like = db.session.scalar(db.select(Like).where(Like.post_id == post.id, Like.user_id == current_user.id))
    if like:
        db.session.delete(like)
    else:
        db.session.add(Like(post=post, user=current_user))
    db.session.commit()
    if not like and post.author_id != current_user.id:
        notify_user(post.author, "Нова реакція на публікацію", f"{current_user.username} вподобав(ла) вашу публікацію «{post.title}».")
    return redirect(request.referrer or url_for("posts.post_detail", post_id=post.id))


@post_bp.route("/<int:post_id>/comments", methods=["POST"])
@login_required
def add_comment(post_id):
    post = db.get_or_404(Post, post_id)
    form = CommentForm()
    if form.validate_on_submit():
        db.session.add(Comment(content=form.content.data.strip(), post=post, user=current_user))
        db.session.commit()
        if post.author_id != current_user.id:
            notify_user(post.author, "Новий коментар", f"{current_user.username} прокоментував(ла) вашу публікацію «{post.title}».")
        flash("Коментар додано.", "success")
    return redirect(url_for("posts.post_detail", post_id=post.id))


@post_bp.route("/comments/<int:comment_id>/update", methods=["POST"])
@login_required
def update_comment(comment_id):
    comment = db.get_or_404(Comment, comment_id)
    if not (current_user.is_admin or comment.user_id == current_user.id):
        abort(403)
    form = CommentForm()
    if form.validate_on_submit():
        comment.content = form.content.data.strip()
        db.session.commit()
    return redirect(url_for("posts.post_detail", post_id=comment.post_id))


@post_bp.route("/comments/<int:comment_id>/delete", methods=["POST"])
@login_required
def delete_comment(comment_id):
    if not DeletePostForm().validate_on_submit():
        abort(400)
    comment = db.get_or_404(Comment, comment_id)
    if not (current_user.is_admin or comment.user_id == current_user.id or current_user.id == comment.post.author_id):
        abort(403)
    post_id = comment.post_id
    db.session.delete(comment)
    db.session.commit()
    return redirect(url_for("posts.post_detail", post_id=post_id))
