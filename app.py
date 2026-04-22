from flask import Flask, render_template, request, jsonify
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import pandas as pd

app = Flask(__name__)
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ── CSV PARSER ────────────────────────────────────────────────────────────────
def parse_csv(filepath):
    df = pd.read_csv(filepath, parse_dates=["date"])
    df.columns = df.columns.str.strip().str.lower()
    df["revenue"] = pd.to_numeric(df["revenue"], errors="coerce").fillna(0)
    df["target"] = pd.to_numeric(df["target"], errors="coerce").fillna(0)
    df["units_sold"] = pd.to_numeric(df["units_sold"], errors="coerce").fillna(0).astype(int)
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce").fillna(0)
    df.dropna(subset=["date"], inplace=True)
    return df


# ── ANALYTICS ENGINE ──────────────────────────────────────────────────────────
def compute_analytics(df):
    if df.empty:
        return {}

    total_revenue = df["revenue"].sum()
    total_target = df["target"].sum()
    total_units = int(df["units_sold"].sum())
    achievement_pct = round((total_revenue / total_target * 100), 1) if total_target else 0

    # Revenue by month — sorted chronologically
    df["month_period"] = df["date"].dt.to_period("M")
    monthly_grp = df.groupby("month_period").agg(
        revenue=("revenue", "sum"),
        target=("target", "sum")
    ).sort_index()
    sorted_months = [p.strftime("%b %Y") for p in monthly_grp.index]
    monthly_data = {
        "labels": sorted_months,
        "revenue": [round(v) for v in monthly_grp["revenue"].tolist()],
        "target": [round(v) for v in monthly_grp["target"].tolist()],
    }

    # Revenue by product
    by_product = (
        df.groupby("product")["revenue"].sum()
        .sort_values(ascending=False)
    )

    # Revenue by region
    by_region = (
        df.groupby("region")["revenue"].sum()
        .sort_values(ascending=False)
    )

    # Leaderboard by salesperson
    by_person = df.groupby("salesperson").agg(
        revenue=("revenue", "sum"),
        target=("target", "sum"),
        units=("units_sold", "sum")
    ).sort_values("revenue", ascending=False)

    leaderboard = []
    for name, row in by_person.iterrows():
        pct = round((row["revenue"] / row["target"] * 100), 1) if row["target"] else 0
        leaderboard.append({
            "name": name,
            "revenue": round(row["revenue"]),
            "target": round(row["target"]),
            "units": int(row["units"]),
            "achievement": pct
        })

    # ── ANOMALY DETECTION ─────────────────────────────────────────────────────
    anomalies = []
    rev_values = monthly_grp["revenue"].tolist()
    tgt_values = monthly_grp["target"].tolist()
    avg_rev = monthly_grp["revenue"].mean()

    # 1. Months below 80% of target
    for month, rev, tgt in zip(sorted_months, rev_values, tgt_values):
        if tgt > 0:
            pct = rev / tgt * 100
            if pct < 80:
                anomalies.append({
                    "type": "underperformance",
                    "severity": "high" if pct < 60 else "medium",
                    "message": f"{month} missed target by {round(100 - pct, 1)}% (${round(rev):,} vs ${round(tgt):,})",
                    "icon": "📉"
                })

    # 2. Salespeople below 70% target
    for p in leaderboard:
        if p["achievement"] < 70:
            anomalies.append({
                "type": "salesperson",
                "severity": "medium",
                "message": f"{p['name']} achieved only {p['achievement']}% of target (${p['revenue']:,} vs ${p['target']:,})",
                "icon": "👤"
            })

    # 3. Revenue spikes >50% above average
    for month, rev in zip(sorted_months, rev_values):
        if rev > avg_rev * 1.5:
            anomalies.append({
                "type": "spike",
                "severity": "info",
                "message": f"{month} revenue spike: ${round(rev):,} — {round(rev / avg_rev * 100 - 100)}% above average",
                "icon": "🚀"
            })

    # 4. Best month
    best_period = monthly_grp["revenue"].idxmax()
    best_idx = list(monthly_grp.index).index(best_period)
    anomalies.append({
        "type": "best",
        "severity": "success",
        "message": f"Best month: {sorted_months[best_idx]} with ${round(max(rev_values)):,} revenue",
        "icon": "🏆"
    })

    date_range = f"{df['date'].min().strftime('%Y-%m-%d')} → {df['date'].max().strftime('%Y-%m-%d')}"

    return {
        "summary": {
            "total_revenue": round(total_revenue),
            "total_target": round(total_target),
            "total_units": total_units,
            "achievement_pct": achievement_pct,
            "total_rows": len(df),
            "date_range": date_range
        },
        "monthly": monthly_data,
        "by_product": {"labels": by_product.index.tolist(), "values": [round(v) for v in by_product.tolist()]},
        "by_region": {"labels": by_region.index.tolist(), "values": [round(v) for v in by_region.tolist()]},
        "leaderboard": leaderboard,
        "anomalies": anomalies
    }


