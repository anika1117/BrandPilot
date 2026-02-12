import streamlit as st
import os
import json
import bcrypt
import requests
import base64
from io import BytesIO
from PIL import Image
from dotenv import load_dotenv
from groq import Groq
import random
from fpdf import FPDF
import datetime

# -----------------------------------------------------------------------------
# 1. CONFIGURATION & SETUP
# -----------------------------------------------------------------------------

# Load environment variables
load_dotenv()

# Constants
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
STABILITY_API_KEY = os.getenv("STABILITY_API_KEY")
DB_FILE = "users.json"

st.set_page_config(
    page_title="BrandPilot",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# -----------------------------------------------------------------------------
# 2. STATE & SESSION MANAGEMENT
# -----------------------------------------------------------------------------

if 'brand_dna' not in st.session_state:
    st.session_state['brand_dna'] = {
        "name": "",
        "industry": "",
        "audience": "",
        "value_prop": "",
        "tone": "",
        "mission": "",
        "vision": "",
        "tagline": "",
        "description": "",
        "colors": []
    }

if 'current_stage' not in st.session_state:
    st.session_state['current_stage'] = 0

if 'current_page' not in st.session_state:
    st.session_state['current_page'] = "Dashboard"

STAGES = [
    "Foundation",
    "Identity",
    "Visual",
    "Strategy",
    "Marketing",
    "Optimize",
    "BuzzAI",
    "Brand Kit"
]

# -----------------------------------------------------------------------------
# 3. CUSTOM CSS AND UI HELPERS
# -----------------------------------------------------------------------------

def inject_custom_css():
    st.markdown("""
    <style>
        /* General Body */
        .stApp {
            background: #111827;
            color: #f8fafc;
            font-family: 'Inter', sans-serif;
        }
        
        /* Sidebar Removal */
        section[data-testid="stSidebar"] {
            display: none;
        }

        /* Global Header */
        .global-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: rgba(31, 41, 55, 0.8);
            backdrop-filter: blur(10px);
            padding: 1rem 2rem;
            border-bottom: 1px solid rgba(255, 255, 255, 0.1);
            margin-bottom: 2rem;
            position: sticky;
            top: 0;
            z-index: 9999;
        }
        
        .header-logo {
            font-size: 1.5rem;
            font-weight: 700;
            color: white;
            display: flex;
            align-items: center;
            gap: 10px;
        }

        /* Top Navigation Bar (Dashboard Stages) */
        .nav-container {
            display: flex;
            justify-content: center;
            align-items: center;
            background: #1f2937;
            padding: 1rem 2rem;
            margin-bottom: 2rem;
            border-bottom: 1px solid #374151;
            border-radius: 12px;
        }
        
        /* Premium Card Design */
        .premium-card {
            background: #1f2937;
            border: 1px solid #374151;
            border-radius: 16px;
            padding: 2rem;
            margin-bottom: 2rem;
            box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
        }
        
        /* History Card */
        .history-card {
            background: #2d3748;
            border-left: 4px solid #6366f1;
            padding: 1rem;
            margin-bottom: 1rem;
            border-radius: 8px;
        }

        /* Typography */
        h1, h2, h3 {
            color: #f3f4f6;
            font-weight: 700;
        }
        
        /* Buttons */
        .stButton button {
            background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
            color: white;
            border: none;
            border-radius: 8px;
            padding: 0.75rem 1.5rem;
            font-weight: 600;
            transition: all 0.2s;
            width: 100%;
        }
        .stButton button:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(59, 130, 246, 0.4);
        }
        
        /* Inputs */
        .stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] {
            background-color: #374151 !important;
            color: #f8fafc !important;
            border: 1px solid #4b5563 !important;
            border-radius: 8px !important;
        }
        
        /* Success Message */
        .stAlert {
            background-color: rgba(16, 185, 129, 0.1);
            border: 1px solid #10b981;
            color: #10b981;
        }
    </style>
    """, unsafe_allow_html=True)

def init_session_state():
    if 'brand_dna' not in st.session_state:
        st.session_state['brand_dna'] = {
            "name": "", "industry": "", "audience": "", "value_prop": "",
            "tone": "", "mission": "", "vision": "", "tagline": "",
            "description": "", "colors": []
        }
    if 'current_stage' not in st.session_state:
        st.session_state['current_stage'] = 0
    if 'completed_stages' not in st.session_state:
        st.session_state['completed_stages'] = [False] * len(STAGES)
    if 'sub_stage' not in st.session_state:
        st.session_state['sub_stage'] = 0

def render_top_nav():
    cols = st.columns(len(STAGES))
    for i, stage in enumerate(STAGES):
        with cols[i]:
            # Styling based on state
            if i == st.session_state['current_stage']:
                st.button(f"👉 {stage}", key=f"nav_{i}", disabled=True, type="primary") # Current
            elif st.session_state['completed_stages'][i]:
                if st.button(f"✅ {stage}", key=f"nav_{i}"):
                     st.session_state['current_stage'] = i
                     st.session_state['sub_stage'] = 0
                     st.rerun()
            else:
                # Fully clickable now, no locking
                if st.button(f"{stage}", key=f"nav_{i}"):
                    st.session_state['current_stage'] = i
                    st.session_state['sub_stage'] = 0
                    st.rerun()

def complete_stage_and_advance():
    curr = st.session_state['current_stage']
    st.session_state['completed_stages'][curr] = True
    if curr < len(STAGES) - 1:
        st.session_state['current_stage'] += 1
        st.session_state['sub_stage'] = 0
        st.rerun()
    else:
        st.success("All stages completed!")

# Helper to skip back/forward within sub-stages (DEPRECATED -> Removed)
# Sub-stages now use segmented button navigation managed by st.radio.
# -----------------------------------------------------------------------------
# 4. AUTHENTICATION & DATABASE
# -----------------------------------------------------------------------------

def load_db():
    try:
        if not os.path.exists(DB_FILE):
            with open(DB_FILE, 'w') as f:
                json.dump({"users": []}, f)
            return {"users": []}
        with open(DB_FILE, 'r') as f:
            return json.load(f)
    except Exception as e:
        st.error(f"Error loading database: {e}")
        return {"users": []}

def save_db(data):
    try:
        with open(DB_FILE, 'w') as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        st.error(f"Error saving database: {e}")

def hash_password(password):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def verify_password(password, hashed):
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError: 
        return False

def get_user(username):
    db = load_db()
    for user in db['users']:
        if user['username'] == username:
            return user
    return None

def create_user(username, password):
    if get_user(username):
        return False
    db = load_db()
    new_user = {
        "username": username,
        "password_hash": hash_password(password),
        "history": []
    }
    db['users'].append(new_user)
    save_db(db)
    return True

def save_history(username, feature, input_data, output_data):
    db = load_db()
    for user in db['users']:
        if user['username'] == username:
            user['history'].append({
                "feature": feature,
                "input": input_data,
                "output": output_data,
                "timestamp": str(os.times())
            })
            save_db(db)
            break

# -----------------------------------------------------------------------------
# 5. AI HELPERS
# -----------------------------------------------------------------------------

def get_groq_response(prompt, system_prompt="You are BrandPilot, an elite AI branding strategist."):
    if not GROQ_API_KEY:
        st.error("GROQ_API_KEY missing.")
        return "Error: API Key Missing"
    
    client = Groq(api_key=GROQ_API_KEY)
    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.7,
            max_tokens=2000,
            top_p=0.9,
        )
        return chat_completion.choices[0].message.content
    except Exception as e:
        st.error(f"Groq API Error: {str(e)}")
        return f"Error: {str(e)}"

