import os
import streamlit as st
import requests
import pandas as pd
from datetime import datetime
import time

# =========================================================
# PAGE CONFIGURATION
# =========================================================
st.set_page_config(
    page_title="CKD Patient Management System",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
API_URL = os.getenv("API_URL", "https://ckd-backend-9c6p.onrender.com").rstrip("/")

# =========================================================
# SESSION STATE
# =========================================================
DEFAULTS = {
    "access_token": None,
    "admin": None,
    "page": "Home",
    "last_prediction": None,
    "registered_patient_id": None,
    "login_error": None,
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

# =========================================================
# PROFESSIONAL HIGH-CONTRAST THEME
# =========================================================
st.markdown("""
<style>
.stApp { background:#F3F6FA; color:#172B4D; }
[data-testid="stHeader"] { background:#F3F6FA; }
.block-container { max-width:1450px; padding-top:1.4rem; padding-bottom:2rem; }
html, body, [class*="css"] { color:#172B4D; font-family:Arial,sans-serif; }
p, label, span, div { }
h1,h2,h3,h4 { color:#12345A !important; }
.app-header {
    background:#FFFFFF; border:1px solid #D7E1EC; border-radius:16px;
    padding:18px 22px; box-shadow:0 3px 12px rgba(20,40,70,.06);
}
.app-title { color:#12345A !important; font-size:25px; font-weight:800; }
.app-subtitle { color:#52677F !important; font-size:13px; margin-top:5px; }
.section-title { color:#12345A !important; font-size:24px; font-weight:800; margin:8px 0; }
.section-description { color:#52677F !important; margin-bottom:18px; }
.module-card {
    background:#FFFFFF; border:1px solid #D7E1EC; border-radius:17px;
    padding:22px 14px; text-align:center; min-height:145px;
    box-shadow:0 3px 12px rgba(20,40,70,.05);
}
.module-icon { font-size:35px; margin-bottom:8px; }
.module-name { color:#12345A !important; font-size:16px; font-weight:800; }
.module-description { color:#52677F !important; font-size:12px; margin-top:6px; }
/* Clear labels and form text on every module */
[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label,
[data-testid="stWidgetLabel"] span,
.stTextInput label, .stTextArea label, .stNumberInput label,
.stSelectbox label, .stDateInput label {
    color:#183B61 !important; font-weight:800 !important; font-size:14px !important;
}
div[data-baseweb="input"] input,
div[data-baseweb="textarea"] textarea,
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {
    background:#FFFFFF !important; color:#172B4D !important;
    -webkit-text-fill-color:#172B4D !important;
    border:1px solid #8FA6BD !important; border-radius:8px !important;
    opacity:1 !important;
}
div[data-baseweb="input"] input::placeholder,
div[data-baseweb="textarea"] textarea::placeholder,
[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder {
    color:#687C91 !important; -webkit-text-fill-color:#687C91 !important; opacity:1 !important;
}
div[data-baseweb="input"] input:focus,
div[data-baseweb="textarea"] textarea:focus {
    border:2px solid #087F8C !important; box-shadow:0 0 0 2px rgba(8,127,140,.12) !important;
}
/* FORCE LIGHT, HIGH-CONTRAST SELECTBOX AND MULTISELECT CONTROLS */
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div,
[data-testid="stSelectbox"] [data-baseweb="select"] > div > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div > div,
[data-testid="stSelectbox"] [role="combobox"],
[data-testid="stMultiSelect"] [role="combobox"] {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    color: #172B4D !important;
    border-color: #7892AC !important;
    opacity: 1 !important;
}

/* Actual selected text and placeholder rendered by BaseWeb */
[data-testid="stSelectbox"] [data-baseweb="select"] [class*="singleValue"],
[data-testid="stSelectbox"] [data-baseweb="select"] [class*="SingleValue"],
[data-testid="stSelectbox"] [data-baseweb="select"] [class*="value"],
[data-testid="stSelectbox"] [data-baseweb="select"] [class*="Value"],
[data-testid="stSelectbox"] [data-baseweb="select"] [class*="placeholder"],
[data-testid="stMultiSelect"] [data-baseweb="select"] [class*="value"],
[data-testid="stMultiSelect"] [data-baseweb="select"] [class*="Value"],
[data-testid="stMultiSelect"] [data-baseweb="tag"] {
    color: #172B4D !important;
    -webkit-text-fill-color: #172B4D !important;
    opacity: 1 !important;
    font-weight: 600 !important;
}

/* Force all text inside the closed control to remain dark and visible */
[data-testid="stSelectbox"] [data-baseweb="select"] *,
[data-testid="stMultiSelect"] [data-baseweb="select"] * {
    color: #172B4D !important;
    -webkit-text-fill-color: #172B4D !important;
    opacity: 1 !important;
}

/* Keep placeholder slightly muted, but readable */
[data-testid="stSelectbox"] [data-baseweb="select"] [class*="placeholder"] {
    color: #64788D !important;
    -webkit-text-fill-color: #64788D !important;
}

/* Select border and focus state */
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div {
    border: 1.5px solid #7892AC !important;
    border-radius: 9px !important;
    box-shadow: 0 1px 3px rgba(20,40,70,.08) !important;
}
[data-testid="stSelectbox"] [data-baseweb="select"]:focus-within > div,
[data-testid="stMultiSelect"] [data-baseweb="select"]:focus-within > div {
    border: 2px solid #087F8C !important;
    box-shadow: 0 0 0 2px rgba(8,127,140,.12) !important;
}

/* Keep selected tags and search text readable */
[data-testid="stMultiSelect"] [data-baseweb="tag"] {
    background: #E5F2F5 !important;
    color: #172B4D !important;
}
[data-testid="stSelectbox"] [data-baseweb="select"] svg,
[data-testid="stMultiSelect"] [data-baseweb="select"] svg {
    fill: #34536F !important;
    color: #34536F !important;
    opacity: 1 !important;
}

/* Dropdown popup and every scrollable option row */
[data-baseweb="popover"] > div,
[data-baseweb="popover"] [role="listbox"],
[role="listbox"],
ul[role="listbox"] {
    background:#FFFFFF !important;
    border:1px solid #AFC0D2 !important;
    border-radius:9px !important;
    box-shadow:0 6px 18px rgba(20,40,70,.18) !important;
}
[role="option"],
[data-baseweb="menu"] [role="option"],
[data-baseweb="select"] [role="option"] {
    background:#FFFFFF !important;
    color:#172B4D !important;
    opacity:1 !important;
    min-height:38px !important;
}
[role="option"]:hover,
[role="option"][aria-selected="true"],
[data-baseweb="menu"] [role="option"]:hover {
    background:#E5F2F5 !important;
    color:#12345A !important;
}
/* Keep dropdown arrows and clear icons visible */
[data-baseweb="select"] svg { fill:#34536F !important; color:#34536F !important; opacity:1 !important; }
/* Visible scrollbar track and thumb in dropdowns and other scroll panels */
[data-baseweb="popover"] [style*="overflow"],
[role="listbox"] {
    scrollbar-width:thin !important;
    scrollbar-color:#7892AC #EAF0F5 !important;
}
[data-baseweb="popover"] ::-webkit-scrollbar,
[role="listbox"]::-webkit-scrollbar,
[data-testid="stSelectbox"] ::-webkit-scrollbar,
[data-testid="stMultiSelect"] ::-webkit-scrollbar {
    width:12px !important;
    height:12px !important;
}
[data-baseweb="popover"] ::-webkit-scrollbar-track,
[role="listbox"]::-webkit-scrollbar-track,
[data-testid="stSelectbox"] ::-webkit-scrollbar-track,
[data-testid="stMultiSelect"] ::-webkit-scrollbar-track {
    background:#EAF0F5 !important;
    border-radius:10px !important;
}
[data-baseweb="popover"] ::-webkit-scrollbar-thumb,
[role="listbox"]::-webkit-scrollbar-thumb,
[data-testid="stSelectbox"] ::-webkit-scrollbar-thumb,
[data-testid="stMultiSelect"] ::-webkit-scrollbar-thumb {
    background:#7892AC !important;
    border:2px solid #EAF0F5 !important;
    border-radius:10px !important;
}
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
    background:#087F8C !important; color:#FFFFFF !important; border:0 !important;
    border-radius:9px !important; font-weight:700 !important; min-height:42px;
}
.stButton > button:hover, .stFormSubmitButton > button:hover,
.stDownloadButton > button:hover { background:#05636D !important; color:#FFFFFF !important; }
[data-testid="stMetric"] {
    background:#FFFFFF; border:1px solid #D7E1EC; border-radius:13px; padding:15px;
}
[data-testid="stMetricLabel"] { color:#52677F !important; }
[data-testid="stMetricValue"] { color:#12345A !important; }
/* Alert backdrops: login errors, registration success, warnings and info */
[data-testid="stAlert"],
[data-testid="stAlertContainer"] {
    background:#FFFFFF !important;
    border:1px solid #B8C9D9 !important;
    border-left:6px solid #087F8C !important;
    border-radius:12px !important;
    padding:10px 14px !important;
    box-shadow:0 3px 12px rgba(20,40,70,.08) !important;
}
[data-testid="stAlert"] p,
[data-testid="stAlert"] div,
[data-testid="stAlert"] span,
[data-testid="stAlertContainer"] p {
    color:#172B4D !important; font-weight:700 !important;
    opacity:1 !important;
}
[data-testid="stAlert"] svg { fill:#087F8C !important; }
/* Make captions and ordinary text readable over the page background */
.stCaption, [data-testid="stCaptionContainer"] *,
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li {
    color:#263F5B;
}
[data-testid="stDataFrame"] { border:1px solid #D7E1EC; border-radius:10px; }
hr { border-color:#D5E0EA !important; }
.footer { text-align:center; color:#65778B !important; font-size:12px; padding:22px 0 5px; }
.login-panel {
    background:#FFFFFF; border:1px solid #D7E1EC; border-radius:18px;
    padding:26px; box-shadow:0 4px 18px rgba(20,40,70,.07);
}
.small-note { color:#52677F !important; font-size:12px; }
</style>
""", unsafe_allow_html=True)

# =========================================================
# API HELPERS
# =========================================================
def api_request(method, endpoint, payload=None, authenticated=True):
    headers = {}
    token = st.session_state.get("access_token")

    if authenticated and token:
        headers["Authorization"] = f"Bearer {token}"

    max_attempts = 6

    for attempt in range(max_attempts):
        try:
            response = requests.request(
                method=method,
                url=f"{API_URL}{endpoint}",
                json=payload,
                headers=headers,
                timeout=20
            )

            # Retry when Render is waking up
            if response.status_code in (502, 503, 504):
                if attempt < max_attempts - 1:
                    time.sleep(5)
                    continue

            if response.status_code >= 400:
                try:
                    detail = response.json().get("detail", response.text)
                except Exception:
                    detail = response.text

                if response.status_code == 401 and authenticated:
                    st.session_state.access_token = None
                    st.session_state.admin = None

                return None, str(detail)

            if response.status_code == 204 or not response.content:
                return {}, None

            content_type = response.headers.get("content-type", "")

            if "application/json" in content_type:
                return response.json(), None

            return response.content, None

        except (requests.exceptions.ConnectionError,
                requests.exceptions.Timeout) as exc:
            if attempt == max_attempts - 1:
                return None, "Backend is waking up or unavailable. Please try again."

            time.sleep(5)

        except Exception as exc:
            return None, str(exc)

    return None, "Unable to connect to the backend."


def download_pdf(endpoint):
    headers = {"Authorization": f"Bearer {st.session_state.access_token}"}
    try:
        response = requests.get(f"{API_URL}{endpoint}", headers=headers, timeout=60)
        if response.status_code >= 400:
            try:
                message = response.json().get("detail", response.text)
            except Exception:
                message = response.text
            st.error(f"PDF generation failed: {message}")
            return None
        return response.content
    except requests.RequestException as exc:
        st.error(f"Could not download PDF: {exc}")
        return None


def get_patients():
    return api_request("GET", "/patients/")


def get_patient(patient_id):
    return api_request("GET", f"/patients/{patient_id}")


def get_patient_predictions(patient_id):
    return api_request("GET", f"/patients/{patient_id}/predictions/")


def show_table(data, empty_message="No records found."):
    if isinstance(data, pd.DataFrame):
        if not data.empty:
            st.dataframe(data, use_container_width=True, hide_index=True)
        else:
            st.info(empty_message)
    elif isinstance(data, list) and data:
        st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)
    else:
        st.info(empty_message)


# =========================================================
# NAVIGATION / AUTH
# =========================================================
def go_home():
    st.session_state.page = "Home"
    st.rerun()


def logout():
    st.session_state.access_token = None
    st.session_state.admin = None
    st.session_state.page = "Home"
    st.session_state.last_prediction = None
    st.rerun()


def login_page():
    left, center, right = st.columns([1, 1.15, 1])
    with center:
        st.markdown("""
        <div style="text-align:center;padding:22px 0 12px">
            <div style="font-size:54px">🩺</div>
            <div style="font-size:28px;font-weight:800;color:#12345A">CKD Patient Management</div>
            <div style="font-size:14px;color:#52677F;margin-top:7px">Secure administrator access</div>
        </div>
        """, unsafe_allow_html=True)
        st.markdown('<div class="login-panel">', unsafe_allow_html=True)
        st.subheader("Admin Login")
        with st.form("admin_login_form"):
            email = st.text_input("Email Address", placeholder="Enter your admin email")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            submitted = st.form_submit_button("Sign In", use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

        if submitted:
            if not email.strip() or not password:
                st.error("Enter both email and password.")
            else:
                result, error = api_request(
                    "POST", "/auth/login",
                    {"email": email.strip(), "password": password},
                    authenticated=False
                )
                if error:
                    st.error(f"Login failed: {error}")
                else:
                    token = result.get("access_token") if isinstance(result, dict) else None
                    if not token:
                        st.error("The login response did not contain an access token.")
                    else:
                        st.session_state.access_token = token
                        admin, admin_error = api_request("GET", "/auth/me")
                        if admin_error:
                            st.session_state.access_token = None
                            st.error(f"Could not load administrator details: {admin_error}")
                        else:
                            st.session_state.admin = admin
                            st.session_state.page = "Home"
                            st.rerun()
        st.markdown(
            '<div class="small-note" style="text-align:center;margin-top:16px">'
            'Authorized administrators only. Keep patient information confidential.'
            '</div>', unsafe_allow_html=True
        )


def exit_dialog():
    @st.dialog("Exit Application")
    def _dialog():
        st.write("Are you sure you want to log out and leave this session?")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Yes, Log Out", use_container_width=True):
                logout()
        with c2:
            if st.button("Cancel", use_container_width=True):
                st.rerun()
    _dialog()


def application_header():
    admin = st.session_state.get("admin") or {}
    name = admin.get("admin_name") or admin.get("name") or admin.get("email") or "Administrator"
    c1, c2, c3 = st.columns([6, 1.2, 1.4])
    with c1:
        st.markdown(f"""
        <div class="app-header">
            <div class="app-title">🩺 CKD Patient Management System</div>
            <div class="app-subtitle">Patient registration · Clinical prediction · Verification · Reports</div>
        </div>
        """, unsafe_allow_html=True)
    with c2:
        st.write("")
        if st.button("🏠 Home", use_container_width=True):
            go_home()
    with c3:
        st.write("")
        if st.button("🚪 Log Out", use_container_width=True):
            exit_dialog()
    st.caption(f"Signed in as: {name}")


def page_heading(title, description=""):
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)
    if description:
        st.markdown(f'<div class="section-description">{description}</div>', unsafe_allow_html=True)


# =========================================================
# HOME / DASHBOARD
# =========================================================
MODULES = [
    ("📊", "Dashboard", "System overview and recent patient records", "Dashboard"),
    ("📝", "Patient Registration", "Register patients and print registration slips", "Patient Registration"),
    ("🧪", "CKD Prediction", "Enter clinical measurements and generate predictions", "CKD Prediction"),
    ("👥", "Patient Management", "View, update, review history and download reports", "Patient Management"),
    ("✅", "Verified Results", "Review clinician-verified prediction records", "Verified Results"),
    ("🛡️", "Admin Management", "Create and view administrator accounts", "Admin Management"),
    ("📚", "Audit Logs", "Review administrator activity and login logs", "Audit Logs"),
]


def home_page():
    st.markdown("""
    <div style="text-align:center;padding:22px 8px 16px">
        <div style="font-size:48px">🩺</div>
        <div style="font-size:30px;font-weight:800;color:#12345A">Welcome to CKD Patient Management</div>
        <div style="font-size:14px;color:#52677F;margin-top:8px">
            A centralized workspace for patient records and clinical decision support
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.divider()
    page_heading("Application Modules", "Choose a module to continue.")
    for start in range(0, len(MODULES), 3):
        group = MODULES[start:start + 3]
        cols = st.columns(3)
        for col, module in zip(cols, group):
            icon, name, description, page_name = module
            with col:
                st.markdown(f"""
                <div class="module-card">
                    <div class="module-icon">{icon}</div>
                    <div class="module-name">{name}</div>
                    <div class="module-description">{description}</div>
                </div>
                """, unsafe_allow_html=True)
                if st.button(f"Open {name} →", key=f"open_{page_name}", use_container_width=True):
                    st.session_state.page = page_name
                    st.rerun()


def dashboard_page():
    page_heading("📊 Dashboard", "Overview of registered patients and prediction activity.")
    patients, error = get_patients()
    if error:
        st.error(error)
        return
    patients = patients if isinstance(patients, list) else []
    predictions, pred_error = api_request("GET", "/predictions/")
    predictions = predictions if not pred_error and isinstance(predictions, list) else []
    verified, ver_error = api_request("GET", "/verified-results/")
    verified = verified if not ver_error and isinstance(verified, list) else []

    a, b, c, d = st.columns(4)
    a.metric("Total Patients", len(patients))
    b.metric("Prediction Records", len(predictions))
    c.metric("Verified Results", len(verified))
    d.metric("Backend Status", "Connected")
    st.divider()
    st.subheader("Recently Registered Patients")
    if patients:
        df = pd.DataFrame(patients)
        cols = [x for x in ["patient_id", "name", "age", "phone_number", "created_at"] if x in df.columns]
        st.dataframe(df[cols].tail(10), use_container_width=True, hide_index=True)
    else:
        st.info("No patients have been registered yet.")


# =========================================================
# PATIENT REGISTRATION + SLIP
# =========================================================
def patient_registration_page():
    page_heading("📝 Patient Registration", "Enter patient details to create a new patient record.")
    with st.form("patient_registration_form", clear_on_submit=False):
        st.subheader("Personal Information")
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("Patient Name", placeholder="Enter full name")
            age = st.number_input("Age", min_value=0, max_value=120, value=None, placeholder="Age in years")
            phone = st.text_input("Phone Number", placeholder="Enter contact number")
        with c2:
            address = st.text_area("Address", placeholder="Enter residential address")
            guardian = st.text_input("Guardian Name", placeholder="Enter guardian name")
            guardian_phone = st.text_input("Guardian Phone Number", placeholder="Enter guardian contact number")
        submitted = st.form_submit_button("Register Patient", use_container_width=True)

    if submitted:
        if not name.strip():
            st.error("Please enter the patient name.")
        elif age is None:
            st.error("Please enter the patient's age.")
        else:
            payload = {
                "name": name.strip(),
                "age": int(age),
                "address": address.strip() or None,
                "phone_number": phone.strip() or None,
                "guardian_name": guardian.strip() or None,
                "guardian_number": guardian_phone.strip() or None
            }
            result, error = api_request("POST", "/patients/", payload)
            if error:
                st.error(f"Registration failed: {error}")
            else:
                patient_id = result.get("patient_id")
                st.session_state.registered_patient_id = patient_id
                st.success(f"Patient registered successfully. Patient ID: {patient_id}")
                st.json(result)

    patient_id = st.session_state.get("registered_patient_id")

    if patient_id:
        st.divider()
        st.subheader("Registration Slip")
        st.write(f"Registration completed for Patient ID: **{patient_id}**")

        if st.button("⬇️ Download Registration Slip (PDF)", use_container_width=True):
            pdf = download_pdf(f"/patients/{patient_id}/registration-slip")

            if pdf:
                st.download_button(
                    "Save Registration Slip",
                    data=pdf,
                    file_name=f"patient_{patient_id}_registration_slip.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    key=f"registration_slip_{patient_id}"
                )


# =========================================================
# CKD PREDICTION
# =========================================================
def prediction_page():
    page_heading("🧪 CKD Prediction", "Select a registered patient and enter clinical measurements from laboratory reports.")
    patients, error = get_patients()
    if error:
        st.error(error)
        return
    if not isinstance(patients, list) or not patients:
        st.warning("Register a patient before generating a prediction.")
        return

    patient_options = {f"{p['patient_id']} - {p['name']}": p["patient_id"] for p in patients}
    with st.form("prediction_form"):
        st.subheader("Patient Selection")
        selected_patient = st.selectbox("Select Patient", list(patient_options), index=None, placeholder="Choose a patient")
        st.divider()
        st.subheader("Numeric Clinical Features")
        st.caption("Enter values from the patient's laboratory report; use the units indicated.")
        c1, c2 = st.columns(2)
        with c1:
            age = st.number_input("Age", min_value=0.0, max_value=120.0, value=None, step=1.0)
            bp = st.number_input("Blood Pressure (bp) · mmHg", min_value=0.0, max_value=300.0, value=None)
            sg = st.selectbox("Specific Gravity (sg)", [1.005, 1.010, 1.015, 1.020, 1.025], index=None, placeholder="Select value")
            al = st.selectbox("Albumin (al)", [0, 1, 2, 3, 4, 5], index=None, placeholder="Select level")
            su = st.selectbox("Sugar (su)", [0, 1, 2, 3, 4, 5], index=None, placeholder="Select level")
            bgr = st.number_input("Random Blood Glucose (bgr) · mg/dL", min_value=0.0, max_value=1000.0, value=None)
            bu = st.number_input("Blood Urea (bu) · mg/dL", min_value=0.0, max_value=500.0, value=None)
        with c2:
            sc = st.number_input("Serum Creatinine (sc) · mg/dL", min_value=0.0, max_value=50.0, value=None)
            sod = st.number_input("Sodium (sod) · mEq/L", min_value=0.0, max_value=250.0, value=None)
            pot = st.number_input("Potassium (pot) · mEq/L", min_value=0.0, max_value=30.0, value=None)
            hemo = st.number_input("Hemoglobin (hemo) · g/dL", min_value=0.0, max_value=30.0, value=None)
            pcv = st.number_input("Packed Cell Volume (pcv)", min_value=0.0, max_value=100.0, value=None)
            wbcc = st.number_input("White Blood Cell Count (wbcc)", min_value=0.0, max_value=100000.0, value=None)
            rbcc = st.number_input("Red Blood Cell Count (rbcc)", min_value=0.0, max_value=15.0, value=None)

        st.divider()
        st.subheader("Categorical Clinical Features")
        c1, c2 = st.columns(2)
        with c1:
            rbc = st.selectbox("Red Blood Cells (rbc)", ["normal", "abnormal"], index=None)
            pc = st.selectbox("Pus Cell (pc)", ["normal", "abnormal"], index=None)
            pcc = st.selectbox("Pus Cell Clumps (pcc)", ["notpresent", "present"], index=None)
            ba = st.selectbox("Bacteria (ba)", ["notpresent", "present"], index=None)
            htn = st.selectbox("Hypertension (htn)", ["no", "yes"], index=None)
        with c2:
            dm = st.selectbox("Diabetes Mellitus (dm)", ["no", "yes"], index=None)
            cad = st.selectbox("Coronary Artery Disease (cad)", ["no", "yes"], index=None)
            appet = st.selectbox("Appetite (appet)", ["good", "poor"], index=None)
            pe = st.selectbox("Pedal Edema (pe)", ["no", "yes"], index=None)
            ane = st.selectbox("Anemia (ane)", ["no", "yes"], index=None)

        submitted = st.form_submit_button("Generate CKD Prediction", use_container_width=True)

    if submitted:
        numeric = {
            "age": age, "bp": bp, "sg": sg, "al": al, "su": su, "bgr": bgr, "bu": bu,
            "sc": sc, "sod": sod, "pot": pot, "hemo": hemo, "pcv": pcv, "wbcc": wbcc, "rbcc": rbcc
        }
        categorical = {
            "rbc": rbc, "pc": pc, "pcc": pcc, "ba": ba, "htn": htn,
            "dm": dm, "cad": cad, "appet": appet, "pe": pe, "ane": ane
        }
        missing = [k for k, v in {**numeric, **categorical}.items() if v is None]
        if selected_patient is None:
            st.error("Please select a patient.")
        elif missing:
            st.error("Complete all clinical fields: " + ", ".join(missing))
        else:
            payload = {"patient_id": patient_options[selected_patient], **numeric, **categorical}
            result, error = api_request("POST", "/predictions/", payload)
            if error:
                st.error(f"Prediction failed: {error}")
            else:
                st.session_state.last_prediction = result
                st.success("Prediction generated and saved successfully.")
                st.subheader("Prediction Result")
                prediction = result.get("prediction", "Not available")
                if prediction == "CKD":
                    st.error(f"Model Prediction: {prediction}")
                else:
                    st.success(f"Model Prediction: {prediction}")
                st.metric("Prediction Confidence", f"{float(result.get('confidence') or 0):.2f}%")
                st.json(result)
                st.warning("This model output is a decision-support result, not a medical diagnosis. A qualified clinician must interpret the findings.")


# =========================================================
# PATIENT MANAGEMENT + REPORT DOWNLOAD
# =========================================================
def patient_management_page():
    page_heading("👥 Patient Management", "Search patient records, update details, review prediction history and download reports.")
    patients, error = get_patients()
    if error:
        st.error(error)
        return
    if not isinstance(patients, list) or not patients:
        st.info("No patient records are available.")
        return

    st.subheader("Registered Patients")
    show_table(patients)
    patient_options = {f"{p['patient_id']} - {p['name']}": p["patient_id"] for p in patients}
    selected = st.selectbox("Select a patient to manage", list(patient_options), index=None)
    if selected is None:
        return

    patient_id = patient_options[selected]
    patient, error = get_patient(patient_id)
    if error:
        st.error(error)
        return

    st.divider()
    st.subheader("Patient Details")
    st.json(patient)

    c1, c2 = st.columns(2)
    with c1:
        if st.button("⬇️ Download Registration Slip", use_container_width=True):
            pdf = download_pdf(f"/patients/{patient_id}/registration-slip")
            if pdf:
                st.download_button("Save Registration Slip PDF", pdf, f"patient_{patient_id}_registration_slip.pdf", "application/pdf", key=f"slip_{patient_id}")
    with c2:
        if st.button("⬇️ Generate Patient Medical Report", use_container_width=True):
            pdf = download_pdf(f"/patients/{patient_id}/report")
            if pdf:
                st.download_button("Save Patient Report PDF", pdf, f"patient_{patient_id}_medical_report.pdf", "application/pdf", key=f"report_{patient_id}")

    with st.expander("✏️ Update Patient Details"):
        with st.form(f"update_patient_{patient_id}"):
            a, b = st.columns(2)
            with a:
                new_name = st.text_input("Patient Name", value=patient.get("name") or "")
                current_age = patient.get("age")
                new_age = st.number_input("Age", min_value=0, max_value=120, value=int(current_age) if current_age is not None else 0)
                new_phone = st.text_input("Phone Number", value=patient.get("phone_number") or "")
            with b:
                new_address = st.text_area("Address", value=patient.get("address") or "")
                new_guardian = st.text_input("Guardian Name", value=patient.get("guardian_name") or "")
                new_guardian_phone = st.text_input("Guardian Phone Number", value=patient.get("guardian_number") or "")
            update = st.form_submit_button("Save Patient Changes", use_container_width=True)
        if update:
            if not new_name.strip():
                st.error("Patient name cannot be empty.")
            else:
                payload = {
                    "name": new_name.strip(), "age": int(new_age),
                    "address": new_address.strip() or None,
                    "phone_number": new_phone.strip() or None,
                    "guardian_name": new_guardian.strip() or None,
                    "guardian_number": new_guardian_phone.strip() or None
                }
                result, err = api_request("PUT", f"/patients/{patient_id}", payload)
                if err:
                    st.error(err)
                else:
                    st.success("Patient details updated.")
                    st.rerun()

    with st.expander("📋 Prediction History"):
        history, err = get_patient_predictions(patient_id)
        if err:
            st.error(err)
        else:
            show_table(history, "No prediction history is available.")

    with st.expander("🗑️ Delete Patient"):
        st.warning("Deletion may be blocked if prediction history exists. This action cannot be undone.")
        confirm = st.checkbox("I confirm that I want to delete this patient.", key=f"confirm_delete_{patient_id}")
        if st.button("Delete Patient Record", key=f"delete_{patient_id}", use_container_width=True):
            if not confirm:
                st.error("Confirm deletion first.")
            else:
                result, err = api_request("DELETE", f"/patients/{patient_id}")
                if err:
                    st.error(err)
                else:
                    st.success("Patient deleted.")
                    st.rerun()


# =========================================================
# VERIFIED RESULTS
# =========================================================
def verified_results_page():
    page_heading("✅ Verified Results", "Review prediction records and record the clinician-confirmed result.")
    records, error = api_request("GET", "/predictions/")
    if error:
        st.error(error)
        return
    if not isinstance(records, list) or not records:
        st.info("No prediction records are available.")
        return

    pending = [r for r in records if not r.get("actual_result")]
    verified, ver_error = api_request("GET", "/verified-results/")
    if ver_error:
        st.error(ver_error)
        verified = []
    c1, c2 = st.columns(2)
    c1.metric("Pending Verification", len(pending))
    c2.metric("Verified Records", len(verified) if isinstance(verified, list) else 0)

    st.subheader("All Prediction Records")
    display = [{k: r.get(k) for k in [
        "record_id", "patient_id", "prediction", "confidence", "actual_result",
        "verified_by", "verified_at", "visit_datetime"
    ]} for r in records]
    show_table(display)

    st.divider()
    st.subheader("Verify a Prediction")
    options = {
        f"Record {r.get('record_id')} · Patient {r.get('patient_id')} · Model: {r.get('prediction')}": r
        for r in records
    }
    selected = st.selectbox("Select prediction record", list(options), index=None)
    if selected:
        record = options[selected]
        st.write(f"**Model prediction:** {record.get('prediction')}")
        st.write(f"**Confidence:** {record.get('confidence')}%")
        with st.form(f"verify_form_{record.get('record_id')}"):
            actual = st.selectbox("Clinician-confirmed result", ["CKD", "Not CKD"])
            confirm = st.checkbox("I confirm this result is based on clinical assessment.")
            submitted = st.form_submit_button("Save Verified Result", use_container_width=True)
        if submitted:
            if not confirm:
                st.error("Please confirm before saving the verified result.")
            else:
                result, err = api_request(
                    "PUT", f"/predictions/{record.get('record_id')}/verify",
                    {"actual_result": actual}
                )
                if err:
                    st.error(f"Verification failed: {err}")
                else:
                    st.success("Verified result saved successfully.")
                    st.json(result)
                    st.rerun()

    st.divider()
    st.subheader("Verified Results")
    show_table(verified, "No verified results have been recorded.")


# =========================================================
# ADMIN MANAGEMENT
# =========================================================
def admin_management_page():
    page_heading(
        "🛡️ Admin Management",
        "Create administrator accounts and manage account access."
    )

    current_admin = st.session_state.get("admin") or {}

    if current_admin.get("role") != "super_admin":
        st.error("Only the Super Admin can access administrator management.")
        return

    st.info(
        "Only the Super Admin can create, activate or deactivate administrator accounts."
    )

    with st.expander("➕ Create Administrator", expanded=True):
        with st.form("create_admin_form"):
            name = st.text_input("Administrator Name")
            email = st.text_input("Email Address")
            phone = st.text_input("Phone Number")
            password = st.text_input("Temporary Password", type="password")
            role = st.selectbox("Role", ["admin", "super_admin"])

            submitted = st.form_submit_button(
                "Create Administrator",
                use_container_width=True
            )

        if submitted:
            if not name.strip() or not email.strip() or not password:
                st.error("Name, email and password are required.")
            else:
                payload = {
                    "admin_name": name.strip(),
                    "email": email.strip(),
                    "phone_number": phone.strip() or None,
                    "password": password,
                    "role": role
                }

                result, error = api_request(
                    "POST",
                    "/admins/",
                    payload
                )

                if error:
                    st.error(f"Could not create administrator: {error}")
                else:
                    st.success("Administrator created successfully.")
                    st.rerun()

    st.divider()
    st.subheader("Administrator Accounts")

    admins, error = api_request("GET", "/admins/")

    if error:
        st.error(error)
        return

    if not isinstance(admins, list) or not admins:
        st.info("No administrator accounts found.")
        return

    show_table(admins)

    st.divider()
    st.subheader("Manage Account Access")

    admin_options = {
        f"{item['admin_id']} - {item['admin_name']} ({item['email']})": item
        for item in admins
        if item["admin_id"] != current_admin.get("admin_id")
    }

    if not admin_options:
        st.info("There are no other administrator accounts to manage.")
        return

    selected = st.selectbox(
        "Select Administrator",
        list(admin_options.keys()),
        index=None,
        placeholder="Choose an administrator"
    )

    if selected:
        target = admin_options[selected]

        st.write(f"**Administrator:** {target['admin_name']}")
        st.write(f"**Email:** {target['email']}")
        st.write(f"**Role:** {target['role']}")

        if target["is_active"]:
            st.success("Account Status: Active")
            action_label = "Deactivate Account"
            new_status = False
        else:
            st.warning("Account Status: Inactive")
            action_label = "Activate Account"
            new_status = True

        if st.button(
            action_label,
            key=f"admin_status_{target['admin_id']}",
            use_container_width=True
        ):
            result, error = api_request(
                "PUT",
                f"/admins/{target['admin_id']}/status",
                {"is_active": new_status}
            )

            if error:
                st.error(error)
            else:
                st.success(result.get("message", "Account status updated."))
                st.rerun()

# =========================================================
# AUDIT LOGS
# =========================================================
def audit_logs_page():
    page_heading("📚 Audit Logs", "Track administrator actions and login activity.")

    def format_ist(df, column):
        if column in df.columns:
            timestamps = pd.to_datetime(df[column], errors="coerce", utc=True)
            df[column] = timestamps.dt.tz_convert(
                "Asia/Kolkata"
            ).dt.strftime("%d-%m-%Y %I:%M:%S %p")
        return df

    tab1, tab2 = st.tabs(["Activity Logs", "Admin Login Logs"])

    with tab1:
        logs, error = api_request("GET", "/activity-logs/")

        if error:
            st.error(f"Could not load activity logs: {error}")
        elif isinstance(logs, list) and logs:
            df = pd.DataFrame(logs)
            df = format_ist(df, "action_time")
            show_table(df)
        else:
            st.info("No activity logs found.")

    with tab2:
        logs, error = api_request("GET", "/admin-login-logs/")

        if error:
            st.error(f"Could not load administrator login logs: {error}")
        elif isinstance(logs, list) and logs:
            df = pd.DataFrame(logs)
            df = format_ist(df, "login_time")
            show_table(df)
        else:
            st.info("No administrator login logs found.")

# =========================================================
# FOOTER / MAIN ROUTER
# =========================================================
def application_footer():
    st.markdown("""
    <div class="footer">
        CKD Patient Management System · Clinical decision-support application ·
        Not a substitute for professional medical diagnosis
    </div>
    """, unsafe_allow_html=True)


if not st.session_state.get("access_token"):
    login_page()
else:
    # Validate token and retrieve current admin once per Streamlit session.
    if not st.session_state.get("admin"):
        admin, auth_error = api_request("GET", "/auth/me")
        if auth_error:
            st.session_state.access_token = None
            st.session_state.admin = None
            st.warning("Your login session has expired. Please sign in again.")
            st.rerun()
        st.session_state.admin = admin

    application_header()
    page = st.session_state.page

    if page == "Home":
        home_page()
    elif page == "Dashboard":
        dashboard_page()
    elif page == "Patient Registration":
        patient_registration_page()
    elif page == "CKD Prediction":
        prediction_page()
    elif page == "Patient Management":
        patient_management_page()
    elif page == "Verified Results":
        verified_results_page()
    elif page == "Admin Management":
        admin_management_page()
    elif page == "Audit Logs":
        audit_logs_page()
    else:
        st.session_state.page = "Home"
        st.rerun()

    application_footer()
