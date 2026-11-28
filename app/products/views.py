from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from flask import (
    current_app,
    render_template,
    redirect,
    url_for,
    flash,
    request,
    abort,
    make_response,
)
from werkzeug.utils import secure_filename

from app.products import products_bp
from app.products.forms import DeleteProductForm, ProductForm
from app.products.storage import (
    get_all_products,
    get_product,
    create_product,
    update_product,
    delete_product,
)


ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}


def save_image(file_storage):
    """Зберігає завантажене зображення та повертає відносний шлях."""
    if not file_storage or not file_storage.filename:
        return None

    original_name = secure_filename(file_storage.filename)

    if not original_name or "." not in original_name:
        raise ValueError("Некоректне ім'я файла.")

    extension = original_name.rsplit(".", 1)[1].lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Дозволені лише PNG, JPG та JPEG.")

    upload_dir = Path(current_app.root_path) / "products" / "static" / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{uuid4().hex}.{extension}"
    file_storage.save(upload_dir / filename)

    return f"uploads/{filename}"


def delete_image_file(relative_path):
    """Видаляє файл, якщо він належить каталогу uploads."""
    if not relative_path or not relative_path.startswith("uploads/"):
        return

    upload_dir = (
        Path(current_app.root_path)
        / "products"
        / "static"
        / "uploads"
    ).resolve()

    file_path = (upload_dir / relative_path.removeprefix("uploads/")).resolve()

    if file_path.parent == upload_dir and file_path.is_file():
        file_path.unlink()


def form_to_data(form, image_path):
    return {
        "name": form.name.data.strip(),
        "content": form.content.data.strip(),
        "price": format(Decimal(form.price.data), ".2f"),
        "category": form.category.data,
        "quantity": form.quantity.data,
        "image": image_path,
    }


@products_bp.route("/")
def product_list():
    products = get_all_products()

    return render_template(
        "products/products.html",
        products=products,
        title="Каталог товарів",
    )


@products_bp.route("/<int:product_id>")
def product_detail(product_id):
    product = get_product(product_id)

    if product is None:
        abort(404)

    return render_template(
        "products/detail_product.html",
        product=product,
        delete_form=DeleteProductForm(),
        title=product["name"],
    )


@products_bp.route("/add", methods=["GET", "POST"])
def add_product():
    form = ProductForm()

    if form.validate_on_submit():
        try:
            image_path = save_image(form.image.data)
            data = form_to_data(form, image_path)
            data["created_at"] = datetime.now(timezone.utc).isoformat()

            create_product(data)

            flash("Товар успішно додано.", "success")
            return redirect(url_for("products.product_list"))

        except (OSError, ValueError):
            current_app.logger.exception("Не вдалося додати товар")
            flash("Не вдалося додати товар. Перевірте дані та файл.", "error")

    elif request.method == "POST":
        flash("Перевірте поля форми: знайдено помилки.", "error")

    return render_template(
        "products/product_form.html",
        form=form,
        product=None,
        title="Додати товар",
    )


@products_bp.route("/<int:product_id>/edit", methods=["GET", "POST"])
def edit_product(product_id):
    product = get_product(product_id)

    if product is None:
        abort(404)

    form = ProductForm()

    if request.method == "GET":
        form.name.data = product["name"]
        form.content.data = product["content"]
        form.price.data = Decimal(product["price"])
        form.category.data = product["category"]
        form.quantity.data = product["quantity"]

    if form.validate_on_submit():
        old_image = product.get("image")
        new_image = old_image

        try:
            uploaded_file = form.image.data

            if uploaded_file and uploaded_file.filename:
                new_image = save_image(uploaded_file)

            data = form_to_data(form, new_image)

            # Не змінюємо id та created_at.
            update_product(product_id, data)

            if new_image != old_image:
                delete_image_file(old_image)

            flash("Товар успішно оновлено.", "success")
            return redirect(
                url_for("products.product_detail", product_id=product_id)
            )

        except (OSError, ValueError):
            current_app.logger.exception("Не вдалося оновити товар")
            flash("Не вдалося оновити товар. Перевірте дані та файл.", "error")

    elif request.method == "POST":
        flash("Перевірте поля форми: знайдено помилки.", "error")

    return render_template(
        "products/product_form.html",
        form=form,
        product=product,
        title="Редагувати товар",
    )


@products_bp.route("/<int:product_id>/delete", methods=["POST"])
def delete_product_route(product_id):
    form = DeleteProductForm()

    if not form.validate_on_submit():
        flash("Не вдалося підтвердити видалення товару.", "error")
        return redirect(
            url_for("products.product_detail", product_id=product_id)
        )

    product = get_product(product_id)

    if product is None:
        abort(404)

    if delete_product(product_id):
        delete_image_file(product.get("image"))
        flash("Товар успішно видалено.", "success")
    else:
        flash("Не вдалося видалити товар.", "error")

    return redirect(url_for("products.product_list"))


@products_bp.errorhandler(404)
def product_not_found(error):
    return render_template(
        "products/product_not_found.html",
        title="Товар не знайдено",
    ), 404