def generate_image(prompt):
    if not STABILITY_API_KEY:
        st.error("STABILITY_API_KEY missing.")
        return None, "Error: API Key Missing"
    
    url = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"
    body = {
        "steps": 40, "width": 1024, "height": 1024, "seed": 0, "cfg_scale": 5, "samples": 1,
        "text_prompts": [{"text": prompt, "weight": 1}, {"text": "blurry, bad quality, watermark", "weight": -1}]
    }
    headers = {"Accept": "application/json", "Content-Type": "application/json", "Authorization": f"Bearer {STABILITY_API_KEY}"}

    try:
        response = requests.post(url, headers=headers, json=body)
        if response.status_code != 200:
            return None, f"Error: {response.text}"
        data = response.json()
        image_base64 = data["artifacts"][0]["base64"]
        return Image.open(BytesIO(base64.b64decode(image_base64))), None
    except Exception as e:
        return None, f"Error: {str(e)}"

# -----------------------------------------------------------------------------
# 6. STAGE IMPLEMENTATIONS
# -----------------------------------------------------------------------------

# -----------------------------------------------------------------------------
# 6. STAGE IMPLEMENTATIONS
# -----------------------------------------------------------------------------

# -----------------------------------------------------------------------------
# 6. STAGE IMPLEMENTATIONS
# -----------------------------------------------------------------------------

def stage_foundation():
    st.markdown("## 🏗️ Step 1: Foundation - Define Brand DNA")
    st.markdown("<p style='color: #94a3b8; margin-bottom: 2rem;'>The blueprint of your entire brand strategy.</p>", unsafe_allow_html=True)
    
    st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        st.session_state['brand_dna']['industry'] = st.text_input("Industry / Niche", value=st.session_state['brand_dna'].get('industry', ''), placeholder="e.g. SaaS, Fintech, Health")
        st.session_state['brand_dna']['audience'] = st.text_input("Target Audience", value=st.session_state['brand_dna'].get('audience', ''), placeholder="e.g. millennial freelancers")
        st.session_state['brand_dna']['tone'] = st.selectbox("Brand Tone", ["Modern & Minimalist", "Bold & Energetic", "Professional & Corporate", "Friendly & Playful", "Luxury & Premium"], index=0)
    with col2:
        st.session_state['brand_dna']['value_prop'] = st.text_area("Unique Value Proposition", value=st.session_state['brand_dna'].get('value_prop', ''), placeholder="e.g. We help freelancers automate taxes.")
        st.session_state['brand_dna']['current_idea'] = st.text_area("Core Offering", value=st.session_state['brand_dna'].get('current_idea', ''), placeholder="Describe your primary product or service in one clear sentence.")
    st.markdown("</div>", unsafe_allow_html=True)

    if st.button("Confirm Foundation & Next →", key="foundation_next"):
        if not st.session_state['brand_dna']['industry']:
            st.error("Please enter an industry to proceed.")
        else:
            complete_stage_and_advance()

