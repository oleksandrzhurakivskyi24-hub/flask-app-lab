import unittest
from datetime import datetime

from app import create_app, db
from app.posts.models import Post
from app.users.models import User


class PostCrudTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.app.config["WTF_CSRF_ENABLED"] = False
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()
            author = User(username="post-author", email="post-author@example.com")
            author.set_password("test-pass-123")
            db.session.add(author)
            db.session.commit()
            self.author_id = author.id
        self.login()

    def login(self):
        response = self.client.post(
            "/users/login",
            data={"username": "post-author", "password": "test-pass-123"},
        )
        self.assertEqual(response.status_code, 302)

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def create_post(self, **overrides):
        values = {
            "title": "Test post",
            "content": "A post used in a CRUD test.",
            "posted": datetime(2026, 1, 1, 12, 0),
            "category": "news",
            "author_id": self.author_id,
        }
        values.update(overrides)
        with self.app.app_context():
            post = Post(**values)
            db.session.add(post)
            db.session.commit()
            return post.id

    def valid_form_data(self, **overrides):
        values = {
            "title": "New post",
            "content": "Content for the new post.",
            "enabled": "y",
            "publish_date": "2026-11-30T12:30",
            "category": "publication",
            "author_id": str(self.author_id),
        }
        values.update(overrides)
        return values

    def test_create_post_uses_selected_author(self):
        response = self.client.post(
            "/post/create",
            data=self.valid_form_data(),
        )

        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            post = db.session.scalar(db.select(Post))
            self.assertEqual(post.title, "New post")
            self.assertEqual(post.author.username, "post-author")
            self.assertTrue(post.is_active)

    def test_post_list_shows_only_active_posts_in_descending_date_order(self):
        self.create_post(title="Older", posted=datetime(2026, 1, 1))
        self.create_post(title="Newer", posted=datetime(2026, 2, 1))
        self.create_post(
            title="Hidden",
            posted=datetime(2026, 3, 1),
            is_active=False,
        )

        response = self.client.get("/post")

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"Hidden", response.data)
        self.assertLess(response.data.index(b"Newer"), response.data.index(b"Older"))

    def test_post_detail_and_missing_post(self):
        post_id = self.create_post()

        response = self.client.get(f"/post/{post_id}")
        missing_response = self.client.get("/post/999")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Test post", response.data)
        self.assertEqual(missing_response.status_code, 404)

    def test_update_post_prefills_form_and_saves_changes(self):
        post_id = self.create_post()

        page = self.client.get(f"/post/{post_id}/update")
        response = self.client.post(
            f"/post/{post_id}/update",
            data=self.valid_form_data(
                title="Updated post",
                content="Updated content.",
                enabled="",
            ),
        )

        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Test post", page.data)
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            post = db.session.get(Post, post_id)
            self.assertEqual(post.title, "Updated post")
            self.assertEqual(post.content, "Updated content.")
            self.assertFalse(post.is_active)

    def test_delete_requires_confirmation_then_removes_post(self):
        post_id = self.create_post()

        confirmation = self.client.get(f"/post/{post_id}/delete")
        response = self.client.post(f"/post/{post_id}/delete", data={})

        self.assertEqual(confirmation.status_code, 200)
        self.assertIn(b"Test post", confirmation.data)
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            self.assertIsNone(db.session.get(Post, post_id))


if __name__ == "__main__":
    unittest.main()
