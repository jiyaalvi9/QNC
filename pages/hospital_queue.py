"""City Hospital Queue: Streamlit port of the Android app."""
import hashlib, hmac, json, math, os, sys, threading, time
from datetime import datetime
from pathlib import Path
import streamlit as st

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import Config, Status  # shared with the web app
DATA = HERE / "hq_queue.json"
NAMES, LIMIT, MINUTES = ["Emergency", "OPD", "Pharmacy"], [15, 25, 20], [1.25, 0.9, 0.8]
CODES = {1: "OPD-1", 2: "PHARMACY-1"}

def secret(name):
    try:
        return st.secrets.get(name, "")
    except Exception:
        return ""

@st.cache_resource
def store():  # one copy shared by every visitor
    if DATA.exists():
        db = json.loads(DATA.read_text())
    else:  # start empty, no sample numbers
        db = {"emergency": 0, "serving": [0, 0, 0], "last": [0, 0, 0],
              "waiting": [[], [], []], "taken": [[], [], []], "early": [], "users": {}, "mine": {}}
    return db, threading.RLock()

db, lock = store()

def save():
    DATA.write_text(json.dumps(db))

def shared(a):  # the record the web app also reads and writes
    return Status.read_status().get(NAMES[a])

def people(a):
    r = shared(a)
    if r:
        return r["crowd_count"] if a == 0 else r["queue_count"]
    return db["emergency"] if a == 0 else len(db["waiting"][a])

def wait(a):
    r = shared(a)
    return r["est_wait_min"] if r else estimate(people(a))

def estimate(n):
    return math.ceil(n * Config.SERVICE_MINUTES_PER_PERSON / Config.DEFAULT_COUNTERS)

