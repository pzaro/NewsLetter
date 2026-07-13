import streamlit as st
import google.generativeai as genai
import re
import json
from playwright.sync_api import sync_playwright

# =====================================================================
# Zarkolia Health - Medical Newsletter Generator
# =====================================================================

# --- 1. ΦΟΡΤΩΣΗ ΔΕΔΟΜΕΝΩΝ (topics.json) ---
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

# --- 3. SIDEBAR: API KEY & ΜΟΝΤΕΛΟ ---
st.sidebar.header("⚙️ Ρυθμίσεις API")

api_key = st.sidebar.text_input("Gemini API Key:", type="password")

# Ενεργά μοντέλα (Ιούλιος 2026).
# ΠΡΟΣΟΧΗ: τα gemini-pro / gemini-1.5-* / gemini-2.0-* έχουν τερματιστεί και δίνουν 404.
DEFAULT_MODELS = [
    "gemini-flash-latest",      # alias -> πάντα στο τρέχον Flash (προτεινόμενο)
    "gemini-3.5-flash",         # GA Flash
    "gemini-3.1-pro-preview",   # Pro - βαθύτερη ανάλυση, πιο αργό/ακριβό
    "gemini-3.1-flash-lite",    # οικονομικό
]


@st.cache_data(show_spinner=False)
def fetch_available_models(key: str):
    """Ρωτάει το API ποια μοντέλα υποστηρίζουν generateContent για ΑΥΤΟ το key."""
    genai.configure(api_key=key)
    return [
        m.name.replace("models/", "")
        for m in genai.list_models()
        if "generateContent" in m.supported_generation_methods
    ]


model_options = DEFAULT_MODELS

if api_key and st.sidebar.button("🔍 Έλεγχος διαθέσιμων μοντέλων"):
    try:
        live_models = fetch_available_models(api_key)
        if live_models:
            st.session_state["live_models"] = live_models
            st.sidebar.success(f"Βρέθηκαν {len(live_models)} μοντέλα.")
        else:
            st.sidebar.warning("Δεν επιστράφηκαν μοντέλα για αυτό το key.")
    except Exception as e:
        st.sidebar.error(f"Αποτυχία ελέγχου: {e}")

if "live_models" in st.session_state:
    model_options = st.session_state["live_models"]

selected_model = st.sidebar.selectbox("Μοντέλο Gemini:", model_options)

st.sidebar.caption(
    "Αν δεις σφάλμα 404, πάτησε «Έλεγχος διαθέσιμων μοντέλων» "
    "και διάλεξε ένα από τη λίστα που επιστρέφει το API σου."
)

# --- 4. ΕΠΙΛΟΓΗ ΠΡΟΪΟΝΤΟΣ ---
st.header("1. Επιλέξτε Προϊόν Παρουσίασης")
products = [
    "1. Zplast Total Repair",
    "2. Zplast Cream",
    "3. Revitacell+ Face Cream 50 ml",
    "4. Hydralia Face Cream 50 ml",
    "5. Revitacell Eyes Luce cream 30ml",
    "6. Bruise Off Gel",
    "7. Alveolair Sir",
    "8. Z-Boost caps",
    "9. Nutri-MX D3 4000 IU + K2 100 µg",
    "10. Nutri-MX Magnesium + B6",
    "11. Nutri-MX Omega-3 1000 mg",
    "12. Nutri-MX Probiotic Premium",
    "13. Nutri-MX Joint Support",
    "14. Nutri-MX A-Z Multivitamin & Minerals",
]
selected_product = st.selectbox("Προϊόν κορυφής:", products)

# --- 5. ΕΠΙΛΟΓΗ ΘΕΜΑΤΩΝ ---
st.header("2. Επιλέξτε Θέματα για την «Ανάλυση της Εβδομάδας»")
selected_topics = []

if topics_db:
    for category_name, topic_list in topics_db.items():
        with st.expander(category_name):
            for topic in topic_list:
                # μοναδικό key ανά checkbox για αποφυγή συγκρούσεων
                if st.checkbox(topic, key=f"{category_name}|{topic}"):
                    selected_topics.append(topic.split()[0])  # κρατάμε τον κωδικό (π.χ. "4.3")
else:
    st.warning("Δεν φορτώθηκαν θέματα. Ελέγξτε το αρχείο topics.json.")

if selected_topics:
    st.info(f"Επιλεγμένα θέματα: {', '.join(selected_topics)}")


