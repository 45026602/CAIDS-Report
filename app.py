"""
CAIDS Central Reporting System
Centre for Augmented Intelligence and Data Science - UNISA
Prototype: Streamlit + SQLite

Run with: streamlit run app.py
"""

import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date
import json
import os
from pathlib import Path
import hashlib

# -----------------------------------------------------------------------------
# Config & Setup
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="CAIDS Reporting System",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Database location: prefer local project folder, fall back to /tmp
_BASE = Path(__file__).parent
_LOCAL_DB = _BASE / "caids_reporting.db"
_TMP_DB = Path("/tmp/caids_reporting.db")
DB_PATH = _LOCAL_DB if _LOCAL_DB.exists() or os.access(str(_BASE), os.W_OK) else _TMP_DB
SCHEMA_PATH = _BASE / "schema.sql"

THEMATIC_AREAS = [
    "Machine Learning",
    "Natural Language Processing",
    "Computer Vision",
    "Augmented Intelligence",
    "Data Science"
]

AREA_SHORT = {
    "Machine Learning": "ML",
    "Natural Language Processing": "NLP",
    "Computer Vision": "CV",
    "Augmented Intelligence": "AI",
    "Data Science": "DS"
}

# -----------------------------------------------------------------------------
# Database Helpers
# -----------------------------------------------------------------------------
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def migrate_users_roles_if_needed():
    """Recreate users table without restrictive role CHECK so new roles work on existing DBs."""
    if not DB_PATH.exists():
        return
    conn = get_conn()
    try:
        # Detect old CHECK by trying a harmless probe via sqlite_master sql text
        row = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='users'"
        ).fetchone()
        if not row or not row[0]:
            conn.close()
            return
        create_sql = row[0]
        if "CHECK" not in create_sql.upper() or "thematic_leader" not in create_sql:
            conn.close()
            return
        # Migrate
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                email TEXT,
                role TEXT NOT NULL DEFAULT 'thematic_leader',
                thematic_area TEXT,
                school TEXT,
                password_hash TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            INSERT OR IGNORE INTO users_new
                (id, username, full_name, email, role, thematic_area, school, password_hash, created_at)
            SELECT id, username, full_name, email, role, thematic_area, school, password_hash, created_at
            FROM users;
            DROP TABLE users;
            ALTER TABLE users_new RENAME TO users;
        """)
        conn.commit()
    except Exception:
        conn.rollback()
    finally:
        conn.close()


def init_db():
    if not DB_PATH.exists():
        conn = get_conn()
        with open(SCHEMA_PATH, "r") as f:
            conn.executescript(f.read())
        seed_demo_data(conn)
        conn.commit()
        conn.close()
    else:
        # Existing DB: lift old role CHECK so collaborator / distinguished_professor can be added
        migrate_users_roles_if_needed()

def seed_demo_data(conn):
    """Load realistic sample data for demonstration."""
    # Users
    users = [
        ("ml_leader", "Prof Katleho Moloi", "moloik@unisa.ac.za", "thematic_leader", "Machine Learning", "College of Science, Engineering & Technology"),
        ("nlp_leader", "TBF", "l.nkosi@unisa.ac.za", "thematic_leader", "Natural Language Processing", "College of Science, Engineering & Technology"),
        ("cv_leader", "Prof. Hendrick Langa", "langahm@unisa.ac.za", "thematic_leader", "Computer Vision", "College of Science, Engineering & Technology"),
        ("ai_leader", "Prof. Lindani Dube", "Dubel1@unisa.ac.za", "thematic_leader", "Augmented Intelligence", "College of Science, Engineering & Technology"),
        ("ds_leader", "TBF", "tbf@unisa.ac.za", "thematic_leader", "Data Science", "College of Science, Engineering & Technology"),
        ("director", "Prof. Ernest Mnkandla", "mnkane@caids.unisa.ac.za", "director", None, "CAIDS Directorate"),
        ("admin", "System Admin", "admin@caids.unisa.ac.za", "admin", None, "IT Support"),
    ]
    for u in users:
        # Simple demo password: "caids2026"
        pw = hashlib.sha256("caids2026".encode()).hexdigest()
        conn.execute(
            "INSERT OR IGNORE INTO users (username, full_name, email, role, thematic_area, school, password_hash) VALUES (?,?,?,?,?,?,?)",
            (*u, pw)
        )

    # Periods
    periods = [
        ("Q3 2026", "2026-07-01", "2026-09-30", 2026, 3, 1),
        ("Q4 2026", "2026-10-01", "2026-12-31", 2026, 4, 0),
        ("Annual 2026", "2026-01-01", "2026-12-31", 2026, None, 0),
    ]
    for p in periods:
        conn.execute(
            "INSERT OR IGNORE INTO reporting_periods (label, start_date, end_date, year, quarter, is_active) VALUES (?,?,?,?,?,?)",
            p
        )

    # Sample reports for Q3 2026
    period_id = 1  # Q3 2026

    # Machine Learning report
    conn.execute("""
        INSERT INTO thematic_reports (user_id, period_id, thematic_area, submission_date, overall_health,
        strategic_alignment, executive_summary, key_achievements, major_challenges, status)
        VALUES (1, ?, 'Machine Learning', '2026-10-08', 'On Track',
        'Strong alignment with CAIDS goal of applied AI for African contexts, especially risk analytics and adaptive systems.',
        'The ML theme delivered solid progress in anomaly detection for credit risk and adaptive models. Two new projects initiated. Funding pipeline healthy. Student supervision expanding. Key challenge remains computational resources for large-scale experiments.',
        '• Completed Isolation Forest vs LOF comparative study for rare-event detection\n• Submitted Wellcome Discovery Award related component\n• 3 new MSc students recruited under risk analytics theme',
        '• Limited GPU access for deep learning experiments\n• Delays in ethics clearance for one industry dataset',
        'Submitted')
    """, (period_id,))
    report_ml = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

    # NLP report
    conn.execute("""
        INSERT INTO thematic_reports (user_id, period_id, thematic_area, submission_date, overall_health,
        strategic_alignment, executive_summary, key_achievements, major_challenges, status)
        VALUES (2, ?, 'Natural Language Processing', '2026-10-09', 'Exceeding Target',
        'Excellent contribution to multilingual African language technologies and NLP for sustainability.',
        'NLP theme exceeded publication and collaboration targets. Strong industry engagement with local fintech for document intelligence. Hosted successful workshop.',
        '• 2 journal papers accepted (one in Q1 venue)\n• MoU signed with University of Belgrade for research visit\n• Hosted 3-day CAIDS Data Science Workshop session on NLP',
        '• Scarcity of high-quality annotated African language datasets',
        'Submitted')
    """, (period_id,))
    report_nlp = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

    # Sample projects for ML
    projects_ml = [
        ("Adaptive ML for Credit Risk Drift", "ML-2025-03", "Prof Katleho Moloi", "S'Thabile Dube", "2025-03-01", "2027-02-28", 65, "Model versioning pipeline live; SHAP interpretability dashboard deployed", "Full production pilot with partner bank Q4", 0),
        ("Unsupervised Anomaly Detection Benchmark", "ML-2026-01", "Prof Katleho Moloi", None, "2026-01-15", "2026-12-15", 80, "Isolation Forest, LOF, One-Class SVM comparison complete on 3 datasets", "Journal manuscript submission", 0),
        ("Interpretable AI Framework for Wholesale Lending", "ML-2026-07", "S'Thabile Dube", "Prof Katleho Moloi", "2026-07-01", "2028-06-30", 25, "Literature review + data access agreements signed", "Baseline models + ethics approval", 0),
    ]
    for p in projects_ml:
        conn.execute("""
            INSERT INTO projects (report_id, title, code, pi_name, co_pi, start_date, end_date, status_percent, key_milestones, next_deliverables, is_delayed)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (report_ml, *p))

    # Funding for ML
    funding_ml = [
        ("Wellcome Discovery Awards", "AI for GBV Prevention & Risk Analytics", 4500000, 0, "Under Review", "Co-PI"),
        ("NRF Research Excellence 2026", "Adaptive Credit Risk Models for SA Banks", 850000, 0, "Submitted", "Lead"),
        ("CoE-MaSS 2027", "Mathematical Foundations of Anomaly Detection", 1200000, 0, "Pipeline", "Lead"),
        ("Industry Contract - Bank Partner", "Production Anomaly Detection Pilot", 320000, 320000, "Awarded", "Lead"),
    ]
    for f in funding_ml:
        conn.execute("""
            INSERT INTO funding (report_id, funder_call, project_title, amount_applied, amount_awarded, status, role)
            VALUES (?,?,?,?,?,?,?)
        """, (report_ml, *f))

    # Students for ML
    students_ml = [
        ("S'Thabile Dube", "PhD", "Interpretable Adaptive ML for Credit Risk in African Finance", "Prof Katleho Moloi", "CAIDS / NRF", "Proposal stage + pilot models", 1, 0),
        ("Kagiso Molefe", "Masters", "SHAP-based Explainability for Isolation Forest in Fraud Detection", "Prof Katleho Moloi", "SETA", "Data collection complete", 0, 0),
        ("Thandiwe Mokoena", "Masters", "Drift Detection in Credit Scoring Models", "Prof Katleho Moloi", "Self-funded", "Literature review", 1, 0),
        ("Lerato Sibeko", "Postdoc", "Scalable Unsupervised Methods for Rare Events", "Prof Katleho Moloi", "CAIDS Postdoc Fund", "2 papers in preparation", 0, 0),
    ]
    for s in students_ml:
        conn.execute("""
            INSERT INTO students (report_id, full_name, degree, thesis_title, supervisor, funding_source, progress, is_new_this_period, is_graduated_this_period)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (report_ml, *s))

    # Publications ML
    pubs_ml = [
        ("Journal", "Comparative Study of Isolation Forest and LOF for Rare Event Detection in Credit Data", "Molefe T., Dube S.", "Expert Systems with Applications (IF 8.5)", "Under Review", "—", "Yes"),
        ("Conference", "SHAP Interpretability Layer for Adaptive Credit Risk Models", "Dube S., Molefe T.", "SAICSIT 2026", "Accepted", "—", "Pending"),
    ]
    for p in pubs_ml:
        conn.execute("""
            INSERT INTO publications (report_id, type, title, authors, venue, status, doi_link, UNISA_RO)
            VALUES (?,?,?,?,?,?,?,?)
        """, (report_ml, *p))

    # Collaborations ML
    conn.execute("""
        INSERT INTO collaborations (report_id, partner, type, nature, mou_status, joint_activities, outcome)
        VALUES (?, 'University of Belgrade - Faculty of Mathematics', 'International', 'Research visit + joint anomaly detection methods', 'In discussion', 'Planned 2-week visit Q1 2027', 'Funding application in progress')
    """, (report_ml,))
    conn.execute("""
        INSERT INTO collaborations (report_id, partner, type, nature, mou_status, joint_activities, outcome)
        VALUES (?, 'Major SA Retail Bank - Risk Analytics Unit', 'Industry', 'Data sharing + pilot deployment of anomaly models', 'Signed', 'Weekly technical meetings; pilot live', 'R320k contract secured')
    """, (report_ml,))

    # Events
    conn.execute("""
        INSERT INTO events (report_id, title, event_date, participants, thematic_focus, outcome)
        VALUES (?, 'CAIDS ML Reading Group - Anomaly Detection Series', '2026-08-15', 28, 'Machine Learning', '4 sessions completed; strong engagement from MSc/PhD cohort')
    """, (report_ml,))

    # Challenges
    conn.execute("""
        INSERT INTO challenges (report_id, challenge, impact, root_cause, mitigation, support_required)
        VALUES (?, 'Limited high-performance compute (GPU)', 'High', 'Shared institutional cluster capacity', 'Applied for cloud credits; prioritising efficient algorithms', 'CAIDS advocacy for dedicated GPU node or AWS/Azure credits')
    """, (report_ml,))
    conn.execute("""
        INSERT INTO challenges (report_id, challenge, impact, root_cause, mitigation, support_required)
        VALUES (?, 'Ethics clearance delays for industry datasets', 'Medium', 'REC backlog + POPIA sensitivity', 'Early engagement with REC; anonymisation protocols strengthened', 'Fast-track pathway for CAIDS industry projects')
    """, (report_ml,))

    # NLP sample data (lighter)
    conn.execute("""
        INSERT INTO projects (report_id, title, code, pi_name, start_date, end_date, status_percent, key_milestones, next_deliverables)
        VALUES (?, 'Multilingual Document Intelligence for African Fintech', 'NLP-2025-11', 'TBF', '2025-11-01', '2027-10-31', 55, 'Prototype NER pipeline for 3 languages', 'Pilot with 2 fintech partners')
    """, (report_nlp,))
    conn.execute("""
        INSERT INTO funding (report_id, funder_call, project_title, amount_applied, amount_awarded, status, role)
        VALUES (?, 'Gates Foundation AI Workshop Grant', 'Capacity Building in African NLP', 1800000, 0, 'Under Review', 'Lead')
    """, (report_nlp,))
    conn.execute("""
        INSERT INTO publications (report_id, type, title, authors, venue, status, doi_link, UNISA_RO)
        VALUES (?, 'Journal', 'Low-Resource Named Entity Recognition for Southern African Languages', 'TBF et al.', 'ACL Findings 2026', 'Accepted', '—', 'Yes')
    """, (report_nlp,))
    conn.execute("""
        INSERT INTO events (report_id, title, event_date, participants, thematic_focus, outcome)
        VALUES (?, '3-day CAIDS Data Science Workshop - NLP Track', '2026-09-12', 65, 'Natural Language Processing', 'High satisfaction scores; 12 follow-up collaboration enquiries')
    """, (report_nlp,))

    # Minimal reports for other areas so dashboard has data
    for uid, area, health in [(3, "Computer Vision", "On Track"), (4, "Augmented Intelligence", "At Risk"), (5, "Data Science", "On Track")]:
        conn.execute("""
            INSERT INTO thematic_reports (user_id, period_id, thematic_area, submission_date, overall_health, status, executive_summary)
            VALUES (?, ?, ?, '2026-10-10', ?, 'Submitted', 'Progress ongoing. Detailed report to be expanded.')
        """, (uid, period_id, area, health))

    # KPI targets example
    for area in THEMATIC_AREAS:
        conn.execute("INSERT INTO kpi_targets (period_id, thematic_area, kpi_name, target_value) VALUES (1, ?, 'Active Projects', 3)", (area,))
        conn.execute("INSERT INTO kpi_targets (period_id, thematic_area, kpi_name, target_value) VALUES (1, ?, 'Publications', 2)", (area,))
        conn.execute("INSERT INTO kpi_targets (period_id, thematic_area, kpi_name, target_value) VALUES (1, ?, 'Postgrad Recruited', 2)", (area,))

def query_df(sql, params=None):
    conn = get_conn()
    df = pd.read_sql_query(sql, conn, params=params or [])
    conn.close()
    return df

def execute(sql, params=None):
    conn = get_conn()
    cur = conn.execute(sql, params or [])
    conn.commit()
    last_id = cur.lastrowid
    conn.close()
    return last_id

# -----------------------------------------------------------------------------
# Auth (simple demo)
# -----------------------------------------------------------------------------
def check_login(username, password):
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM users WHERE username = ?", (username,)
    ).fetchone()
    conn.close()
    if row and row["password_hash"] == hashlib.sha256(password.encode()).hexdigest():
        return dict(row)
    return None

def login_page():
    st.title("CAIDS Central Reporting System")
    st.markdown("### Centre for Augmented Intelligence and Data Science • UNISA")
    st.markdown("---")
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.info("**Demo credentials** (password for all: `caids2026`)\n\n"
                "- `ml_leader` → Prof Katleho Moloi (Machine Learning)\n"
                "- `cv_leader` → Prof. Hendrick Langa (Computer Vision)\n"
                "- `ai_leader` → Prof. Lindani Dube (Augmented Intelligence)\n"
                "- `nlp_leader` / `ds_leader` → To Be Filled\n"
                "- `director` → Prof. Ernest Mnkandla\n"
                "- `admin`")
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign In", use_container_width=True)
            if submitted:
                user = check_login(username, password)
                if user:
                    st.session_state.user = user
                    st.session_state.logged_in = True
                    st.rerun()
                else:
                    st.error("Invalid credentials. Use demo accounts above.")

# -----------------------------------------------------------------------------
# Sidebar Navigation
# -----------------------------------------------------------------------------
def sidebar():
    user = st.session_state.user
    st.sidebar.title("CAIDS Reporting")
    st.sidebar.markdown(f"**{user['full_name']}**")
    role = (user.get("role") or "").strip().lower()
    role_labels = {
        "thematic_leader": "Thematic Leader",
        "collaborator": "Collaborator",
        "distinguished_professor": "Distinguished Professor",
        "director": "Director",
        "admin": "Admin",
    }
    role_label = role_labels.get(role, role.replace("_", " ").title())
    st.sidebar.caption(
        role_label + (f" • {user['thematic_area']}" if user.get("thematic_area") else "")
    )
    st.sidebar.markdown("---")

    # Director & Admin: overview + admin tools
    # Thematic Leader, Collaborator, Distinguished Professor: same reporting tools
    if role in ("director", "admin"):
        pages = ["Director Dashboard", "All Themes Overview", "Export Reports", "Admin"]
    else:
        pages = [
            "My Dashboard",
            "Enter / Update Report",
            "My Projects",
            "Funding",
            "Students & Supervision",
            "Publications",
            "Collaborations & Events",
            "Challenges & Plans",
            "Export My Report",
        ]

    choice = st.sidebar.radio("Navigation", pages, label_visibility="collapsed")
    st.sidebar.markdown("---")
    if st.sidebar.button("Sign Out"):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()
    return choice

# -----------------------------------------------------------------------------
# Director Views
# -----------------------------------------------------------------------------
def director_dashboard():
    st.title("Director Dashboard")
    st.caption("Real-time overview of all thematic areas • Q3 2026")

    # KPI cards
    reports = query_df("SELECT * FROM thematic_reports WHERE period_id = 1")
    total_projects = query_df("SELECT COUNT(*) as c FROM projects p JOIN thematic_reports r ON p.report_id = r.id WHERE r.period_id = 1").iloc[0]["c"]
    total_funding_secured = query_df("SELECT COALESCE(SUM(amount_awarded),0) as s FROM funding f JOIN thematic_reports r ON f.report_id = r.id WHERE r.period_id = 1").iloc[0]["s"]
    total_pubs = query_df("SELECT COUNT(*) as c FROM publications p JOIN thematic_reports r ON p.report_id = r.id WHERE r.period_id = 1").iloc[0]["c"]
    total_students = query_df("SELECT COUNT(*) as c FROM students s JOIN thematic_reports r ON s.report_id = r.id WHERE r.period_id = 1").iloc[0]["c"]

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Active Projects", int(total_projects))
    c2.metric("Funding Secured (ZAR)", f"R {total_funding_secured:,.0f}")
    c3.metric("Publications", int(total_pubs))
    c4.metric("Postgrad / Postdocs", int(total_students))
    c5.metric("Reports Submitted", f"{len(reports)} / 5")

    st.markdown("---")

    # Health status
    st.subheader("Thematic Health Status")
    health_df = reports[["thematic_area", "overall_health", "status", "submission_date"]].copy()
    health_df.columns = ["Thematic Area", "Health", "Report Status", "Submitted"]
    st.dataframe(health_df, use_container_width=True, hide_index=True)

    # Charts
    col1, col2 = st.columns(2)
    with col1:
        proj_by_area = query_df("""
            SELECT r.thematic_area, COUNT(p.id) as projects
            FROM thematic_reports r
            LEFT JOIN projects p ON p.report_id = r.id
            WHERE r.period_id = 1
            GROUP BY r.thematic_area
        """)
        fig = px.bar(proj_by_area, x="thematic_area", y="projects", title="Active Projects by Theme",
                     color="projects", color_continuous_scale="Blues")
        fig.update_layout(xaxis_title="", yaxis_title="Projects")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fund_by_area = query_df("""
            SELECT r.thematic_area, 
                   COALESCE(SUM(f.amount_applied),0) as applied,
                   COALESCE(SUM(f.amount_awarded),0) as awarded
            FROM thematic_reports r
            LEFT JOIN funding f ON f.report_id = r.id
            WHERE r.period_id = 1
            GROUP BY r.thematic_area
        """)
        fig2 = go.Figure(data=[
            go.Bar(name="Applied", x=fund_by_area["thematic_area"], y=fund_by_area["applied"]),
            go.Bar(name="Awarded", x=fund_by_area["thematic_area"], y=fund_by_area["awarded"])
        ])
        fig2.update_layout(barmode="group", title="Funding Applied vs Awarded (ZAR)", xaxis_title="")
        st.plotly_chart(fig2, use_container_width=True)

def all_themes_overview():
    st.title("All Themes Overview")
    period = st.selectbox("Reporting Period", ["Q3 2026", "Q4 2026", "Annual 2026"])
    # For prototype we only have Q3 data
    st.info("Prototype currently contains detailed sample data for Q3 2026.")

    reports = query_df("""
        SELECT r.*, u.full_name as leader
        FROM thematic_reports r
        JOIN users u ON r.user_id = u.id
        WHERE r.period_id = 1
        ORDER BY r.thematic_area
    """)

    for _, row in reports.iterrows():
        with st.expander(f"**{row['thematic_area']}** — {row['leader']} | Health: {row['overall_health']} | Status: {row['status']}"):
            st.markdown(f"**Executive Summary**\n\n{row['executive_summary'] or '_No summary provided_'}")
            if row["key_achievements"]:
                st.markdown("**Key Achievements**")
                st.markdown(row["key_achievements"])
            # Quick stats
            rid = row["id"]
            n_proj = query_df("SELECT COUNT(*) as c FROM projects WHERE report_id = ?", [rid]).iloc[0]["c"]
            n_fund = query_df("SELECT COALESCE(SUM(amount_awarded),0) as s FROM funding WHERE report_id = ?", [rid]).iloc[0]["s"]
            n_stud = query_df("SELECT COUNT(*) as c FROM students WHERE report_id = ?", [rid]).iloc[0]["c"]
            n_pub = query_df("SELECT COUNT(*) as c FROM publications WHERE report_id = ?", [rid]).iloc[0]["c"]
            st.caption(f"Projects: {n_proj} | Funding secured: R{n_fund:,.0f} | Students: {n_stud} | Publications: {n_pub}")

# -----------------------------------------------------------------------------
# Thematic Leader Views
# -----------------------------------------------------------------------------
def get_or_create_report(user_id, period_id=1):
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM thematic_reports WHERE user_id = ? AND period_id = ?",
        (user_id, period_id)
    ).fetchone()
    if row:
        conn.close()
        return dict(row)
    # Create draft
    area = st.session_state.user["thematic_area"]
    cur = conn.execute("""
        INSERT INTO thematic_reports (user_id, period_id, thematic_area, status)
        VALUES (?, ?, ?, 'Draft')
    """, (user_id, period_id, area))
    conn.commit()
    rid = cur.lastrowid
    row = conn.execute("SELECT * FROM thematic_reports WHERE id = ?", (rid,)).fetchone()
    conn.close()
    return dict(row)

def my_dashboard():
    user = st.session_state.user
    st.title(f"{user['thematic_area']} Dashboard")
    report = get_or_create_report(user["id"])
    rid = report["id"]

    st.markdown(f"**Report Status:** {report['status']} | **Health:** {report.get('overall_health') or 'Not set'}")

    # KPIs for this theme
    n_proj = query_df("SELECT COUNT(*) as c FROM projects WHERE report_id = ?", [rid]).iloc[0]["c"]
    fund = query_df("SELECT COALESCE(SUM(amount_applied),0) as a, COALESCE(SUM(amount_awarded),0) as w FROM funding WHERE report_id = ?", [rid]).iloc[0]
    n_stud = query_df("SELECT COUNT(*) as c FROM students WHERE report_id = ?", [rid]).iloc[0]["c"]
    n_pub = query_df("SELECT COUNT(*) as c FROM publications WHERE report_id = ?", [rid]).iloc[0]["c"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Active Projects", int(n_proj))
    c2.metric("Funding Secured", f"R {fund['w']:,.0f}")
    c3.metric("Students Supervised", int(n_stud))
    c4.metric("Publications", int(n_pub))

    st.markdown("---")
    if report["executive_summary"]:
        st.subheader("Executive Summary")
        st.write(report["executive_summary"])
    else:
        st.info("No executive summary yet. Go to **Enter / Update Report** to add one.")

    # Recent projects
    st.subheader("Projects Snapshot")
    projs = query_df("SELECT title, status_percent, key_milestones FROM projects WHERE report_id = ?", [rid])
    if not projs.empty:
        st.dataframe(projs, use_container_width=True, hide_index=True)
    else:
        st.caption("No projects recorded yet.")

def enter_report():
    user = st.session_state.user
    st.title("Enter / Update Report")
    report = get_or_create_report(user["id"])
    rid = report["id"]

    with st.form("exec_summary_form"):
        st.subheader("1. Executive Summary & Overall Status")
        health = st.selectbox("Overall Thematic Health", 
                              ["On Track", "At Risk", "Delayed", "Exceeding Target"],
                              index=["On Track", "At Risk", "Delayed", "Exceeding Target"].index(report["overall_health"]) if report["overall_health"] else 0)
        summary = st.text_area("Executive Summary (max ~250 words)", value=report["executive_summary"] or "", height=150)
        achievements = st.text_area("Key Achievements (use bullets)", value=report["key_achievements"] or "", height=100)
        challenges = st.text_area("Major Challenges", value=report["major_challenges"] or "", height=80)
        alignment = st.text_area("Strategic Alignment with CAIDS Goals", value=report["strategic_alignment"] or "", height=80)
        status = st.selectbox("Report Status", ["Draft", "Submitted"], 
                              index=0 if report["status"] == "Draft" else 1)
        if st.form_submit_button("Save Executive Summary", use_container_width=True):
            execute("""
                UPDATE thematic_reports SET overall_health=?, executive_summary=?, key_achievements=?,
                major_challenges=?, strategic_alignment=?, status=?, updated_at=CURRENT_TIMESTAMP,
                submission_date = CASE WHEN ? = 'Submitted' THEN date('now') ELSE submission_date END
                WHERE id = ?
            """, (health, summary, achievements, challenges, alignment, status, status, rid))
            st.success("Saved successfully.")
            st.rerun()

def manage_projects():
    user = st.session_state.user
    report = get_or_create_report(user["id"])
    rid = report["id"]
    st.title("Projects")
    st.caption("Add, edit, or remove research projects under your thematic area.")

    projs = query_df("SELECT * FROM projects WHERE report_id = ? ORDER BY id", [rid])

    if not projs.empty:
        st.subheader("Current Projects")
        display_cols = ["id", "title", "code", "pi_name", "status_percent", "key_milestones", "next_deliverables"]
        available = [c for c in display_cols if c in projs.columns]
        st.dataframe(projs[available], use_container_width=True, hide_index=True)

        st.markdown("#### Edit or Remove a Project")
        options = {f"{row['id']} — {row['title'][:60]}": int(row["id"]) for _, row in projs.iterrows()}
        selected = st.selectbox("Select project", ["— Select —"] + list(options.keys()), key="proj_sel")

        if selected != "— Select —":
            pid = options[selected]
            row = projs[projs["id"] == pid].iloc[0]

            if st.button("🗑️ Delete Project", type="primary", key="del_proj_btn"):
                execute("DELETE FROM projects WHERE id = ? AND report_id = ?", (pid, rid))
                st.success("Project removed.")
                st.rerun()

            with st.expander("✏️ Edit selected project", expanded=True):
                with st.form("edit_project_form"):
                    title = st.text_input("Project Title *", value=row["title"] or "")
                    code = st.text_input("Project Code", value=row["code"] or "")
                    pi = st.text_input("PI / Lead", value=row["pi_name"] or user["full_name"])
                    co_pi = st.text_input("Co-PI", value=row["co_pi"] or "")
                    c1, c2 = st.columns(2)
                    try:
                        start_val = date.fromisoformat(str(row["start_date"])[:10]) if row["start_date"] else date(2026, 1, 1)
                    except Exception:
                        start_val = date(2026, 1, 1)
                    try:
                        end_val = date.fromisoformat(str(row["end_date"])[:10]) if row["end_date"] else date(2027, 12, 31)
                    except Exception:
                        end_val = date(2027, 12, 31)
                    start = c1.date_input("Start Date", value=start_val)
                    end = c2.date_input("End Date", value=end_val)
                    status_pct = st.slider("Status %", 0, 100, int(row["status_percent"] or 0))
                    milestones = st.text_area("Key Milestones This Period", value=row["key_milestones"] or "")
                    next_del = st.text_area("Next Deliverables", value=row["next_deliverables"] or "")
                    delayed = st.checkbox("Is Delayed?", value=bool(row["is_delayed"]))
                    if st.form_submit_button("Update Project", use_container_width=True):
                        if title.strip():
                            execute("""
                                UPDATE projects SET title=?, code=?, pi_name=?, co_pi=?, start_date=?, end_date=?,
                                status_percent=?, key_milestones=?, next_deliverables=?, is_delayed=?
                                WHERE id=? AND report_id=?
                            """, (title.strip(), code, pi, co_pi, start.isoformat(), end.isoformat(),
                                  status_pct, milestones, next_del, delayed, pid, rid))
                            st.success("Project updated.")
                            st.rerun()
                        else:
                            st.error("Project Title is required.")
    else:
        st.info("No projects recorded yet. Add your first project below.")

    with st.expander("➕ Add New Project", expanded=projs.empty):
        with st.form("project_form", clear_on_submit=True):
            title = st.text_input("Project Title *")
            code = st.text_input("Project Code")
            pi = st.text_input("PI / Lead", value=user["full_name"])
            co_pi = st.text_input("Co-PI")
            c1, c2 = st.columns(2)
            start = c1.date_input("Start Date", value=date(2026, 1, 1), key="new_proj_start")
            end = c2.date_input("End Date", value=date(2027, 12, 31), key="new_proj_end")
            status_pct = st.slider("Status %", 0, 100, 20, key="new_proj_pct")
            milestones = st.text_area("Key Milestones This Period")
            next_del = st.text_area("Next Deliverables")
            delayed = st.checkbox("Is Delayed?")
            if st.form_submit_button("Save Project", use_container_width=True):
                if title.strip():
                    execute("""
                        INSERT INTO projects (report_id, title, code, pi_name, co_pi, start_date, end_date,
                        status_percent, key_milestones, next_deliverables, is_delayed)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?)
                    """, (rid, title.strip(), code, pi, co_pi, start.isoformat(), end.isoformat(),
                          status_pct, milestones, next_del, delayed))
                    st.success("Project added successfully.")
                    st.rerun()
                else:
                    st.error("Project Title is required.")


def manage_funding():
    user = st.session_state.user
    report = get_or_create_report(user["id"])
    rid = report["id"]
    st.title("Research Funding")
    st.caption("Track funding applications, awards, and pipeline.")

    funds = query_df("SELECT * FROM funding WHERE report_id = ? ORDER BY id", [rid])

    if not funds.empty:
        st.subheader("Funding Entries")
        display_cols = ["id", "funder_call", "project_title", "amount_applied", "amount_awarded", "status", "role"]
        available = [c for c in display_cols if c in funds.columns]
        st.dataframe(funds[available], use_container_width=True, hide_index=True)

        total_applied = funds["amount_applied"].sum()
        total_awarded = funds["amount_awarded"].sum()
        c1, c2 = st.columns(2)
        c1.metric("Total Applied (Period)", f"R {total_applied:,.0f}")
        c2.metric("Total Secured (Period)", f"R {total_awarded:,.0f}")

        st.markdown("#### Edit or Remove a Funding Entry")
        options = {f"{row['id']} — {row['funder_call'][:50]} ({row['status']})": int(row["id"]) for _, row in funds.iterrows()}
        selected = st.selectbox("Select entry", ["— Select —"] + list(options.keys()), key="fund_sel")

        if selected != "— Select —":
            fid = options[selected]
            row = funds[funds["id"] == fid].iloc[0]

            if st.button("🗑️ Delete Funding Entry", type="primary", key="del_fund_btn"):
                execute("DELETE FROM funding WHERE id = ? AND report_id = ?", (fid, rid))
                st.success("Funding entry removed.")
                st.rerun()

            with st.expander("✏️ Edit selected funding entry", expanded=True):
                with st.form("edit_fund_form"):
                    funder = st.text_input("Funder / Call *", value=row["funder_call"] or "")
                    ptitle = st.text_input("Project Title", value=row["project_title"] or "")
                    c1, c2 = st.columns(2)
                    applied = c1.number_input("Amount Applied (ZAR)", min_value=0.0, step=10000.0, format="%.0f",
                                              value=float(row["amount_applied"] or 0))
                    awarded = c2.number_input("Amount Awarded (ZAR)", min_value=0.0, step=10000.0, format="%.0f",
                                              value=float(row["amount_awarded"] or 0))
                    status_opts = ["Submitted", "Under Review", "Awarded", "Rejected", "Pipeline"]
                    status_idx = status_opts.index(row["status"]) if row["status"] in status_opts else 0
                    status = st.selectbox("Status", status_opts, index=status_idx)
                    role_opts = ["Lead", "Co-PI", "Collaborator"]
                    role_idx = role_opts.index(row["role"]) if row["role"] in role_opts else 0
                    role = st.selectbox("Role", role_opts, index=role_idx)
                    if st.form_submit_button("Update Funding Entry", use_container_width=True):
                        if funder.strip():
                            execute("""
                                UPDATE funding SET funder_call=?, project_title=?, amount_applied=?, amount_awarded=?, status=?, role=?
                                WHERE id=? AND report_id=?
                            """, (funder.strip(), ptitle, applied, awarded, status, role, fid, rid))
                            st.success("Funding entry updated.")
                            st.rerun()
                        else:
                            st.error("Funder / Call is required.")
    else:
        st.info("No funding entries yet. Add one below.")

    with st.expander("➕ Add Funding Entry", expanded=funds.empty):
        with st.form("fund_form", clear_on_submit=True):
            funder = st.text_input("Funder / Call *")
            ptitle = st.text_input("Project Title")
            c1, c2 = st.columns(2)
            applied = c1.number_input("Amount Applied (ZAR)", min_value=0.0, step=10000.0, format="%.0f")
            awarded = c2.number_input("Amount Awarded (ZAR)", min_value=0.0, step=10000.0, format="%.0f")
            status = st.selectbox("Status", ["Submitted", "Under Review", "Awarded", "Rejected", "Pipeline"])
            role = st.selectbox("Role", ["Lead", "Co-PI", "Collaborator"])
            if st.form_submit_button("Save Funding Entry", use_container_width=True):
                if funder.strip():
                    execute("""
                        INSERT INTO funding (report_id, funder_call, project_title, amount_applied, amount_awarded, status, role)
                        VALUES (?,?,?,?,?,?,?)
                    """, (rid, funder.strip(), ptitle, applied, awarded, status, role))
                    st.success("Funding entry added.")
                    st.rerun()
                else:
                    st.error("Funder / Call is required.")


def manage_students():
    user = st.session_state.user
    report = get_or_create_report(user["id"])
    rid = report["id"]
    st.title("Students & Supervision")
    st.caption("Track postgraduate students, interns and postdocs under your thematic area.")

    studs = query_df("SELECT * FROM students WHERE report_id = ? ORDER BY id", [rid])

    if not studs.empty:
        st.subheader("Current Students")
        display_cols = ["id", "full_name", "degree", "thesis_title", "supervisor", "funding_source", "progress"]
        available = [c for c in display_cols if c in studs.columns]
        st.dataframe(studs[available], use_container_width=True, hide_index=True)

        st.markdown("#### Edit or Remove a Student Record")
        options = {f"{row['id']} — {row['full_name']} ({row['degree']})": int(row["id"]) for _, row in studs.iterrows()}
        selected = st.selectbox("Select student", ["— Select —"] + list(options.keys()), key="stud_sel")

        if selected != "— Select —":
            sid = options[selected]
            row = studs[studs["id"] == sid].iloc[0]

            if st.button("🗑️ Delete Student Record", type="primary", key="del_stud_btn"):
                execute("DELETE FROM students WHERE id = ? AND report_id = ?", (sid, rid))
                st.success("Student record removed.")
                st.rerun()

            with st.expander("✏️ Edit selected student", expanded=True):
                with st.form("edit_stud_form"):
                    name = st.text_input("Full Name *", value=row["full_name"] or "")
                    deg_opts = ["Honours", "Masters", "PhD", "Postdoc", "Intern"]
                    deg_idx = deg_opts.index(row["degree"]) if row["degree"] in deg_opts else 0
                    degree = st.selectbox("Degree", deg_opts, index=deg_idx)
                    thesis = st.text_input("Thesis / Project Title", value=row["thesis_title"] or "")
                    supervisor = st.text_input("Supervisor(s)", value=row["supervisor"] or user["full_name"])
                    funding = st.text_input("Funding Source", value=row["funding_source"] or "")
                    progress = st.text_input("Progress / Stage", value=row["progress"] or "")
                    c1, c2 = st.columns(2)
                    is_new = c1.checkbox("New this period", value=bool(row["is_new_this_period"]))
                    is_grad = c2.checkbox("Graduated this period", value=bool(row["is_graduated_this_period"]))
                    if st.form_submit_button("Update Student", use_container_width=True):
                        if name.strip():
                            execute("""
                                UPDATE students SET full_name=?, degree=?, thesis_title=?, supervisor=?, funding_source=?,
                                progress=?, is_new_this_period=?, is_graduated_this_period=?
                                WHERE id=? AND report_id=?
                            """, (name.strip(), degree, thesis, supervisor, funding, progress, is_new, is_grad, sid, rid))
                            st.success("Student updated.")
                            st.rerun()
                        else:
                            st.error("Full Name is required.")
    else:
        st.info("No students recorded yet.")

    with st.expander("➕ Add Student", expanded=studs.empty):
        with st.form("stud_form", clear_on_submit=True):
            name = st.text_input("Full Name *")
            degree = st.selectbox("Degree", ["Honours", "Masters", "PhD", "Postdoc", "Intern"])
            thesis = st.text_input("Thesis / Project Title")
            supervisor = st.text_input("Supervisor(s)", value=user["full_name"])
            funding = st.text_input("Funding Source")
            progress = st.text_input("Progress / Stage")
            c1, c2 = st.columns(2)
            is_new = c1.checkbox("New this period")
            is_grad = c2.checkbox("Graduated this period")
            if st.form_submit_button("Save Student", use_container_width=True):
                if name.strip():
                    execute("""
                        INSERT INTO students (report_id, full_name, degree, thesis_title, supervisor, funding_source, progress, is_new_this_period, is_graduated_this_period)
                        VALUES (?,?,?,?,?,?,?,?,?)
                    """, (rid, name.strip(), degree, thesis, supervisor, funding, progress, is_new, is_grad))
                    st.success("Student added.")
                    st.rerun()
                else:
                    st.error("Full Name is required.")


def manage_publications():
    user = st.session_state.user
    report = get_or_create_report(user["id"])
    rid = report["id"]
    st.title("Publications & Research Outputs")
    st.caption("Record journal articles, conference papers, chapters and other outputs. Edit status as papers progress.")

    pubs = query_df("SELECT * FROM publications WHERE report_id = ? ORDER BY id", [rid])

    if not pubs.empty:
        st.subheader("Current Publications")
        display_cols = ["id", "type", "title", "authors", "venue", "status", "doi_link", "UNISA_RO"]
        available = [c for c in display_cols if c in pubs.columns]
        st.dataframe(pubs[available], use_container_width=True, hide_index=True)

        st.markdown("#### Edit or Remove a Publication")
        options = {f"{row['id']} — [{row['type']}] {row['title'][:55]}": int(row["id"]) for _, row in pubs.iterrows()}
        selected = st.selectbox("Select publication", ["— Select —"] + list(options.keys()), key="pub_sel")

        if selected != "— Select —":
            pid = options[selected]
            row = pubs[pubs["id"] == pid].iloc[0]

            if st.button("🗑️ Delete Publication", type="primary", key="del_pub_btn"):
                execute("DELETE FROM publications WHERE id = ? AND report_id = ?", (pid, rid))
                st.success("Publication removed.")
                st.rerun()

            with st.expander("✏️ Edit selected publication", expanded=True):
                with st.form("edit_pub_form"):
                    type_opts = ["Journal", "Conference", "Book Chapter", "Preprint", "Other"]
                    type_idx = type_opts.index(row["type"]) if row["type"] in type_opts else 0
                    ptype = st.selectbox("Type", type_opts, index=type_idx)
                    title = st.text_input("Title *", value=row["title"] or "")
                    authors = st.text_input("Authors", value=row["authors"] or "")
                    venue = st.text_input("Venue (Journal / Conference)", value=row["venue"] or "")
                    status_opts = ["Published", "Accepted", "Submitted", "Under Review"]
                    status_idx = status_opts.index(row["status"]) if row["status"] in status_opts else 0
                    status = st.selectbox("Status", status_opts, index=status_idx)
                    doi = st.text_input("DOI / Link", value=row["doi_link"] or "")
                    ro_opts = ["", "Yes", "No", "Pending", "Not applicable"]
                    current_ro = row["UNISA_RO"] if "UNISA_RO" in row.index and pd.notna(row.get("UNISA_RO")) and row["UNISA_RO"] in ro_opts else ""
                    ro_idx = ro_opts.index(current_ro) if current_ro in ro_opts else 0
                    unisa_ro = st.selectbox("UNISA Research Output (UNISA_RO)", ro_opts, index=ro_idx)
                    if st.form_submit_button("Update Publication", use_container_width=True):
                        if title.strip():
                            execute("""
                                UPDATE publications SET type=?, title=?, authors=?, venue=?, status=?, doi_link=?, UNISA_RO=?
                                WHERE id=? AND report_id=?
                            """, (ptype, title.strip(), authors, venue, status, doi, unisa_ro, pid, rid))
                            st.success("Publication updated.")
                            st.rerun()
                        else:
                            st.error("Title is required.")
    else:
        st.info("No publications recorded yet.")

    with st.expander("➕ Add Publication", expanded=pubs.empty):
        with st.form("pub_form", clear_on_submit=True):
            ptype = st.selectbox("Type", ["Journal", "Conference", "Book Chapter", "Preprint", "Other"])
            title = st.text_input("Title *")
            authors = st.text_input("Authors")
            venue = st.text_input("Venue (Journal / Conference)")
            status = st.selectbox("Status", ["Published", "Accepted", "Submitted", "Under Review"])
            doi = st.text_input("DOI / Link")
            unisa_ro = st.selectbox("UNISA Research Output (UNISA_RO)", ["", "Yes", "No", "Pending", "Not applicable"])
            if st.form_submit_button("Save Publication", use_container_width=True):
                if title.strip():
                    execute("""
                        INSERT INTO publications (report_id, type, title, authors, venue, status, doi_link, UNISA_RO)
                        VALUES (?,?,?,?,?,?,?,?)
                    """, (rid, ptype, title.strip(), authors, venue, status, doi, unisa_ro))
                    st.success("Publication added.")
                    st.rerun()
                else:
                    st.error("Title is required.")


def manage_collab_events():
    user = st.session_state.user
    report = get_or_create_report(user["id"])
    rid = report["id"]
    st.title("Collaborations & Events")

    tab1, tab2 = st.tabs(["Collaborations", "Workshops / Events"])

    with tab1:
        collabs = query_df("SELECT * FROM collaborations WHERE report_id = ? ORDER BY id", [rid])
        if not collabs.empty:
            st.dataframe(collabs[["id", "partner", "type", "nature", "mou_status", "outcome"]], use_container_width=True, hide_index=True)

            st.markdown("#### Edit or Remove a Collaboration")
            options = {f"{row['id']} — {row['partner'][:50]}": int(row["id"]) for _, row in collabs.iterrows()}
            selected = st.selectbox("Select collaboration", ["— Select —"] + list(options.keys()), key="collab_sel")

            if selected != "— Select —":
                cid = options[selected]
                row = collabs[collabs["id"] == cid].iloc[0]

                if st.button("🗑️ Delete Collaboration", type="primary", key="del_collab_btn"):
                    execute("DELETE FROM collaborations WHERE id = ? AND report_id = ?", (cid, rid))
                    st.success("Collaboration removed.")
                    st.rerun()

                with st.expander("✏️ Edit selected collaboration", expanded=True):
                    with st.form("edit_collab_form"):
                        partner = st.text_input("Partner Institution / Industry *", value=row["partner"] or "")
                        type_opts = ["National", "International", "Industry"]
                        type_idx = type_opts.index(row["type"]) if row["type"] in type_opts else 0
                        ctype = st.selectbox("Type", type_opts, index=type_idx)
                        nature = st.text_input("Nature of Collaboration", value=row["nature"] or "")
                        mou = st.text_input("MoU Status", value=row["mou_status"] or "")
                        activities = st.text_input("Joint Activities", value=row["joint_activities"] or "")
                        outcome = st.text_input("Outcome", value=row["outcome"] or "")
                        if st.form_submit_button("Update Collaboration", use_container_width=True):
                            if partner.strip():
                                execute("""
                                    UPDATE collaborations SET partner=?, type=?, nature=?, mou_status=?, joint_activities=?, outcome=?
                                    WHERE id=? AND report_id=?
                                """, (partner.strip(), ctype, nature, mou, activities, outcome, cid, rid))
                                st.success("Collaboration updated.")
                                st.rerun()
                            else:
                                st.error("Partner is required.")
        else:
            st.info("No collaborations recorded yet.")

        with st.expander("➕ Add Collaboration", expanded=collabs.empty):
            with st.form("collab_form", clear_on_submit=True):
                partner = st.text_input("Partner Institution / Industry *")
                ctype = st.selectbox("Type", ["National", "International", "Industry"])
                nature = st.text_input("Nature of Collaboration")
                mou = st.text_input("MoU Status")
                activities = st.text_input("Joint Activities")
                outcome = st.text_input("Outcome")
                if st.form_submit_button("Add Collaboration", use_container_width=True):
                    if partner.strip():
                        execute("""
                            INSERT INTO collaborations (report_id, partner, type, nature, mou_status, joint_activities, outcome)
                            VALUES (?,?,?,?,?,?,?)
                        """, (rid, partner.strip(), ctype, nature, mou, activities, outcome))
                        st.success("Collaboration added.")
                        st.rerun()
                    else:
                        st.error("Partner is required.")

    with tab2:
        events = query_df("SELECT * FROM events WHERE report_id = ? ORDER BY id", [rid])
        if not events.empty:
            st.dataframe(events[["id", "title", "event_date", "participants", "thematic_focus", "outcome"]], use_container_width=True, hide_index=True)

            st.markdown("#### Edit or Remove an Event")
            options = {f"{row['id']} — {row['title'][:50]}": int(row["id"]) for _, row in events.iterrows()}
            selected = st.selectbox("Select event", ["— Select —"] + list(options.keys()), key="event_sel")

            if selected != "— Select —":
                eid = options[selected]
                row = events[events["id"] == eid].iloc[0]

                if st.button("🗑️ Delete Event", type="primary", key="del_event_btn"):
                    execute("DELETE FROM events WHERE id = ? AND report_id = ?", (eid, rid))
                    st.success("Event removed.")
                    st.rerun()

                with st.expander("✏️ Edit selected event", expanded=True):
                    with st.form("edit_event_form"):
                        title = st.text_input("Event Title *", value=row["title"] or "")
                        try:
                            edate_val = date.fromisoformat(str(row["event_date"])[:10]) if row["event_date"] else date.today()
                        except Exception:
                            edate_val = date.today()
                        edate = st.date_input("Date", value=edate_val)
                        participants = st.number_input("Number of Participants", min_value=0, step=1, value=int(row["participants"] or 0))
                        focus = st.text_input("Thematic Focus", value=row["thematic_focus"] or (user["thematic_area"] or ""))
                        outcome = st.text_area("Outcome", value=row["outcome"] or "")
                        if st.form_submit_button("Update Event", use_container_width=True):
                            if title.strip():
                                execute("""
                                    UPDATE events SET title=?, event_date=?, participants=?, thematic_focus=?, outcome=?
                                    WHERE id=? AND report_id=?
                                """, (title.strip(), edate.isoformat(), participants, focus, outcome, eid, rid))
                                st.success("Event updated.")
                                st.rerun()
                            else:
                                st.error("Event Title is required.")
        else:
            st.info("No events recorded yet.")

        with st.expander("➕ Add Workshop / Event", expanded=events.empty):
            with st.form("event_form", clear_on_submit=True):
                title = st.text_input("Event Title *")
                edate = st.date_input("Date", key="new_event_date")
                participants = st.number_input("Number of Participants", min_value=0, step=1)
                focus = st.text_input("Thematic Focus", value=user["thematic_area"] or "")
                outcome = st.text_area("Outcome")
                if st.form_submit_button("Add Event", use_container_width=True):
                    if title.strip():
                        execute("""
                            INSERT INTO events (report_id, title, event_date, participants, thematic_focus, outcome)
                            VALUES (?,?,?,?,?,?)
                        """, (rid, title.strip(), edate.isoformat(), participants, focus, outcome))
                        st.success("Event added.")
                        st.rerun()
                    else:
                        st.error("Event Title is required.")


def manage_challenges_plans():
    user = st.session_state.user
    report = get_or_create_report(user["id"])
    rid = report["id"]
    st.title("Challenges, Risks & Next Quarter Plan")

    st.subheader("Current Challenges & Risks")
    chals = query_df("SELECT * FROM challenges WHERE report_id = ? ORDER BY id", [rid])

    if not chals.empty:
        st.dataframe(chals[["id", "challenge", "impact", "root_cause", "mitigation", "support_required"]], use_container_width=True, hide_index=True)

        st.markdown("#### Edit or Remove a Challenge")
        options = {f"{row['id']} — {row['challenge'][:55]} ({row['impact']})": int(row["id"]) for _, row in chals.iterrows()}
        selected = st.selectbox("Select challenge", ["— Select —"] + list(options.keys()), key="chal_sel")

        if selected != "— Select —":
            cid = options[selected]
            row = chals[chals["id"] == cid].iloc[0]

            if st.button("🗑️ Delete Challenge", type="primary", key="del_chal_btn"):
                execute("DELETE FROM challenges WHERE id = ? AND report_id = ?", (cid, rid))
                st.success("Challenge removed.")
                st.rerun()

            with st.expander("✏️ Edit selected challenge", expanded=True):
                with st.form("edit_chal_form"):
                    challenge = st.text_input("Challenge / Risk *", value=row["challenge"] or "")
                    impact_opts = ["High", "Medium", "Low"]
                    impact_idx = impact_opts.index(row["impact"]) if row["impact"] in impact_opts else 0
                    impact = st.selectbox("Impact", impact_opts, index=impact_idx)
                    root = st.text_input("Root Cause", value=row["root_cause"] or "")
                    mitigation = st.text_input("Mitigation", value=row["mitigation"] or "")
                    support = st.text_input("Support Required from CAIDS", value=row["support_required"] or "")
                    if st.form_submit_button("Update Challenge", use_container_width=True):
                        if challenge.strip():
                            execute("""
                                UPDATE challenges SET challenge=?, impact=?, root_cause=?, mitigation=?, support_required=?
                                WHERE id=? AND report_id=?
                            """, (challenge.strip(), impact, root, mitigation, support, cid, rid))
                            st.success("Challenge updated.")
                            st.rerun()
                        else:
                            st.error("Challenge description is required.")
    else:
        st.info("No challenges recorded yet.")

    with st.expander("➕ Add Challenge / Risk", expanded=chals.empty):
        with st.form("chal_form", clear_on_submit=True):
            challenge = st.text_input("Challenge / Risk *")
            impact = st.selectbox("Impact", ["High", "Medium", "Low"])
            root = st.text_input("Root Cause")
            mitigation = st.text_input("Mitigation")
            support = st.text_input("Support Required from CAIDS")
            if st.form_submit_button("Add Challenge", use_container_width=True):
                if challenge.strip():
                    execute("""
                        INSERT INTO challenges (report_id, challenge, impact, root_cause, mitigation, support_required)
                        VALUES (?,?,?,?,?,?)
                    """, (rid, challenge.strip(), impact, root, mitigation, support))
                    st.success("Challenge added.")
                    st.rerun()
                else:
                    st.error("Challenge description is required.")

    st.markdown("---")
    st.subheader("Plan for Next Quarter")
    st.info("Capture high-level objectives and targets in the **Enter / Update Report** section (Executive Summary). "
            "Detailed next-quarter planning can be expanded in a future version.")



def export_my_report():
    user = st.session_state.user
    report = get_or_create_report(user["id"])
    rid = report["id"]
    st.title("Export My Report")
    st.markdown("Generate a formal progress report for submission. Choose format and content.")

    view = st.radio("Report content", [
        "Full Thematic Report (all sections)",
        "Executive Summary only",
        "Projects + Funding",
        "Students & Publications",
        "KPI Snapshot"
    ], horizontal=False)

    col1, col2, col3 = st.columns(3)

    # ---- helpers to load data once ----
    def _load_sections():
        data = {
            "projects": query_df("SELECT * FROM projects WHERE report_id = ? ORDER BY id", [rid]),
            "funding": query_df("SELECT * FROM funding WHERE report_id = ? ORDER BY id", [rid]),
            "students": query_df("SELECT * FROM students WHERE report_id = ? ORDER BY id", [rid]),
            "publications": query_df("SELECT * FROM publications WHERE report_id = ? ORDER BY id", [rid]),
            "collaborations": query_df("SELECT * FROM collaborations WHERE report_id = ? ORDER BY id", [rid]),
            "events": query_df("SELECT * FROM events WHERE report_id = ? ORDER BY id", [rid]),
            "challenges": query_df("SELECT * FROM challenges WHERE report_id = ? ORDER BY id", [rid]),
        }
        data["kpi"] = {
            "Active Projects": int(query_df("SELECT COUNT(*) as c FROM projects WHERE report_id = ?", [rid]).iloc[0]["c"]),
            "Funding Secured (ZAR)": float(query_df("SELECT COALESCE(SUM(amount_awarded),0) as s FROM funding WHERE report_id = ?", [rid]).iloc[0]["s"]),
            "Publications": int(query_df("SELECT COUNT(*) as c FROM publications WHERE report_id = ?", [rid]).iloc[0]["c"]),
            "Students": int(query_df("SELECT COUNT(*) as c FROM students WHERE report_id = ?", [rid]).iloc[0]["c"]),
        }
        return data

    area_code = AREA_SHORT.get(report["thematic_area"], "Theme")
    base_name = f"CAIDS_{area_code}_Q3_2026_Report"

    # ========== EXCEL ==========
    with col1:
        if st.button("📊 Generate Excel", use_container_width=True):
            from io import BytesIO
            data = _load_sections()
            buffer = BytesIO()
            with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
                summary_data = {
                    "Field": ["Thematic Area", "Leader", "Period", "Health", "Status", "Submission Date", "Executive Summary"],
                    "Value": [
                        report["thematic_area"], user["full_name"], "Q3 2026",
                        report.get("overall_health"), report["status"],
                        report.get("submission_date"), report.get("executive_summary")
                    ]
                }
                pd.DataFrame(summary_data).to_excel(writer, sheet_name="Summary", index=False)

                if view in ["Full Thematic Report (all sections)", "Projects + Funding"]:
                    data["projects"].to_excel(writer, sheet_name="Projects", index=False)
                    data["funding"].to_excel(writer, sheet_name="Funding", index=False)
                if view in ["Full Thematic Report (all sections)", "Students & Publications"]:
                    data["students"].to_excel(writer, sheet_name="Students", index=False)
                    data["publications"].to_excel(writer, sheet_name="Publications", index=False)
                if view == "Full Thematic Report (all sections)":
                    data["collaborations"].to_excel(writer, sheet_name="Collaborations", index=False)
                    data["events"].to_excel(writer, sheet_name="Events", index=False)
                    data["challenges"].to_excel(writer, sheet_name="Challenges", index=False)

                pd.DataFrame({
                    "KPI": list(data["kpi"].keys()),
                    "Actual": list(data["kpi"].values())
                }).to_excel(writer, sheet_name="KPI Snapshot", index=False)

            st.download_button(
                label="Download Excel",
                data=buffer.getvalue(),
                file_name=f"{base_name}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_xlsx"
            )
            st.success("Excel ready.")

    # ========== PDF ==========
    with col2:
        if st.button("📄 Generate PDF", use_container_width=True, type="primary"):
            from io import BytesIO
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import mm, cm
            from reportlab.platypus import (
                SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                PageBreak, HRFlowable, KeepTogether
            )
            from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY

            data = _load_sections()
            buffer = BytesIO()
            doc = SimpleDocTemplate(
                buffer, pagesize=A4,
                leftMargin=18*mm, rightMargin=18*mm,
                topMargin=18*mm, bottomMargin=18*mm
            )
            styles = getSampleStyleSheet()
            styles.add(ParagraphStyle(name="CoverTitle", parent=styles["Title"], fontSize=18, alignment=TA_CENTER, spaceAfter=6))
            styles.add(ParagraphStyle(name="CoverSub", parent=styles["Normal"], fontSize=12, alignment=TA_CENTER, spaceAfter=4))
            styles.add(ParagraphStyle(name="SectionHead", parent=styles["Heading1"], fontSize=13, spaceBefore=14, spaceAfter=6, textColor=colors.HexColor("#1a365d")))
            styles.add(ParagraphStyle(name="BodyText2", parent=styles["Normal"], fontSize=10, alignment=TA_JUSTIFY, spaceAfter=6, leading=13))
            styles.add(ParagraphStyle(name="Small", parent=styles["Normal"], fontSize=9, leading=11))
            styles.add(ParagraphStyle(name="TableCell", parent=styles["Normal"], fontSize=8, leading=10))

            story = []

            # Cover / header
            story.append(Paragraph("CAIDS", styles["CoverTitle"]))
            story.append(Paragraph("Centre for Augmented Intelligence and Data Science", styles["CoverSub"]))
            story.append(Paragraph("University of South Africa (UNISA)", styles["CoverSub"]))
            story.append(Spacer(1, 8))
            story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#1a365d")))
            story.append(Spacer(1, 8))
            story.append(Paragraph("Thematic Leaders Progress & Research Performance Report", styles["CoverSub"]))
            story.append(Spacer(1, 12))

            meta = [
                ["Thematic Area:", report["thematic_area"] or "—"],
                ["Thematic Leader:", user["full_name"] or "—"],
                ["Reporting Period:", "Q3 2026"],
                ["Overall Health:", report.get("overall_health") or "—"],
                ["Report Status:", report.get("status") or "—"],
                ["Date of Submission:", str(report.get("submission_date") or "—")],
            ]
            meta_t = Table(meta, colWidths=[45*mm, 120*mm])
            meta_t.setStyle(TableStyle([
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]))
            story.append(meta_t)
            story.append(Spacer(1, 10))
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))

            def add_section(title):
                story.append(Paragraph(title, styles["SectionHead"]))
                story.append(HRFlowable(width="100%", thickness=0.4, color=colors.HexColor("#cbd5e0")))

            def para(text):
                if text:
                    for line in str(text).split("\n"):
                        story.append(Paragraph(line.replace("•", "•") or " ", styles["BodyText2"]))
                else:
                    story.append(Paragraph("<i>No information provided.</i>", styles["Small"]))

            def simple_table(df, cols, col_widths=None):
                if df is None or df.empty:
                    story.append(Paragraph("<i>None recorded for this period.</i>", styles["Small"]))
                    return
                use_cols = [c for c in cols if c in df.columns]
                header = [Paragraph(f"<b>{c}</b>", styles["TableCell"]) for c in use_cols]
                rows = [header]
                for _, r in df.iterrows():
                    rows.append([Paragraph(str(r[c])[:120] if pd.notna(r[c]) else "—", styles["TableCell"]) for c in use_cols])
                t = Table(rows, colWidths=col_widths, repeatRows=1)
                t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a365d")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#a0aec0")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 3),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
                ]))
                story.append(t)

            # Executive Summary
            if view in ["Full Thematic Report (all sections)", "Executive Summary only", "KPI Snapshot"]:
                add_section("1. Executive Summary")
                para(report.get("executive_summary"))
                if report.get("key_achievements"):
                    story.append(Paragraph("<b>Key Achievements</b>", styles["Small"]))
                    para(report.get("key_achievements"))
                if report.get("major_challenges"):
                    story.append(Paragraph("<b>Major Challenges</b>", styles["Small"]))
                    para(report.get("major_challenges"))
                if report.get("strategic_alignment"):
                    story.append(Paragraph("<b>Strategic Alignment with CAIDS Goals</b>", styles["Small"]))
                    para(report.get("strategic_alignment"))

            # KPI
            add_section("2. KPI Snapshot")
            kpi_rows = [["KPI", "Actual"]] + [[k, f"{v:,.0f}" if isinstance(v, float) else str(v)] for k, v in data["kpi"].items()]
            kt = Table(kpi_rows, colWidths=[80*mm, 40*mm])
            kt.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2b6cb0")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#a0aec0")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#ebf8ff")]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(kt)

            if view in ["Full Thematic Report (all sections)", "Projects + Funding"]:
                add_section("3. Project Progress")
                simple_table(data["projects"],
                             ["title", "code", "pi_name", "status_percent", "key_milestones", "next_deliverables"],
                             col_widths=[45*mm, 22*mm, 28*mm, 15*mm, 40*mm, 35*mm])

                add_section("4. Research Funding")
                simple_table(data["funding"],
                             ["funder_call", "project_title", "amount_applied", "amount_awarded", "status", "role"],
                             col_widths=[40*mm, 40*mm, 25*mm, 25*mm, 22*mm, 20*mm])
                if not data["funding"].empty:
                    tot_a = data["funding"]["amount_applied"].sum()
                    tot_w = data["funding"]["amount_awarded"].sum()
                    story.append(Paragraph(f"<b>Period totals — Applied: R {tot_a:,.0f} | Secured: R {tot_w:,.0f}</b>", styles["Small"]))

            if view in ["Full Thematic Report (all sections)", "Students & Publications"]:
                add_section("5. Students & Supervision")
                simple_table(data["students"],
                             ["full_name", "degree", "thesis_title", "supervisor", "progress"],
                             col_widths=[32*mm, 18*mm, 55*mm, 30*mm, 35*mm])

                add_section("6. Publications & Research Outputs")
                simple_table(data["publications"],
                             ["type", "title", "authors", "venue", "status", "UNISA_RO"],
                             col_widths=[22*mm, 50*mm, 28*mm, 35*mm, 22*mm, 18*mm])

            if view == "Full Thematic Report (all sections)":
                add_section("7. Collaborations & Partnerships")
                simple_table(data["collaborations"],
                             ["partner", "type", "nature", "mou_status", "outcome"],
                             col_widths=[45*mm, 22*mm, 40*mm, 25*mm, 35*mm])

                add_section("8. Workshops, Seminars & Events")
                simple_table(data["events"],
                             ["title", "event_date", "participants", "thematic_focus", "outcome"],
                             col_widths=[45*mm, 22*mm, 20*mm, 30*mm, 50*mm])

                add_section("9. Challenges, Risks & Mitigation")
                simple_table(data["challenges"],
                             ["challenge", "impact", "root_cause", "mitigation", "support_required"],
                             col_widths=[45*mm, 15*mm, 35*mm, 35*mm, 35*mm])

            # Sign-off
            story.append(Spacer(1, 16))
            story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#1a365d")))
            story.append(Spacer(1, 8))
            story.append(Paragraph("<b>Declaration & Sign-off</b>", styles["Small"]))
            story.append(Spacer(1, 6))
            sign = [
                ["Thematic Leader:", user["full_name"], "Date:", str(report.get("submission_date") or "____________")],
                ["CAIDS Director Review:", "________________________", "Date:", "____________"],
            ]
            st_table = Table(sign, colWidths=[40*mm, 60*mm, 15*mm, 40*mm])
            st_table.setStyle(TableStyle([
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))
            story.append(st_table)
            story.append(Spacer(1, 10))
            story.append(Paragraph("<i>Generated from the CAIDS Central Reporting System • UNISA</i>", styles["Small"]))

            doc.build(story)
            st.download_button(
                label="Download PDF Report",
                data=buffer.getvalue(),
                file_name=f"{base_name}.pdf",
                mime="application/pdf",
                key="dl_pdf"
            )
            st.success("PDF ready.")

    # ========== WORD ==========
    with col3:
        if st.button("📝 Generate Word", use_container_width=True):
            from io import BytesIO
            from docx import Document
            from docx.shared import Pt, Inches, RGBColor, Cm
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            from docx.oxml.ns import qn
            from docx.oxml import OxmlElement

            data = _load_sections()
            document = Document()

            # Margins
            for section in document.sections:
                section.top_margin = Cm(1.8)
                section.bottom_margin = Cm(1.8)
                section.left_margin = Cm(1.8)
                section.right_margin = Cm(1.8)

            def add_heading(text, level=1):
                h = document.add_heading(text, level=level)
                for run in h.runs:
                    run.font.color.rgb = RGBColor(0x1A, 0x36, 0x5D)
                return h

            def add_para(text, bold=False):
                p = document.add_paragraph()
                run = p.add_run(str(text) if text else "")
                run.font.size = Pt(10)
                run.bold = bold
                p.paragraph_format.space_after = Pt(6)
                return p

            # Cover
            t = document.add_paragraph()
            t.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = t.add_run("CAIDS")
            r.bold = True
            r.font.size = Pt(20)
            r.font.color.rgb = RGBColor(0x1A, 0x36, 0x5D)

            for line in [
                "Centre for Augmented Intelligence and Data Science",
                "University of South Africa (UNISA)",
                "",
                "Thematic Leaders Progress & Research Performance Report"
            ]:
                p = document.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run(line)
                run.font.size = Pt(11)

            document.add_paragraph()

            meta_items = [
                ("Thematic Area", report["thematic_area"]),
                ("Thematic Leader", user["full_name"]),
                ("Reporting Period", "Q3 2026"),
                ("Overall Health", report.get("overall_health")),
                ("Report Status", report.get("status")),
                ("Date of Submission", report.get("submission_date")),
            ]
            for label, val in meta_items:
                p = document.add_paragraph()
                r1 = p.add_run(f"{label}: ")
                r1.bold = True
                r1.font.size = Pt(10)
                r2 = p.add_run(str(val or "—"))
                r2.font.size = Pt(10)

            def add_table_from_df(df, cols):
                if df is None or df.empty:
                    add_para("None recorded for this period.")
                    return
                use_cols = [c for c in cols if c in df.columns]
                table = document.add_table(rows=1, cols=len(use_cols))
                table.style = "Table Grid"
                hdr = table.rows[0].cells
                for i, c in enumerate(use_cols):
                    hdr[i].text = c
                    for paragraph in hdr[i].paragraphs:
                        for run in paragraph.runs:
                            run.bold = True
                            run.font.size = Pt(8)
                for _, row in df.iterrows():
                    cells = table.add_row().cells
                    for i, c in enumerate(use_cols):
                        val = row[c]
                        cells[i].text = str(val)[:100] if pd.notna(val) else "—"
                        for paragraph in cells[i].paragraphs:
                            for run in paragraph.runs:
                                run.font.size = Pt(8)
                document.add_paragraph()

            # Sections
            if view in ["Full Thematic Report (all sections)", "Executive Summary only", "KPI Snapshot"]:
                add_heading("1. Executive Summary", 1)
                add_para(report.get("executive_summary") or "No information provided.")
                if report.get("key_achievements"):
                    add_para("Key Achievements", bold=True)
                    add_para(report.get("key_achievements"))
                if report.get("major_challenges"):
                    add_para("Major Challenges", bold=True)
                    add_para(report.get("major_challenges"))
                if report.get("strategic_alignment"):
                    add_para("Strategic Alignment with CAIDS Goals", bold=True)
                    add_para(report.get("strategic_alignment"))

            add_heading("2. KPI Snapshot", 1)
            kpi_table = document.add_table(rows=1, cols=2)
            kpi_table.style = "Table Grid"
            kpi_table.rows[0].cells[0].text = "KPI"
            kpi_table.rows[0].cells[1].text = "Actual"
            for k, v in data["kpi"].items():
                row = kpi_table.add_row().cells
                row[0].text = k
                row[1].text = f"{v:,.0f}" if isinstance(v, float) else str(v)
            document.add_paragraph()

            if view in ["Full Thematic Report (all sections)", "Projects + Funding"]:
                add_heading("3. Project Progress", 1)
                add_table_from_df(data["projects"], ["title", "code", "pi_name", "status_percent", "key_milestones", "next_deliverables"])
                add_heading("4. Research Funding", 1)
                add_table_from_df(data["funding"], ["funder_call", "project_title", "amount_applied", "amount_awarded", "status", "role"])

            if view in ["Full Thematic Report (all sections)", "Students & Publications"]:
                add_heading("5. Students & Supervision", 1)
                add_table_from_df(data["students"], ["full_name", "degree", "thesis_title", "supervisor", "progress"])
                add_heading("6. Publications & Research Outputs", 1)
                add_table_from_df(data["publications"], ["type", "title", "authors", "venue", "status", "UNISA_RO"])

            if view == "Full Thematic Report (all sections)":
                add_heading("7. Collaborations & Partnerships", 1)
                add_table_from_df(data["collaborations"], ["partner", "type", "nature", "mou_status", "outcome"])
                add_heading("8. Workshops, Seminars & Events", 1)
                add_table_from_df(data["events"], ["title", "event_date", "participants", "thematic_focus", "outcome"])
                add_heading("9. Challenges, Risks & Mitigation", 1)
                add_table_from_df(data["challenges"], ["challenge", "impact", "root_cause", "mitigation", "support_required"])

            add_heading("Declaration & Sign-off", 1)
            add_para(f"Thematic Leader: {user['full_name']}          Date: {report.get('submission_date') or '____________'}")
            add_para("CAIDS Director Review: ________________________          Date: ____________")
            add_para("Generated from the CAIDS Central Reporting System • UNISA")

            buffer = BytesIO()
            document.save(buffer)
            st.download_button(
                label="Download Word Report",
                data=buffer.getvalue(),
                file_name=f"{base_name}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                key="dl_docx"
            )
            st.success("Word document ready.")



def export_reports_director():
    st.title("Export Reports")
    st.markdown("Download consolidated views across all thematic areas.")

    if st.button("Generate Consolidated Excel (All Themes)", type="primary"):
        from io import BytesIO
        buffer = BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            # Overview
            overview = query_df("""
                SELECT r.thematic_area, u.full_name as leader, r.overall_health, r.status, r.submission_date
                FROM thematic_reports r JOIN users u ON r.user_id = u.id
                WHERE r.period_id = 1
            """)
            overview.to_excel(writer, sheet_name="Overview", index=False)

            # All projects
            query_df("""
                SELECT r.thematic_area, p.title, p.code, p.pi_name, p.status_percent, p.key_milestones
                FROM projects p JOIN thematic_reports r ON p.report_id = r.id WHERE r.period_id = 1
            """).to_excel(writer, sheet_name="All Projects", index=False)

            # All funding
            query_df("""
                SELECT r.thematic_area, f.funder_call, f.project_title, f.amount_applied, f.amount_awarded, f.status
                FROM funding f JOIN thematic_reports r ON f.report_id = r.id WHERE r.period_id = 1
            """).to_excel(writer, sheet_name="All Funding", index=False)

            # All students
            query_df("""
                SELECT r.thematic_area, s.full_name, s.degree, s.thesis_title, s.supervisor, s.progress
                FROM students s JOIN thematic_reports r ON s.report_id = r.id WHERE r.period_id = 1
            """).to_excel(writer, sheet_name="All Students", index=False)

            # All publications
            query_df("""
                SELECT r.thematic_area, p.type, p.title, p.authors, p.venue, p.status
                FROM publications p JOIN thematic_reports r ON p.report_id = r.id WHERE r.period_id = 1
            """).to_excel(writer, sheet_name="All Publications", index=False)

        st.download_button(
            label="Download Consolidated Excel",
            data=buffer.getvalue(),
            file_name="CAIDS_All_Themes_Q3_2026_Consolidated.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------
def main():
    init_db()

    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False

    if not st.session_state.logged_in:
        login_page()
        return

    page = sidebar()

    if page == "Director Dashboard":
        director_dashboard()
    elif page == "All Themes Overview":
        all_themes_overview()
    elif page == "Export Reports":
        export_reports_director()
    elif page == "Admin":
        st.title("Admin — User Management")
        st.caption("Add, edit, or remove users and set login details. Password is stored hashed.")

        users_df = query_df(
            "SELECT id, username, full_name, email, role, thematic_area, school FROM users ORDER BY role, full_name"
        )
        st.subheader("Current users")
        if not users_df.empty:
            st.dataframe(users_df, use_container_width=True, hide_index=True)
        else:
            st.info("No users found.")

        # ---- Edit / Remove existing user ----
        if not users_df.empty:
            st.markdown("#### Edit or remove a user")
            options = {
                f"{row['id']} — {row['username']} ({row['full_name']}) [{row['role']}]": int(row["id"])
                for _, row in users_df.iterrows()
            }
            selected = st.selectbox("Select user", ["— Select —"] + list(options.keys()), key="admin_user_sel")

            if selected != "— Select —":
                uid = options[selected]
                row = users_df[users_df["id"] == uid].iloc[0]

                cdel, _ = st.columns([1, 3])
                with cdel:
                    # Prevent deleting the last admin or yourself accidentally in a simple way
                    if st.button("🗑️ Delete user", type="primary", key="admin_del_user"):
                        if row["username"] == st.session_state.user.get("username"):
                            st.error("You cannot delete the account you are currently logged in with.")
                        else:
                            execute("DELETE FROM users WHERE id = ?", (uid,))
                            st.success(f"User '{row['username']}' removed.")
                            st.rerun()

                with st.expander("✏️ Edit selected user", expanded=True):
                    with st.form("admin_edit_user_form"):
                        full_name = st.text_input("Full name *", value=row["full_name"] or "")
                        email = st.text_input("Email", value=row["email"] or "")
                        role_opts = [
                            "thematic_leader",
                            "collaborator",
                            "distinguished_professor",
                            "director",
                            "admin",
                        ]
                        role_idx = role_opts.index(row["role"]) if row["role"] in role_opts else 0
                        role = st.selectbox(
                            "Role",
                            role_opts,
                            index=role_idx,
                            format_func=lambda r: {
                                "thematic_leader": "Thematic Leader",
                                "collaborator": "Collaborator",
                                "distinguished_professor": "Distinguished Professor",
                                "director": "Director",
                                "admin": "Admin",
                            }.get(r, r),
                        )
                        area_opts = [""] + THEMATIC_AREAS
                        cur_area = row["thematic_area"] if pd.notna(row["thematic_area"]) else ""
                        area_idx = area_opts.index(cur_area) if cur_area in area_opts else 0
                        thematic_area = st.selectbox("Thematic area (leaders / collaborators / distinguished professors)", area_opts, index=area_idx)
                        school = st.text_input("School / College", value=row["school"] or "")
                        new_password = st.text_input(
                            "New password (leave blank to keep current)", type="password"
                        )
                        if st.form_submit_button("Update user", use_container_width=True):
                            if not full_name.strip():
                                st.error("Full name is required.")
                            else:
                                area_val = thematic_area if thematic_area else None
                                if new_password.strip():
                                    pw_hash = hashlib.sha256(new_password.strip().encode()).hexdigest()
                                    execute(
                                        """UPDATE users SET full_name=?, email=?, role=?, thematic_area=?, school=?, password_hash=?
                                           WHERE id=?""",
                                        (full_name.strip(), email, role, area_val, school, pw_hash, uid),
                                    )
                                else:
                                    execute(
                                        """UPDATE users SET full_name=?, email=?, role=?, thematic_area=?, school=?
                                           WHERE id=?""",
                                        (full_name.strip(), email, role, area_val, school, uid),
                                    )
                                st.success("User updated.")
                                st.rerun()

        # ---- Add new user ----
        st.markdown("---")
        with st.expander("➕ Add new user", expanded=users_df.empty):
            with st.form("admin_add_user_form", clear_on_submit=True):
                username = st.text_input("Username * (used to log in)")
                full_name = st.text_input("Full name *")
                email = st.text_input("Email")
                role = st.selectbox(
                    "Role",
                    [
                        "thematic_leader",
                        "collaborator",
                        "distinguished_professor",
                        "director",
                        "admin",
                    ],
                    format_func=lambda r: {
                        "thematic_leader": "Thematic Leader",
                        "collaborator": "Collaborator",
                        "distinguished_professor": "Distinguished Professor",
                        "director": "Director",
                        "admin": "Admin",
                    }.get(r, r),
                )
                thematic_area = st.selectbox(
                    "Thematic area (for leaders / collaborators / distinguished professors)",
                    [""] + THEMATIC_AREAS,
                )
                school = st.text_input("School / College", value="College of Science, Engineering & Technology")
                password = st.text_input("Password *", type="password")
                password2 = st.text_input("Confirm password *", type="password")
                if st.form_submit_button("Create user", use_container_width=True):
                    if not username.strip() or not full_name.strip() or not password:
                        st.error("Username, full name and password are required.")
                    elif password != password2:
                        st.error("Passwords do not match.")
                    else:
                        # Check username unique
                        existing = query_df("SELECT id FROM users WHERE username = ?", [username.strip()])
                        if not existing.empty:
                            st.error(f"Username '{username.strip()}' already exists.")
                        else:
                            pw_hash = hashlib.sha256(password.encode()).hexdigest()
                            area_val = thematic_area if thematic_area else None
                            execute(
                                """INSERT INTO users (username, full_name, email, role, thematic_area, school, password_hash)
                                   VALUES (?,?,?,?,?,?,?)""",
                                (username.strip(), full_name.strip(), email, role, area_val, school, pw_hash),
                            )
                            st.success(f"User '{username.strip()}' created. They can log in with that username and password.")
                            st.rerun()
    elif page == "My Dashboard":
        my_dashboard()
    elif page == "Enter / Update Report":
        enter_report()
    elif page == "My Projects":
        manage_projects()
    elif page == "Funding":
        manage_funding()
    elif page == "Students & Supervision":
        manage_students()
    elif page == "Publications":
        manage_publications()
    elif page == "Collaborations & Events":
        manage_collab_events()
    elif page == "Challenges & Plans":
        manage_challenges_plans()
    elif page == "Export My Report":
        export_my_report()

if __name__ == "__main__":
    main()
