import unittest

from tinydb import TinyDB
from tinydb.storages import MemoryStorage

from app import app
from app.products import storage


class ProductBlueprintTestCase(unittest.TestCase):

    def setUp(self):
        self.original_products_table = storage.products_table
        self.original_testing = app.config.get("TESTING")
        self.had_csrf_setting = "WTF_CSRF_ENABLED" in app.config
        self.original_csrf_setting = app.config.get("WTF_CSRF_ENABLED")

        self.test_db = TinyDB(storage=MemoryStorage)
        storage.products_table = self.test_db.table("products")

        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False
        self.client = app.test_client()

    def tearDown(self):
        storage.products_table = self.original_products_table
        self.test_db.close()

        app.config["TESTING"] = self.original_testing
        if self.had_csrf_setting:
            app.config["WTF_CSRF_ENABLED"] = self.original_csrf_setting
        else:
            app.config.pop("WTF_CSRF_ENABLED", None)

    def add_test_product(self):
        return storage.create_product(
            {
                "name": "Test laptop",
                "content": "A laptop for testing.",
                "price": "1200.00",
                "category": "electronics",
                "quantity": 2,
                "image": None,
                "created_at": "2026-01-01T00:00:00+00:00",
            }
        )

    def test_product_list_reads_products(self):
        self.add_test_product()

        response = self.client.get("/products/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Test laptop", response.data)

    def test_product_detail_reads_product(self):
        product = self.add_test_product()

        response = self.client.get(f"/products/{product['id']}")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Test laptop", response.data)
        self.assertIn(b"A laptop for testing.", response.data)

    def test_create_product(self):
        response = self.client.post(
            "/products/add",
            data={
                "name": "New laptop",
                "content": "A newly added laptop.",
                "price": "950.50",
                "category": "electronics",
                "quantity": "4",
            },
        )

        self.assertEqual(response.status_code, 302)
        products = storage.get_all_products()
        self.assertEqual(len(products), 1)
        self.assertEqual(products[0]["name"], "New laptop")
        self.assertEqual(products[0]["id"], 1)
        self.assertIn("created_at", products[0])

    def test_update_product(self):
        product = self.add_test_product()

        response = self.client.post(
            f"/products/{product['id']}/edit",
            data={
                "name": "Updated laptop",
                "content": "The laptop description is updated.",
                "price": "1100.00",
                "category": "electronics",
                "quantity": "5",
            },
        )

        updated = storage.get_product(product["id"])
        self.assertEqual(response.status_code, 302)
        self.assertEqual(updated["name"], "Updated laptop")
        self.assertEqual(updated["price"], "1100.00")
        self.assertEqual(updated["id"], product["id"])
        self.assertEqual(updated["created_at"], product["created_at"])

    def test_delete_product(self):
        product = self.add_test_product()

        response = self.client.post(f"/products/{product['id']}/delete")

        self.assertEqual(response.status_code, 302)
        self.assertIsNone(storage.get_product(product["id"]))

    def test_product_not_found(self):
        response = self.client.get("/products/999")

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
