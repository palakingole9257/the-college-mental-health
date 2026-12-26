import os, re, json, uuid, hmac, hashlib, secrets, datetime as dt
import httpx, joblib, jwt
from fastapi import FastAPI, APIRouter, HTTPException, Depends, Header, Body
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text

# ---------- Database ----------
DB = os.getenv("DATABASE_URL", "sqlite:///app.db").replace("postgresql://", "postgresql+psycopg://", 1)
SECRET = os.getenv("JWT_SECRET") or ("dev-only-secret-change-me-before-deploying" if DB.startswith("sqlite") else None)
if not SECRET:
    raise RuntimeError("Set JWT_SECRET")
engine = create_engine(DB, pool_pre_ping=True)
with engine.begin() as c:
    c.execute(text("CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, email TEXT UNIQUE, pw TEXT, state TEXT)"))

# ---------- Helpers ----------
now = lambda: dt.datetime.now(dt.timezone.utc)
new_id = lambda p: f"{p}-{uuid.uuid4().hex[:10]}"

def hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + "$" + hashlib.scrypt(pw.encode(), salt=salt.encode(), n=2**14, r=8, p=1).hex()

def new_state(uid, name, email, university):
    return {
        "profile": {"id": uid, "name": name, "preferredName": (name.split() or ["Student"])[0], "email": email,
            "university": university, "yearOfStudy": "", "pronouns": "", "avatarId": "sage",
            "emergencyContactName": "", "emergencyContactPhone": "", "sleepHoursAvg": 7, "stressLevel": 3,
            "currentMood": "neutral", "joinedDate": now().date().isoformat(), "isDemo": False},
        "consent": {"coreDataProcessing": False, "aiSafetyScreening": False, "anonymousAnalytics": False,
            "researchOptIn": False, "acceptedAt": None},
        "notifications": {"pushEnabled": False, "weeklyPhq4Reminder": True, "dailyMoodCheckin": True,
            "supportAlerts": True, "soundEnabled": True, "weeklyDigestEmail": False},
        "phq4History": [], "activities": [], "journal": [], "conversations": [], "centres": [],
        "weeklyAnalytics": [], "monthlyAnalytics": [], "quarterAnalytics": [], "streakDays": 0,
        "sleepLastNightHours": 0, "sleepDeepHours": 0, "sleepStartTime": "--", "sleepWakeTime": "--"}

def current(authorization: str = Header("")):
    try:
        uid = jwt.decode(authorization.removeprefix("Bearer "), SECRET, algorithms=["HS256"])["sub"]
    except jwt.PyJWTError:
        raise HTTPException(401, "Please sign in")
    with engine.connect() as c:
        row = c.execute(text("SELECT state FROM users WHERE id=:i"), {"i": uid}).first()
    if not row:
        raise HTTPException(401, "Account not found")
    return json.loads(row[0])

def save(s):
    with engine.begin() as c:
        c.execute(text("UPDATE users SET state=:s WHERE id=:i"), {"s": json.dumps(s), "i": s["profile"]["id"]})

def signed(profile):
    token = jwt.encode({"sub": profile["id"], "exp": now() + dt.timedelta(days=7)}, SECRET, algorithm="HS256")
    return {**profile, "token": token}

api = APIRouter(prefix="/api/v1")

@api.get("/health")
def health():
    return {"ok": True}

# ---------- Accounts ----------
@api.post("/auth/register")
def register(b: dict = Body()):
    email, pw = str(b.get("email", "")).strip().lower(), str(b.get("password", ""))
    if "@" not in email or len(pw) < 8:
        raise HTTPException(422, "Valid email and a password of 8+ characters required")
    uid = new_id("stu")
    s = new_state(uid, str(b.get("name", "")).strip(), email, str(b.get("university", "")))
    try:
        with engine.begin() as c:
            c.execute(text("INSERT INTO users VALUES(:i,:e,:p,:s)"), {"i": uid, "e": email, "p": hash_pw(pw), "s": json.dumps(s)})
    except Exception:
        raise HTTPException(409, "Email already registered")
    return signed(s["profile"])

