import os
import secrets
import base64
import hashlib
import hmac
import json
import time
from urllib.parse import urlencode
from urllib.request import urlopen

from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from pydantic import BaseModel, Field

from database import Base, engine, get_db, SessionLocal
from models import Organization, Service, Slot, Booking, Waitlist, User


# =====================================================
# DATABASE
# =====================================================

Base.metadata.create_all(bind=engine)

# Eski bazaga yangi ustunlarni qo'shish (ma'lumotlar saqlanadi)
with engine.begin() as con:
    for table, column, kind in (("users", "phone", "VARCHAR(40)"), ("users", "telegram_id", "BIGINT"),
                                ("bookings", "user_id", "INTEGER"),
                                ("services", "active", "BOOLEAN NOT NULL DEFAULT TRUE")):
        if column not in [c["name"] for c in inspect(con).get_columns(table)]:
            con.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {kind}"))

app = FastAPI(
    title="NewBron API",
    version="1.0.0"
)

origins = [
    x.strip().rstrip("/")
    for x in os.getenv(
        "FRONTEND_URL",
        "http://localhost:5173"
    ).split(",")
]
origins.append("https://dancing-sunshine-3271ec.netlify.app")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.get("/")
def root():
    return {
        "name": "NewBron API",
        "status": "ok"
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy"
    }


def _iso_utc(value: datetime) -> str:
    # Bazada vaqt UTC holida saqlanadi
    return value.isoformat() + "Z"


# =====================================================
# DEMO DATA
# =====================================================

def seed_demo_data():

    db = SessionLocal()

    try:

        if db.query(Organization).count() > 0:
            return

        organizations_data = [

            {
                "name": "Beauty House",
                "category": "Go'zallik saloni",
                "description": "Soch turmagi, bo'yash va parvarish xizmatlari.",
                "address": "Toshkent, Chilonzor",
                "phone": "+998901110101",
                "owner_telegram_id": 900000001,
                "services": [
                    ("Soch turmagi", 60, 80000),
                    ("Soch bo'yash", 120, 250000),
                    ("Manikyur", 60, 100000),
                    ("Makiyaj", 90, 180000)
                ]
            },

            {
                "name": "Shifo Clinic",
                "category": "Klinika",
                "description": "Malakali shifokorlar qabuli va konsultatsiya.",
                "address": "Toshkent, Yunusobod",
                "phone": "+998902220202",
                "owner_telegram_id": 900000002,
                "services": [
                    ("Terapevt qabuli", 30, 120000),
                    ("Kardiolog qabuli", 40, 180000),
                    ("Pediatr qabuli", 30, 130000),
                    ("UZI tekshiruvi", 30, 150000)
                ]
            },

            {
                "name": "AutoPro Service",
                "category": "Avtoservis",
                "description": "Avtomobil diagnostikasi va texnik xizmat.",
                "address": "Toshkent, Sergeli",
                "phone": "+998903330303",
                "owner_telegram_id": 900000003,
                "services": [
                    ("Kompyuter diagnostikasi", 40, 150000),
                    ("Moy almashtirish", 45, 180000),
                    ("Avtomobil yuvish", 60, 70000),
                    ("Tormoz tizimi tekshiruvi", 60, 200000)
                ]
            },

            {
                "name": "Smile Dental",
                "category": "Stomatologiya",
                "description": "Tish davolash va stomatolog konsultatsiyasi.",
                "address": "Toshkent, Mirzo Ulug'bek",
                "phone": "+998904440404",
                "owner_telegram_id": 900000004,
                "services": [
                    ("Stomatolog konsultatsiyasi", 30, 100000),
                    ("Tish tozalash", 45, 250000),
                    ("Tish plombalash", 60, 350000),
                    ("Tish oqartirish", 60, 500000)
                ]
            },

            {
                "name": "FitLife Studio",
                "category": "Fitness",
                "description": "Shaxsiy trener va guruh mashg'ulotlari.",
                "address": "Toshkent, Yakkasaroy",
                "phone": "+998905550505",
                "owner_telegram_id": 900000005,
                "services": [
                    ("Shaxsiy trening", 60, 150000),
                    ("Yoga", 60, 90000),
                    ("Pilates", 60, 100000),
                    ("Fitness konsultatsiya", 30, 50000)
                ]
            }

        ]

        all_slots = []

        for org_data in organizations_data:

            services_data = org_data.pop("services")

            org = Organization(**org_data)

            db.add(org)
            db.flush()

            services = []

            for name, duration, price in services_data:

                service = Service(
                    organization_id=org.id,
                    name=name,
                    duration_minutes=duration,
                    price=price
                )

                db.add(service)
                services.append(service)

            db.flush()

            for day in range(1, 31):

                for service in services:

                    for hour in (9, 13, 16):

                        starts_at = (
                            datetime.utcnow() + timedelta(days=day)
                        ).replace(
                            # Toshkent vaqti (UTC+5) -> UTC
                            hour=hour - 5,
                            minute=0,
                            second=0,
                            microsecond=0
                        )

                        slot = Slot(
                            organization_id=org.id,
                            service_id=service.id,
                            starts_at=starts_at,
                            status="available"
                        )

                        db.add(slot)

                        all_slots.append(
                            (slot, org, service)
                        )

        db.flush()

        demo_customers = [

            (700000001, "Aziz Karimov", "+998901010101"),
            (700000002, "Madina Aliyeva", "+998902020202"),
            (700000003, "Jasur Rahimov", "+998903030303"),
            (700000004, "Sevara Ismoilova", "+998904040404"),
            (700000005, "Bekzod Xasanov", "+998905050505"),
            (700000006, "Malika Qodirova", "+998906060606"),
            (700000007, "Sardor Ergashev", "+998907070707"),
            (700000008, "Nilufar Sobirova", "+998908080808"),
            (700000009, "Oybek Tursunov", "+998909090909"),
            (700000010, "Diyora Axmedova", "+998900000010"),

        ]

        for index, (telegram_id, name, phone) in enumerate(demo_customers):

            slot, org, service = all_slots[index * 5]

            slot.status = "booked"

            db.add(
                Booking(
                    slot_id=slot.id,
                    organization_id=org.id,
                    service_id=service.id,
                    customer_telegram_id=telegram_id,
                    customer_name=name,
                    customer_phone=phone,
                    status="confirmed"
                )
            )

        db.commit()

        print("NewBron demo ma'lumotlari yaratildi.")

    except Exception:

        db.rollback()
        raise

    finally:

        db.close()


