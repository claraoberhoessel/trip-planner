from app.extensions import db
from app.models.user import User
from app.exceptions import AppError


def register_user(email: str, password: str) -> User:
    """Create a new user. Raises AppError(409) if email already taken."""
    if User.query.filter_by(email=email.lower()).first():
        raise AppError(409, "An account with that email already exists.")
    user = User(email=email.lower())
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


def authenticate_user(email: str, password: str) -> User:
    """Return User if credentials are valid. Raises AppError(401) otherwise."""
    user = User.query.filter_by(email=email.lower()).first()
    if user is None or not user.check_password(password):
        raise AppError(401, "Invalid email or password.")
    return user