def stage_identity():
    st.markdown("## 🆔 Step 2: Identity - Name & Voice")
    st.markdown("<p style='color: #94a3b8; margin-bottom: 2rem;'>Crafting the perfect name, tagline, and mission.</p>", unsafe_allow_html=True)
    
    dna = st.session_state['brand_dna']
    
    # Segmented Navigation (Buttons)
    if 'identity_nav' not in st.session_state:
        st.session_state['identity_nav'] = "Brand Name"
        
    cols = st.columns(3)
    with cols[0]:
        if st.button("Brand Name", key="nav_id_1", type="primary" if st.session_state['identity_nav'] == "Brand Name" else "secondary", use_container_width=True):
            st.session_state['identity_nav'] = "Brand Name"
            st.rerun()
    with cols[1]:
        if st.button("Tagline", key="nav_id_2", type="primary" if st.session_state['identity_nav'] == "Tagline" else "secondary", use_container_width=True):
            st.session_state['identity_nav'] = "Tagline"
            st.rerun()
    with cols[2]:
        if st.button("Mission & Vision", key="nav_id_3", type="primary" if st.session_state['identity_nav'] == "Mission & Vision" else "secondary", use_container_width=True):
            st.session_state['identity_nav'] = "Mission & Vision"
            st.rerun()

    active_tab = st.session_state['identity_nav']

    st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
    
    # Tab 1: Brand Name
    if active_tab == "Brand Name":
        st.markdown("### 🏷️ Brand Name")
        
        # Inject specific CSS for Name Cards only within this scope if possible, 
        # or just rely on global styles. We'll add a style block here for the grid buttons.
        st.markdown("""
        <style>
        div[data-testid="column"] > div > div > div > div > .stButton > button {
            height: 100%;
            width: 100%;
            text-align: left;
            display: flex;
            flex-direction: column;
            align-items: flex-start;
            justify-content: flex-start;
            padding: 1.5rem;
            border-radius: 12px;
            border: 1px solid #374151;
            background-color: #1f2937;
            color: #f3f4f6;
            transition: all 0.2s ease;
            white-space: pre-wrap; /* Allow multiline text */
        }
        div[data-testid="column"] > div > div > div > div > .stButton > button:hover {
            border-color: #6366f1;
            transform: translateY(-2px);
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
        }
        div[data-testid="column"] > div > div > div > div > .stButton > button:focus {
            border-color: #6366f1;
            box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.5);
        }
        div[data-testid="column"] > div > div > div > div > .stButton > button p {
            font-size: 0.85rem;
            color: #9ca3af;
            font-weight: 400;
            margin-top: 0.5rem;
        }
        </style>
        """, unsafe_allow_html=True)

        if not dna['industry']:
             st.warning("⚠️ Please complete the Foundation stage first.")
        else:
             col_gen, col_status = st.columns([1, 3])
             with col_gen:
                 if st.button("✨ Generate New Names", key="gen_names_btn", type="primary" if 'generated_brand_names' not in st.session_state else "secondary"):
                     prompt = f"""
                     Generate 9 unique brand names for a {dna['industry']} startup. 
                     Core Offering: {dna['current_idea']}. Tone: {dna['tone']}. Audience: {dna['audience']}.
                     Return ONLY a JSON array of objects with keys "name" and "explanation" (max 10 words).
                     """
                     with st.spinner("Brainstorming..."):
                         result = get_groq_response(prompt)
                         try:
                             start = result.find('[')
                             end = result.rfind(']') + 1
                             if start != -1:
                                 st.session_state['generated_brand_names'] = json.loads(result[start:end])
                                 save_history("Brand Names", f"Industry: {dna['industry']}, Idea: {dna['current_idea']}", st.session_state['generated_brand_names'])
                         except:
                             st.error("Error generating names.")

        if 'generated_brand_names' in st.session_state:
            names_list = st.session_state['generated_brand_names']
            
            # 3-Column Grid
            cols = st.columns(3)
            for i, item in enumerate(names_list):
                col = cols[i % 3]
                with col:
                    # Determine if selected
                    is_selected = dna.get('name') == item['name']
                    # Button label with Name and Explanation
                    label = f"**{item['name']}**\n\n{item['explanation']}"
                    
                    # We use a unique key for each button. 
                    # If clicked, update session state.
                    if st.button(label, key=f"btn_name_{i}", type="primary" if is_selected else "secondary", use_container_width=True):
                        st.session_state['brand_dna']['name'] = item['name']
                        st.rerun()

            # Bottom Action Bar
            st.markdown("---")
            c1, c2 = st.columns([3, 1])
            with c1:
                if dna.get('name'):
                    st.markdown(f"<span style='color: #10b981; font-weight: 600; background: rgba(16, 185, 129, 0.1); padding: 0.5rem 1rem; border-radius: 9999px;'>Selected: {dna['name']}</span>", unsafe_allow_html=True)
            with c2:
                # "Continue -> Tagline" Button
                # We need to switch the radio button state for "Navigate Identity" to "Tagline"
                # This requires updating a session state key associated with the radio if we want it to reflect in UI.
                # However, st.radio key 'identity_nav' doesn't auto-update from state unless we manually set it.
                # Standard Streamlit: widget state is persistent. We can't easily force-change a widget value from code *after* it's rendered without a rerun and setting a default.
                # Strategy: We can set a session state variable 'active_identity_tab' and use `index` param in radio, but radio is already rendered.
                # Workaround: rerunning with a flag? or just manual instruction?
                # The user requirement: "Navigate automatically to Identity -> Tagline section".
                # I will handle this by checking a session state flag 'force_nav_tagline' before rendering the radio?
                # No, simpler: `st.session_state.identity_nav = "Tagline"` works IF the widget key is `identity_nav`.
                if st.button("Continue → Tagline", key="continue_tagline", type="primary", disabled=not dna.get('name'), on_click=lambda: st.session_state.update(identity_nav="Tagline")):
                    pass
    # Tab 2: Tagline
    elif active_tab == "Tagline":
        st.markdown(f"### 🏷️ Tagline for **{dna['name']}**")
        
        if st.button("✨ Generate Taglines", key="gen_tagline_btn"):
             prompt = f"""
             Generate 5 taglines for '{dna['name']}'. 
             Tone: {dna['tone']}. Value Prop: {dna['value_prop']}.
             Return ONLY a JSON array of strings.
             """
             with st.spinner("Writing..."):
                 res = get_groq_response(prompt)
                 try:
                     start = res.find('[')
                     end = res.rfind(']') + 1
                     if start != -1:
                         st.session_state['generated_taglines'] = json.loads(res[start:end])
                         save_history("Taglines", f"Name: {dna['name']}, Tone: {dna['tone']}", st.session_state['generated_taglines'])
                 except:
                     st.error("Error generating taglines.")
        
        if 'generated_taglines' in st.session_state:
             options = st.session_state['generated_taglines']
             selected = st.radio("Select Tagline:", options)
             if selected:
                 st.session_state['brand_dna']['tagline'] = selected
                 st.success(f"Selected: **{selected}**")
                 
                 st.markdown("---")
                 if st.button("Continue → Mission", key="to_mission", type="primary", on_click=lambda: st.session_state.update(identity_nav="Mission & Vision")):
                     pass

    # Tab 3: Mission
    elif active_tab == "Mission & Vision":
        st.markdown(f"### 📜 Mission & Vision")
        
        if st.button("✨ Generate Options", key="gen_mission_btn"):
             prompt = f"""
             Create 3 pairs of Mission and Vision statements for '{dna['name']}'.
             Return ONLY a JSON array of objects with keys "mission" and "vision".
             """
             with st.spinner("Drafting..."):
                 res = get_groq_response(prompt)
                 try:
                     start = res.find('[')
                     end = res.rfind(']') + 1
                     if start != -1:
                         st.session_state['generated_mission_vision'] = json.loads(res[start:end])
                         save_history("Mission & Vision", f"Name: {dna['name']}", st.session_state['generated_mission_vision'])
                 except:
                     st.error("Error generating mission.")

        if 'generated_mission_vision' in st.session_state:
             mv_options = st.session_state['generated_mission_vision']
             fmt = lambda i: f"Option {i+1}: {mv_options[i]['mission'][:60]}..."
             idx = st.radio("Select Option:", range(len(mv_options)), format_func=fmt)
             
             st.markdown(f"**Mission:** {mv_options[idx]['mission']}")
             st.markdown(f"**Vision:** {mv_options[idx]['vision']}")
             
             st.session_state['brand_dna']['mission'] = mv_options[idx]['mission']
             st.session_state['brand_dna']['vision'] = mv_options[idx]['vision']
             
             st.markdown("---")
             if st.button("Confirm Identity & Next →", key="confirm_identity", type="primary"):
                 complete_stage_and_advance()

    st.markdown("</div>", unsafe_allow_html=True)

