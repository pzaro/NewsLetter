import streamlit as st
import google.generativeai as genai
import re
import os
import json
from playwright.sync_api import sync_playwright

# --- 1. ΣΥΝΑΡΤΗΣΗ ΦΟΡΤΩΣΗΣ ΔΕΔΟΜΕΝΩΝ (ΑΠΟ ΤΟ JSON) ---
@st.cache_data
def load_topics():
    try:
        with open("topics.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        st.error("Το αρχείο topics.json δεν βρέθηκε. Βεβαιωθείτε ότι υπάρχει στον ίδιο φάκελο.")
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

# --- 4. UI: ΔΥΝΑΜΙΚΗ ΦΟΡΤΩΣΗ ΤΩΝ ΘΕΜΑΤΩΝ ΑΠΟ ΤΟ JSON ---
st.header("2. Επιλέξτε Θέματα για την «Ανάλυση της Εβδομάδας»")
selected_topics = []

if topics_db:
    for category_name, topic_list in topics_db.items():
        with st.expander(category_name):
            for topic in topic_list:
                if st.checkbox(topic):
                    # Κρατάμε μόνο τον κωδικό (π.χ. "4.3") για να τον στείλουμε στο Prompt
                    selected_topics.append(topic.split()[0])
else:
    st.warning("Δεν φορτώθηκαν θέματα. Ελέγξτε το αρχείο topics.json.")

# --- 5. ΠΑΡΑΓΩΓΗ NEWSLETTER (Το API Call) ---
st.header("3. Παραγωγή και Λήψη")
api_key = st.text_input("Εισάγετε το Gemini API Key σας:", type="password")

if st.button("🚀 Δημιουργία Newsletter", type="primary"):
    if not api_key:
        st.error("Παρακαλώ εισάγετε το API Key.")
    elif not selected_topics:
        st.warning("Παρακαλώ επιλέξτε τουλάχιστον 1 θέμα.")
    else:
        with st.spinner("Γίνεται επικοινωνία με το API και παραγωγή γραφικών..."):
            try:
                # Ρύθμιση του API
                genai.configure(api_key=api_key)
                
                # Χρήση της έκδοσης -latest για αποφυγή του σφάλματος 404
                model = genai.GenerativeModel('gemini-1.5-pro-latest')
                
                topics_str = ", ".join(selected_topics)
                
                # Το Απόλυτο Master Prompt (ΔΙΟΡΘΩΜΕΝΟ)
                prompt = f"""
Είσαι ένας κορυφαίος Clinical Pharmacist και Biochemist, εξειδικευμένος στο Medical Marketing και το Scientific Copywriting. 
Ο στόχος σου είναι να δημιουργήσεις ένα άκρως επιστημονικό newsletter σε μορφή κώδικα HTML (συμβατό με Mailchimp), το οποίο απευθύνεται σε γιατρούς ως συνάδελφος προς συνάδελφο.

Δημιούργησε ΑΠΕΥΘΕΙΑΣ τον κώδικα HTML για το ΠΡΟΪΟΝ: {selected_product} και για τα ΚΛΙΝΙΚΑ ΘΕΜΑΤΑ: {topics_str}.

Ακολούθησε αυστηρά τις παρακάτω προδιαγραφές δομής και σχεδιασμού:

1. ΑΡΧΙΤΕΚΤΟΝΙΚΗ HTML (Mailchimp Safe):
- Χρησιμοποίησε αποκλειστικά δομές <table>, <tr>, <td> για όλο το layout. Απαγορεύεται αυστηρά το CSS Grid ή Flexbox.
- Max-width: 600px, centered.
- Γραμματοσειρά: 'Helvetica Neue', Helvetica, Arial, sans-serif.
- Φόντο σώματος: #f4f7f6, Φόντο κεντρικού πίνακα: #ffffff.

2. ΙΕΡΑΡΧΙΑ ΓΡΑΜΜΑΤΟΣΕΙΡΩΝ:
- Κεντρικός Τίτλος Προϊόντος (H1): 26px, bold, λευκά γράμματα μέσα σε header με background #004d99.
- Τίτλοι Ενοτήτων (H2): 18px, χρώμα #004d99, με bottom border 2px solid #e6f0fa.
- Κύριο Κείμενο & Λίστες: 14px, χρώμα #333333, line-height 1.5 (ιδανικό για mobile ανάγνωση).
- Βιβλιογραφία & Disclaimer: 11px, χρώμα #666666.

3. ΣΧΕΔΙΑΣΜΟΣ ΕΝΔΕΙΞΕΩΝ (Card / Block Design):
- Απαγορεύονται οι απλές κουκκίδες. Κάθε ένδειξη του προϊόντος πρέπει να μπει σε αυτόνομο πίνακα (width="100%") με απαλό γκρι-μπλε φόντο (#f8fafc), έντονο χρωματιστό αριστερό περιθώριο (left border: 3px solid) και ένα σχετικό emoji στην αριστερή πλευρά (<td>). Τίτλος ένδειξης με <strong>, 14px, #2c3e50.

4. ΜΟΡΙΑΚΗ ΣΥΝΕΡΓΕΙΑ:
- Δώσε μια βαθιά βιοχημική και φαρμακολογική ανάλυση των συστατικών του επιλεγμένου προϊόντος. Εξήγησε τους ακριβείς μηχανισμούς δράσης σε κυτταρικό επίπεδο, αποφεύγοντας γενικόλογα διαφημιστικά σλόγκαν.

5. THE WEEKLY ANALYSIS (Ανάπτυξη Θεμάτων):
- Για κάθε έναν από τους κωδικούς θεμάτων που ζητήθηκαν ({topics_str}), γράψε μια άκρως επιστημονική παράγραφο ανάλυσης.
- Ακριβώς κάτω από την παράγραφο, σχεδίασε ένα Visual Stat Bar (μια οριζόντια μπάρα προόδου χρησιμοποιώντας nested tables/divs). Εξωτερικό φόντο #e9ecef. Εσωτερικό γεμάτο με έντονο ιατρικό χρώμα (π.χ. κόκκινο #e74c3c για κινδύνους/τοξικότητα, πράσινο #27ae60 για επιβίωση). Στα δεξιά της μπάρας γράψε καθαρά τον στατιστικό δείκτη.

6. ΚΑΘΑΡΗ ΒΙΒΛΙΟΓΡΑΦΙΑ:
- Ανέφερε τις μελέτες ως απλό κείμενο (Συγγραφέας, Τίτλος, Περιοδικό ή PMID).
- ΚΡΙΣΙΜΟ: Μην συμπεριλάβεις ΚΑΝΕΝΑΝ ενεργό σύνδεσμο (hyperlink / <a> tag) στη βιβλιογραφία.

Επίστρεψε ΜΟΝΟ τον καθαρό κώδικα HTML, χωρίς επεξηγηματικά κείμενα πριν ή μετά.
"""
                response = model.generate_content(prompt)
                html_content = response.text
                
                # Καθαρισμός markdown fences (αν το μοντέλο επιστρέψει ```html ... ```)
                html_content = re.sub(r'^```html\s*', '', html_content, flags=re.MULTILINE)
                html_content = re.sub(r'```$', '', html_content, flags=re.MULTILINE)
                
                # Παραγωγή PNG μέσω Playwright
                with sync_playwright() as p:
                    browser = p.chromium.launch(headless=True)
                    page = browser.new_page(viewport={"width": 600, "height": 1200})
                    page.set_content(html_content)
                    page.wait_for_load_state("networkidle")
                    png_data = page.screenshot(full_page=True)
                    browser.close()
                
                st.success("✓ Το Newsletter δημιουργήθηκε επιτυχώς!")
                
                # --- 6. ΕΜΦΑΝΙΣΗ ΑΠΟΤΕΛΕΣΜΑΤΩΝ & ΛΗΨΗ ---
                tab1, tab2 = st.tabs(["👁️ Live Preview", "💻 Κώδικας HTML"])
                with tab1:
                    st.components.v1.html(html_content, height=600, scroller=True)
                with tab2:
                    st.code(html_content, language="html")
                
                col1, col2 = st.columns(2)
                with col1:
                    st.download_button(
                        label="📥 Κατέβασμα HTML",
                        data=html_content,
                        file_name="newsletter.html",
                        mime="text/html"
                    )
                with col2:
                    st.download_button(
                        label="🖼️ Κατέβασμα PNG",
                        data=png_data,
                        file_name="newsletter.png",
                        mime="image/png"
                    )
                    
            except Exception as e:
                st.error(f"Προέκυψε σφάλμα: {str(e)}")
                st.info("💡 Tip: Αν το σφάλμα επιμένει, δοκιμάστε να αλλάξετε τη γραμμή `model = genai.GenerativeModel('gemini-1.5-pro-latest')` σε `model = genai.GenerativeModel('gemini-pro')`.")