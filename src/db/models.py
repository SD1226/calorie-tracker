from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from datetime import datetime, date

class Base(DeclarativeBase):
    pass

class FoodEntry(Base):
    __tablename__ = "food_entries"

    id: Mapped[int] = mapped_column(primary_key=True, index=True, autoincrement=True)
    tag: Mapped[str] = mapped_column(nullable=False)
    food_name: Mapped[str] = mapped_column(nullable=False)
    quantity: Mapped[float] = mapped_column(nullable=False)
    units: Mapped[str] = mapped_column(nullable=False)
    calories: Mapped[float] = mapped_column(nullable=False)
    entry_time: Mapped[datetime] = mapped_column(nullable=False, default=datetime.now)

class StepEntry(Base):
    __tablename__ = "step_entries"

    id: Mapped[int] = mapped_column(primary_key=True, index=True, autoincrement=True)
    steps: Mapped[int] = mapped_column(nullable=False)
    calories_burnt: Mapped[float] = mapped_column(nullable=False)
    entry_date: Mapped[date] = mapped_column(nullable=False, default=date.today)