# ── EMAIL REPORT ──────────────────────────────────────────────────────────────
def build_email_html(analytics):
    s = analytics["summary"]
    anomaly_rows = ""
    for a in analytics.get("anomalies", []):
        color = {"high": "#ff3c3c", "medium": "#ffcc00", "info": "#00d4ff", "success": "#00ff9d"}.get(a["severity"], "#aaa")
        anomaly_rows += f"<tr><td style='padding:8px;font-size:14px;'>{a['icon']} {a['message']}</td><td style='padding:8px;color:{color};font-weight:bold;text-transform:uppercase;font-size:12px;'>{a['severity']}</td></tr>"

    leader_rows = ""
    for p in analytics.get("leaderboard", []):
        bar = min(int(p['achievement']), 100)
        leader_rows += f"<tr><td style='padding:8px;font-size:14px;'>{p['name']}</td><td style='padding:8px;font-size:14px;'>${p['revenue']:,}</td><td style='padding:8px;font-size:14px;'>{p['achievement']}%</td></tr>"

    return f"""
    <div style="font-family:Georgia,serif;max-width:640px;margin:0 auto;background:#0a0f1a;color:#c8e0f0;border-radius:12px;overflow:hidden;">
      <div style="background:linear-gradient(135deg,#0f2744,#1a3a5c);padding:40px;text-align:center;">
        <h1 style="font-size:28px;color:#00d4ff;letter-spacing:4px;margin:0;">SALES REPORT</h1>
        <p style="color:#4a7a9b;font-size:12px;letter-spacing:2px;margin-top:8px;">AUTOMATED SUMMARY · {s['date_range']}</p>
      </div>
      <div style="padding:32px;">
        <table style="width:100%;border-collapse:collapse;margin-bottom:32px;">
          <tr>
            <td style="text-align:center;padding:16px;background:#0f1e2d;border-radius:8px;">
              <div style="font-size:28px;color:#00d4ff;font-weight:bold;">${s['total_revenue']:,}</div>
              <div style="font-size:11px;color:#4a7a9b;letter-spacing:2px;margin-top:4px;">TOTAL REVENUE</div>
            </td>
            <td style="width:16px;"></td>
            <td style="text-align:center;padding:16px;background:#0f1e2d;border-radius:8px;">
              <div style="font-size:28px;color:{'#00ff9d' if s['achievement_pct'] >= 100 else '#ffcc00' if s['achievement_pct'] >= 80 else '#ff3c3c'};font-weight:bold;">{s['achievement_pct']}%</div>
              <div style="font-size:11px;color:#4a7a9b;letter-spacing:2px;margin-top:4px;">TARGET ACHIEVED</div>
            </td>
            <td style="width:16px;"></td>
            <td style="text-align:center;padding:16px;background:#0f1e2d;border-radius:8px;">
              <div style="font-size:28px;color:#00ff9d;font-weight:bold;">{s['total_units']:,}</div>
              <div style="font-size:11px;color:#4a7a9b;letter-spacing:2px;margin-top:4px;">UNITS SOLD</div>
            </td>
          </tr>
        </table>

        <h2 style="font-size:13px;letter-spacing:3px;color:#4a7a9b;border-bottom:1px solid #1a3a5c;padding-bottom:8px;margin-bottom:16px;">ALERTS & ANOMALIES</h2>
        <table style="width:100%;border-collapse:collapse;margin-bottom:32px;">
          {anomaly_rows}
        </table>

        <h2 style="font-size:13px;letter-spacing:3px;color:#4a7a9b;border-bottom:1px solid #1a3a5c;padding-bottom:8px;margin-bottom:16px;">SALES LEADERBOARD</h2>
        <table style="width:100%;border-collapse:collapse;">
          <tr style="font-size:11px;color:#4a7a9b;letter-spacing:2px;">
            <th style="text-align:left;padding:8px;">NAME</th>
            <th style="text-align:left;padding:8px;">REVENUE</th>
            <th style="text-align:left;padding:8px;">ACHIEVEMENT</th>
          </tr>
          {leader_rows}
        </table>
      </div>
      <div style="padding:20px;text-align:center;font-size:11px;color:#1a3a5c;letter-spacing:2px;">
        GENERATED BY SALES DASHBOARD · ANDRES VARGAS · ICMS 2026
      </div>
    </div>
    """


# ── ROUTES ────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    f = request.files["file"]
    if not f.filename.endswith(".csv"):
        return jsonify({"error": "Only CSV files are supported"}), 400
    path = os.path.join(UPLOAD_FOLDER, "data.csv")
    f.save(path)
    try:
        df = parse_csv(path)
        analytics = compute_analytics(df)
        return jsonify({"success": True, "analytics": analytics, "rows": len(df)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/load-sample", methods=["POST"])
def load_sample():
    sample_path = os.path.join(os.path.dirname(__file__), "sample_sales_data.csv")
    try:
        df = parse_csv(sample_path)
        analytics = compute_analytics(df)
        return jsonify({"success": True, "analytics": analytics, "rows": len(df)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/send-report", methods=["POST"])
def send_report():
    data = request.json
    email = data.get("email", "").strip()
    analytics = data.get("analytics")

    if not email or not analytics:
        return jsonify({"error": "Email and analytics data required"}), 400

    try:
        html_body = build_email_html(analytics)
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"📊 Sales Report — {analytics['summary']['date_range']}"
        msg["From"] = "salesreport@salesdashboard.local"
        msg["To"] = email
        msg.attach(MIMEText(html_body, "html"))

        # Using Gmail SMTP — user provides credentials via env or config
        smtp_host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
        smtp_port = int(os.environ.get("SMTP_PORT", 587))
        smtp_user = os.environ.get("SMTP_USER", "")
        smtp_pass = os.environ.get("SMTP_PASS", "")

        if not smtp_user or not smtp_pass:
            # Return preview mode if no SMTP configured
            return jsonify({
                "success": True,
                "preview": True,
                "html": html_body,
                "message": "Email preview generated (configure SMTP_USER and SMTP_PASS env vars to send real emails)"
            })

        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, email, msg.as_string())

        return jsonify({"success": True, "preview": False, "message": f"Report sent to {email}"})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5051)