# --- 6. ΤΟ MASTER PROMPT ---
def build_prompt(product: str, topics_str: str) -> str:
    return f"""
Είσαι ένας κορυφαίος Clinical Pharmacist και Biochemist, εξειδικευμένος στο Medical Marketing και το Scientific Copywriting.
Ο στόχος σου είναι να δημιουργήσεις ένα άκρως επιστημονικό newsletter σε μορφή κώδικα HTML (συμβατό με Mailchimp), το οποίο απευθύνεται σε γιατρούς ως συνάδελφος προς συνάδελφο.

Δημιούργησε ΑΠΕΥΘΕΙΑΣ τον κώδικα HTML για το ΠΡΟΪΟΝ: {product} και για τα ΚΛΙΝΙΚΑ ΘΕΜΑΤΑ: {topics_str}.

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


def clean_html(raw: str) -> str:
    """Αφαιρεί markdown code fences αν το μοντέλο τα επιστρέψει."""
    cleaned = re.sub(r"^\s*```(?:html)?\s*", "", raw.strip())
    cleaned = re.sub(r"\s*```\s*$", "", cleaned)
    return cleaned.strip()


def render_png(html: str) -> bytes:
    """Παράγει full-page screenshot του newsletter μέσω Playwright."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 600, "height": 1200})
        page.set_content(html, wait_until="networkidle")
        png = page.screenshot(full_page=True)
        browser.close()
    return png


# --- 7. ΠΑΡΑΓΩΓΗ ---
st.header("3. Παραγωγή και Λήψη")

if st.button("🚀 Δημιουργία Newsletter", type="primary"):
    if not api_key:
        st.error("Παρακαλώ εισάγετε το API Key στο πλαϊνό μενού.")
    elif not selected_topics:
        st.warning("Παρακαλώ επιλέξτε τουλάχιστον 1 θέμα.")
    else:
        html_content = None

        # Βήμα 1: κλήση στο Gemini
        with st.spinner(f"Επικοινωνία με το μοντέλο ({selected_model})..."):
            try:
                genai.configure(api_key=api_key)
                model = genai.GenerativeModel(selected_model)
                topics_str = ", ".join(selected_topics)
                response = model.generate_content(build_prompt(selected_product, topics_str))
                html_content = clean_html(response.text)
            except Exception as e:
                msg = str(e)
                st.error(f"Σφάλμα στην κλήση του API: {msg}")
                if "404" in msg or "not found" in msg.lower():
                    st.info(
                        "💡 Το μοντέλο δεν υπάρχει ή δεν υποστηρίζεται από το key σου. "
                        "Πάτησε «🔍 Έλεγχος διαθέσιμων μοντέλων» στο πλαϊνό μενού "
                        "και διάλεξε ένα από τη λίστα που επιστρέφει το API."
                    )
                elif "API_KEY" in msg or "PERMISSION" in msg.upper():
                    st.info("💡 Έλεγξε ότι το API Key είναι σωστό και ενεργό.")

        # Βήμα 2: εμφάνιση + PNG (μόνο αν πήραμε HTML)
        if html_content:
            st.success("✓ Το Newsletter δημιουργήθηκε επιτυχώς!")

            tab1, tab2 = st.tabs(["👁️ Live Preview", "💻 Κώδικας HTML"])
            with tab1:
                st.components.v1.html(html_content, height=800, scrolling=True)
            with tab2:
                st.code(html_content, language="html")

            col1, col2 = st.columns(2)
            with col1:
                st.download_button(
                    label="📥 Κατέβασμα HTML",
                    data=html_content,
                    file_name="newsletter.html",
                    mime="text/html",
                )

            # Το PNG είναι "best effort" - αν λείπει ο Chromium, δεν χαλάει το HTML
            with col2:
                try:
                    with st.spinner("Παραγωγή PNG..."):
                        png_data = render_png(html_content)
                    st.download_button(
                        label="🖼️ Κατέβασμα PNG",
                        data=png_data,
                        file_name="newsletter.png",
                        mime="image/png",
                    )
                except Exception as e:
                    st.warning(
                        "Το PNG δεν παρήχθη (το HTML είναι διαθέσιμο κανονικά).\n\n"
                        f"Λόγος: {e}\n\n"
                        "💡 Τρέξε `playwright install chromium` στο περιβάλλον σου."
                    )