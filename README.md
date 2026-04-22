# 📊 SalesFlow — Revenue Intelligence Dashboard

A full-stack business automation dashboard that transforms raw CSV sales data into real-time visual intelligence. Upload any sales CSV and instantly get charts, KPIs, anomaly alerts, and a formatted email report.

![Python](https://img.shields.io/badge/Python-3.8+-blue?style=flat-square&logo=python)
![Flask](https://img.shields.io/badge/Flask-3.0-green?style=flat-square&logo=flask)
![Chart.js](https://img.shields.io/badge/Chart.js-4.4-orange?style=flat-square)
![Automation](https://img.shields.io/badge/Focus-Business%20Automation-gold?style=flat-square)

---

## Features

| Feature | Description |
|---|---|
| 📁 **CSV Ingestion** | Drag-and-drop or upload any sales CSV — auto-parsed on the fly |
| 📈 **Revenue Charts** | Monthly revenue vs. target bar/line chart + regional doughnut chart |
| 🧮 **KPI Summary** | Total revenue, target achievement %, units sold, transaction count |
| 🚨 **Anomaly Detection** | Auto-flags underperforming months, struggling salespeople, and revenue spikes |
| 🏆 **Sales Leaderboard** | Ranked salespeople with achievement % and animated progress bars |
| ✉️ **Email Reports** | One-click HTML email report with KPIs, alerts, and leaderboard |

---

## Tech Stack

- **Backend:** Python 3, Flask
- **Frontend:** Vanilla JS, HTML5, CSS3, Chart.js 4
- **Email:** Python `smtplib` + `email` (standard library)
- **Data processing:** Python `csv`, `collections`, `datetime` (no pandas needed)

---

## Getting Started

### Prerequisites
- Python 3.8+
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/sales-dashboard.git
cd sales-dashboard

# Install dependencies
pip install -r requirements.txt

# Run the app
python app.py
```

Open your browser at: **http://localhost:5051**

---

## Usage

### Option 1 — Load Sample Data
Click **"Load Sample Data"** to instantly see the dashboard with 47 pre-loaded transactions across 4 salespeople, 4 products, and 4 Australian regions.

### Option 2 — Upload Your Own CSV
Your CSV must include these columns:
```
date, region, product, salesperson, units_sold, unit_price, revenue, target
```

### Email Reports
Click **"Email Report"** and enter any email address. If SMTP is not configured, a styled HTML preview is shown in the browser.

To enable real email sending, set environment variables:
```bash
export SMTP_USER=your@gmail.com
export SMTP_PASS=your_app_password
```

---

## Anomaly Detection Logic

The dashboard automatically flags:
- **Months below 80% target** — highlighted as high/medium severity
- **Salespeople below 70% achievement** — flagged for review
- **Revenue spikes >50% above average** — potential one-off or upsell opportunity
- **Best performing month** — positive reinforcement insight

---

## Project Structure

```
sales-dashboard/
├── app.py                  # Flask backend + analytics + email engine
├── requirements.txt        # Dependencies
├── sample_sales_data.csv   # 47-row sample dataset (AU regions)
├── templates/
│   └── index.html          # Full frontend dashboard
└── README.md
```

---

## Learning Outcomes

This project demonstrates:
- Automating repetitive business reporting from raw CSV data
- Building data pipelines without heavy dependencies (no pandas)
- Anomaly detection logic for business metrics
- Chart.js integration for real-time data visualization
- HTML email generation via Python's standard library
- Full-stack Python/Flask web application architecture

---

## Author

**Andres Vargas**  
Master of Information Technology — ICMS, Sydney (2026)  
Specialization: Cybersecurity & Data Visualization

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-blue?style=flat-square&logo=linkedin)](https://linkedin.com/in/andres-vargas)
[![GitHub](https://img.shields.io/badge/GitHub-Profile-black?style=flat-square&logo=github)](https://github.com/YOUR_USERNAME)