def publish(a, queue, crowd=None):
    old = shared(a) or {}
    old.pop("age_seconds", None)
    crowd = old.get("crowd_count", queue) if crowd is None else crowd
    Status.write_status({**old, "area": NAMES[a], "crowd_count": crowd, "queue_count": queue,
                         "level": Status.crowd_level(crowd), "est_wait_min": estimate(queue),
                         "avg_wait_in_zone_min": old.get("avg_wait_in_zone_min", 0.0),
                         "ts": time.time(), "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})

def take_token(a):
    with lock:
        db["last"][a] += 1
        db["waiting"][a].append(db["last"][a])
        db["taken"][a] = [t for t in db["taken"][a] if t > time.time() - 3600] + [time.time()]
        save()
        publish(a, len(db["waiting"][a]))
        return db["last"][a]

def call_next(a):
    with lock:
        if db["waiting"][a]:
            n = db["serving"][a] = db["waiting"][a].pop(0)
            db["early"] = [e for e in db["early"] if (e["area"], e["token"]) != (a, n)]
            save()
            publish(a, len(db["waiting"][a]))

def set_emergency(n):
    with lock:
        db["emergency"] = int(n)
        save()
        publish(0, int(n), int(n))

def hashed(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()

def login_screen():
    patient, staff = st.tabs(["I am a patient", "I am staff"])
    with patient, st.form("hq_patient"):
        email = st.text_input("Email address").strip().lower()
        pw = st.text_input("Password", type="password")
        c1, c2 = st.columns(2)
        sign_in, create = c1.form_submit_button("Sign in"), c2.form_submit_button("Create account")
        user = db["users"].get(email)
        if sign_in:
            if user and hmac.compare_digest(user[1], hashed(pw, user[0])):
                st.session_state.hq_user = ("patient", email)
                st.rerun()
            st.error("Wrong email or password.")
        if create:
            if "@" not in email:
                st.error("Enter a valid email address.")
            elif len(pw) < 6:
                st.error("Password must be at least 6 characters.")
            elif user:
                st.error("That email already has an account.")
            else:
                with lock:
                    salt = os.urandom(16).hex()
                    db["users"][email] = [salt, hashed(pw, salt)]
                    save()
                st.session_state.hq_user = ("patient", email)
                st.rerun()
    with staff, st.form("hq_staff"):
        email = st.text_input("Staff email").strip().lower()
        pw = st.text_input("Staff password", type="password")
        key = st.text_input("Staff access key", type="password")
        if st.form_submit_button("Sign in"):
            want = [secret("HQ_STAFF_EMAIL"), secret("HQ_STAFF_PASSWORD"), secret("HQ_STAFF_KEY")]
            if all(want) and [email, pw, key] == want:
                st.session_state.hq_user = ("staff", email)
                st.rerun()
            st.error("Wrong email, password or access key.")

def patient_screen(email):
    st.warning("In an emergency, do not wait for the queue count. Go to Emergency or call for help now.")
    st.button("Refresh")
    mine = db["mine"].setdefault(email, {})
    for a in (1, 2):
        with st.container(border=True):
            st.metric(f"{NAMES[a]}: people waiting", people(a), f"about {wait(a)} min wait", delta_color="off")
            token = mine.get(str(a))
            if token and token != db["serving"][a] and token not in db["waiting"][a]:
                token = None  # already finished
            if not token:
                if st.button(f"Get {NAMES[a]} token", key=f"hq_get{a}"):
                    mine[str(a)] = take_token(a)
                    with lock:
                        save()
                    st.rerun()
                continue
            ahead = sum(n < token for n in db["waiting"][a])
            st.subheader(f"Your token: {token}")
            st.write("It is your turn now" if token == db["serving"][a]
                     else f"Now serving {db['serving'][a]} · {ahead} people ahead of you")
            code = st.text_input("Counter code (at the counter)", key=f"hq_code{a}")
            if st.button("Check in at counter", key=f"hq_in{a}"):
                if code.strip().upper() != CODES[a]:
                    st.error("That counter code is not valid.")
                elif token == db["serving"][a]:
                    st.success("Checked in. It is your turn.")
                else:
                    with lock:
                        if not any((e["area"], e["token"]) == (a, token) for e in db["early"]):
                            db["early"].append({"area": a, "token": token,
                                                "serving": db["serving"][a], "time": time.time()})
                            save()
                    st.info("It is not your turn yet. Staff have been told.")

@st.cache_resource(show_spinner="Loading the crowd model...")
def load_model():
    from ultralytics import YOLO
    path = Path(Config.YOLO_MODEL)
    if not path.is_absolute():
        path = HERE.parent / path
    return YOLO(str(path))

def count_people(picture):
    from PIL import Image, ImageDraw, ImageOps
    img = ImageOps.exif_transpose(Image.open(picture)).convert("RGB")
    found = load_model().predict(img, conf=Config.CONF, imgsz=Config.IMG_SIZE,
                                 classes=[Config.PERSON_CLASS], verbose=False)[0].boxes.xyxy.tolist()
    draw = ImageDraw.Draw(img)
    for box in found:
        draw.rectangle(box, outline="#ff2a3a", width=2)
    return len(found), img

def queues():
    for a, col in enumerate(st.columns(3)):
        r = shared(a)
        level = r["level"] if r else Status.crowd_level(people(a))
        level = {"Low": "🟢", "Medium": "🟠", "High": "🔴"}[level] + " " + level
        col.metric(NAMES[a], people(a), f"{wait(a)} min", delta_color="off")
        col.write(level)
        if r:
            col.caption(f"In room {r['crowd_count']} · in queue {r['queue_count']}")
    a = NAMES.index(st.radio("Manage area", NAMES, horizontal=True))
    if a == 0:
        n = st.number_input("People now in Emergency", 0, 500, people(0))
        if st.button("Update count"):
            set_emergency(n)
            st.rerun()
        if st.toggle("Camera counting"):
            picture = st.camera_input("Take a photo of the waiting area") or st.file_uploader(
                "Or upload a photo", type=["jpg", "jpeg", "png"])
            if picture:
                count, img = count_people(picture)
                st.image(img, caption=f"People detected: {count}")
                if st.button("Save as Emergency count"):
                    set_emergency(count)
                    st.rerun()
        return
    st.write(f"**Now serving: {db['serving'][a]}**")
    c1, c2 = st.columns(2)
    if c1.button("Call next token"):
        call_next(a)
        st.rerun()
    if c2.button("Issue reception token"):
        st.session_state.hq_issued = (a, take_token(a))
        st.rerun()
    issued = st.session_state.get("hq_issued")
    if issued and issued[0] == a:
        st.success(f"Reception token {issued[1]} issued. Give this number to the patient.")
    early = {e["token"] for e in db["early"] if e["area"] == a}
    for n in db["waiting"][a]:
        st.write(f"Token {n} · " + (":red[checked in early]" if n in early else "waiting"))
    if not db["waiting"][a]:
        st.write("No tokens waiting.")

def alerts():
    shown = 0
    for i, e in reversed(list(enumerate(db["early"]))):
        st.error(f"Out of turn at {NAMES[e['area']]}: token {e['token']} checked in while token "
                 f"{e['serving']} was being called ({int((time.time() - e['time']) // 60)} min ago).")
        if st.button("Mark as handled", key=f"hq_done{i}"):
            with lock:
                db["early"].remove(e)
                save()
            st.rerun()
        shown += 1
    for a in range(3):
        if people(a) > LIMIT[a]:
            st.error(f"{NAMES[a]} is overcrowded: {people(a)} people, limit is {LIMIT[a]}. "
                     "Consider adding one more staff member.")
            shown += 1
        recent = sum(t > time.time() - 600 for t in db["taken"][a])
        if a and recent >= 5:
            st.warning(f"{NAMES[a]} queue is growing: up by {recent} people in 10 minutes.")
            shown += 1
    if not shown:
        st.write("No alerts right now.")

def reply(q):
    text = q.lower()
    words = set("".join(c if c.isalnum() else " " for c in text).split())
    hello = "Hi! Ask me which area is busiest, how many people are waiting, or about Emergency, OPD or Pharmacy."
    if words & {"hi", "hello", "hey", "salam", "assalam", "aoa"} and len(words) <= 3:
        return hello
    named = [f"{NAMES[a]}: {people(a)} waiting, about {wait(a)} minutes." for a in range(3) if NAMES[a].lower() in text]
    if named:
        return " ".join(named)
    if any(w in text for w in ("busy", "busiest", "crowd", "most", "worst")):
        b = max(range(3), key=lambda a: people(a) / LIMIT[a])
        if not people(b):
            return "No one is waiting right now."
        return f"{NAMES[b]} is busiest: {people(b)} people, about {wait(b)} minutes."
    if any(w in text for w in ("total", "how many", "wait")):
        return f"{sum(people(a) for a in range(3))} people are waiting in all areas."
    try:  # anything else goes to the same chatbot as the web app
        import ChatBot
        return ChatBot.ask(q, Status.read_status(), [], Config.OLLAMA_MODEL)
    except Exception:
        return hello

def assistant():
    q = st.text_input("Type a question").strip()
    st.info(reply(q or "hi"))

st.title("City Hospital Queue")
user = st.session_state.get("hq_user")
if not user:
    login_screen()
else:
    if st.button("← Sign out"):
        del st.session_state.hq_user
        st.rerun()
    if user[0] == "patient":
        patient_screen(user[1])
    else:
        for tab, screen in zip(st.tabs(["Home", "Alerts", "Assistant"]), (queues, alerts, assistant)):
            with tab:
                screen()
