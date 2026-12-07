"""P4 : interface Streamlit de démonstration (3 onglets).

Lancer : streamlit run frontend/app.py
"""

import streamlit as st

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="biotrust-multimodal", layout="centered")
st.title("Contrôle d'accès biométrique — laboratoire")

onglet_enrolement, onglet_acces, onglet_audit = st.tabs(["Enrôlement", "Accès", "Audit"])

with onglet_enrolement:
    st.info("À implémenter : photo + enregistrement vocal -> POST /enroll")

with onglet_acces:
    st.info("À implémenter : POST /challenge puis POST /verify")

with onglet_audit:
    st.info("À implémenter : GET /logs (rôle auditeur)")