@app.on_event("startup")
def startup_seed():
    seed_demo_data()


SECRET_KEY = os.getenv(
    "SECRET_KEY",
    "DEV_ONLY_change-this-secret-before-deploying"
)

TOKEN_TTL_HOURS = int(
    os.getenv("TOKEN_TTL_HOURS", "12")
)


def _b64(data: bytes) -> str:

    return base64.urlsafe_b64encode(
        data
    ).decode().rstrip("=")


def _hash_password(
    password: str,
    salt: str | None = None
) -> str:

    salt = salt or secrets.token_hex(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        bytes.fromhex(salt),
        240000
    )

    return f"pbkdf2_sha256${salt}${digest.hex()}"


def _verify_password(
    password: str,
    encoded: str
) -> bool:

    try:

        scheme, salt, expected = encoded.split("$")

        return (
            scheme == "pbkdf2_sha256"
            and hmac.compare_digest(
                _hash_password(password, salt).split("$")[-1],
                expected
            )
        )

    except Exception:

        return False


def _make_token(user: User) -> str:

    header = _b64(
        json.dumps(
            {"alg": "HS256", "typ": "JWT"},
            separators=(",", ":")
        ).encode()
    )

    payload = _b64(
        json.dumps(
            {
                "sub": user.id,
                "role": user.role,
                "exp": int(time.time()) + TOKEN_TTL_HOURS * 3600
            },
            separators=(",", ":")
        ).encode()
    )

    body = f"{header}.{payload}"

    signature = _b64(
        hmac.new(
            SECRET_KEY.encode(),
            body.encode(),
            hashlib.sha256
        ).digest()
    )

    return f"{body}.{signature}"


def _current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db)
) -> User:

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            401,
            "Avval tizimga kiring"
        )

    try:

        token = authorization.split(" ", 1)[1]

        header, payload, signature = token.split(".")

        expected = _b64(
            hmac.new(
                SECRET_KEY.encode(),
                f"{header}.{payload}".encode(),
                hashlib.sha256
            ).digest()
        )

        if not hmac.compare_digest(signature, expected):
            raise ValueError("signature")

        claims = json.loads(
            base64.urlsafe_b64decode(
                payload + "=" * (-len(payload) % 4)
            )
        )

        if claims.get("exp", 0) < time.time():
            raise ValueError("expired")

        user = db.get(User, int(claims["sub"]))

        if not user or not user.active:
            raise ValueError("inactive")

        return user

    except Exception:

        raise HTTPException(
            401,
            "Sessiya yaroqsiz yoki muddati tugagan"
        )


