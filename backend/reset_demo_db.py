"""Bazani o'chirib, demo ma'lumotlarni qayta yaratadi. DIQQAT: barcha bronlar o'chadi."""
from database import Base, engine
from main import seed_demo_data, seed_role_accounts

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)
seed_demo_data()
seed_role_accounts()
print("Baza qayta yaratildi.")
