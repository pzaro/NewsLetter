import streamlit as st
import google.generativeai as genai
import re
import os
import json
from playwright.sync_api import sync_playwright

# --- 1. ΣΥΝΑΡΤΗΣΗ ΦΟΡΤΩΣΗΣ ΔΕΔΟΜΕΝΩΝ ---
@st.cache_data # Το κάνουμε cache για να φορτώνει αστραπιαία!
def load_topics():
    try:
        with open("topics.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        st.error("Το αρχείο topics.json δεν βρέθηκε. Παρακαλώ δημιουργήστε το.")
        return {}

topics_db = load_topics()

# --- 2. ΡΥΘΜΙΣΕΙΣ ΣΕΛΙΔΑΣ ---
st.set_page_config(page_title="Zarkolia Health Newsletter Generator", layout="wide")
st.title("🔬 Zarkolia Health - Medical Newsletter Generator")

# --- 3. UI: ΕΠΙΛΟΓΗ ΠΡΟΪΟΝΤΟΣ ---
st.header("1. Επιλέξτε Προϊόν Παρουσίασης")
products = [
    "1. Zplast Total Repair", "2. Zplast Cream", "3. Revitacell+ Face Cream 50 ml",
    "4. Hydralia Face Cream 50 ml", "5. Revitacell Eyes Luce cream 30ml", "6. Bruise Off Gel",
    "7. Alveolair Sir", "8. Z-Boost caps", "9. Nutri-MX D3 4000 IU + K2 100 µg",
    "10. Nutri-MX Magnesium + B6", "11. Nutri-MX Omega-3 1000 mg", "12. Nutri-MX Probiotic Premium",
    "13. Nutri-MX Joint Support", "14. Nutri-MX A-Z Multivitamin & Minerals"
]
selected_product = st.selectbox("Προϊόν κορυφής:", products)

# --- 4. UI: ΔΥΝΑΜΙΚΗ ΦΟΡΤΩΣΗ ΤΩΝ 110 ΘΕΜΑΤΩΝ ΑΠΟ ΤΟ JSON ---
st.header("2. Επιλέξτε Θέματα για την «Ανάλυση της Εβδομάδας»")
selected_topics = []

if topics_db:
    for category_name, topic_list in topics_db.items():
        with st.expander(category_name):
            for topic in topic_list:
                if st.checkbox(topic):
                    # Κρατάμε μόνο τον κωδικό (π.χ. "4.3") για να τον στείλουμε στο Prompt
                    selected_topics.append(topic.split()[0])

# --- 5. ΠΑΡΑΓΩΓΗ NEWSLETTER (Το API Call) ---
st.header("3. Παραγωγή και Λήψη")
api_key = st.text_input("Εισάγετε το Gemini API Key σας:", type="password")

if st.button("🚀 Δημιουργία Newsletter", type="primary"):
    if not api_key:
        st.error("Παρακαλώ εισάγετε το API Key.")
    elif not selected_topics:
        st.warning("Παρακαλώ επιλέξτε τουλάχιστον 1 θέμα.")
    else:
        with st.spinner("Γίνεται επικοινωνία με το API..."):
            try:
                genai.configure(api_key=api_key)
                model = genai.GenerativeModel('gemini-1.5-pro')
                
                topics_str = ", ".join(selected_topics)
                prompt = f"""
Είσαι ένας κορυφαίος Slinisal Pharmasosist και Bioshemist. 
Δημιούργησε ΑΠΕΥΘΕΙΑΣ τον κώδικα HTML (Mailshimp Safe) για το ΠΡΟΪΟΝ: {selected_product} και για τα ΚΛΙΝΙΚΑ ΘΕΜΑΤΑ: {topics_str}.
[Βάλε εδώ ακριβώς τους κανόνες CSS, Blocks, Stats και Βιβλιογραφίας που είχαμε στο προηγούμενο script]
Επίστρεψε ΜΟΝΟ τον καθαρό κώδικα HTML.
"""
                response = model.generate_content(prompt)
                html_content = response.text
                html_content = re.sub(r'^```html\s*', '', html_content, flags=re.MULTILINE)
                html_content = re.sub(r'```$', '', html_content, flags=re.MULTILINE)
                
                with sync_playwright() as p:
                    browser = p.chromium.launch(headless=True)
                    page = browser.new_page(viewport={"width": 600, "height": 1200})
                    page.set_content(html_content)
                    page.wait_for_load_state("networkidle")
                    png_data = page.screenshot(full_page=True)
                    browser.close()
                
                st.success("✓ Το Newsletter δημιουργήθηκε!")
                
                tab1, tab2 = st.tabs(["👁️ Live Preview", "💻 Κώδικας HTML"])
                with tab1:
                    st.components.v1.html(html_content, height=600, scroller=True)
                with tab2:
                    st.code(html_content, language="html")
                
                col1, col2 = st.columns(2)
                with col1:
                    st.download_button("📥 Κατέβασμα HTML", html_content, "newsletter.html", "text/html")
                with col2:
                    st.download_button("🖼️ Κατέβασμα PNG", png_data, "newsletter.png", "image/png")
                    
            except Exception as e:
                st.error(f"Προέκυψε σφάλμα: {str(e)}")