def _require_roles(*roles):

    def dependency(
        user: User = Depends(_current_user)
    ):

        if user.role not in roles:
            raise HTTPException(
                403,
                "Bu bo‘limga ruxsatingiz yo‘q"
            )

        return user

    return dependency


def _user_json(user: User):

    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "organization_id": user.organization_id,
        "phone": user.phone
    }


# =====================================================
# DEMO ROLE ACCOUNTS
# =====================================================

def seed_role_accounts():

    db = SessionLocal()

    try:

        orgs = {
            o.name: o.id
            for o in db.query(Organization).all()
        }

        accounts = [

            (
                "NewBron Super Admin",
                "superadmin@newbron.uz",
                os.getenv("SUPERADMIN_PASSWORD", "Admin12345"),
                "super_admin",
                None
            ),

            (
                "Beauty House Admin",
                "beauty@newbron.uz",
                "Beauty12345",
                "org_admin",
                orgs.get("Beauty House")
            ),

            (
                "Shifo Clinic Admin",
                "shifo@newbron.uz",
                "Shifo12345",
                "org_admin",
                orgs.get("Shifo Clinic")
            ),

            (
                "AutoPro Admin",
                "auto@newbron.uz",
                "Auto12345",
                "org_admin",
                orgs.get("AutoPro Service")
            ),

            (
                "Demo Customer",
                "mijoz@newbron.uz",
                "Mijoz12345",
                "customer",
                None
            )

        ]

        if os.getenv("SEED_DEMO", "1") == "0":
            accounts = accounts[:1]

        for name, email, password, role, org_id in accounts:

            if db.query(User).filter_by(email=email).first():
                continue

            db.add(
                User(
                    full_name=name,
                    email=email,
                    password_hash=_hash_password(password),
                    role=role,
                    organization_id=org_id
                )
            )

        db.commit()

    finally:

        db.close()


@app.on_event("startup")
def seed_role_users():
    seed_role_accounts()
    with engine.begin() as con:
        con.execute(text("UPDATE users SET phone = '+998900000000' "
                         "WHERE email = 'mijoz@newbron.uz' AND COALESCE(phone, '') = ''"))


# ================= API =================
class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: str
    password: str = Field(min_length=8, max_length=128)
    phone: str = Field(default="", max_length=40)
    telegram_id: int | None = None

class LoginIn(BaseModel):
    email: str
    password: str

class OrgCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    category: str = "Boshqa"
    address: str = ""
    phone: str = ""
    telegram_id: int = 0
    admin_name: str = Field(min_length=2)
    admin_email: str
    admin_password: str = Field(min_length=8)

class ServiceIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    duration_minutes: int = Field(ge=5, le=600)
    price: int = Field(ge=0)

class SlotIn(BaseModel):
    service_id: int
    starts_at: datetime

class BookIn(BaseModel):
    slot_id: int

customer = _require_roles("customer")
org_admin = _require_roles("org_admin")
boss = _require_roles("super_admin")

def _new_user(db, name, email, password, **extra):
    email = email.strip().lower()
    if "@" not in email:
        raise HTTPException(400, "Email noto‘g‘ri")
    if db.query(User).filter_by(email=email).first():
        raise HTTPException(409, "Bu email band")
    user = User(full_name=name.strip(), email=email, password_hash=_hash_password(password), **extra)
    db.add(user)
    return user

def _session(user):
    return {"access_token": _make_token(user), "user": _user_json(user)}

def _org(db, org_id):
    org = db.get(Organization, org_id)
    if not org or not org.active:
        raise HTTPException(403, "Bu servis o‘chirilgan yoki topilmadi")
    return org

def _services(db, org_id):
    return [{"id": s.id, "name": s.name, "price": s.price, "duration_minutes": s.duration_minutes}
            for s in db.query(Service).filter_by(organization_id=org_id, active=True)]

def _org_json(o):
    return {k: getattr(o, k) for k in ("id", "name", "category", "address", "phone", "active")}

