import os, logging
from datetime import date
from fastapi import FastAPI, Depends, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from .models import *
from .security import *
from . import schemas as dto
from .db import MODE, Session
from .seed import add
from .workflow import router
from .analytics import analytics
from .extras import extra
from .dispatch import dispatch
from .preview import mount_preview

app = FastAPI(title="SORTSMART")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        os.getenv("FRONTEND", "http://localhost:5173"),
        "http://127.0.0.1:5173",
    ],
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type", "X-Demo-Id", "X-Demo-Method"],
)
for r in [router, analytics, extra]:
    app.include_router(r, prefix="/api")
app.include_router(dispatch, prefix="/api")


@app.middleware("http")
async def no_cache(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(IntegrityError)
async def conflict(_, exc):
    logging.warning("Constraint conflict")
    return JSONResponse({"detail": "Duplicate or inconsistent record"}, 409)


@app.get("/api/config")
def config(s=Depends(db)):
    check(s.get(Environment, 1).mode == MODE, "Database mode mismatch", 503)
    return dict(
        mode=MODE,
        localGuide=not all(os.getenv(k) for k in ["LLM_URL", "LLM_KEY", "LLM_MODEL"]),
        wards=s.query(Ward).all(),
        categories=[
            dict(
                id=c.id,
                name=c.name,
                stream=c.stream,
                instruction=r.instruction,
                mistake=r.mistake,
                source=r.source,
            )
            for c, r in s.query(Category, Rule).join(Rule).order_by(Category.id)
        ],
    )


@app.post("/api/auth/register", dependencies=[Depends(limit)])
def register(d: dto.Registration, s=Depends(db)):
    check(s.get(Ward, d.ward), "Unknown ward")
    u = add(s, User(email=d.email.lower(), password=hashed(d.password), name=d.name))
    s.add(Home(user=u.id, **d.model_dump(include={"ward", "size", "location"})))
    s.commit()
    return dict(token=token(u))


@app.post("/api/auth/login", dependencies=[Depends(limit)])
def login(d: dto.SignIn, s=Depends(db)):
    u = s.query(User).filter_by(email=d.email.lower(), active=True).first()
    check(
        u
        and (d.role is None or d.role == u.role)
        and len(d.password.encode()) <= 72
        and bcrypt.checkpw(d.password.encode(), u.password.encode()),
        "Check your role, email and password",
        401,
    )
    return dict(token=token(u))


@app.get("/api/auth/me")
@app.get("/api/households/me", dependencies=[Depends(resident)])
def me(u=Depends(current), s=Depends(db)):
    check(s.get(Environment, 1).mode == MODE, "Database mode mismatch", 503)
    return dict(
        id=u.id,
        name=u.name,
        role=u.role,
        email=u.email,
        home=s.query(Home).filter_by(user=u.id).first(),
    )


@app.put("/api/households/me")
def profile(d: dto.Profile, u=Depends(resident), s=Depends(db)):
    h = s.query(Home).filter_by(user=u.id).one()
    if d.ward != h.ward:
        check(
            not s.query(Waste).filter_by(home=h.id).first(),
            "Ward changes require a new reporting cohort",
        )
    u.name, h.size, h.ward, h.location = d.name, d.size, d.ward, d.location
    s.commit()
    return h


@app.get("/api/users")
def users(u=Depends(admin), s=Depends(db)):
    return [
        dict(
            id=x.id,
            name=x.name,
            role=x.role,
            active=x.active,
            home=h.id if h else None,
            ward=h.ward if h else None,
        )
        for x, h in s.query(User, Home).outerjoin(Home)
    ]


@app.post("/api/users")
def create(d: dto.Staff, u=Depends(admin), s=Depends(db)):
    s.add(
        User(
            email=d.email.lower(),
            name=d.name,
            password=hashed(d.password),
            role="worker",
        )
    )
    s.commit()


@app.patch("/api/users/{uid}")
def toggle(uid: int, u=Depends(admin), s=Depends(db)):
    x = s.get(User, uid)
    check(x and x.role != "admin")
    x.active = not x.active
    s.commit()


@app.post("/api/wards")
def zone(d: dto.Zone, u=Depends(admin), s=Depends(db)):
    x = s.query(Ward).filter_by(name=d.name).first() or add(s, Ward(name=d.name))
    x.zone, x.schedule = d.zone, d.schedule
    s.commit()


@app.post("/api/rules")
def guide(d: dto.Guide, u=Depends(admin), s=Depends(db)):
    c = s.query(Category).filter_by(name=d.name).first()
    if not c:
        c = add(s, Category(name=d.name))
        s.add(Lesson(category=c.id, question="Which item is this guidance for?"))
    c.stream = d.stream
    r = s.query(Rule).filter_by(category=c.id).first() or add(s, Rule(category=c.id))
    r.instruction, r.mistake, r.source = d.instruction, d.mistake, d.source
    s.commit()


@app.post("/api/waste/records")
@app.put("/api/waste/records/{wid}")
def record(d: dto.Entry, wid: int = 0, u=Depends(resident), s=Depends(db)):
    h = s.query(Home).filter_by(user=u.id).one()
    check(
        d.weight > 0 and d.day <= date.today(),
        "Enter a positive weight and a date through today",
    )
    if d.photo:
        check(s.query(Photo).filter_by(id=d.photo, owner=u.id).first())
    x = editable(s, h, wid) if wid else Waste(home=h.id)
    for k, v in d.model_dump().items():
        setattr(x, k, v)
    s.add(x)
    s.commit()
    return x


def editable(s, h, wid):
    x = s.query(Waste).filter_by(home=h.id, id=wid).with_for_update().first()
    check(x, "Record unavailable", 404)
    check(
        not any(
            s.query(t).filter_by(waste=wid).first() for t in [Request, Movement, Audit]
        ),
        "Tracked entries are locked",
        409,
    )
    return x


@app.delete("/api/waste/records/{wid}")
def remove(wid: int, u=Depends(resident), s=Depends(db)):
    s.delete(editable(s, s.query(Home).filter_by(user=u.id).one(), wid))
    s.commit()


@app.get("/api/waste/records")
def entries(page: int = 1, u=Depends(roles("household", "admin")), s=Depends(db)):
    q = s.query(Waste).join(Home)
    if u.role == "household":
        q = q.filter(Home.user == u.id)
    rows = (
        q.order_by(Waste.day.desc(), Waste.id.desc())
        .offset(max(0, page - 1) * 50)
        .limit(50)
        .all()
    )
    linked = {
        i
        for model in [Audit, Movement, Request]
        for (i,) in s.query(model.waste).filter(model.waste.in_([x.id for x in rows]))
    }
    cancelled = {
        i
        for (i,) in s.query(Request.waste).filter(
            Request.waste.in_([x.id for x in rows]), Request.status == "Cancelled"
        )
    }
    return [
        dict(
            id=x.id,
            category=x.category,
            method=x.method,
            day=x.day,
            weight=x.weight,
            locked=x.id in linked,
            can_request=x.id not in linked or x.id in cancelled,
            notes=x.notes if u.role == "household" else "",
            photo=x.photo if u.role == "household" else None,
        )
        for x in rows
    ]


mount_preview(app)