def stage_visual():
    st.markdown("## 🎨 Step 3: Visual - Look & Feel")
    st.markdown("<p style='color: #94a3b8; margin-bottom: 2rem;'>Defining your brand's aesthetic.</p>", unsafe_allow_html=True)
    
    dna = st.session_state['brand_dna']
    
    # Segmented Navigation (Buttons)
    if 'visual_nav' not in st.session_state:
        st.session_state['visual_nav'] = "Color Palette"
        
    cols = st.columns(2)
    with cols[0]:
        if st.button("Color Palette", key="nav_vis_1", type="primary" if st.session_state['visual_nav'] == "Color Palette" else "secondary", use_container_width=True):
            st.session_state['visual_nav'] = "Color Palette"
            st.rerun()
    with cols[1]:
        if st.button("Logo", key="nav_vis_2", type="primary" if st.session_state['visual_nav'] == "Logo" else "secondary", use_container_width=True):
            st.session_state['visual_nav'] = "Logo"
            st.rerun()

    active_tab = st.session_state['visual_nav']
    
    st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
    
    # Sub 0=Colors
    if active_tab == "Color Palette":
        st.markdown("### 🎨 Color Palette")
        
        if st.button("✨ Suggest Palettes", key="gen_colors"):
             prompt = f"""
             Suggest 3 distinct color palettes for a {dna['tone']} {dna['industry']} brand named '{dna['name']}'.
             Return ONLY a JSON array of objects with keys "name", "colors" (array of hex), and "explanation".
             """
             with st.spinner("Mixing colors..."):
                 res = get_groq_response(prompt)
                 try:
                     start = res.find('[')
                     end = res.rfind(']') + 1
                     if start != -1:
                         st.session_state['generated_palettes'] = json.loads(res[start:end])
                         save_history("Color Palettes", f"Name: {dna['name']}, Tone: {dna['tone']}", st.session_state['generated_palettes'])
                 except:
                     st.error("Error generating palettes.")

        if 'generated_palettes' in st.session_state:
             palettes = st.session_state['generated_palettes']
             p_options = [f"{p['name']} - {', '.join(p['colors'])}" for p in palettes]
             sel_p_str = st.radio("Select Palette:", p_options)
             sel_p_idx = p_options.index(sel_p_str)
             selected_palette = palettes[sel_p_idx]
             
             st.markdown("Preview:")
             cols_preview = st.columns(len(selected_palette['colors']))
             for idx, c in enumerate(selected_palette['colors']):
                 with cols_preview[idx]:
                     st.color_picker(f"Color {idx+1}", c, disabled=True)
             st.write(selected_palette['explanation'])
             
             st.session_state['brand_dna']['colors'] = selected_palette['colors']
             
             st.markdown("---")
             if st.button("Continue → Logo", key="to_logo", type="primary", on_click=lambda: st.session_state.update(visual_nav="Logo")):
                 pass

    # Sub 1=Logo
    elif active_tab == "Logo":
        st.markdown("### 🖼 Logo")
        
        if st.button("✨ Generate Logo", key="gen_logo_concepts"):
             prompt = f"""
             Generate 3 distinct logo design concepts (prompts) for {dna['name']}.
             Industry: {dna['industry']}. Tone: {dna['tone']}.
             Return ONLY a JSON array of strings (the prompts).
             """
             with st.spinner("Ideating..."):
                 res = get_groq_response(prompt)
                 try:
                     start = res.find('[')
                     end = res.rfind(']') + 1
                     if start != -1:
                          st.session_state['generated_logo_prompts'] = json.loads(res[start:end])
                          save_history("Logo Prompts", f"Name: {dna['name']}, Industry: {dna['industry']}", st.session_state['generated_logo_prompts'])
                 except:
                     st.error("Error generating prompts.")
        
        if 'generated_logo_prompts' in st.session_state:
              prompts = st.session_state['generated_logo_prompts']
              sel_prompt = st.radio("Select Concept:", prompts)
              
              if st.button("🎨 Generate Image"):
                  with st.spinner("Designing..."):
                     img, error = generate_image(sel_prompt)
                     if img:
                         st.image(img)
                         nav_buf = BytesIO()
                         img.save(nav_buf, format="PNG")
                         st.download_button("Download Logo", nav_buf.getvalue(), "logo.png", "image/png")
                     else:
                         st.error(error)

              st.markdown("---")
              if st.button("Confirm Visual & Next →", key="confirm_visual", type="primary"):
                  complete_stage_and_advance()

    st.markdown("</div>", unsafe_allow_html=True)

def stage_strategy():
    st.markdown("## ♟️ Step 4: Strategy - Pitch & Persona")
    st.markdown("<p style='color: #94a3b8; margin-bottom: 2rem;'>Positioning your brand for success.</p>", unsafe_allow_html=True)
    
    dna = st.session_state['brand_dna']
    
    # Segmented Navigation (Buttons)
    if 'strategy_nav' not in st.session_state:
        st.session_state['strategy_nav'] = "Brand Story"
        
    cols = st.columns(3)
    with cols[0]:
        if st.button("Brand Story", key="nav_strat_1", type="primary" if st.session_state['strategy_nav'] == "Brand Story" else "secondary", use_container_width=True):
            st.session_state['strategy_nav'] = "Brand Story"
            st.rerun()
    with cols[1]:
        if st.button("Investor Pitch", key="nav_strat_2", type="primary" if st.session_state['strategy_nav'] == "Investor Pitch" else "secondary", use_container_width=True):
            st.session_state['strategy_nav'] = "Investor Pitch"
            st.rerun()
    with cols[2]:
        if st.button("Customer Persona", key="nav_strat_3", type="primary" if st.session_state['strategy_nav'] == "Customer Persona" else "secondary", use_container_width=True):
            st.session_state['strategy_nav'] = "Customer Persona"
            st.rerun()
            
    active_tab = st.session_state['strategy_nav']
    
    st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
    
    # Tab 1: Brand Story
    if active_tab == "Brand Story":
        st.markdown("### 📖 Brand Story")
        
        if st.button("✨ Generate Stories", key="gen_desc"):
             prompt = f"""
             Write 3 distinct 'Brand Story' CONCEPTS for '{dna['name']}'.
             Each concept must have a unique angle.
             Core Offering: {dna['current_idea']}.
             Return ONLY a JSON array of objects with keys "title", "short" (1 sentence), "medium" (3 sentences), "long" (2 paragraphs).
             """
             with st.spinner("Writing..."):
                 res = get_groq_response(prompt)
                 try:
                     start = res.find('[')
                     end = res.rfind(']') + 1
                     if start != -1:
                         json_str = res[start:end]
                         # Clean control characters that break JSON parsing
                         import re
                         json_str = re.sub(r'[\x00-\x1f\x7f-\x9f]', ' ', json_str)
                         st.session_state['generated_descriptions'] = json.loads(json_str)
                         save_history("Brand Stories", f"Name: {dna['name']}, Idea: {dna['current_idea']}", st.session_state['generated_descriptions'])
                 except Exception as e:
                     st.error(f"Error generating stories: {str(e)}")
                     st.code(res[:500])  # Show first 500 chars for debugging

        if 'generated_descriptions' in st.session_state:
             opts = st.session_state['generated_descriptions']
             fmt = lambda i: f"Concept {i+1}: {opts[i]['title']}"
             sel_idx = st.radio("Select Story Concept:", range(len(opts)), format_func=fmt)
             sel_desc = opts[sel_idx]
             
             st.markdown(f"**Short:** {sel_desc['short']}")
             st.markdown(f"**Medium:** {sel_desc['medium']}")
             with st.expander("Read Long Version"):
                 st.write(sel_desc['long'])
             
             st.session_state['brand_dna']['description'] = sel_desc['medium']
             st.session_state['brand_dna']['full_story'] = sel_desc
             
             st.markdown("---")
             if st.button("Continue → Investor Pitch", key="to_pitch", type="primary", on_click=lambda: st.session_state.update(strategy_nav="Investor Pitch")):
                 pass

    # Tab 2: Investor Pitch
    elif active_tab == "Investor Pitch":
        st.markdown("### 🎤 Investor Pitch")
        
        if st.button("✨ Generate Pitches", key="gen_pitch"):
             prompt = f"""
             Create 3 distinct 'Investor Pitch' elevator pitches for '{dna['name']}'.
             Each pitch must be approximately 5 lines long (75-100 words).
             Return ONLY a JSON array of objects with keys "angle", "pitch".
             """
             with st.spinner("Pitching..."):
                 res = get_groq_response(prompt)
                 try:
                     start = res.find('[')
                     end = res.rfind(']') + 1
                     if start != -1:
                         st.session_state['generated_pitches'] = json.loads(res[start:end])
                         save_history("Investor Pitches", f"Name: {dna['name']}", st.session_state['generated_pitches'])
                 except:
                     st.error("Error generating pitch.")

        if 'generated_pitches' in st.session_state:
             pitches = st.session_state['generated_pitches']
             fmt_p = lambda i: f"Angle {i+1}: {pitches[i]['angle']}"
             sel_p_idx = st.radio("Select Pitch Angle:", range(len(pitches)), format_func=fmt_p)
             st.markdown(pitches[sel_p_idx]['pitch'])
             
             st.markdown("---")
             if st.button("Continue → Customer Persona", key="to_persona", type="primary", on_click=lambda: st.session_state.update(strategy_nav="Customer Persona")):
                 pass

    # Tab 3: Customer Persona
    elif active_tab == "Customer Persona":
        st.markdown("### 👤 Customer Persona")
        
        if st.button("✨ Generate Personas", key="gen_persona"):
             prompt = f"""
             Create 3 detailed Customer Personas for '{dna['name']}'. Target Audience: {dna['audience']}.
             Return ONLY a JSON array of objects with keys "name", "details".
             """
             with st.spinner("Analyzing..."):
                 res = get_groq_response(prompt)
                 try:
                     start = res.find('[')
                     end = res.rfind(']') + 1
                     if start != -1:
                         st.session_state['generated_personas'] = json.loads(res[start:end])
                         save_history("Customer Personas", f"Name: {dna['name']}, Audience: {dna['audience']}", st.session_state['generated_personas'])
                 except:
                     st.error("Error generating personas.")

        if 'generated_personas' in st.session_state:
             personas = st.session_state['generated_personas']
             fmt_per = lambda i: f"Persona {i+1}: {personas[i]['name']}"
             sel_per_idx = st.radio("Select Primary Persona:", range(len(personas)), format_func=fmt_per)
             st.write(personas[sel_per_idx]['details'])
             
             st.markdown("---")
             if st.button("Confirm Strategy & Next →", key="confirm_strategy", type="primary"):
                 complete_stage_and_advance()

    st.markdown("</div>", unsafe_allow_html=True)

