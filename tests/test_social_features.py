import unittest
from datetime import datetime, timedelta
from io import BytesIO
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app import create_app, db
from app.posts.models import Comment, Like, Post, Tag
from app.users.models import User


class SocialFeaturesTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.app = create_app("testing")
        self.app.config.update(
            WTF_CSRF_ENABLED=False,
            SQLALCHEMY_ECHO=False,
            POST_UPLOAD_FOLDER=str(Path(self.temp_dir.name) / "post_uploads"),
            AVATAR_UPLOAD_FOLDER=str(Path(self.temp_dir.name) / "avatar_uploads"),
        )
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()
            self.owner_id = self.create_user("owner", "owner@example.com")
            self.member_id = self.create_user("member", "member@example.com")
            self.other_id = self.create_user("other", "other@example.com")
            self.admin_id = self.create_user("admin", "admin@example.com", is_admin=True)
            self.post_id = self.create_post(self.owner_id, "Owner post")
            db.session.commit()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
        self.temp_dir.cleanup()

    @staticmethod
    def create_user(username, email, is_admin=False):
        user = User(username=username, email=email, is_admin=is_admin)
        user.set_password("test-pass-123")
        db.session.add(user)
        db.session.flush()
        return user.id

    @staticmethod
    def create_post(author_id, title, content="A useful test post.", posted=None):
        post = Post(
            author_id=author_id,
            title=title,
            content=content,
            category="news",
            posted=posted or datetime(2026, 1, 1),
        )
        db.session.add(post)
        db.session.flush()
        return post.id

    def client_as(self, username):
        client = self.app.test_client()
        response = client.post(
            "/users/login",
            data={"username": username, "password": "test-pass-123"},
        )
        self.assertEqual(response.status_code, 302)
        return client

    def post_form(self, author_id, **overrides):
        data = {
            "title": "A new post",
            "content": "<p>New content</p>",
            "enabled": "y",
            "publish_date": "2026-12-01T12:00",
            "category": "publication",
            "author_id": str(author_id),
        }
        data.update(overrides)
        return data

    def test_profile_edit_and_legacy_profile_render_with_follow_form(self):
        client = self.client_as("member")
        profile = client.get(f"/users/{self.owner_id}")
        self.assertEqual(profile.status_code, 200)
        self.assertIn("Підписатися".encode(), profile.data)

        response = client.post(
            "/users/profile/edit",
            data={
                "username": "member",
                "bio": "About me",
                "email_notifications": "y",
                "avatar": (BytesIO(b"\x89PNG\r\n\x1a\n" + b"test-image"), "profile.png"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            member = db.session.get(User, self.member_id)
            self.assertEqual(member.bio, "About me")
            self.assertTrue(member.email_notifications)
            self.assertTrue((Path(self.temp_dir.name) / "avatar_uploads" / member.avatar.split("/")[-1]).exists())

    def test_follow_unfollow_and_notification(self):
        client = self.client_as("member")
        with patch("app.users.views.notify_user") as notify:
            response = client.post(f"/users/{self.owner_id}/follow")
            self.assertEqual(response.status_code, 302)
            notify.assert_called_once()

        with self.app.app_context():
            member = db.session.get(User, self.member_id)
            owner = db.session.get(User, self.owner_id)
            self.assertIn(owner, member.following)
            self.assertIn(member, owner.followers)

        client.post(f"/users/{self.owner_id}/follow")
        with self.app.app_context():
            member = db.session.get(User, self.member_id)
            self.assertEqual(member.following, [])
        self.assertEqual(client.post(f"/users/{self.member_id}/follow").status_code, 400)

    def test_personalized_feed_includes_followed_and_own_posts(self):
        client = self.client_as("member")
        with self.app.app_context():
            member = db.session.get(User, self.member_id)
            member.following.append(db.session.get(User, self.owner_id))
            self.create_post(self.member_id, "My feed post")
            self.create_post(self.other_id, "Unfollowed post")
            db.session.commit()

        response = client.get("/post?feed=following")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Owner post", response.data)
        self.assertIn(b"My feed post", response.data)
        self.assertNotIn(b"Unfollowed post", response.data)

    def test_user_search_is_paginated(self):
        with self.app.app_context():
            for index in range(12):
                self.create_user(f"directory-user-{index:02}", f"directory-{index}@example.com")
            db.session.commit()

        first_page = self.client.get("/users/all?q=directory-user")
        second_page = self.client.get("/users/all?q=directory-user&page=2")
        self.assertEqual(first_page.status_code, 200)
        self.assertIn(b"directory-user-00", first_page.data)
        self.assertNotIn(b"directory-user-11", first_page.data)
        self.assertIn(b"directory-user-11", second_page.data)

    def test_post_search_and_pagination(self):
        with self.app.app_context():
            for index in range(12):
                self.create_post(
                    self.owner_id,
                    f"Searchable item {index:02}",
                    posted=datetime(2026, 1, 1) + timedelta(minutes=index),
                )
            db.session.commit()

        first_page = self.client.get("/post?q=Searchable")
        second_page = self.client.get("/post?q=Searchable&page=2")
        self.assertEqual(first_page.status_code, 200)
        self.assertIn(b"Searchable item 11", first_page.data)
        self.assertNotIn(b"Searchable item 00", first_page.data)
        self.assertIn(b"Searchable item 00", second_page.data)

    def test_create_post_sanitizes_html_and_uploads_image(self):
        client = self.client_as("member")
        response = client.post(
            "/post/create",
            data=self.post_form(
                self.member_id,
                content='<p>Safe text</p><script>alert("xss")</script>',
                image=(BytesIO(b"\x89PNG\r\n\x1a\n" + b"test-image"), "post.png"),
            ),
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            post = db.session.scalar(db.select(Post).where(Post.author_id == self.member_id))
            self.assertEqual(post.content, "<p>Safe text</p>")
            self.assertTrue(post.image.startswith("uploads/"))
            self.assertTrue((Path(self.temp_dir.name) / "post_uploads" / post.image.split("/")[-1]).exists())
            post_id = post.id

        detail = client.get(f"/post/{post_id}")
        self.assertIn(b"Safe text", detail.data)
        self.assertNotIn(b"<script>", detail.data)

    def test_post_form_allows_server_side_validation_with_rich_editor(self):
        client = self.client_as("member")
        page = client.get("/post/create")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b'<form id="post-form"', page.data)
        self.assertIn(b"novalidate", page.data)
        self.assertIn(b"editor.updateSourceElement()", page.data)

        with self.app.app_context():
            tag = Tag(name="Holiday")
            db.session.add(tag)
            db.session.commit()
            tag_id = tag.id
        response = client.post(
            "/post/create",
            data=self.post_form(self.member_id, title="fhk", content="cgm", tags=[str(tag_id)], publish_date="2026-12-22T15:34"),
        )
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            post = db.session.scalar(db.select(Post).where(Post.title == "fhk"))
            self.assertIsNotNone(post)
            self.assertEqual(post.content, "cgm")
            self.assertEqual([item.name for item in post.tags], ["Holiday"])

    def test_avatar_upload_uses_image_content_even_without_standard_extension(self):
        client = self.client_as("member")
        response = client.post(
            "/users/profile/edit",
            data={
                "username": "member",
                "bio": "Avatar test",
                "avatar": (BytesIO(b"\x89PNG\r\n\x1a\n" + b"test-image"), "avatar.upload"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            member = db.session.get(User, self.member_id)
            self.assertTrue(member.avatar.endswith(".png"))
            stored_file = Path(self.temp_dir.name) / "avatar_uploads" / member.avatar.split("/")[-1]
            self.assertTrue(stored_file.is_file())

    def test_invalid_avatar_content_shows_validation_error_and_is_not_saved(self):
        client = self.client_as("member")
        response = client.post(
            "/users/profile/edit",
            data={
                "username": "member",
                "bio": "Avatar test",
                "avatar": (BytesIO(b"plain text, not an image"), "fake.png"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("справжнє зображення".encode(), response.data)
        with self.app.app_context():
            self.assertIsNone(db.session.get(User, self.member_id).avatar)

    def test_invalid_post_form_explains_why_creation_failed(self):
        client = self.client_as("member")
        response = client.post(
            "/post/create",
            data=self.post_form(self.member_id, title="", publish_date="not-a-date"),
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("Перевірте помилки у формі".encode(), response.data)
        self.assertIn("Введіть заголовок".encode(), response.data)

    def test_post_owner_can_edit_and_delete_but_other_users_cannot(self):
        member = self.client_as("member")
        self.assertEqual(member.get(f"/post/{self.post_id}/update").status_code, 403)
        self.assertEqual(member.post(f"/post/{self.post_id}/delete").status_code, 403)

        owner = self.client_as("owner")
        update = owner.post(
            f"/post/{self.post_id}/update",
            data=self.post_form(self.owner_id, title="Updated by owner"),
        )
        self.assertEqual(update.status_code, 302)
        with self.app.app_context():
            self.assertEqual(db.session.get(Post, self.post_id).title, "Updated by owner")
        self.assertEqual(owner.post(f"/post/{self.post_id}/delete").status_code, 302)
        with self.app.app_context():
            self.assertIsNone(db.session.get(Post, self.post_id))

    def test_like_toggle_and_notification(self):
        client = self.client_as("member")
        with patch("app.posts.views.notify_user") as notify:
            response = client.post(f"/post/{self.post_id}/like")
            self.assertEqual(response.status_code, 302)
            notify.assert_called_once()
        with self.app.app_context():
            self.assertEqual(db.session.scalar(db.select(db.func.count(Like.id))), 1)

        client.post(f"/post/{self.post_id}/like")
        with self.app.app_context():
            self.assertEqual(db.session.scalar(db.select(db.func.count(Like.id))), 0)

    def test_comment_crud_and_role_checks(self):
        member = self.client_as("member")
        with patch("app.posts.views.notify_user") as notify:
            response = member.post(
                f"/post/{self.post_id}/comments",
                data={"content": "A first comment"},
            )
            self.assertEqual(response.status_code, 302)
            notify.assert_called_once()
        with self.app.app_context():
            comment = db.session.scalar(db.select(Comment))
            comment_id = comment.id

        owner = self.client_as("owner")
        self.assertEqual(
            owner.post(f"/post/comments/{comment_id}/update", data={"content": "forbidden"}).status_code,
            403,
        )
        update = member.post(
            f"/post/comments/{comment_id}/update",
            data={"content": "Edited comment"},
        )
        self.assertEqual(update.status_code, 302)
        with self.app.app_context():
            self.assertEqual(db.session.get(Comment, comment_id).content, "Edited comment")

        owner.post(f"/post/comments/{comment_id}/delete")
        with self.app.app_context():
            self.assertIsNone(db.session.get(Comment, comment_id))

    def test_admin_can_manage_other_users_posts_comments_and_roles(self):
        admin = self.client_as("admin")
        self.assertEqual(admin.get("/users/admin").status_code, 200)

        response = admin.post(
            f"/post/{self.post_id}/update",
            data=self.post_form(self.owner_id, title="Admin edited post"),
        )
        self.assertEqual(response.status_code, 302)

        with self.app.app_context():
            comment = Comment(content="Needs moderation", user_id=self.member_id, post_id=self.post_id)
            db.session.add(comment)
            db.session.commit()
            comment_id = comment.id

        response = admin.post(
            f"/post/comments/{comment_id}/update",
            data={"content": "Admin edited comment"},
        )
        self.assertEqual(response.status_code, 302)
        admin.post(f"/users/admin/users/{self.member_id}/toggle")
        with self.app.app_context():
            self.assertTrue(db.session.get(User, self.member_id).is_admin)
            self.assertEqual(db.session.get(Comment, comment_id).content, "Admin edited comment")

    def test_admin_can_delete_users_posts_and_comments(self):
        with self.app.app_context():
            member = db.session.get(User, self.member_id)
            member.following.append(db.session.get(User, self.owner_id))
            member_post_id = self.create_post(self.member_id, "Post to moderate")
            member_comment = Comment(content="Member comment", user_id=self.member_id, post_id=self.post_id)
            other_comment = Comment(content="Other comment", user_id=self.other_id, post_id=self.post_id)
            db.session.add_all([member_comment, other_comment, Like(user_id=self.member_id, post_id=self.post_id)])
            db.session.commit()
            member_comment_id = member_comment.id
            other_comment_id = other_comment.id

        admin = self.client_as("admin")
        self.assertEqual(admin.post(f"/users/admin/users/{self.member_id}/delete").status_code, 302)
        with self.app.app_context():
            self.assertIsNone(db.session.get(User, self.member_id))
            self.assertIsNone(db.session.get(Post, member_post_id))
            self.assertIsNone(db.session.get(Comment, member_comment_id))
            self.assertEqual(db.session.scalar(db.select(db.func.count(Like.id))), 0)
        self.assertEqual(admin.post(f"/post/comments/{other_comment_id}/delete").status_code, 302)
        self.assertEqual(admin.post(f"/post/{self.post_id}/delete").status_code, 302)
        with self.app.app_context():
            self.assertIsNone(db.session.get(Comment, other_comment_id))
            self.assertIsNone(db.session.get(Post, self.post_id))

    def test_email_notification_helper_uses_smtp_and_respects_preference(self):
        from app.notifications import notify_user

        with self.app.app_context():
            user = db.session.get(User, self.owner_id)
            with patch.dict(os.environ, {
                "MAIL_SERVER": "smtp.example.test",
                "MAIL_PORT": "587",
                "MAIL_DEFAULT_SENDER": "no-reply@example.test",
                "MAIL_USERNAME": "sender",
                "MAIL_PASSWORD": "secret",
            }), patch("app.notifications.smtplib.SMTP") as smtp:
                notify_user(user, "Test subject", "Test body")
                smtp.assert_called_once_with("smtp.example.test", 587, timeout=10)
                smtp.return_value.__enter__.return_value.starttls.assert_called_once()
                smtp.return_value.__enter__.return_value.send_message.assert_called_once()

            user.email_notifications = False
            with patch("app.notifications.smtplib.SMTP") as smtp:
                notify_user(user, "Ignored", "Disabled")
                smtp.assert_not_called()


if __name__ == "__main__":
    unittest.main()
