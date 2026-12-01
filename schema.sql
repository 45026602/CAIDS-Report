-- CAIDS Central Reporting System Database Schema
-- SQLite compatible

-- Users / Thematic Leaders
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    full_name TEXT NOT NULL,
    email TEXT,
    role TEXT CHECK(role IN ('thematic_leader', 'director', 'admin')) DEFAULT 'thematic_leader',
    thematic_area TEXT,  -- ML, NLP, CV, AI, DS (null for director/admin)
    school TEXT,
    password_hash TEXT,  -- for demo: plain or simple
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Reporting Periods
CREATE TABLE IF NOT EXISTS reporting_periods (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    label TEXT NOT NULL,  -- e.g. "Q3 2026", "Annual 2026"
    start_date DATE,
    end_date DATE,
    year INTEGER,
    quarter INTEGER,  -- 1-4 or NULL for annual
    is_active BOOLEAN DEFAULT 0
);

-- Thematic Area Reports (one per leader per period)
CREATE TABLE IF NOT EXISTS thematic_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    period_id INTEGER NOT NULL,
    thematic_area TEXT NOT NULL,
    submission_date DATE,
    overall_health TEXT CHECK(overall_health IN ('On Track', 'At Risk', 'Delayed', 'Exceeding Target')),
    strategic_alignment TEXT,
    executive_summary TEXT,
    key_achievements TEXT,  -- JSON or bullet text
    major_challenges TEXT,
    status TEXT DEFAULT 'Draft' CHECK(status IN ('Draft', 'Submitted', 'Reviewed', 'Approved')),
    director_comments TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (period_id) REFERENCES reporting_periods(id),
    UNIQUE(user_id, period_id)
);

-- 1. Projects
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    code TEXT,
    pi_name TEXT,
    co_pi TEXT,
    start_date DATE,
    end_date DATE,
    status_percent INTEGER DEFAULT 0 CHECK(status_percent BETWEEN 0 AND 100),
    key_milestones TEXT,
    next_deliverables TEXT,
    is_delayed BOOLEAN DEFAULT 0,
    FOREIGN KEY (report_id) REFERENCES thematic_reports(id) ON DELETE CASCADE
);

-- 2. Funding Applications & Awards
CREATE TABLE IF NOT EXISTS funding (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id INTEGER NOT NULL,
    funder_call TEXT NOT NULL,
    project_title TEXT,
    amount_applied REAL DEFAULT 0,
    amount_awarded REAL DEFAULT 0,
    status TEXT CHECK(status IN ('Submitted', 'Under Review', 'Awarded', 'Rejected', 'Pipeline')),
    role TEXT,  -- Lead, Co-PI, Collaborator
    FOREIGN KEY (report_id) REFERENCES thematic_reports(id) ON DELETE CASCADE
);

-- 3. Commercialization / Innovation
CREATE TABLE IF NOT EXISTS innovations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    type TEXT CHECK(type IN ('Patent', 'Prototype', 'Spin-off', 'License', 'Other')),
    trl INTEGER CHECK(trl BETWEEN 1 AND 9),
    partner TEXT,
    status TEXT,
    revenue_impact TEXT,
    FOREIGN KEY (report_id) REFERENCES thematic_reports(id) ON DELETE CASCADE
);

-- 4. Academic Programs
CREATE TABLE IF NOT EXISTS academic_programs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id INTEGER NOT NULL,
    program_module TEXT NOT NULL,
    level TEXT CHECK(level IN ('Short Course', 'Diploma', 'Degree', 'MSc', 'PhD', 'Other')),
    status TEXT CHECK(status IN ('Proposed', 'Approved', 'Launched')),
    thematic_relevance TEXT,
    expected_intake INTEGER,
    collaborating_faculty TEXT,
    FOREIGN KEY (report_id) REFERENCES thematic_reports(id) ON DELETE CASCADE
);

