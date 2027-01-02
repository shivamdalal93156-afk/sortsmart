from sqlalchemy import (
    Column as C,
    String,
    Integer,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    JSON,
    LargeBinary,
    CheckConstraint,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()


def fk(table, **kw):
    return C(Integer, ForeignKey(table + ".id"), index=True, **kw)


def txt(default=""):
    return C(String, nullable=False, default=default)


def kg():
    return C(Numeric(12, 3), nullable=False, default=0)


class Row(Base):
    __abstract__ = True
    id = C(Integer, primary_key=True)
    created_at = C(DateTime(timezone=True), server_default=func.now())
    updated_at = C(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Environment(Row):
    __tablename__ = "environment"
    mode = txt()


class Ward(Row):
    __tablename__ = "wards"
    name = C(String, unique=True, nullable=False)
    zone = txt()
    schedule = txt()


class User(Row):
    __tablename__ = "users"
    email = C(String, unique=True, nullable=False)
    password = txt()
    name = txt()
    role = txt("household")
    active = C(Boolean, default=True)


class Home(Row):
    __tablename__ = "households"
    user = fk("users", unique=True, nullable=False)
    ward = fk("wards", nullable=False)
    size = C(Integer, nullable=False)
    location = txt()


class Category(Row):
    __tablename__ = "waste_categories"
    name = C(String, unique=True, nullable=False)
    stream = txt()


class Rule(Row):
    __tablename__ = "disposal_rules"
    category = fk("waste_categories", unique=True, nullable=False)
    instruction = txt()
    mistake = txt()
    source = txt()


class Photo(Row):
    __tablename__ = "photos"
    owner = fk("users", nullable=False)
    data = C(LargeBinary, nullable=False)


class Prediction(Row):
    __tablename__ = "ai_predictions"
    photo = fk("photos", nullable=False)
    category = fk("waste_categories")
    confidence = C(Numeric(8, 7))
    alternatives = C(JSON)
    mode = txt()


class Feedback(Row):
    __tablename__ = "ai_feedback"
    prediction = fk("ai_predictions", unique=True, nullable=False)
    category = fk("waste_categories", nullable=False)


class Waste(Row):
    __tablename__ = "waste_records"
    home = fk("households", nullable=False)
    category = fk("waste_categories", nullable=False)
    weight = kg()
    day = C(Date, index=True, nullable=False)
    method = txt()
    photo = fk("photos")
    notes = txt()
    __table_args__ = (CheckConstraint("weight>0"),)


class Request(Row):
    __tablename__ = "collection_requests"
    waste = fk("waste_records", unique=True, nullable=False)
    status = txt("Pending")
    location = txt()


class PickupPin(Row):
    __tablename__ = "pickup_pins"
    request = fk("collection_requests", unique=True, nullable=False)
    lat = C(Numeric(9, 6), nullable=False)
    lng = C(Numeric(9, 6), nullable=False)


class AlertSettings(Row):
    __tablename__ = "staff_alert_settings"
    user = fk("users", unique=True, nullable=False)
    email = txt()
    phone = txt()
    digest = C(String, unique=True)


class PickupAlert(Row):
    __tablename__ = "pickup_alerts"
    user = fk("users", nullable=False)
    request = fk("collection_requests", nullable=False)
    body = txt()
    email = txt("Off")
    sms = txt("Off")


class Assignment(Row):
    __tablename__ = "collection_assignments"
    request = fk("collection_requests", unique=True, nullable=False)
    worker = fk("users", nullable=False)


class Collection(Row):
    __tablename__ = "collection_records"
    request = fk("collection_requests", unique=True, nullable=False)
    category = fk("waste_categories", nullable=False)
    accepted = kg()
    rejected = kg()
    reason = txt()
    notes = txt()
    __table_args__ = (CheckConstraint("accepted>=0 and rejected>=0"),)


class Audit(Row):
    __tablename__ = "segregation_audits"
    waste = fk("waste_records", unique=True, nullable=False)
    inspector = fk("users")
    audited = kg()
    correct = kg()
    stream = kg()
    contaminant = kg()
    __table_args__ = (
        CheckConstraint(
            "audited>0 and correct between 0 and audited and stream between 0 and audited and contaminant between 0 and stream and correct+contaminant<=audited"
        ),
    )


class Movement(Row):
    __tablename__ = "recycling_records"
    waste = fk("waste_records", nullable=False)
    kind = txt()
    weight = kg()
    proof = txt()
    verifier = fk("users")
    __table_args__ = (CheckConstraint("weight>0"),)


class Measurement(Row):
    __tablename__ = "impact_measurements"
    batch = txt()
    source = txt()
    day = C(Date, nullable=False)
    scope = txt()
    unit = txt()
    verified = C(Boolean, nullable=False)
    kind = txt()
    value = C(Numeric(14, 3), nullable=False)
    __table_args__ = (UniqueConstraint("source", "day", "scope", "kind", "unit"),)


class Lesson(Row):
    __tablename__ = "educational_modules"
    category = fk("waste_categories", nullable=False)
    question = txt()


class Progress(Row):
    __tablename__ = "education_progress"
    user = fk("users")
    lesson = fk("educational_modules")
    passed = C(Boolean)


class Report(Row):
    __tablename__ = "community_reports"
    user = fk("users")
    title = txt()
    description = txt()
    issue = txt()
    location = txt()
    photo = fk("photos")
    status = txt("Submitted")
    worker = fk("users")


class History(Row):
    __tablename__ = "report_status_history"
    report = fk("community_reports")
    actor = fk("users")
    status = txt()
