import streamlit as st
import sqlite3
from datetime import datetime, date, time, timedelta
from pathlib import Path

DB_PATH = Path(__file__).with_name("tracker.db")

st.set_page_config(page_title="Assignment & Deadline Tracker", page_icon="🎓", layout="wide")

def connect():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def setup_db():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_name TEXT NOT NULL,
                course_code TEXT DEFAULT ''
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                due_date TEXT NOT NULL,
                due_time TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending',
                reminder_sent INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE
            )
        """)

def get_courses():
    with connect() as conn:
        return conn.execute("SELECT * FROM courses ORDER BY course_name").fetchall()

def get_assignments():
    with connect() as conn:
        return conn.execute("""
            SELECT a.*, c.course_name, c.course_code
            FROM assignments a JOIN courses c ON a.course_id = c.id
            ORDER BY a.due_date, a.due_time
        """).fetchall()

def notify_due_tomorrow():
    # Desktop notifications are optional; app still works without plyer.
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    with connect() as conn:
        rows = conn.execute("""
            SELECT a.id, a.title, c.course_name, a.due_time
            FROM assignments a JOIN courses c ON a.course_id = c.id
            WHERE a.due_date = ? AND a.status = 'Pending' AND a.reminder_sent = 0
        """, (tomorrow,)).fetchall()
        if not rows:
            return 0, False
        sent_any = False
        try:
            from plyer import notification
            for row in rows:
                notification.notify(
                    title="Assignment deadline tomorrow!",
                    message=f"{row['title']} ({row['course_name']}) is due tomorrow at {row['due_time']}.",
                    app_name="Assignment Tracker",
                    timeout=10
                )
                conn.execute("UPDATE assignments SET reminder_sent = 1 WHERE id = ?", (row["id"],))
                sent_any = True
        except Exception:
            return len(rows), False
    return len(rows), sent_any

setup_db()

st.markdown("""
<style>
    .block-container {padding-top: 1.8rem; padding-bottom: 2rem; max-width: 1200px;}
    div[data-testid="stMetric"] {background: #f4f7fb; padding: 14px; border-radius: 12px;}
    .small-note {color: #687386; font-size: 0.88rem;}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.title("🎓 Assignment Tracker")
    st.caption("Student Academic Dashboard")
    page = st.radio("Navigation", ["Dashboard", "Courses", "Assignments", "Reminders"])
    st.divider()
    st.caption("Your data is saved locally in tracker.db.")

st.title("Assignment & Deadline Tracker")
st.caption("Manage semester courses, assignments and submission deadlines in one place.")

courses = get_courses()
assignments = get_assignments()
today = date.today()
pending = [a for a in assignments if a["status"] == "Pending"]
completed = [a for a in assignments if a["status"] == "Completed"]
upcoming = [a for a in pending if date.fromisoformat(a["due_date"]) >= today]

if page == "Dashboard":
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Courses", len(courses))
    c2.metric("Total Assignments", len(assignments))
    c3.metric("Pending", len(pending))
    c4.metric("Completed", len(completed))
    st.subheader("Upcoming deadlines")
    if upcoming:
        for a in upcoming[:8]:
            due = date.fromisoformat(a["due_date"])
            days_left = (due - today).days
            label = "Due today" if days_left == 0 else f"{days_left} day(s) left"
            with st.container(border=True):
                left, right = st.columns([4, 1])
                left.markdown(f"**{a['title']}**")
                left.caption(f"{a['course_name']} · {a['due_date']} at {a['due_time']}")
                right.warning(label) if days_left <= 1 else right.info(label)
    else:
        st.info("No upcoming pending assignments. Add one from the Assignments page.")
    st.subheader("Recent assignments")
    if assignments:
        for a in assignments[-5:][::-1]:
            st.write(f"**{a['title']}** — {a['course_name']} · {a['status']}")
    else:
        st.info("No assignments added yet.")

elif page == "Courses":
    st.subheader("Course management")
    with st.form("add_course", clear_on_submit=True):
        name = st.text_input("Course name", placeholder="e.g. Software Engineering")
        code = st.text_input("Course code (optional)", placeholder="e.g. CSE 3xxx")
        submitted = st.form_submit_button("Add course", type="primary")
        if submitted:
            if not name.strip():
                st.error("Please enter a course name.")
            else:
                with connect() as conn:
                    conn.execute("INSERT INTO courses(course_name, course_code) VALUES (?, ?)", (name.strip(), code.strip()))
                st.success("Course added successfully.")
                st.rerun()
    st.divider()
    if courses:
        for course in courses:
            with st.container(border=True):
                col1, col2, col3 = st.columns([3, 2, 1])
                col1.markdown(f"**{course['course_name']}**")
                col2.caption(course["course_code"] or "No course code")
                if col3.button("Delete", key=f"del_course_{course['id']}"):
                    with connect() as conn:
                        conn.execute("DELETE FROM assignments WHERE course_id = ?", (course["id"],))
                        conn.execute("DELETE FROM courses WHERE id = ?", (course["id"],))
                    st.rerun()
    else:
        st.info("No courses yet. Add your semester courses above.")

elif page == "Assignments":
    st.subheader("Add a new assignment")
    if not courses:
        st.warning("Add at least one course from the Courses page first.")
    else:
        course_options = {f"{c['course_name']} ({c['course_code']})" if c['course_code'] else c['course_name']: c["id"] for c in courses}
        with st.form("add_assignment", clear_on_submit=True):
            selected_course = st.selectbox("Course", list(course_options.keys()))
            title = st.text_input("Assignment title", placeholder="e.g. System Analysis Report")
            description = st.text_area("Description / notes (optional)")
            col1, col2 = st.columns(2)
            due_date = col1.date_input("Submission date", value=date.today() + timedelta(days=7))
            due_time = col2.time_input("Submission time", value=time(23, 59))
            submitted = st.form_submit_button("Save assignment", type="primary")
            if submitted:
                if not title.strip():
                    st.error("Please enter an assignment title.")
                elif datetime.combine(due_date, due_time) < datetime.now():
                    st.error("Please choose a future deadline.")
                else:
                    with connect() as conn:
                        conn.execute("""
                            INSERT INTO assignments(course_id, title, description, due_date, due_time)
                            VALUES (?, ?, ?, ?, ?)
                        """, (course_options[selected_course], title.strip(), description.strip(), due_date.isoformat(), due_time.strftime("%H:%M")))
                    st.success("Assignment saved.")
                    st.rerun()
    st.divider()
    st.subheader("All assignments")
    if assignments:
        filter_course = st.selectbox("Filter by course", ["All courses"] + [c["course_name"] for c in courses])
        filter_status = st.selectbox("Filter by status", ["All", "Pending", "Completed"])
        search = st.text_input("Search assignment")
        shown = assignments
        if filter_course != "All courses":
            shown = [a for a in shown if a["course_name"] == filter_course]
        if filter_status != "All":
            shown = [a for a in shown if a["status"] == filter_status]
        if search.strip():
            shown = [a for a in shown if search.lower() in a["title"].lower()]
        for a in shown:
            with st.expander(f"{a['title']} — {a['course_name']} | Due {a['due_date']} {a['due_time']}"):
                st.write(a["description"] or "No description added.")
                new_status = st.selectbox("Status", ["Pending", "Completed"], index=0 if a["status"] == "Pending" else 1, key=f"status_{a['id']}")
                with st.form(f"edit_{a['id']}"):
                    title_edit = st.text_input("Assignment title", value=a["title"])
                    desc_edit = st.text_area("Description", value=a["description"])
                    course_names = list(course_options.keys())
                    current_course_label = next((k for k,v in course_options.items() if v == a["course_id"]), course_names[0])
                    course_edit = st.selectbox("Course", course_names, index=course_names.index(current_course_label))
                    d1, d2 = st.columns(2)
                    date_edit = d1.date_input("Submission date", value=date.fromisoformat(a["due_date"]), key=f"date_{a['id']}")
                    time_edit = d2.time_input("Submission time", value=datetime.strptime(a["due_time"], "%H:%M").time(), key=f"time_{a['id']}")
                    save = st.form_submit_button("Update assignment")
                    if save:
                        with connect() as conn:
                            conn.execute("""
                                UPDATE assignments
                                SET course_id=?, title=?, description=?, due_date=?, due_time=?, status=?, reminder_sent=0
                                WHERE id=?
                            """, (course_options[course_edit], title_edit.strip(), desc_edit.strip(), date_edit.isoformat(), time_edit.strftime("%H:%M"), new_status, a["id"]))
                        st.success("Assignment updated.")
                        st.rerun()
                if st.button("Delete assignment", key=f"delete_{a['id']}", type="secondary"):
                    with connect() as conn:
                        conn.execute("DELETE FROM assignments WHERE id = ?", (a["id"],))
                    st.rerun()
    else:
        st.info("No assignments yet. Add your first assignment above.")

elif page == "Reminders":
    st.subheader("Deadline reminders")
    st.info("The app checks for pending assignments due tomorrow and can show a desktop notification while the app is running.")
    st.write("Reminder timing: **1 day before the submission date**.")
    if st.button("Check reminders now", type="primary"):
        count, sent = notify_due_tomorrow()
        if count == 0:
            st.success("No pending assignments are due tomorrow.")
        elif sent:
            st.success(f"Reminder notification sent for {count} assignment(s).")
        else:
            st.warning(f"{count} reminder(s) are due, but desktop notification could not be sent. Install plyer and allow notifications.")
    st.caption("For automatic checking, keep the app open. The reminder check is also performed whenever this page is opened.")
    count, sent = notify_due_tomorrow()
    if count and not sent:
        st.warning("A reminder is due. Install plyer with: pip install plyer")
    st.divider()
    st.subheader("Pending assignments due tomorrow")
    tomorrow = (today + timedelta(days=1)).isoformat()
    due_tomorrow = [a for a in pending if a["due_date"] == tomorrow]
    if due_tomorrow:
        for a in due_tomorrow:
            st.write(f"🔔 **{a['title']}** — {a['course_name']} · {a['due_time']}")
    else:
        st.caption("Nothing due tomorrow.")
