from pydantic import BaseModel


class BookingIn(BaseModel):
    slot_id: int
    customer_telegram_id: int
    customer_name: str
    customer_phone: str = ""


class WaitlistIn(BaseModel):
    slot_id: int
    customer_telegram_id: int
    customer_name: str