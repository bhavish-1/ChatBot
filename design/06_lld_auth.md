# LLD — Auth

## Password storage
```python
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
hashed = pwd_context.hash(plain_password)
pwd_context.verify(plain_password, hashed)
```
Bcrypt: auto-salted, deliberately slow (brute-force resistant). Never plaintext, never fast hashes (SHA256).

## JWT
```python
payload = {"sub": user.id, "email": user.email,
           "exp": now + 24h, "iat": now}
token = jwt.encode(payload, SECRET_KEY, algorithm="HS256")
```
- `SECRET_KEY` in `.env`
- 24h expiry, **no refresh-token flow** (deliberate simplification — refresh rotation/revocation is real added complexity not worth it at this scale)

## Verification (FastAPI dependency, all protected routes)
```python
async def get_current_user(authorization: str = Header(...)):
    token = authorization.replace("Bearer ", "")
    payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])  # raises on expired/invalid
    return payload["sub"]
```

## Frontend (Streamlit)
- Token stored in `st.session_state["token"]` — lives per browser tab, cleared on refresh/close
- Sent as `Authorization: Bearer <token>` on every backend call
- 401 response → clear session state, redirect to login

## Why JWT over cookies/sessions
Frontend and backend are separate containers/origins; JWT-in-header avoids cross-origin cookie handling and is stateless — fits horizontally-scaled backend (no shared session store needed).
