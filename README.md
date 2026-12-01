# CAIDS Central Reporting System

**Centre for Augmented Intelligence and Data Science (CAIDS) • University of South Africa**

A modern, web-based central reporting platform that replaces the static Word-based *Thematic Leaders Reporting Template*.

## Why this system?

The previous quarterly Word template required manual completion, email submission, and manual aggregation. This platform allows:

- **Real-time visibility** – Directors and leaders can view progress at any time
- **Structured data entry** – Forms for Projects, Funding, Students, Publications, Collaborations, Events, Challenges
- **Automatic aggregation** – KPI dashboards across all five thematic areas
- **Flexible exports** – Download Excel summaries tailored to the view you need (full report, executive only, projects+funding, consolidated all-themes, etc.)
- **Historical tracking** – Built for multiple reporting periods (quarters + annual)
- **Role-based access** – Thematic Leaders see only their area; Director sees everything

## Thematic Areas Supported

1. Machine Learning  
2. Natural Language Processing  
3. Computer Vision  
4. Augmented Intelligence  
5. Data Science  

## Quick Start (Prototype)

### Requirements
- Python 3.10+
- Packages: `streamlit`, `pandas`, `plotly`, `openpyxl`

```bash
pip install streamlit pandas plotly openpyxl
```

### Run
```bash
cd caids_reporting_system
streamlit run app.py
```

The app will create `caids_reporting.db` (SQLite) on first run and seed it with realistic demo data for **Q3 2026**.

### Demo Login Credentials
Password for **all** accounts: `caids2026`

| Username     | Role              | Thematic Area              |
|--------------|-------------------|----------------------------|
| ml_leader    | Thematic Leader   | Machine Learning           |
| nlp_leader   | Thematic Leader   | Natural Language Processing|
| cv_leader    | Thematic Leader   | Computer Vision            |
| ai_leader    | Thematic Leader   | Augmented Intelligence     |
| ds_leader    | Thematic Leader   | Data Science               |
| director     | Director          | All themes                 |
| admin        | Admin             | System                     |

## Core Features in Prototype


### Delete / Remove items
Every list section (Projects, Funding, Students, Publications, Collaborations, Events, Challenges) now supports **removing** entries:
1. Select the item from the dropdown
2. Click the red Delete button

Forms also clear after successful submission for cleaner data entry.

### For Thematic Leaders
- Personal dashboard with live KPIs
- Executive Summary + Health status editor
- Full CRUD-style forms for:
  - Projects (title, code, PI, % complete, milestones, deliverables)
  - Funding applications & awards
  - Student supervision records
  - Publications
  - Collaborations & MoUs
  - Workshops / Events
  - Challenges & Risks
- Export personal report as multi-sheet Excel (choose view)

### For Director / Admin
- Cross-theme KPI cards (projects, funding secured, publications, students, submission rate)
- Thematic Health overview table
- Charts: projects per theme, funding applied vs awarded
- Expandable detailed view of every theme’s executive summary
- Consolidated Excel export of all themes

## Data Model Highlights

The SQLite schema closely mirrors the original Word template sections while enabling relational queries and aggregation:

- `thematic_reports` – one record per leader per period (status, health, executive narrative)
- `projects`, `funding`, `students`, `publications`, `collaborations`, `events`, `challenges`
- `reporting_periods` – supports Q1–Q4 + Annual
- `users` – role-based (thematic_leader / director / admin)
- `kpi_targets` – ready for target-vs-actual dashboards
- `attachments` – metadata for future file uploads (annexures)

## Roadmap to Production

This is a fully functional prototype. Recommended next steps for a production system:

1. **Authentication** – Replace simple SHA-256 with proper auth (Azure AD / UNISA SSO / Auth0)
2. **Hosting** – Deploy on UNISA infrastructure or cloud (Streamlit Community Cloud for quick internal pilot, or convert to FastAPI + React for enterprise)
3. **File uploads** – Implement annexure storage (S3 / SharePoint / institutional repository)
4. **Notifications** – Email reminders 7 days before quarter-end deadline
5. **Audit trail** – Track who changed what and when
6. **PDF generation** – Formal branded PDF reports using the original template layout
7. **Multi-period history** – Trend charts (funding over time, student growth, publication trajectory)
8. **Approval workflow** – Draft → Submitted → Director Reviewed → Approved
9. **Mobile-friendly** – Already responsive via Streamlit; further polish possible

## Mapping from Original Template

| Original Word Section              | System Equivalent                          |
|------------------------------------|--------------------------------------------|
| Cover (Thematic Area, Leader, Period) | Login + report header + period selector   |
| Executive Summary                  | Dedicated form + dashboard display         |
| 1. Project Progress                | Projects module + % complete tracking      |
| 2. Research Funding                | Funding module + applied/awarded totals    |
| 3. Commercialization & Impact      | Innovations table (schema ready)           |
| 4. Academic Programs               | Academic Programs table (schema ready)     |
| 5. Student Recruitment & Supervision | Students module + enrolment stats        |
| 6. Research Outputs & Publications | Publications module                        |
| 7. Collaborations & Partnerships   | Collaborations module                      |
| 8. Workshops, Infrastructure, Ethics | Events + free-text notes                 |
| 9. Challenges, Risks & Mitigation  | Challenges module                          |
| 10. Plan for Next Quarter          | Part of executive / challenges             |
| 11. KPI Dashboard Summary          | Live KPI cards + exportable snapshot       |
| Declaration & Sign-off             | Status workflow (Draft / Submitted)        |
| Annexures                          | Attachments table (future file support)    |

## Contact / Ownership

Prototype developed for CAIDS Directorate, UNISA.  
Extend, customise, and deploy according to institutional IT and data governance policies.

---
*Generated as a working prototype – November 2026*
