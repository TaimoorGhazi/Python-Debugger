"""
User Authentication System

Handles user registration, login, and session management.
"""

import hashlib
import time


class User:
    def __init__(self, username, email, password):
        self.username = username
        self.email = email
        self.password_hash = self._hash_password(password)
        self.created_at = time.time()
        self.last_login = None
        self.is_active = True

    def _hash_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest()

    def check_password(self, password):
        return self._hash_password(password) == self.password_hash


class UserDatabase:
    def __init__(self):
        self.users = {}

    def add_user(self, user):
        if user.username in self.users:
            raise ValueError(f"User '{user.username}' already exists")
        self.users[user.username] = user

    def find_user(self, username):
        """Find a user by username. Returns None if not found."""
        return self.users.get(username)

    def delete_user(self, username):
        if username in self.users:
            del self.users[username]


def authenticate(db, username, password):
    """Authenticate a user. Returns the user object on success."""
    user = db.find_user(username)
    # BUG: Doesn't check if user is None before accessing .check_password
    if user.check_password(password):
        user.last_login = time.time()
        return user
    return None


def get_user_profile(db, username):
    """Get a user's profile information."""
    user = db.find_user(username)
    # BUG: Same pattern - doesn't check for None
    return {
        "username": user.username,
        "email": user.email,
        "member_since": user.created_at,
        "last_login": user.last_login,
        "is_active": user.is_active,
    }


def register_and_login(db, username, email, password):
    """Register a new user and immediately log them in."""
    user = User(username, email, password)
    db.add_user(user)
    return authenticate(db, username, password)


def main():
    print("User authentication system starting...")
    db = UserDatabase()

    # Register a user
    print("Registering alice...")
    register_and_login(db, "alice", "alice@example.com", "secret123")

    # Try to authenticate a non-existent user
    print("Attempting login for bob (not registered)...")
    result = authenticate(db, "bob", "password456")
    if result:
        print(f"Welcome, {result.username}!")
    else:
        print("Login failed.")

    # Try to get profile for non-existent user
    print("Fetching profile for charlie (not registered)...")
    profile = get_user_profile(db, "charlie")
    print(f"Profile: {profile}")


if __name__ == "__main__":
    main()
