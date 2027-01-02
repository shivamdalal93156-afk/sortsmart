from alembic import op
from app.models import PickupPin, AlertSettings, PickupAlert

revision = "v2"
down_revision = "v1"
tables = (PickupPin, AlertSettings, PickupAlert)


def upgrade():
    for table in tables:
        table.__table__.create(op.get_bind(), checkfirst=True)


def downgrade():
    for table in reversed(tables):
        table.__table__.drop(op.get_bind(), checkfirst=True)