@api.post("/auth/login")
def login(b: dict = Body()):
    with engine.connect() as c:
        row = c.execute(text("SELECT pw,state FROM users WHERE email=:e"), {"e": str(b.get("email", "")).strip().lower()}).first()
    if not row or not hmac.compare_digest(row[0], hash_pw(str(b.get("password", "")), row[0].split("$")[0])):
        raise HTTPException(401, "Wrong email or password")
    return signed(json.loads(row[1])["profile"])

# ---------- Wellness data ----------
@api.get("/dashboard")
def dashboard(s=Depends(current)):
    return s

@api.post("/onboarding")
def onboarding(b: dict = Body(), s=Depends(current)):
    p = s["profile"]
    for k in ("university", "yearOfStudy", "avatarId", "stressLevel"):
        if b.get(k): p[k] = b[k]
    p["currentMood"] = b.get("mood", p["currentMood"])
    p["sleepHoursAvg"] = {1: 4.5, 2: 5.5, 3: 6.5, 4: 7.4, 5: 8.3}.get(b.get("sleepQuality"), 7)
    save(s); return s

@api.put("/consent")
def consent(b: dict = Body(), s=Depends(current)):
    s["consent"] = {**b, "acceptedAt": now().isoformat()}; save(s); return s["consent"]

@api.post("/assessments/phq4")
def phq4(b: dict = Body(), s=Depends(current)):
    keys = ("q1Nervous", "q2Worrying", "q3LittleInterest", "q4FeelingDown")
    q = [b.get(k) for k in keys]
    if not all(type(v) is int and 0 <= v <= 3 for v in q):
        raise HTTPException(422, "Each answer must be 0-3")
    total = sum(q)
    r = {"id": new_id("phq"), "date": now().date().isoformat(), **dict(zip(keys, q)), "note": b.get("note"),
         "totalScore": total, "anxietyScore": q[0] + q[1], "depressionScore": q[2] + q[3],
         "severity": ["Normal", "Mild", "Moderate", "Severe"][min(total // 3, 3)]}
    s["phq4History"].insert(0, r); save(s); return r

@api.post("/mood")
def mood(b: dict = Body(), s=Depends(current)):
    s["profile"]["currentMood"] = b["mood"]; save(s); return {"ok": True}

def add(s, key, prefix, item):
    item = {**item, "id": new_id(prefix)}
    s[key].insert(0, item); save(s); return item

def remove(s, key, item_id):
    s[key] = [x for x in s[key] if x["id"] != item_id]; save(s); return s[key]

@api.post("/activities")
def add_activity(b: dict = Body(), s=Depends(current)):
    return add(s, "activities", "act", b)

@api.patch("/activities/{i}")
def toggle(i: str, s=Depends(current)):
    for a in s["activities"]:
        if a["id"] == i: a["completed"] = not a["completed"]
    save(s); return s["activities"]

@api.delete("/activities/{i}")
def del_activity(i: str, s=Depends(current)):
    return remove(s, "activities", i)

@api.post("/journal")
def add_journal(b: dict = Body(), s=Depends(current)):
    return add(s, "journal", "jrn", {**b, "createdAt": now().isoformat()})

@api.delete("/journal/{i}")
def del_journal(i: str, s=Depends(current)):
    return remove(s, "journal", i)

# ---------- Chat ----------
def message(sender, body, **extra):
    ist = now() + dt.timedelta(hours=5, minutes=30)
    return {"id": new_id("msg"), "sender": sender, "text": body, "timestamp": ist.strftime("%H:%M"), **extra}

@api.post("/chat/conversations")
def new_chat(b: dict = Body(), s=Depends(current)):
    hello = message("assistant", "Hi, I'm an AI companion, not a counsellor. What's on your mind?")
    return add(s, "conversations", "conv", {**b, "emotionSummary": "neutral", "updatedAt": now().isoformat(), "messages": [hello]})

@api.delete("/chat/conversations/{i}")
def del_chat(i: str, s=Depends(current)):
    return remove(s, "conversations", i)

CRISIS = re.compile(r"suicid|kill myself|end(ing)? my life|want to die|don'?t want to (live|be alive|exist)|hurt(ing)? myself|self[- ]?harm|better off without me", re.I)
CRISIS_REPLY = ("I'm really sorry you're hurting this much. You deserve help from a real person right now. "
    "Please call Tele-MANAS on 14416 (free, 24/7), or 112 if you are in immediate danger. "
    "Is there someone near you who can stay with you?")

def llm(history):
    key = os.getenv("GEMINI_API_KEY")
    fallback = "Thank you for telling me. What feels heaviest right now?"
    if not key:
        return fallback
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    try:
        r = httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"x-goog-api-key": key}, timeout=20, json={
            "system_instruction": {"parts": [{"text": "You are a supportive wellbeing companion for college students in India. Be brief and warm. Never diagnose or give medication or self-harm details. For any sign of risk, give Tele-MANAS 14416."}]},
            "contents": [{"role": "user" if m["sender"] == "student" else "model", "parts": [{"text": m["text"]}]} for m in history[-10:]]})
        r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return fallback

@api.post("/chat/conversations/{i}/messages")
def send(i: str, b: dict = Body(), s=Depends(current)):
    conv = next((x for x in s["conversations"] if x["id"] == i), None)
    body = str(b.get("text", "")).strip()[:2000]
    if not conv or not body:
        raise HTTPException(404, "Conversation or message missing")
    me = message("student", body)
    risk = bool(CRISIS.search(body)) or any(m.get("isCrisis") for m in conv["messages"])
    reply = message("assistant", CRISIS_REPLY, isCrisis=True) if risk else message("assistant", llm(conv["messages"] + [me]))
    conv["messages"] += [me, reply]; conv["updatedAt"] = now().isoformat()
    save(s); return {"studentMessage": me, "assistantMessage": reply}

# ---------- Settings ----------
@api.patch("/students/me")
def profile(b: dict = Body(), s=Depends(current)):
    s["profile"].update({k: v for k, v in b.items() if k in s["profile"] and k not in ("id", "email", "isDemo")})
    save(s); return s["profile"]

@api.delete("/students/me")
def delete_me(s=Depends(current)):
    with engine.begin() as c:
        c.execute(text("DELETE FROM users WHERE id=:i"), {"i": s["profile"]["id"]})
    return {"ok": True}

@api.patch("/settings/notifications")
def notifications(b: dict = Body(), s=Depends(current)):
    s["notifications"] = b; save(s); return b

# ---------- I-HOPE research demo ----------
def models():
    if not os.path.exists("models.joblib"):
        raise HTTPException(503, "Run train.py first")
    return joblib.load("models.joblib")

@api.get("/research/students")
def students(s=Depends(current)):
    return [{"uid": u, **m["metrics"]} for u, m in models().items()]

@api.post("/research/predict")
def predict(b: dict = Body(), s=Depends(current)):
    m = models().get(b.get("uid"))
    if not m:
        raise HTTPException(404, "Unknown research participant")
    x = [[float(b[f"{n}_score"]) for n in ("leisure", "me", "phone", "sleep", "social")]]
    p = m["model"].predict_proba(m["scaler"].transform(x))[0]
    names = ["Normal", "Mild", "Moderate", "Severe"]
    return {"probabilities": {names[int(c)]: round(float(v), 3) for c, v in zip(m["model"].classes_, p)},
            "holdout": m["metrics"], "note": "Research demo on CES data. Not a diagnosis."}

# ---------- App ----------
app = FastAPI(title="Mindful Student API")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("FRONTEND_ORIGIN", "http://localhost:3000").split(","),
                   allow_methods=["*"], allow_headers=["*"])
app.include_router(api)