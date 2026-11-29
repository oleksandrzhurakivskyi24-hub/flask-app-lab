import os

from dotenv import load_dotenv

load_dotenv()

from app import create_app

app = create_app(os.environ.get("FLASK_CONFIG", "development"))

if __name__ == "__main__":
    print("RUN.PY: Starting Flask")
    # Чомусь пропав вивід посилання в консолі, це єдина калька, яку я зміг придумати
    print("Сайт доступний за адресою: http://127.0.0.1:5000")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=app.config.get("DEBUG", False),
        use_reloader=False
    )
