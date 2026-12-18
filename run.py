from app import create_app
from app.extensions import db

app = create_app()

# Safety net: create any missing tables on startup (does nothing if they already exist).
# The admin account and demo data are still created by:  python -m scripts.init_db --demo
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