-- 5. Students
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id INTEGER NOT NULL,
    full_name TEXT NOT NULL,
    degree TEXT CHECK(degree IN ('Honours', 'Masters', 'PhD', 'Postdoc', 'Intern')),
    thesis_title TEXT,
    supervisor TEXT,
    funding_source TEXT,
    progress TEXT,  -- e.g. "Proposal approved", "Data collection", "Writing"
    is_new_this_period BOOLEAN DEFAULT 0,
    is_graduated_this_period BOOLEAN DEFAULT 0,
    FOREIGN KEY (report_id) REFERENCES thematic_reports(id) ON DELETE CASCADE
);

-- Enrolment summary (aggregated, can be derived or stored)
CREATE TABLE IF NOT EXISTS enrolment_stats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id INTEGER NOT NULL,
    category TEXT,  -- Current Enrolled, New Recruited, Graduated, Target
    masters INTEGER DEFAULT 0,
    phd INTEGER DEFAULT 0,
    postdoc INTEGER DEFAULT 0,
    honours_interns INTEGER DEFAULT 0,
    FOREIGN KEY (report_id) REFERENCES thematic_reports(id) ON DELETE CASCADE
);

-- 6. Publications & Outputs
CREATE TABLE IF NOT EXISTS publications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id INTEGER NOT NULL,
    type TEXT CHECK(type IN ('Journal', 'Conference', 'Book Chapter', 'Preprint', 'Other')),
    title TEXT NOT NULL,
    authors TEXT,
    venue TEXT,
    impact_factor TEXT,
    status TEXT CHECK(status IN ('Published', 'Accepted', 'Submitted', 'Under Review')),
    doi_link TEXT,
    UNISA_RO TEXT,  -- Yes/No or link to UNISA Research Output submission
    FOREIGN KEY (report_id) REFERENCES thematic_reports(id) ON DELETE CASCADE
);

-- 7. Collaborations
CREATE TABLE IF NOT EXISTS collaborations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id INTEGER NOT NULL,
    partner TEXT NOT NULL,
    type TEXT CHECK(type IN ('National', 'International', 'Industry')),
    nature TEXT,
    mou_status TEXT,
    joint_activities TEXT,
    outcome TEXT,
    FOREIGN KEY (report_id) REFERENCES thematic_reports(id) ON DELETE CASCADE
);

-- 8. Events (Workshops, Seminars, Hackathons)
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    event_date DATE,
    participants INTEGER,
    thematic_focus TEXT,
    outcome TEXT,
    FOREIGN KEY (report_id) REFERENCES thematic_reports(id) ON DELETE CASCADE
);

-- 9. Challenges & Risks
CREATE TABLE IF NOT EXISTS challenges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id INTEGER NOT NULL,
    challenge TEXT NOT NULL,
    impact TEXT CHECK(impact IN ('High', 'Medium', 'Low')),
    root_cause TEXT,
    mitigation TEXT,
    support_required TEXT,
    FOREIGN KEY (report_id) REFERENCES thematic_reports(id) ON DELETE CASCADE
);

-- 10. Next Quarter Plans (stored in report or separate)
-- Can use thematic_reports fields or a plans table

-- KPI Targets (optional, for dashboard comparison)
CREATE TABLE IF NOT EXISTS kpi_targets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    period_id INTEGER,
    thematic_area TEXT,
    kpi_name TEXT,
    target_value REAL,
    FOREIGN KEY (period_id) REFERENCES reporting_periods(id)
);

-- Attachments / Annexures metadata
CREATE TABLE IF NOT EXISTS attachments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id INTEGER NOT NULL,
    file_name TEXT,
    file_path TEXT,
    category TEXT,  -- funding_letter, publication, mou, student_list, other
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (report_id) REFERENCES thematic_reports(id) ON DELETE CASCADE
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_reports_period ON thematic_reports(period_id);
CREATE INDEX IF NOT EXISTS idx_reports_area ON thematic_reports(thematic_area);
CREATE INDEX IF NOT EXISTS idx_projects_report ON projects(report_id);
CREATE INDEX IF NOT EXISTS idx_funding_report ON funding(report_id);
CREATE INDEX IF NOT EXISTS idx_students_report ON students(report_id);
CREATE INDEX IF NOT EXISTS idx_pubs_report ON publications(report_id);
