import os, json
from pathlib import Path
from datetime import date, timedelta
from .db import MODE, Session
from .models import *
from .security import hashed

guide = [
    (
        "Organic / Biodegradable",
        "Organic",
        "Separate food scraps for an approved composting route.",
        "Leaving packaging in scraps",
    ),
    (
        "Plastic",
        "Dry",
        "Empty plastic packaging and check which types the collector accepts.",
        "Leaving food inside",
    ),
    ("Paper", "Dry", "Keep clean paper dry and separate.", "Mixing in soiled tissues"),
    (
        "Cardboard",
        "Dry",
        "Flatten clean boxes and separate greasy sections for local guidance.",
        "Mixing oily and clean cardboard",
    ),
    (
        "Glass",
        "Dry",
        "Check the designated glass collection route before handover.",
        "Mixing loose shards with paper",
    ),
    (
        "Metal",
        "Dry",
        "Separate empty metal containers and confirm acceptance.",
        "Including pressurised containers",
    ),
    (
        "Electronic Waste",
        "Special",
        "Confirm an authorised electronics drop-off route.",
        "Mixing electronics with ordinary dry waste",
    ),
    (
        "Sanitary Waste",
        "Special",
        "Ask the local service for dedicated sanitary waste instructions.",
        "Placing sanitary waste in recycling",
    ),
    (
        "Hazardous Waste",
        "Special",
        "Keep batteries separate from ordinary waste and ask about designated take-back.",
        "Putting batteries in mixed recycling",
    ),
    (
        "Mixed / Residual Waste",
        "Residual",
        "Ask the collection service about residual waste.",
        "Assuming mixed waste can be recycled",
    ),
]


def add(s, obj):
    s.add(obj)
    s.flush()
    return obj


def seed(session=None):
    if session is None:
        with Session.begin() as conn:
            return seed(conn)
    s=session
    if s is not None:
        env = s.get(Environment, 1)
        if env:
            if env.mode != MODE:
                raise ValueError("Use a separate database for each mode")
            return
        add(s, Environment(id=1, mode=MODE))
        cats = []
        for name, stream, instruction, mistake in guide:
            c = add(s, Category(name=name, stream=stream))
            cats.append(c.id)
            s.add(
                Rule(
                    category=c.id,
                    instruction=instruction,
                    mistake=mistake,
                    source="General guidance • confirm locally",
                )
            )
            s.add(Lesson(category=c.id, question="Which item is this guidance for?"))
        wards = (
            [
                add(
                    s,
                    Ward(
                        name="Ward " + str(i),
                        zone="Demo zone",
                        schedule="Wednesday • 9–11 am (demo)",
                    ),
                )
                for i in (1, 2)
            ]
            if MODE == "demo"
            else []
        )
        pw = hashed(os.environ["DEMO_PASSWORD" if MODE == "demo" else "ADMIN_PASSWORD"])

        def user(n, role):
            return add(
                s,
                User(
                    email=n + "@sortsmart.test"
                    if MODE == "demo"
                    else os.environ["ADMIN_EMAIL"].lower(),
                    name=n.title(),
                    password=pw,
                    role=role,
                ),
            )

        user("admin", "admin")
        if MODE == "real":
            for i, name in enumerate(
                json.loads(Path(__file__).with_name("wards.json").read_text()), 1
            ):
                s.add(
                    Ward(
                        name=f"{i:02} · {name}",
                        zone="Chalakudy M08032",
                        schedule="No confirmed schedule",
                    )
                )
            return
        w = user("worker", "worker")
        for i, n in enumerate(["home", "maya", "vinu", "gita"]):
            h = add(
                s,
                Home(
                    user=user(n, "household").id,
                    ward=wards[i % 2].id,
                    size=i + 2,
                    location="Demo block " + str(i + 1),
                ),
            )
            for j in range(56):
                c = cats[(i + j) % 6]
                amount = 1000 + 100 * ((j * 11 + i) % 7)

                def kilos(k):
                    return k / 1000

                x = add(
                    s,
                    Waste(
                        home=h.id,
                        day=date.today() - timedelta(days=j),
                        weight=kilos(amount),
                        category=c,
                        method="Handover",
                        notes="Synthetic sample",
                    ),
                )
                if j == 0:
                    continue
                req = add(
                    s,
                    Request(
                        waste=x.id,
                        location=h.location,
                        status="Assigned" if j == 1 else "Completed",
                    ),
                )
                s.add(Assignment(request=req.id, worker=w.id))
                if j == 1:
                    continue
                s.add(Collection(request=req.id, category=c, accepted=x.weight))
                loss = 100 if j < 28 else 250
                dry = c != cats[0]
                s.add(
                    Audit(
                        waste=x.id,
                        inspector=w.id,
                        audited=x.weight,
                        correct=kilos(amount - loss),
                        stream=x.weight if dry else 0,
                        contaminant=kilos(loss) if dry else 0,
                    )
                )
                s.add(
                    Movement(
                        waste=x.id,
                        kind="Recycled" if dry else "Composted",
                        weight=kilos(amount - loss),
                        proof="Demo receipt",
                        verifier=1,
                    )
                )


if __name__ == "__main__":
    seed()
