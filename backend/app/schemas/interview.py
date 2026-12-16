from datetime import date

from pydantic import BaseModel, Field


class InterviewDaysIn(BaseModel):
    dates: list[date] = Field(min_length=1, max_length=366)
    capacity: int = Field(3, ge=1, le=50)
    note: str | None = Field(default=None, max_length=200)


class BookingIn(BaseModel):
    date: date
