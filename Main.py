import io
import os
import sqlite3
from datetime import datetime, timezone
from urllib.parse import urlparse, urlencode

import pandas as pd
import qrcode
import streamlit as st

st.set_page_config(
    page_title="QR Security Awareness Simulator",
    page_icon="🔐",
    layout="centered"
)

DB_FILE = "demo_records.db"


def init_db():
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                demo_username TEXT NOT NULL,
                test_email TEXT,
                test_phone TEXT,
                submitted_at TEXT NOT NULL
            )
        """)
        conn.commit()


def save_submission(username, email, phone):
    # Deliberately does NOT save the password field.
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute(
            """INSERT INTO submissions
               (demo_username, test_email, test_phone, submitted_at)
               VALUES (?, ?, ?, ?)""",
            (
                username.strip(),
                email.strip(),
                phone.strip(),
                datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            )
        )
        conn.commit()


def load_submissions():
    with sqlite3.connect(DB_FILE) as conn:
        return pd.read_sql_query(
            """SELECT id, demo_username, test_email, test_phone, submitted_at
               FROM submissions ORDER BY id DESC""",
            conn
        )


def valid_https_url(value):
    try:
        parsed = urlparse(value.strip())
        return parsed.scheme == "https" and bool(parsed.netloc)
    except Exception:
        return False


init_db()

# A QR URL opens the participant page directly.
query_page = st.query_params.get("page", "")
default_page = "Participant Demo" if query_page == "participant" else "QR Generator"

st.sidebar.title("🔐 QR Security Simulator")
page = st.sidebar.radio(
    "Navigate",
    ["QR Generator", "Participant Demo", "Admin Dashboard"],
    index=["QR Generator", "Participant Demo", "Admin Dashboard"].index(default_page)
)

st.title("🔐 QR Phishing Awareness Simulator")
st.caption("A consent-based cybersecurity learning project")

if page == "QR Generator":
    st.header("1. Generate your demo QR code")
    st.write(
        "After deploying this app, paste its public HTTPS URL below. "
        "The generated QR will open the participant demo page."
    )

    app_url = st.text_input(
        "Your deployed Streamlit app URL",
        placeholder="https://your-app-name.streamlit.app"
    )

    if st.button("Generate QR Code", type="primary"):
        if not valid_https_url(app_url):
            st.error("Please enter a valid public HTTPS URL.")
        else:
            participant_url = app_url.strip().rstrip("/") + "/?" + urlencode(
                {"page": "participant"}
            )
            qr = qrcode.QRCode(
                version=None,
                error_correction=qrcode.constants.ERROR_CORRECT_M,
                box_size=10,
                border=4
            )
            qr.add_data(participant_url)
            qr.make(fit=True)
            image = qr.make_image(fill_color="black", back_color="white")

            buffer = io.BytesIO()
            image.save(buffer, format="PNG")
            qr_bytes = buffer.getvalue()

            st.image(qr_bytes, caption="Scan to open the participant demo", width=260)
            st.code(participant_url)
            st.download_button(
                "Download QR Code",
                data=qr_bytes,
                file_name="qr_security_demo.png",
                mime="image/png"
            )

elif page == "Participant Demo":
    st.header("2. Educational login simulation")
    st.warning(
        "TRAINING DEMO ONLY. Do not enter your real Instagram password, "
        "real email, or real phone number. Use invented test details."
    )

    st.markdown("### Instagram-inspired demo")
    st.caption("This is an independent awareness simulation, not Instagram.")

    with st.form("demo_form"):
        username = st.text_input("Demo username")
        password = st.text_input(
            "Dummy password (not saved)",
            type="password",
            help="Use a made-up password. This field is never stored or transmitted to a database."
        )
        email = st.text_input("Test email (optional)")
        phone = st.text_input("Test phone number (optional)")

        consent = st.checkbox(
            "I understand this is a training demo and agree to submit "
            "only invented test details."
        )
        submitted = st.form_submit_button("Submit demo details")

    if submitted:
        if not consent:
            st.error("Please confirm the training-demo consent first.")
        elif not username.strip():
            st.error("Please enter a demo username.")
        elif not password:
            st.error("Enter a dummy password to complete the simulation.")
        else:
            save_submission(username, email, phone)
            st.success("Training demo completed.")
            st.info(
                "Your demo username and optional test contact details were "
                "added to the training dashboard. The password was not saved."
            )
            st.success(
                "Security lesson: QR codes can lead to imitation login pages. "
                "Always check the website address and never enter credentials "
                "after following an unexpected QR code."
            )

elif page == "Admin Dashboard":
    st.header("3. Admin dashboard")
    st.caption(
        "Displays only consent-based demo submissions. Passwords are never stored."
    )

    data = load_submissions()
    st.metric("Total demo submissions", len(data))

    if data.empty:
        st.info("No demo submissions yet. Scan your QR and submit invented test details.")
    else:
        st.dataframe(data, use_container_width=True, hide_index=True)
        csv_data = data.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download demo records (CSV)",
            data=csv_data,
            file_name="qr_demo_records.csv",
            mime="text/csv"
        )

st.divider()
st.caption(
    "Privacy note: This project does not collect Instagram credentials, "
    "does not access phone contents, and does not identify people from a scan."
)
