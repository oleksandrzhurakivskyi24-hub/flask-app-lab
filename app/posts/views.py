from flask import abort, flash, redirect, render_template, url_for

from app import db
from app.posts import post_bp
from app.posts.forms import DeletePostForm, PostForm
from app.posts.models import Post, Tag
from app.users.models import User


def populate_post(post, form):
    """Copy form fields to their corresponding Post model attributes."""
    post.title = form.title.data.strip()
    post.content = form.content.data.strip()
    post.is_active = form.enabled.data
    post.posted = form.publish_date.data
    post.category = form.category.data
    post.author_id = form.author_id.data
    tag_ids = form.tags.data or []
    post.tags = (
        db.session.scalars(db.select(Tag).where(Tag.id.in_(tag_ids))).all()
        if tag_ids
        else []
    )


def populate_form_choices(form):
    authors = db.session.scalars(db.select(User).order_by(User.id)).all()
    form.author_id.choices = [(author.id, author.username) for author in authors]
    tags = db.session.scalars(db.select(Tag).order_by(Tag.name)).all()
    form.tags.choices = [(tag.id, tag.name) for tag in tags]


@post_bp.route("", methods=["GET"])
def all_posts():
    stmt = (
        db.select(Post)
        .where(Post.is_active.is_(True))
        .order_by(Post.posted.desc())
    )
    posts = db.session.scalars(stmt).all()
    return render_template(
        "posts/posts.html",
        posts=posts,
        title="Усі пости",
    )


@post_bp.route("/create", methods=["GET", "POST"])
def create_post():
    form = PostForm()
    populate_form_choices(form)
    if form.validate_on_submit():
        post = Post()
        populate_post(post, form)
        db.session.add(post)
        db.session.commit()
        flash("Post added successfully", "success")
        return redirect(url_for("posts.all_posts"))

    if form.is_submitted():
        flash("Перевірте поля форми та виправте помилки.", "error")

    return render_template(
        "posts/add_post.html",
        form=form,
        title="Додати пост",
    )


@post_bp.route("/<int:post_id>", methods=["GET"])
def post_detail(post_id):
    post = db.get_or_404(Post, post_id)
    return render_template(
        "posts/detail_post.html",
        post=post,
        title=post.title,
    )


@post_bp.route("/<int:post_id>/update", methods=["GET", "POST"])
def update_post(post_id):
    post = db.get_or_404(Post, post_id)
    form = PostForm(obj=post)
    populate_form_choices(form)

    if not form.is_submitted():
        form.enabled.data = post.is_active
        form.publish_date.data = post.posted
        form.tags.data = [tag.id for tag in post.tags]

    if form.validate_on_submit():
        populate_post(post, form)
        db.session.commit()
        flash("Post updated successfully", "success")
        return redirect(url_for("posts.post_detail", post_id=post.id))

    if form.is_submitted():
        flash("Перевірте поля форми та виправте помилки.", "error")

    return render_template(
        "posts/add_post.html",
        form=form,
        title="Редагувати пост",
        post=post,
    )


@post_bp.route("/<int:post_id>/delete", methods=["GET", "POST"])
def delete_post(post_id):
    post = db.get_or_404(Post, post_id)
    form = DeletePostForm()

    if form.validate_on_submit():
        db.session.delete(post)
        db.session.commit()
        flash("Post deleted successfully", "success")
        return redirect(url_for("posts.all_posts"))

    return render_template(
        "posts/delete_confirm.html",
        form=form,
        post=post,
        title="Підтвердити видалення",
    )
