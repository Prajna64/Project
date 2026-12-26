"""Starts the web app. Run with: python run.py"""

from app import create_app

app = create_app()

if __name__ == "__main__":
    # 0.0.0.0 lets phones on the same Wi-Fi open the app.
    # Debug mode stays off because other devices can reach this address.
    app.run(host="0.0.0.0", port=5000)