def _bookings(db, *where):
    rows = (db.query(Booking, Organization, Service, Slot)
            .join(Organization, Booking.organization_id == Organization.id)
            .join(Service, Booking.service_id == Service.id)
            .join(Slot, Booking.slot_id == Slot.id)
            .filter(*where).order_by(Slot.starts_at))
    return [{"id": b.id, "organization": o.name, "service": s.name, "price": s.price,
             "customer": b.customer_name, "phone": b.customer_phone,
             "address": o.address, "org_phone": o.phone, "status": b.status,
             "starts_at": _iso_utc(t.starts_at)} for b, o, s, t in rows]

@app.post("/api/auth/register")
def register(data: RegisterIn, db: Session = Depends(get_db)):
    user = _new_user(db, data.full_name, data.email, data.password, role="customer",
                     phone=data.phone, telegram_id=data.telegram_id)
    db.commit()
    return _session(user)

@app.post("/api/auth/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(email=data.email.strip().lower()).first()
    if not user or not user.active or not _verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Email yoki parol xato")
    return _session(user)

@app.get("/api/organizations")
def organizations(db: Session = Depends(get_db)):
    return [_org_json(o) for o in db.query(Organization).filter_by(active=True)]

@app.get("/api/organizations/{org_id}")
def organization(org_id: int, db: Session = Depends(get_db)):
    org = _org(db, org_id)
    slots = (db.query(Slot, Service).join(Service, Slot.service_id == Service.id)
             .filter(Slot.organization_id == org_id, Slot.status == "available",
                     Slot.starts_at > datetime.utcnow(), Service.active.is_(True))
             .order_by(Slot.starts_at))
    return {**_org_json(org), "services": _services(db, org_id),
            "slots": [{"id": t.id, "service_id": s.id, "starts_at": _iso_utc(t.starts_at)} for t, s in slots]}

@app.post("/api/bookings")
def book(data: BookIn, user: User = Depends(customer), db: Session = Depends(get_db)):
    slot = db.query(Slot).filter_by(id=data.slot_id).with_for_update().first()
    if not slot or slot.status != "available" or slot.starts_at <= datetime.utcnow():
        raise HTTPException(409, "Bu vaqt band")
    _org(db, slot.organization_id)
    if not db.get(Service, slot.service_id).active:
        raise HTTPException(409, "Bu xizmat o‘chirilgan")
    b = db.query(Booking).filter_by(slot_id=slot.id).first() or Booking(slot_id=slot.id)
    b.organization_id, b.service_id = slot.organization_id, slot.service_id
    b.user_id, b.customer_name, b.customer_phone = user.id, user.full_name, user.phone or ""
    b.customer_telegram_id = user.telegram_id or 0
    b.status, b.cancelled_at, slot.status = "confirmed", None, "booked"
    db.add(b)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Bu vaqt band")
    return {"ok": True}

@app.get("/api/me/bookings")
def my_bookings(user: User = Depends(customer), db: Session = Depends(get_db)):
    return _bookings(db, Booking.user_id == user.id)

@app.post("/api/bookings/{booking_id}/cancel")
def cancel(booking_id: int, user: User = Depends(_current_user), db: Session = Depends(get_db)):
    b = db.get(Booking, booking_id)
    allowed = b and (user.role == "super_admin"
                     or (user.role == "customer" and b.user_id == user.id)
                     or (user.role == "org_admin" and b.organization_id == user.organization_id))
    if not allowed:
        raise HTTPException(404, "Bron topilmadi")
    if b.status != "cancelled":
        b.status, b.cancelled_at = "cancelled", datetime.utcnow()
        db.get(Slot, b.slot_id).status = "available"
        db.commit()
    return {"ok": True}

@app.get("/api/org-admin/panel")
def panel(user: User = Depends(org_admin), db: Session = Depends(get_db)):
    org = _org(db, user.organization_id)
    return {**_org_json(org), "services": _services(db, org.id),
            "bookings": _bookings(db, Booking.organization_id == org.id),
            "slots": [{"id": t.id, "service": s.name, "starts_at": _iso_utc(t.starts_at)}
                      for t, s in db.query(Slot, Service).join(Service, Slot.service_id == Service.id)
                      .filter(Slot.organization_id == org.id, Slot.status == "available",
                              Slot.starts_at > datetime.utcnow(), Service.active.is_(True))
                      .order_by(Slot.starts_at)]}

@app.post("/api/org-admin/services")
def add_service(data: ServiceIn, user: User = Depends(org_admin), db: Session = Depends(get_db)):
    _org(db, user.organization_id)
    db.add(Service(organization_id=user.organization_id, **data.model_dump()))
    db.commit()
    return {"ok": True}

@app.delete("/api/org-admin/services/{service_id}")
def delete_service(service_id: int, user: User = Depends(org_admin), db: Session = Depends(get_db)):
    s = db.get(Service, service_id)
    if not s or s.organization_id != user.organization_id:
        raise HTTPException(404, "Xizmat topilmadi")
    s.active = False
    db.commit()
    return {"ok": True}

@app.post("/api/org-admin/slots")
def add_slot(data: SlotIn, user: User = Depends(org_admin), db: Session = Depends(get_db)):
    _org(db, user.organization_id)
    s = db.get(Service, data.service_id)
    if not s or not s.active or s.organization_id != user.organization_id:
        raise HTTPException(400, "Xizmatni tanlang")
    at = data.starts_at
    if at.tzinfo:
        at = at.astimezone(timezone.utc).replace(tzinfo=None)
    if at <= datetime.utcnow():
        raise HTTPException(400, "Kelajakdagi vaqtni kiriting")
    if db.query(Slot).filter_by(service_id=s.id, starts_at=at).first():
        raise HTTPException(409, "Bu vaqt allaqachon qo‘shilgan")
    db.add(Slot(organization_id=user.organization_id, service_id=s.id, starts_at=at))
    db.commit()
    return {"ok": True}

@app.get("/api/super-admin/organizations")
def all_orgs(user: User = Depends(boss), db: Session = Depends(get_db)):
    admins = {u.organization_id: u.email for u in db.query(User).filter_by(role="org_admin")}
    return [{**_org_json(o), "telegram_id": o.owner_telegram_id, "admin_email": admins.get(o.id)}
            for o in db.query(Organization).order_by(Organization.id)]

@app.post("/api/super-admin/organizations")
def create_org(d: OrgCreateIn, user: User = Depends(boss), db: Session = Depends(get_db)):
    org = Organization(name=d.name, category=d.category, address=d.address,
                       phone=d.phone, owner_telegram_id=d.telegram_id)
    db.add(org)
    db.flush()
    _new_user(db, d.admin_name, d.admin_email, d.admin_password, role="org_admin",
              organization_id=org.id, phone=d.phone, telegram_id=d.telegram_id or None)
    db.commit()
    return {"ok": True}

@app.post("/api/super-admin/organizations/{org_id}/toggle")
def toggle_org(org_id: int, user: User = Depends(boss), db: Session = Depends(get_db)):
    org = db.get(Organization, org_id)
    if not org:
        raise HTTPException(404, "Servis topilmadi")
    org.active = not org.active
    db.commit()
    return {"ok": True}

# ================= TELEGRAM WEBHOOK (Render) =================
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
HOOK_SECRET = hashlib.sha256(BOT_TOKEN.encode()).hexdigest()[:32]

@app.on_event("startup")
def set_webhook():
    base = os.getenv("RENDER_EXTERNAL_URL")
    if base and BOT_TOKEN:
        query = urlencode({"url": base + "/api/telegram", "secret_token": HOOK_SECRET})
        try:
            urlopen(f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook?{query}", timeout=10)
        except Exception:
            print("Webhook o'rnatilmadi: BOT_TOKEN ni tekshiring")

@app.post("/api/telegram")
def telegram(update: dict, x_telegram_bot_api_secret_token: str = Header(default="")):
    if not BOT_TOKEN or x_telegram_bot_api_secret_token != HOOK_SECRET:
        raise HTTPException(403, "Ruxsat yo'q")
    msg = update.get("message") or {}
    if not str(msg.get("text", "")).startswith("/start"):
        return {}
    url = os.getenv("FRONTEND_URL", "").split(",")[0].strip().rstrip("/")
    return {"method": "sendMessage", "chat_id": msg["chat"]["id"],
            "text": "Assalomu alaykum! NewBron orqali qulay vaqtni band qiling.",
            "reply_markup": {"inline_keyboard": [[{"text": "📅 Ilovani ochish", "web_app": {"url": url}}]]}}
