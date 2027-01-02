from datetime import date
from typing import Literal, Annotated
from decimal import Decimal
from pydantic import BaseModel, Field, ConfigDict

Weight = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=3)]
Text = Annotated[str, Field(min_length=1, max_length=500)]


class Data(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, str_max_length=1500
    )


class Login(Data):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=200)
    password: Text


class SignIn(Login):
    role: Literal["admin", "household", "worker"] | None = None


class Profile(Data):
    name: Text
    size: int = Field(gt=0, le=100)
    ward: int
    location: Text


class Registration(Login, Profile):
    pass


class Staff(Login):
    name: Text


class Entry(Data):
    category: int
    weight: Weight
    day: date
    method: Literal["Handover", "Compost", "Reuse", "Other"]
    notes: str = ""
    photo: int | None = None


class Pickup(Data):
    waste: int


class Assign(Data):
    worker: int


class Inspection(Pickup):
    audited: Weight
    correct: Weight
    stream: Weight
    contaminant: Weight


class Finish(Data):
    category: int
    accepted: Weight
    rejected: Weight
    reason: str = ""
    notes: str = ""
    audited: Weight
    correct: Weight
    stream: Weight
    contaminant: Weight


class Verify(Pickup):
    kind: Literal[
        "MCF", "Sorting", "Recycled", "Composted", "Reused", "Recovery", "Disposal"
    ]
    weight: Weight
    proof: Text


class Issue(Data):
    title: Text
    description: Text
    issue: Literal[
        "Dumping",
        "Mixed waste",
        "Missed pickup",
        "Overflow",
        "Burning",
        "Illegal disposal",
        "Rejected waste",
    ]
    location: Text
    photo: int | None = None


class Update(Data):
    status: Literal["Under Review", "Verified", "Assigned", "Resolved", "Rejected"]
    worker: int | None = None


class Zone(Data):
    name: Text
    zone: Text
    schedule: str = ""


class Guide(Data):
    name: Text
    stream: Literal["Organic", "Dry", "Special", "Residual"]
    instruction: Text
    mistake: Text
    source: Text


class Answer(Data):
    lesson: int
    category: int


class Correction(Data):
    prediction: int
    category: int


class Question(Data):
    question: Text