def stage_marketing():
    st.markdown("## � Step 5: Marketing - Go to Market")
    st.markdown("<p style='color: #94a3b8; margin-bottom: 2rem;'>Prepare your message for the world.</p>", unsafe_allow_html=True)
    
    dna = st.session_state['brand_dna']
    
    dna = st.session_state['brand_dna']
    
    # Segmented Navigation (Buttons)
    if 'marketing_nav' not in st.session_state:
        st.session_state['marketing_nav'] = "Social Media"
        
    cols = st.columns(3)
    with cols[0]:
        if st.button("Social Media", key="nav_marketing_1", type="primary" if st.session_state['marketing_nav'] == "Social Media" else "secondary", use_container_width=True):
            st.session_state['marketing_nav'] = "Social Media"
            st.rerun()
    with cols[1]:
        if st.button("Email Campaigns", key="nav_marketing_2", type="primary" if st.session_state['marketing_nav'] == "Email Campaigns" else "secondary", use_container_width=True):
            st.session_state['marketing_nav'] = "Email Campaigns"
            st.rerun()
    with cols[2]:
        if st.button("Content Plan", key="nav_marketing_3", type="primary" if st.session_state['marketing_nav'] == "Content Plan" else "secondary", use_container_width=True):
            st.session_state['marketing_nav'] = "Content Plan"
            st.rerun()
            
    active_tab = st.session_state['marketing_nav']
    
    st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
    
    # Tab 1: Social Media
    if active_tab == "Social Media":
        st.markdown("### 📱 Social Media Content")
        
        topic = st.text_input("Post Topic", placeholder="e.g. Launch Day Announcement")
        if st.button("✨ Generate Variations", key="gen_social"):
             if not topic:
                 st.error("Please enter a topic.")
             else:
                 prompt = f"""
                 Write 3 variations of social media posts (Insta, Twitter, LinkedIn) for '{dna['name']}' about '{topic}'. 
                 Tone: {dna['tone']}.
                 Return ONLY a JSON array of objects with keys "style", "content".
                 """
                 with st.spinner("Drafting posts..."):
                     res = get_groq_response(prompt)
                     try:
                         start = res.find('[')
                         end = res.rfind(']') + 1
                         if start != -1:
                             st.session_state['generated_social'] = json.loads(res[start:end])
                             save_history("Social Media Posts", f"Topic: {topic}, Name: {dna['name']}", st.session_state['generated_social'])
                     except:
                         st.error("Error generating social posts.")
        
        if 'generated_social' in st.session_state:
             posts = st.session_state['generated_social']
             
             # Platform Selector Icons
             st.write("")
             st.markdown("#### Select Platform")
             
             if 'social_platform_idx' not in st.session_state:
                 st.session_state['social_platform_idx'] = None

             c1, c2, c3 = st.columns(3)
             
             # Helper for button type
             def get_type(i):
                 return "primary" if st.session_state['social_platform_idx'] == i else "secondary"

             with c1:
                 if st.button("📸 Instagram", key="btn_insta", type=get_type(0), use_container_width=True):
                     st.session_state['social_platform_idx'] = 0
                     st.rerun()
             with c2:
                 if st.button("🐦 Twitter / X", key="btn_twitter", type=get_type(1), use_container_width=True):
                     st.session_state['social_platform_idx'] = 1
                     st.rerun()
             with c3:
                 if st.button("💼 LinkedIn", key="btn_linkedin", type=get_type(2), use_container_width=True):
                     st.session_state['social_platform_idx'] = 2
                     st.rerun()

             # Content Display
             idx = st.session_state['social_platform_idx']
             
             if idx is not None and idx < len(posts):
                 # Add a subtle fade-in container
                 with st.container():
                     post = posts[idx]
                     st.markdown(f"**Style:** {post.get('style', 'Social Post')}")
                     st.info(post['content'])
                     
                     # Copy Button
                     st.code(post['content'], language="markdown")
             else:
                 st.info("👈 Select a platform icon above to view the generated content.")

    # Tab 2: Email Campaigns
    elif active_tab == "Email Campaigns":
        st.markdown("### 📧 Email Campaigns")
        
        purpose = st.text_input("Email Purpose", placeholder="e.g. Welcome Series")
        if st.button("✨ Generate Drafts", key="gen_email"):
             if not purpose:
                 st.error("Please enter a purpose.")
             else:
                 prompt = f"""
                 Write 3 variations of an email for '{dna['name']}' about '{purpose}'. 
                 Tone: {dna['tone']}.
                 Return ONLY a JSON array of objects with keys "type", "subject", "body".
                 """
                 with st.spinner("Writing emails..."):
                     res = get_groq_response(prompt)
                     try:
                         start = res.find('[')
                         end = res.rfind(']') + 1
                         if start != -1:
                             st.session_state['generated_emails'] = json.loads(res[start:end])
                             save_history("Email Campaigns", f"Purpose: {purpose}, Name: {dna['name']}", st.session_state['generated_emails'])
                     except:
                         st.error("Error generating emails.")
        
        if 'generated_emails' in st.session_state:
             emails = st.session_state['generated_emails']
             fmt_e = lambda i: f"Variation {i+1}: {emails[i]['type']}"
             sel_e_idx = st.radio("Select Email Draft:", range(len(emails)), format_func=fmt_e)
             sel_email = emails[sel_e_idx]
             
             st.subheader(sel_email['subject'])
             st.write(sel_email['body'])
             
    # Tab 3: Content Plan
    elif active_tab == "Content Plan":
        st.markdown("### 📅 7-Day Content Plan")
        
        if st.button("✨ Generate Plans", key="gen_plan"):
             prompt = f"""
             Create 3 distinct 7-Day Social Media Content Calendars for '{dna['name']}' launch. 
             Industry: {dna['industry']}.
             Return ONLY a JSON array of objects with keys "focus", "plan".
             """
             with st.spinner("Planning..."):
                 res = get_groq_response(prompt)
                 try:
                     start = res.find('[')
                     end = res.rfind(']') + 1
                     if start != -1:
                         st.session_state['generated_plans'] = json.loads(res[start:end])
                         save_history("Content Plans", f"Industry: {dna['industry']}, Name: {dna['name']}", st.session_state['generated_plans'])
                 except:
                     st.error("Error generating plans.")
        
        if 'generated_plans' in st.session_state:
             plans = st.session_state['generated_plans']
             fmt_pl = lambda i: f"Strategy {i+1}: {plans[i]['focus']}"
             sel_pl_idx = st.radio("Select Strategy:", range(len(plans)), format_func=fmt_pl)
             st.write(plans[sel_pl_idx]['plan'])
             
             st.markdown("---")
             if st.button("Confirm Launch & Next →", key="confirm_launch", type="primary"):
                 complete_stage_and_advance()

    st.markdown("</div>", unsafe_allow_html=True)

