import streamlit as st
import google.generativeai as genai
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import time

# --- CONFIGURATION ---
st.set_page_config(page_title="Content Repurposer AI", page_icon="✨", layout="centered")

# --- DATABASE CONNECTION (The "Entity" Connection) ---
def connect_to_sheet():
    """
    Connects to Google Sheets using the secure credentials you saved in secrets.toml.
    """
    try:
        # 1. Define the scope (permissions)
        scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
        
        # 2. Load the credentials from .streamlit/secrets.toml
        # This matches the [gcp_service_account] header in your secrets file
        if "gcp_service_account" not in st.secrets:
            st.error("Secrets not found! Make sure .streamlit/secrets.toml exists.")
            return None

        creds_dict = st.secrets["gcp_service_account"]
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
        
        # 3. Authorize and Open
        client = gspread.authorize(creds)
        
        # IMPORTANT: Make sure your actual Google Sheet is named 'app_database'
        # And the tab is named 'licenses'
        sheet = client.open("app_database").worksheet("licenses")
        return sheet
        
    except Exception as e:
        st.error(f"⚠️ Database Connection Error: {e}")
        return None

def check_premium_access(user_key):
    """
    Checks if the user_key exists in the 'key_code' column of the Google Sheet.
    """
    # Safety: Remove spaces (e.g. " PRO-TEST-1 " -> "PRO-TEST-1")
    clean_key = user_key.strip()
    
    sheet = connect_to_sheet()
    if not sheet:
        return False # Fail safe if DB is down

    try:
        # Search for the key in the sheet
        cell = sheet.find(clean_key)
        
        if cell:
            # If found, check the status (Column 2)
            # cell.row gives us the row index, we look at col 2 for 'status'
            status = sheet.cell(cell.row, 2).value
            if status == "active":
                return True
            else:
                return False
        else:
            return False # Key not found

    except Exception as e:
        # Usually happens if the key format is weird or sheet is empty
        return False

# --- AI LOGIC (The "Control" Layer) ---
def generate_content(api_key, text_input, format_type):
    if not api_key:
        return "Error: Please enter a Google API Key."
    
    genai.configure(api_key=api_key)
    
    # UPDATED: Using the latest Gemini 2.5 Flash model
    model = genai.GenerativeModel('gemini-2.5-flash')

    if format_type == "LinkedIn Carousel":
        sys_prompt = "You are a LinkedIn Ghostwriter. Convert input to a 5-slide carousel. No hashtags."
    else:
        sys_prompt = "You are a Twitter expert. Convert input to a viral thread (no hashtags)."
    
    try:
        response = model.generate_content(f"{sys_prompt}\n\nINPUT: {text_input}")
        return response.text
    except Exception as e:
        return f"Error: {e}"

# --- UI (The "Boundary" Layer) ---
def main():
    st.title("✨ Content Repurposer Pro")
    st.markdown("Turn messy notes into viral social media posts.")

    # Sidebar
    with st.sidebar:
        st.header("⚙️ Settings")
        
        # Try to get API key from secrets, otherwise ask user
        if "GEMINI_KEY" in st.secrets:
            api_key = st.secrets["GEMINI_KEY"]
        else:
            api_key = st.text_input("Google API Key", type="password")
        
        st.divider()
        st.subheader("💎 Pro Access")
        license_key = st.text_input("Enter License Key")
        
        # CALL THE DATABASE CHECK
        if license_key:
            with st.spinner("Verifying key..."):
                is_premium = check_premium_access(license_key)
        else:
            is_premium = False

        if is_premium:
            st.success("✅ Pro Plan Active!")
        elif license_key:
            st.error("❌ Invalid Key (Check your Sheet)")
        else:
            st.info("Free Tier: Standard Speed")

    # Main Area
    content_input = st.text_area("Paste your text here:", height=200)
    option = st.radio("Format:", ["LinkedIn Carousel", "Twitter Thread"])
    
    if st.button("Generate 🚀", type="primary"):
        if not content_input:
            st.warning("Please enter text.")
        else:
            if not is_premium:
                st.toast("Free Tier: Waiting 3 seconds...", icon="⏳")
                time.sleep(3) # The "Cost" of being free
            
            result = generate_content(api_key, content_input, option)
            st.markdown("### Draft:")
            st.markdown(result)

if __name__ == "__main__":
    main()
