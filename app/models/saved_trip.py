import json
from datetime import datetime, timezone
from app.extensions import db


class SavedTrip(db.Model):
    __tablename__ = "saved_trip"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    destination_id = db.Column(db.String(64), nullable=False)
    destination_name = db.Column(db.String(256), nullable=False)
    answers_json = db.Column(db.Text, nullable=False)
    saved_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    @property
    def answers(self) -> dict:
        return json.loads(self.answers_json)

    def __repr__(self):
        return f"<SavedTrip {self.destination_id} user={self.user_id}>"
