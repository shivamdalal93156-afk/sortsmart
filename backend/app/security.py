import os, time, bcrypt, jwt
from collections import defaultdict, deque
from fastapi import Depends, HTTPException, Request as HTTPRequest
from fastapi.security import HTTPBearer
from .db import db
from .models import User

key = os.environ["JWT_SECRET"]
if len(key) < 32:
    raise RuntimeError("Use a random JWT_SECRET at least 32 characters long")


def check(condition, detail="Invalid request", code=422):
    if not condition:
        raise HTTPException(code, detail)


def hashed(p):
    check(10 <= len(p.encode()) <= 72, "Password must be 10–72 bytes")
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()


def token(u):
    return jwt.encode(
        {"sub": str(u.id), "exp": int(time.time()) + 28800}, key, algorithm="HS256"
    )


def current(auth=Depends(HTTPBearer()), s=Depends(db)):
    try:
        uid = int(
            jwt.decode(
                auth.credentials,
                key,
                algorithms=["HS256"],
                options={"require": ["exp", "sub"]},
            )["sub"]
        )
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(401, "Sign in again")
    u = s.get(User, uid)
    check(
        u and u.active and u.role in ("admin", "worker", "household"),
        "Access denied",
        403,
    )
    return u


def roles(*allowed):
    def authorize(u=Depends(current)):
        check(u.role in allowed, "Access denied", 403)
        return u

    return authorize


buckets = defaultdict(deque)


def limit(r: HTTPRequest):
    q = buckets[r.client.host, r.url.path]
    now = time.monotonic()
    while q and q[0] < now - 60:
        q.popleft()
    check(len(q) < 20, "Try again in a minute", 429)
    q.append(now)


admin = roles("admin")
resident = roles("household")
worker = roles("worker")
