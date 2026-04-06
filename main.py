"""
main.py - Application entry point.
Run with: python main.py
"""

from app.api import create_app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, port=5000)
