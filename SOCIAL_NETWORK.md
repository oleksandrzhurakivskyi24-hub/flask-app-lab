# Social network features

This project extends the Posts Blueprint with user profiles, follows, a feed, post search, comments, likes, uploaded images, and an administrator area.

## Setup

1. Copy `.env.example` to `.env` and set a private `SECRET_KEY` and the database URL.
2. Set `ADMIN_USERNAMES` to the username that should receive the administrator role when registering. Separate multiple names with commas. Existing accounts can be promoted from the administrator area.
3. Apply the database migration with `flask db upgrade`.
4. Configure `MAIL_SERVER`, `MAIL_PORT`, `MAIL_DEFAULT_SENDER`, `MAIL_USERNAME`, and `MAIL_PASSWORD` to send email alerts. Email is skipped when SMTP is not configured.
5. Start the application with `python run.py`.

## Main routes

- `/post` shows the public feed. Search by adding `?q=term`; signed-in users can use `?feed=following` for posts by followed users and themselves.
- `/users/all` searches users and links to public profiles.
- `/users/<id>` shows a profile, follow controls, and the user's posts.
- `/users/admin` is available to administrators for managing users, posts, and comments.

Post and comment changes are protected by ownership checks, administrator role checks, and CSRF validation. Rich post HTML is sanitized against an explicit allowlist before it is stored and displayed.
