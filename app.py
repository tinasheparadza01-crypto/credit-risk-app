import streamlit as st
import requests
import pandas as pd
import re

st.set_page_config(page_title="LoanGuard System - Zimbabwe", layout="wide", page_icon="🛡️")

st.title("🛡️ LOAN APPLICATION")
st.write("Credit Scoring using EcoCash & ZESA Data")

# --- SIDEBAR: Applicant Identity & Data ---
with st.sidebar:
    st.header("👤 Applicant Identity")
    col_n1, col_n2 = st.columns(2)
    with col_n1:
        first_name = st.text_input("First Name", placeholder="e.g. Samuel")
    with col_n2:
        surname = st.text_input("Surname", placeholder="e.g. Moyo")
    
    national_id = st.text_input("National ID", placeholder="e.g. 29-1234567-X-29")
    
    st.divider()

    st.header("💰 Loan Details")
    loan_amount = st.number_input("Loan Amount ($)", 100, 5000, 500)
    loan_term = st.selectbox("Loan Term (Months)", [3, 6, 12, 24])
    past_defaults = st.number_input("Past Defaults", 0, 5, 0)

    st.header("📲 Financial Proxies")
    ecocash_avg = st.number_input("Monthly EcoCash Inflow", 0.0, 5000.0, 450.0)
    airtime_freq = st.slider("Airtime Frequency (Times/Month)", 0, 30, 5)
    zesa_lag = st.slider("ZESA Payment Delay (Days)", 0, 30, 2)

# --- EVALUATION LOGIC ---
if st.button("Evaluate Loan application"):
    # Basic Validation
    id_pattern = r"^\d{2}-\d{6,7}-[A-Z]-\d{2}$" # Regex for Zim ID format
    
    if not first_name or not surname:
        st.warning("⚠️ Please enter the applicant's full name.")
    elif not re.match(id_pattern, national_id.upper()):
        st.error("❌ Invalid National ID format. Please use 00-0000000-X-00")
    else:
        # 1. Calculate the Feature locally for the report
        monthly_payment = loan_amount / loan_term if loan_term > 0 else 0
        cashflow_ratio = ecocash_avg / (monthly_payment + 1)

        # 2. Build the Payload (Data to send to API)
        payload = {
            "loan_amount": float(loan_amount),
            "loan_term": int(loan_term),
            "past_defaults": int(past_defaults),
            "ecocash_avg": float(ecocash_avg),
            "airtime_freq": int(airtime_freq),
            "zesa_lag": int(zesa_lag),
            "zesa_avg": 20.0,
            "cashflow_ratio": float(cashflow_ratio)
        }

        try:
            # 3. Call the FastAPI Backend
            response = requests.post("http://127.0.0.1:8000/predict", json=payload)
            
            if response.status_code == 200:
                result = response.json()
                risk = result["risk_score"]
                decision = result["decision"]

                # 4. Success UI
                st.subheader(f"Analysis for: {first_name.upper()} {surname.upper()} ({national_id.upper()})")
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Risk Score", f"{risk*100:.1f}%")
                    if risk < 0.3: st.success("LOW RISK 🟢")
                    elif risk < 0.6: st.warning("MEDIUM RISK 🟡")
                    else: st.error("HIGH RISK 🔴")

                with col2:
                    st.metric("Cashflow Ratio", f"{cashflow_ratio:.2f}x")
                    if decision == "APPROVE":
                        st.balloons()
                        st.success("✅ APPROVED")
                    else:
                        st.error("❌ REJECTED")
                
                with col3:
                    st.metric("Monthly Installment", f"${monthly_payment:.2f}")

                st.divider()

                # 5. Explanation & Data Table
                st.subheader("Model Insights")
                st.info(f"**Reasoning:** {result['explanation']}")

                # Prepare Data for Download/Table (Add Personal Info back in)
                full_report_data = payload.copy()
                full_report_data["name"] = f"{first_name} {surname}"
                full_report_data["id_number"] = national_id
                full_report_data["decision"] = decision

                df = pd.DataFrame([full_report_data])
                st.write("### Application Summary")
                st.table(df)

                st.download_button(
                    label="Download Full Applicant Report",
                    data=df.to_csv(index=False),
                    file_name=f"Loan_{surname}_{national_id}.csv",
                    mime="text/csv"
                )
            else:
                st.error("API Error: Backend returned an invalid response.")

        except Exception as e:
            st.error("⚠️ Backend API is not running. Please start your FastAPI server.")