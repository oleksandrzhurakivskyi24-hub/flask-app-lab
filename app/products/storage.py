from pathlib import Path

from tinydb import TinyDB, Query


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "products.json"

db = TinyDB(DB_PATH, ensure_ascii=False, indent=4, encoding="utf-8")
products_table = db.table("products")
Product = Query()


def get_all_products():
    return sorted(
        products_table.all(),
        key=lambda product: product.get("id", 0),
    )


def get_product(product_id):
    return products_table.get(Product.id == product_id)


def create_product(data):
    products = products_table.all()
    next_id = max(
        (product.get("id", 0) for product in products),
        default=0,
    ) + 1

    data["id"] = next_id
    products_table.insert(data)

    return data


def update_product(product_id, data):
    product = get_product(product_id)

    if product is None:
        return False

    products_table.update(
        data,
        Product.id == product_id,
    )

    return True


def delete_product(product_id):
    product = get_product(product_id)

    if product is None:
        return False

    products_table.remove(Product.id == product_id)
    return True
