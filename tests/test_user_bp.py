import unittest
from app import create_app, db
from app.users.models import User


class FlaskAppTestCase(unittest.TestCase):

    def setUp(self):
        self.app = create_app("testing")
        self.app.config.update(WTF_CSRF_ENABLED=False, SQLALCHEMY_ECHO=False)
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def create_user(self, username="existing", email="existing@example.com", password="test-pass-123"):
        with self.app.app_context():
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            return user.id

    def registration_data(self, **overrides):
        data = {
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "new-pass-123",
            "confirm_password": "new-pass-123",
        }
        data.update(overrides)
        return data

    def test_greetings_page(self):
        response = self.client.get("/users/hi/John?age=30")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"JOHN", response.data)
        self.assertIn(b"30", response.data)

    def test_admin_page_requires_admin_role(self):
        response = self.client.get("/users/admin")
        self.assertEqual(response.status_code, 302)

        user_id = self.create_user()
        with self.app.app_context():
            db.session.get(User, user_id).is_admin = True
            db.session.commit()
        self.client.post("/users/login", data={"username": "existing", "password": "test-pass-123"})
        response = self.client.get("/users/admin")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Адміністрування".encode(), response.data)

    def test_registration_and_login_pages_load(self):
        register_response = self.client.get("/users/register")
        login_response = self.client.get("/users/login")

        self.assertEqual(register_response.status_code, 200)
        self.assertIn("Реєстрація".encode(), register_response.data)
        self.assertEqual(login_response.status_code, 200)
        self.assertIn("Вхід у систему".encode(), login_response.data)

    def test_registration_saves_hashed_password_and_logs_user_in(self):
        response = self.client.post(
            "/users/register",
            data=self.registration_data(),
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"newuser", response.data)
        with self.app.app_context():
            user = db.session.scalar(
                db.select(User).where(User.username == "newuser")
            )
            self.assertIsNotNone(user)
            self.assertNotEqual(user.password, "new-pass-123")
            self.assertTrue(user.check_password("new-pass-123"))

    def test_registration_rejects_duplicate_username_and_email(self):
        self.create_user()

        duplicate_username = self.client.post(
            "/users/register",
            data=self.registration_data(
                username="existing",
                email="different@example.com",
            ),
        )
        duplicate_email = self.client.post(
            "/users/register",
            data=self.registration_data(
                username="different",
                email="existing@example.com",
            ),
        )

        self.assertEqual(duplicate_username.status_code, 200)
        self.assertIn("вже зайняте".encode(), duplicate_username.data)
        self.assertEqual(duplicate_email.status_code, 200)
        self.assertIn("вже зареєстрована".encode(), duplicate_email.data)

    def test_login_with_correct_password_and_logout(self):
        self.create_user()

        login_response = self.client.post(
            "/users/login",
            data={"username": "existing", "password": "test-pass-123"},
            follow_redirects=True,
        )
        self.assertEqual(login_response.status_code, 200)
        self.assertIn(b"existing", login_response.data)

        logout_response = self.client.post(
            "/users/logout",
            follow_redirects=True,
        )
        account_response = self.client.get("/users/account")

        self.assertEqual(logout_response.status_code, 200)
        self.assertEqual(account_response.status_code, 302)
        self.assertIn("/users/login", account_response.location)

    def test_login_rejects_wrong_password(self):
        self.create_user()

        response = self.client.post(
            "/users/login",
            data={"username": "existing", "password": "wrong-password"},
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("Неправильне".encode(), response.data)

    def test_all_users_page_is_public(self):
        response = self.client.get("/users/all")
        self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main()