def stage_optimize():
    st.markdown("## ⚡ Step 6: Optimize - Refine & Improve")
    st.markdown("<p style='color: #94a3b8; margin-bottom: 2rem;'>Data-driven improvements.</p>", unsafe_allow_html=True)
    
    dna = st.session_state['brand_dna']
    
    dna = st.session_state['brand_dna']
    
    # Segmented Navigation (Buttons)
    if 'optimize_nav' not in st.session_state:
        st.session_state['optimize_nav'] = "Review Analyzer"
        
    cols = st.columns(3)
    with cols[0]:
        if st.button("Review Analyzer", key="nav_opt_1", type="primary" if st.session_state['optimize_nav'] == "Review Analyzer" else "secondary", use_container_width=True):
            st.session_state['optimize_nav'] = "Review Analyzer"
            st.rerun()
    with cols[1]:
        if st.button("Summarizer", key="nav_opt_2", type="primary" if st.session_state['optimize_nav'] == "Summarizer" else "secondary", use_container_width=True):
            st.session_state['optimize_nav'] = "Summarizer"
            st.rerun()
    with cols[2]:
        if st.button("Brand Consistency", key="nav_opt_3", type="primary" if st.session_state['optimize_nav'] == "Brand Consistency" else "secondary", use_container_width=True):
            st.session_state['optimize_nav'] = "Brand Consistency"
            st.rerun()

    active_tab = st.session_state['optimize_nav']
    
    st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
    
    # Tab 1: Review Analyzer
    if active_tab == "Review Analyzer":
        st.markdown("### 💬 Review Analyzer")
        
        review_text = st.text_area("Paste Customer Review")
        if st.button("✨ Analyze Sentiment"):
            if not review_text:
                st.error("Please paste a review.")
            else:
                prompt = f"Analyze sentiment of this review for '{dna['name']}': '{review_text}'. Suggest a professional response."
                with st.spinner("Analyzing..."):
                    result = get_groq_response(prompt)
                    st.write(result)
                    save_history("Review Analysis", f"Review: {review_text[:50]}...", result)
        
    # Tab 2: Summarizer
    elif active_tab == "Summarizer":
        st.markdown("### 📝 Long Text Summarizer")
        
        long_text = st.text_area("Paste Long Text")
        if st.button("✨ Summarize Text"):
            if not long_text:
                st.error("Please paste text.")
            else:
                prompt = f"Summarize this for an executive: '{long_text}'"
                with st.spinner("Summarizing..."):
                    result = get_groq_response(prompt)
                    st.write(result)
                    save_history("Text Summary", f"Text: {long_text[:50]}...", result)
        
    # Tab 3: Brand Consistency
    elif active_tab == "Brand Consistency":
        st.markdown("### ✅ Brand Consistency Check")
        
        check_text = st.text_area("Paste Content to Check")
        if st.button("✨ Check Consistency"):
            if not check_text:
                st.error("Please paste content.")
            else:
                prompt = f"Does this text match the '{dna['tone']}' tone of '{dna['name']}'? Text: '{check_text}'. Critique it."
                with st.spinner("Checking..."):
                    result = get_groq_response(prompt)
                    st.write(result)
                    save_history("Consistency Check", f"Text: {check_text[:50]}...", result)
            
        st.markdown("---")
        if st.button("Confirm Optimize & Next →", key="confirm_optimize", type="primary"):
            complete_stage_and_advance()
            
    st.markdown("</div>", unsafe_allow_html=True)

def stage_buzzai():
    st.markdown("## 🤖 Step 7: BuzzAI - Strategic Growth Consultant")
    st.markdown("<p style='color: #94a3b8; margin-bottom: 2rem;'>Your AI co-founder for high-level strategy.</p>", unsafe_allow_html=True)
    
    dna = st.session_state['brand_dna']
    
    # Context Sidebar (Simulated)
    with st.expander("View Brand Context", expanded=False):
        st.json(dna)
    
    st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
    
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
        # Initial greeting
        st.session_state.chat_history.append({
            "role": "assistant", 
            "content": f"Hello! I'm BuzzAI. I have studied your brand **{dna['name']}**. I can help with:\n\n1. Pricing Strategy\n2. Market Positioning\n3. Growth Roadmap\n\nWhat's on your mind?"
        })
        
    for msg in st.session_state.chat_history:
        st.chat_message(msg["role"]).write(msg["content"])
        
    if prompt := st.chat_input("Ask BuzzAI for strategic advice..."):
        st.chat_message("user").write(prompt)
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        
        system_context = f"""
        You are BuzzAI, a world-class strategic branding consultant and growth advisor for the startup '{dna['name']}'.
        
        BRAND DNA CONTEXT:
        - Industry: {dna['industry']}
        - Audience: {dna['audience']}
        - Tone: {dna['tone']}
        - Mission: {dna['mission']}
        - Value Prop: {dna['value_prop']}
        
        YOUR ROLE:
        - Provide high-level, actionable strategic advice.
        - Focus on growth, differentiation, and monetization.
        - Be professional, encouraging, and insightful.
        - Do not just repeat the context; apply it.
        """
        
        with st.spinner("BuzzAI is thinking..."):
            response = get_groq_response(prompt, system_prompt=system_context)
            st.chat_message("assistant").write(response)
            st.session_state.chat_history.append({"role": "assistant", "content": response})

    st.markdown("</div>", unsafe_allow_html=True)

    if st.button("Complete Consultancy & Finish →", key="buzzai_finish"):
        complete_stage_and_advance()

