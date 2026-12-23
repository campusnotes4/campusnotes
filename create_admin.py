"""Create an admin account (there is no admin sign-up page, on purpose).

Usage:   python create_admin.py <username>
The password is asked for in the terminal and is not shown while you type.
"""
import getpass
import sys

from app import create_app, db
from app.models import Role, User

if len(sys.argv) not in (2, 3):
    print("Usage: python create_admin.py <username>")
    sys.exit(1)

username = sys.argv[1]
password = sys.argv[2] if len(sys.argv) == 3 else getpass.getpass("Admin password (at least 8 characters): ")
if len(password) < 8:
    print("The password must be at least 8 characters.")
    sys.exit(1)

app = create_app()
with app.app_context():
    user = User.query.filter_by(username=username).first()
    if user is None:
        user = User(username=username)
        db.session.add(user)
    user.role = Role.ADMIN
    user.set_password(password)
    db.session.commit()
    print(f"{username} is now an admin.")
