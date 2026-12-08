"""FR-01 and FR-02: passwords, registration, JWT claims, expiry and signature."""
import time

import jwt
import pytest

from finance.auth.passwords import hash_password, verify_password
from finance.auth.tokens import decode_token, issue_token
from finance.errors import AuthError, ConflictError, ValidationError
from tests.conftest import PASSWORD, SECRET


def test_password_hash_is_salted_and_verifies():
    first, second = hash_password("Secret123"), hash_password("Secret123")
    assert first != second
    assert "Secret123" not in first
    assert verify_password("Secret123", first)
    assert not verify_password("secret123", first)
    assert not verify_password("Secret123", "damaged-hash")


def test_plain_password_is_never_stored(app, ali):
    with app.db.session() as conn:
        stored = conn.execute("SELECT * FROM users").fetchone()
    assert PASSWORD not in "".join(str(value) for value in stored)


@pytest.mark.parametrize("username,password", [
    ("ab", "Good12345"), ("bad name", "Good12345"), ("", "Good12345"),
    ("gooduser", "short1"), ("gooduser", "onlyletters"), ("gooduser", "1234567890"),
])
def test_register_rejects_bad_input(app, username, password):
    with pytest.raises(ValidationError):
        app.auth.register(username, "Name", password)


def test_duplicate_username_rejected_ignoring_case(app, ali):
    with pytest.raises(ConflictError):
        app.auth.register("ALI", "Someone Else", PASSWORD)


def test_login_error_does_not_reveal_which_part_is_wrong(app, ali):
    messages = set()
    for username, password in (("ali", "Wrong12345"), ("nobody", PASSWORD)):
        with pytest.raises(AuthError) as error:
            app.auth.login(username, password)
        messages.add(str(error.value))
    assert len(messages) == 1


def test_token_has_documented_claims():
    claims = decode_token(issue_token(7, SECRET, 60), SECRET)
    assert set(claims) == {"sub", "iat", "exp", "jti"}
    assert claims["sub"] == "7"
    assert claims["exp"] - claims["iat"] == 3600


def _signed(**changes):
    now = int(time.time())
    claims = {"sub": "1", "iat": now, "exp": now + 60, "jti": "x", **changes}
    return {key: value for key, value in claims.items() if value is not None}


@pytest.mark.parametrize("token", [
    pytest.param(None, id="missing"),
    pytest.param("", id="empty"),
    pytest.param("not.a.token", id="malformed"),
    pytest.param(issue_token(1, SECRET, -1), id="expired"),
    pytest.param(issue_token(1, "another-secret-that-is-long-enough-123", 60), id="wrong-signature"),
    pytest.param(jwt.encode(_signed(), "", algorithm="none"), id="unsigned"),
    pytest.param(jwt.encode(_signed(exp=None), SECRET, algorithm="HS256"), id="no-expiry"),
    pytest.param(jwt.encode(_signed(sub="999"), SECRET, algorithm="HS256"), id="unknown-user"),
])
def test_bad_tokens_are_rejected_by_a_protected_operation(app, ali, token):
    with pytest.raises(AuthError):
        app.categories.list_all(token)


def test_logout_revokes_the_token(app, ali):
    app.auth.logout(ali.token)
    with pytest.raises(AuthError):
        app.categories.list_all(ali.token)