def stage_brand_kit():
    st.markdown("## 📦 Step 8: Final Brand Kit")
    st.markdown("<p style='color: #94a3b8; margin-bottom: 2rem;'>Your complete brand identity package.</p>", unsafe_allow_html=True)
    
    dna = st.session_state['brand_dna']
    
    st.markdown("<div class='premium-card'>", unsafe_allow_html=True)
    st.markdown("### � Brand Asset Summary")
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"**Brand Name:** {dna['name']}")
        st.markdown(f"**Tagline:** {dna['tagline']}")
        st.markdown(f"**Tone:** {dna['tone']}")
    with col2:
        st.markdown(f"**Industry:** {dna['industry']}")
        st.markdown(f"**Audience:** {dna['audience']}")
    
    st.markdown("---")
    st.markdown("### 📜 Mission & Vision")
    st.info(f"**Mission:** {dna['mission']}")
    st.info(f"**Vision:** {dna['vision']}")
    
    st.markdown("---")
    st.markdown("### 🎨 Visual Identity")
    if dna['colors']:
        cols = st.columns(len(dna['colors']))
        for i, c in enumerate(dna['colors']):
            with cols[i]:
                st.color_picker(f"C{i+1}", c, disabled=True)
    
    st.markdown("</div>", unsafe_allow_html=True)
    
    # PDF Generator
    def create_brand_kit_pdf(dna):
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)
        
        # Header
        pdf.set_font("Arial", "B", 24)
        pdf.cell(0, 20, f"Brand Kit: {dna.get('name', 'My Brand')}", ln=True, align="C")
        
        if dna.get('tagline'):
            pdf.set_font("Arial", "I", 14)
            pdf.cell(0, 10, f"{dna['tagline']}", ln=True, align="C")
            
        pdf.ln(10)
        
        # Sections
        sections = [
            ("Industry", dna.get('industry', '')),
            ("Target Audience", dna.get('audience', '')),
            ("Brand Tone", dna.get('tone', '')),
            ("Value Proposition", dna.get('value_prop', '')),
            ("Mission Statement", dna.get('mission', '')),
            ("Vision Statement", dna.get('vision', '')),
        ]
        
        for title, content in sections:
            if content:
                pdf.set_font("Arial", "B", 12)
                pdf.cell(0, 10, title, ln=True)
                pdf.set_font("Arial", "", 12)
                # Encode content to latin-1 to avoid unicode errors in standard fpdf
                # Replacing unsupported characters
                safe_content = content.encode('latin-1', 'replace').decode('latin-1')
                pdf.multi_cell(0, 8, safe_content)
                pdf.ln(5)
                
        # Colors
        if dna.get('colors'):
            pdf.set_font("Arial", "B", 12)
            pdf.cell(0, 10, "Color Palette", ln=True)
            pdf.set_font("Arial", "", 12)
            pdf.cell(0, 8, ", ".join(dna['colors']), ln=True)
            
        return pdf.output(dest='S').encode('latin-1')

    # Downloads
    col_d1, col_d2, col_d3 = st.columns(3)
    with col_d1:
        kit_json = json.dumps(dna, indent=4)
        st.download_button("📥 Download Brand Kit (JSON)", kit_json, "brand_kit.json", "application/json")
    with col_d2:
        kit_txt = f"""
        BRAND KIT: {dna['name']}
        -------------------------
        Industry: {dna['industry']}
        Tagline: {dna['tagline']}
        
        Mission:
        {dna['mission']}
        
        Vision:
        {dna['vision']}
        
        Tone: {dna['tone']}
        Value Prop: {dna['value_prop']}
        
        Colors: {', '.join(dna['colors'])}
        """
        st.download_button("📥 Download Brand Kit (TXT)", kit_txt, "brand_kit.txt", "text/plain")
    with col_d3:
        try:
             pdf_bytes = create_brand_kit_pdf(dna)
             st.download_button("📥 Download Brand Kit (PDF)", pdf_bytes, "brand_kit.pdf", "application/pdf")
        except Exception as e:
             st.error(f"Error creating PDF: {e}")
    
    st.markdown("---")
    st.success("🎉 Congratulations! You have successfully completed the BrandPilot Founder Journey.")
    if st.button("🔄 Start New Journey"):
        # Reset everything
        st.session_state['current_stage'] = 0
        st.session_state['sub_stage'] = 0
        st.session_state['completed_stages'] = [False] * len(STAGES)
        st.session_state['brand_dna'] = {
            "name": "", "industry": "", "audience": "", "value_prop": "",
            "tone": "", "mission": "", "vision": "", "tagline": "",
            "description": "", "colors": []
        }
        st.rerun()

# -----------------------------------------------------------------------------
# 7. MAIN APP ROUTING
# -----------------------------------------------------------------------------

# -----------------------------------------------------------------------------
# 7. MAIN APP ROUTING
# -----------------------------------------------------------------------------

# -----------------------------------------------------------------------------
# 5. HEADER & PAGES (PROFILE, HISTORY)
# -----------------------------------------------------------------------------

# -----------------------------------------------------------------------------
# 5. HEADER & PAGES (PROFILE, HISTORY)
# -----------------------------------------------------------------------------

def clean_output(data):
    """
    Transforms raw AI output (JSON, List, Dict, String) into human-readable text.
    """
    if isinstance(data, str):
        # Try to see if it's a JSON string
        try:
            parsed = json.loads(data)
            return clean_output(parsed)
        except:
            return data.strip()
            
    if isinstance(data, list):
        if not data:
            return "No content generated."
        
        # Check first item to guess type
        first = data[0]
        
        # Case: List of Brand Names objects [{'name':..., 'explanation':...}]
        if isinstance(first, dict) and 'name' in first and 'explanation' in first:
            return "\n\n".join([f"**{item['name']}** — {item['explanation']}" for item in data])
            
        # Case: List of Objects with 'title'/'short' (Stories)
        if isinstance(first, dict) and 'title' in first:
            return "\n\n".join([f"### {item['title']}\n{item.get('short', '')}" for item in data])
            
        # Case: List of Objects with 'angle'/'pitch' (Pitches)
        if isinstance(first, dict) and 'angle' in first and 'pitch' in first:
            return "\n\n".join([f"**Angle: {item['angle']}**\n{item['pitch']}" for item in data])

        # Case: List of Objects with 'style'/'content' (Social Posts)
        if isinstance(first, dict) and 'style' in first and 'content' in first:
            return "\n\n".join([f"**Style: {item['style']}**\n{item['content']}" for item in data])
            
        # Case: List of strings (Taglines, Prompts)
        if isinstance(first, str):
            return "\n".join([f"• {item}" for item in data])
            
        # Fallback for other lists of dicts
        if isinstance(first, dict):
            # Try to format nicely
            lines = []
            for item in data:
                # Join values
                val_str = ", ".join([f"**{k}:** {v}" for k,v in item.items()])
                lines.append(f"• {val_str}")
            return "\n\n".join(lines)
            
    if isinstance(data, dict):
        # Case: Mission/Vision pair
        if 'mission' in data and 'vision' in data:
            return f"**Mission:** {data['mission']}\n\n**Vision:** {data['vision']}"
            
        # Fallback dict
        return "\n\n".join([f"**{k.capitalize()}:** {v}" for k,v in data.items()])
        
    return str(data)

def save_history(feature, input_context, raw_output):
    """
    Saves a clean, formatted entry to the user's history.
    input_context is purposely IGNORED to prevent raw logs/prompts from cluttering history.
    """
    if 'user' in st.session_state and st.session_state['logged_in']:
        user = st.session_state['user']
        if 'history' not in user:
            user['history'] = []
        
        # 1. Clean the output
        clean_text = clean_output(raw_output)
        
        # 2. Format Timestamp
        timestamp = datetime.datetime.now().strftime("%d %b %Y – %I:%M %p")
        
        # 3. Create Clean Entry
        entry = {
            "section": feature,
            "timestamp": timestamp,
            "preview": clean_text[:120] + "..." if len(clean_text) > 120 else clean_text,
            "content": clean_text
        }
        
        user['history'].insert(0, entry) # Prepend
        
        # 4. Save to DB
        db = load_db()
        for u in db['users']:
            if u['username'] == user['username']:
                u['history'] = user['history']
                break
        save_db(db)
        
def render_header():
    st.markdown("""
    <div class="global-header">
        <div class="header-logo">
            ✈️ BrandPilot
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Using columns for the interactive buttons since HTML/CSS buttons won't trigger Streamlit events 
    c1, c2, c3, c4, c5 = st.columns([6, 1, 1, 1, 1])
    with c1:
        st.write("") # Spacer
    with c2:
        st.markdown(f"**👤 {st.session_state['user']['username']}**")
    with c3:
        if st.button("📜 History", key="btn_history", use_container_width=True):
            st.session_state['current_page'] = "History"
            st.rerun()
    with c4:
        if st.button("⚙️ Profile", key="btn_profile", use_container_width=True):
            st.session_state['current_page'] = "Profile"
            st.rerun()
    with c5:
        if st.button("🚪 Logout", key="btn_logout", type="primary", use_container_width=True):
            st.session_state['logged_in'] = False
            st.session_state['user'] = None
            st.session_state['current_page'] = "Dashboard"
            st.rerun()
            
    st.markdown("---")

def page_profile():
    st.title("⚙️ User Profile")
    
    user = st.session_state['user']
    history = user.get('history', [])
    
    # Stats
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("<div class='premium-card'><h3>📊 Usage Stats</h3>", unsafe_allow_html=True)
        st.metric("Total Generations", len(history))
        st.metric("Account Status", "Active Premium")
        st.markdown("</div>", unsafe_allow_html=True)
        
    with c2:
        st.markdown("<div class='premium-card'><h3>🔐 Security</h3>", unsafe_allow_html=True)
        st.write(f"**Username:** {user['username']}")
        new_pass = st.text_input("New Password", type="password")
        if st.button("Update Password"):
            if new_pass:
                # Update logic
                db = load_db()
                for u in db['users']:
                    if u['username'] == user['username']:
                        u['password_hash'] = hash_password(new_pass)
                        break
                save_db(db)
                st.success("Password updated!")
            else:
                st.error("Enter a valid password")
        
        st.markdown("---")
        if st.button("⚠️ Delete Account", type="primary"):
            st.error("Contact support to delete account.")
        st.markdown("</div>", unsafe_allow_html=True)
        
    if st.button("← Back to Dashboard"):
        st.session_state['current_page'] = "Dashboard"
        st.rerun()

def page_history():
    st.title("📜 Generation History")
    
    user = st.session_state['user']
    history = user.get('history', [])
    
    if st.button("← Back to Dashboard"):
        st.session_state['current_page'] = "Dashboard"
        st.rerun()
        
    if not history:
        st.info("No history found. Start generating brand assets!")
    else:
        # Header actions
        c1, c2 = st.columns([6, 1])
        with c2:
            if st.button("Clear All"):
                user['history'] = []
                # Update DB
                db = load_db()
                for u in db['users']:
                    if u['username'] == user['username']:
                        u['history'] = []
                        break
                save_db(db)
                st.success("History cleared.")
                st.rerun()
                
        # Timeline UI
        for i, item in enumerate(history):
            # ---------------------------------------------------------
            # DATA MIGRATION CHECK
            # ---------------------------------------------------------
            # If 'section' key is missing, it's an old entry.
            # We skip rendering it to avoid crash/dirty UI.
            if 'section' not in item:
                continue

            # Render Clean Card
            st.markdown(f"""
            <div class="history-card">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
                    <div style="display: flex; align-items: center; gap: 8px;">
                        <span style="font-size: 1.1rem;">✨</span>
                        <h4 style="margin: 0; color: #a78bfa; font-weight: 600;">{item['section']}</h4>
                    </div>
                    <span style="font-size: 0.8rem; color: #9ca3af; background: rgba(31, 41, 55, 0.5); padding: 2px 8px; border-radius: 4px;">{item['timestamp']}</span>
                </div>
                <div style="font-size: 0.95rem; color: #e5e7eb; margin-bottom: 1rem; line-height: 1.6; padding-left: 4px; border-left: 2px solid #4b5563; margin-left: 2px;">
                    {item['preview']}
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Details Expander
            with st.expander(f"View Full Content"):
                st.markdown(item['content'])
                if st.button(f"🗑️ Delete Entry", key=f"del_h_{i}"):
                    history.pop(i)
                    # Update DB
                    db = load_db()
                    for u in db['users']:
                        if u['username'] == user['username']:
                            u['history'] = history
                            break
                    save_db(db)
                    st.rerun()

# -----------------------------------------------------------------------------
# 7. MAIN APP ROUTING
# -----------------------------------------------------------------------------

def main():
    inject_custom_css()
    init_session_state()
    
    if 'logged_in' not in st.session_state:
        st.session_state['logged_in'] = False
        
    if not st.session_state['logged_in']:
        # Login Page
        st.markdown("<div class='premium-card' style='text-align: center; max-width: 500px; margin: 4rem auto;'><h1>✈️ BrandPilot</h1><p style='color: #94a3b8;'>Your AI Branding Co-Founder</p></div>", unsafe_allow_html=True)
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            tab1, tab2 = st.tabs(["Login", "Sign Up"])
            with tab1:
                u = st.text_input("Username")
                p = st.text_input("Password", type="password")
                if st.button("Login"):
                    user = get_user(u)
                    if user and verify_password(p, user['password_hash']):
                        st.session_state['user'] = user
                        st.session_state['logged_in'] = True
                        st.session_state['current_page'] = "Dashboard"
                        st.rerun()
                    else:
                        st.error("Invalid Credentials")
            with tab2:
                nu = st.text_input("New Username")
                np = st.text_input("New Password", type="password")
                if st.button("Sign Up"):
                    if create_user(nu, np):
                        st.success("Created! Login now.")
                    else:
                        st.error("User exists.")
    else:
        # LOGGED IN VIEW
        
        # 1. Render Global Header
        render_header()
        
        # 2. Routing
        page = st.session_state.get('current_page', 'Dashboard')
        
        if page == "Profile":
            page_profile()
        elif page == "History":
            page_history()
        else:
            # DASHBOARD (Original App Flow)
            
            # Top Navigation (Stages)
            render_top_nav()
    
            # Stage Content
            current = st.session_state['current_stage']
            
            with st.container():
                if current == 0:
                    stage_foundation()
                elif current == 1:
                    stage_identity()
                elif current == 2:
                    stage_visual()
                elif current == 3:
                    stage_strategy()
                elif current == 4:
                    stage_marketing()
                elif current == 5:
                    stage_optimize()
                elif current == 6:
                    stage_buzzai()
                elif current == 7:
                    stage_brand_kit()

if __name__ == "__main__":
    main()
