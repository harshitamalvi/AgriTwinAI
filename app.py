import os
import streamlit as nn
import pandas as pd
from datetime import datetime

# Import modular components
import database.db as db
import api.weather_api as weather_api
import advisor.recommendation_engine as rec_engine
import analytics.charts as charts
import models.llm_model as llm_model

# Page Configuration
nn.set_page_config(
    page_title="AgriTwin AI - Agriculture Assistant",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Database on startup
db.init_db()

# Load Custom CSS Style
def load_css():
    css_path = os.path.join(os.path.dirname(__file__), "assets", "style.css")
    if os.path.exists(css_path):
        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()
            nn.markdown(f"<style>{css_content}</style>", unsafe_allow_html=True)

load_css()

# Session State Initializations
if "weather_city" not in nn.session_state:
    nn.session_state["weather_city"] = "San Francisco"
if "model_choice" not in nn.session_state:
    nn.session_state["model_choice"] = "Simulator"

# ----------------- TITLE BANNER -----------------
nn.markdown(
    """
    <div class="main-title-container">
        <h1 class="main-title-text">🌾 AgriTwin AI</h1>
        <p class="main-subtitle-text">Next-Generation Digital Twin & Local AI Agriculture Advisor</p>
    </div>
    """,
    unsafe_allow_html=True
)

# ----------------- SIDEBAR -----------------
nn.sidebar.markdown("### 🚜 Field Selector")
fields_list = db.get_fields()

if not fields_list:
    nn.sidebar.warning("No fields registered. Please go to Field Management tab to add one.")
    selected_field = None
else:
    field_names = [f"{f['name']} ({f['crop_type']})" for f in fields_list]
    selected_name = nn.sidebar.selectbox("Select Active Field Model", field_names)
    # Get selected field dict
    selected_idx = field_names.index(selected_name)
    selected_field = fields_list[selected_idx]

nn.sidebar.markdown("---")

# Quick Field Summary in Sidebar
if selected_field:
    latest_read = db.get_latest_reading(selected_field["id"])
    if latest_read:
        # Run recommendation diagnostics to get status & health score
        analysis = rec_engine.analyze_soil(
            selected_field["crop_type"],
            latest_read["moisture"],
            latest_read["nitrogen"],
            latest_read["phosphorus"],
            latest_read["potassium"],
            latest_read["ph"]
        )
        
        nn.sidebar.markdown(f"**Crop**: `{selected_field['crop_type']}`")
        nn.sidebar.markdown(f"**Soil Type**: `{selected_field['soil_type']}`")
        nn.sidebar.markdown(f"**Area**: `{selected_field['area_acres']} Acres`")
        
        # Display health score circular widget or custom progress bar
        nn.sidebar.markdown(f"**Field Status**: <span style='color:{analysis['status_color']}; font-weight:bold;'>{analysis['status']}</span>", unsafe_allow_html=True)
        nn.sidebar.progress(analysis["health_score"] / 100.0)
        nn.sidebar.markdown(f"**Health Score**: `{analysis['health_score']}/100`")
    else:
        nn.sidebar.info("No soil readings yet. Add one in Field Management.")
else:
    nn.sidebar.info("Create a field to start monitoring.")

nn.sidebar.markdown("---")
# Quick System Info
nn.sidebar.markdown("### ⚙️ Engine State")
nn.sidebar.markdown(f"**AI Core Mode**: `{nn.session_state['model_choice']}`")
if llm_model.HAS_TRANSFORMERS:
    nn.sidebar.success("PyTorch & Transformers: **OK**")
else:
    nn.sidebar.info("Running in offline-optimized mode")

# ----------------- MAIN PAGES TABS -----------------
tab1, tab2, tab3, tab4 = nn.tabs([
    "🌾 Twin Dashboard", 
    "🚜 Field Management", 
    "💬 AI Twin Advisor", 
    "⚙️ System Settings"
])

# ==========================================
# TAB 1: TWIN DASHBOARD
# ==========================================
with tab1:
    if not selected_field:
        nn.warning("Please add an agricultural field under 'Field Management' to populate the dashboard.")
    else:
        latest_read = db.get_latest_reading(selected_field["id"])
        
        if not latest_read:
            nn.info("Selected field does not have any sensor data. Please add readings in 'Field Management'.")
        else:
            # 1. Diagnostic Analysis
            analysis = rec_engine.analyze_soil(
                selected_field["crop_type"],
                latest_read["moisture"],
                latest_read["nitrogen"],
                latest_read["phosphorus"],
                latest_read["potassium"],
                latest_read["ph"]
            )
            
            # Overview Grid
            col1, col2 = nn.columns([1, 2])
            
            with col1:
                # Gauge indicator
                nn.markdown("<div class='glass-card'>", unsafe_allow_html=True)
                gauge_fig = charts.create_health_gauge(
                    analysis["health_score"],
                    analysis["status"],
                    analysis["status_color"]
                )
                nn.plotly_chart(gauge_fig, use_container_width=True)
                nn.markdown("</div>", unsafe_allow_html=True)
                
            with col2:
                # 5 glowing metric cards
                nn.markdown("<div class='glass-card'>", unsafe_allow_html=True)
                nn.markdown("<h3 class='section-header'>📡 Live Telemetry Model</h3>", unsafe_allow_html=True)
                
                m_col1, m_col2, m_col3 = nn.columns(3)
                m_col4, m_col5, _ = nn.columns(3)
                
                # Helper function for custom styled metrics
                def render_metric(col, label, value, status, unit=""):
                    color_map = {
                        "Optimal": "#34D399",
                        "Deficient": "#F87171",
                        "Excessive": "#EF4444",
                        "Acidic": "#60A5FA",
                        "Alkaline": "#F59E0B"
                    }
                    status_color = color_map.get(status, "#CBD5E1")
                    col.markdown(
                        f"""
                        <div class='metric-container'>
                            <div>
                                <div class='metric-label'>{label}</div>
                                <div class='metric-value'>{value}{unit}</div>
                            </div>
                            <span class='metric-trend' style='color:{status_color}; background-color:{status_color}22;'>{status}</span>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                
                render_metric(m_col1, "Soil Moisture", latest_read["moisture"], analysis["diagnostics"].get("moisture", "Optimal"), "%")
                render_metric(m_col2, "Nitrogen (N)", latest_read["nitrogen"], analysis["diagnostics"].get("nitrogen", "Optimal"), " mg/kg")
                render_metric(m_col3, "Phosphorus (P)", latest_read["phosphorus"], analysis["diagnostics"].get("phosphorus", "Optimal"), " mg/kg")
                render_metric(m_col4, "Potassium (K)", latest_read["potassium"], analysis["diagnostics"].get("potassium", "Optimal"), " mg/kg")
                render_metric(m_col5, "Soil pH", latest_read["ph"], analysis["diagnostics"].get("ph", "Optimal"))
                
                nn.markdown("</div>", unsafe_allow_html=True)
            
            # Charts row
            col_chart1, col_chart2 = nn.columns(2)
            
            # Fetch soil reading history
            history_data = db.get_soil_history(selected_field["id"])
            
            with col_chart1:
                nn.markdown("<div class='glass-card'>", unsafe_allow_html=True)
                moisture_fig = charts.create_moisture_trend(history_data)
                nn.plotly_chart(moisture_fig, use_container_width=True)
                nn.markdown("</div>", unsafe_allow_html=True)
                
            with col_chart2:
                nn.markdown("<div class='glass-card'>", unsafe_allow_html=True)
                nutrient_fig = charts.create_nutrient_comparison(latest_read, analysis["optimals"])
                nn.plotly_chart(nutrient_fig, use_container_width=True)
                nn.markdown("</div>", unsafe_allow_html=True)
                
            # Weather and Recommendations Row
            col_weather, col_recs = nn.columns([1, 1])
            
            with col_weather:
                nn.markdown("<div class='glass-card'>", unsafe_allow_html=True)
                nn.markdown("<h3 class='section-header'>🌤️ Weather Diagnostics</h3>", unsafe_allow_html=True)
                
                # Fetch Weather
                w_data = weather_api.fetch_weather(city_name=nn.session_state["weather_city"])
                curr_w = w_data["current"]
                
                # Render current weather
                w_col1, w_col2 = nn.columns([1, 2])
                with w_col1:
                    nn.image(curr_w["icon_url"], width=90)
                    nn.markdown(f"**{curr_w['description']}**")
                with w_col2:
                    nn.markdown(f"### {curr_w['temp']} °C")
                    nn.markdown(f"💧 Humidity: **{curr_w['humidity']}%**")
                    nn.markdown(f"💨 Wind: **{curr_w['wind_speed']} km/h**")
                    nn.markdown(f"📍 Location: **{w_data['location']}**")
                    if w_data["is_mock"]:
                        nn.caption("⚠️ Displaying offline simulated weather")
                
                nn.markdown("---")
                # Outlook Chart
                forecast_fig = charts.create_weather_forecast_chart(w_data["forecast"])
                nn.plotly_chart(forecast_fig, use_container_width=True)
                
                nn.markdown("</div>", unsafe_allow_html=True)
                
            with col_recs:
                nn.markdown("<div class='glass-card'>", unsafe_allow_html=True)
                nn.markdown("<h3 class='section-header'>💡 Smart Recommendations</h3>", unsafe_allow_html=True)
                
                nn.markdown("##### Expert Agronomy System Analysis:")
                for rec in analysis["recommendations"]:
                    alert_class = "success"
                    if "Deficient" in rec or "Acidic" in rec or "Alkaline" in rec or "Deficit" in rec:
                        alert_class = "warning"
                    if "Waterlogged" in rec or "Excess" in rec:
                        alert_class = "danger"
                        
                    nn.markdown(
                        f"""
                        <div class="recommendation-alert {alert_class}">
                            {rec}
                        </div>
                        """, 
                        unsafe_allow_html=True
                    )
                    
                # Include a forecast notice if rain is expected
                rainy_days = [d["date"] for d in w_data["forecast"] if d["pop"] > 50]
                if rainy_days:
                    nn.markdown(
                        f"""
                        <div class="recommendation-alert success">
                            ☔ <b>Precipitation Forecast Alert</b>: High rain probability (>50%) detected for <b>{', '.join(rainy_days[:2])}</b>. 
                            Adjust your irrigation schedules accordingly to prevent nutrient leaching.
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                
                nn.markdown("</div>", unsafe_allow_html=True)

# ==========================================
# TAB 2: FIELD MANAGEMENT
# ==========================================
with tab2:
    nn.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    nn.markdown("<h3 class='section-header'>🚜 Manage Farm Fields</h3>", unsafe_allow_html=True)
    
    col_add, col_list = nn.columns([1, 1])
    
    with col_add:
        nn.markdown("##### 🌾 Add New Field Model")
        with nn.form("add_field_form", clear_on_submit=True):
            f_name = nn.text_input("Field Name", placeholder="e.g. South Pasture")
            f_crop = nn.selectbox("Crop Type", list(rec_engine.CROP_OPTIMALS.keys()))
            f_area = nn.number_input("Field Area (Acres)", min_value=0.1, max_value=1000.0, value=10.0, step=0.5)
            f_soil = nn.selectbox("Soil Type", ["Loam", "Clay Loam", "Sandy Loam", "Silt Loam", "Sandy Clay"])
            
            submitted = nn.form_submit_button("Create Twin Model")
            if submitted:
                if f_name.strip():
                    new_id = db.add_field(f_name, f_crop, f_area, f_soil)
                    # Automatically add a default first reading
                    opt = rec_engine.CROP_OPTIMALS[f_crop]
                    # Mid-points for healthy start
                    mid_moist = (opt["moisture"][0] + opt["moisture"][1]) / 2.0
                    mid_n = (opt["nitrogen"][0] + opt["nitrogen"][1]) / 2.0
                    mid_p = (opt["phosphorus"][0] + opt["phosphorus"][1]) / 2.0
                    mid_k = (opt["potassium"][0] + opt["potassium"][1]) / 2.0
                    mid_ph = (opt["ph"][0] + opt["ph"][1]) / 2.0
                    db.add_soil_reading(new_id, round(mid_moist, 1), round(mid_n, 1), round(mid_p, 1), round(mid_k, 1), round(mid_ph, 2))
                    
                    nn.success(f"Field Model '{f_name}' registered successfully!")
                    nn.rerun()
                else:
                    nn.error("Please enter a valid field name.")
                    
    with col_list:
        nn.markdown("##### 📋 Active Field Twin Profiles")
        if not fields_list:
            nn.info("No field profiles created yet.")
        else:
            fields_df = pd.DataFrame(fields_list)
            # Reformat columns for cleaner view
            fields_df.columns = ["ID", "Field Name", "Crop Type", "Area (Acres)", "Soil Type", "Date Created"]
            nn.dataframe(fields_df, use_container_width=True, hide_index=True)
            
            # Delete field selection
            nn.markdown("##### 🗑️ Remove Field Model")
            del_name = nn.selectbox("Choose Field to Delete", [f["name"] for f in fields_list], key="del_select")
            if nn.button("Confirm Delete Field", type="secondary"):
                to_del = next(f for f in fields_list if f["name"] == del_name)
                db.delete_field(to_del["id"])
                nn.success(f"Deleted field model '{del_name}'")
                nn.rerun()
                
    nn.markdown("</div>", unsafe_allow_html=True)
    
    # Sensor simulation section
    if selected_field:
        nn.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        nn.markdown(f"<h3 class='section-header'>📡 Update Soil Sensor Telemetry: {selected_field['name']}</h3>", unsafe_allow_html=True)
        
        opt_vals = rec_engine.CROP_OPTIMALS[selected_field["crop_type"]]
        latest_vals = db.get_latest_reading(selected_field["id"]) or {
            "moisture": 45.0, "nitrogen": 50.0, "phosphorus": 30.0, "potassium": 120.0, "ph": 6.5
        }
        
        nn.markdown(f"Simulate incoming readings. Standard healthy range for `{selected_field['crop_type']}` is displayed next to each slider.")
        
        col_s1, col_s2, col_s3 = nn.columns(3)
        col_s4, col_s5 = nn.columns(2)
        
        sim_moist = col_s1.slider(
            "Soil Moisture (%)", 
            0.0, 100.0, float(latest_vals["moisture"]), 1.0, 
            help=f"Target: {opt_vals['moisture'][0]}% - {opt_vals['moisture'][1]}%"
        )
        sim_n = col_s2.slider(
            "Nitrogen (N) (mg/kg)", 
            0.0, 150.0, float(latest_vals["nitrogen"]), 1.0,
            help=f"Target: {opt_vals['nitrogen'][0]} - {opt_vals['nitrogen'][1]} mg/kg"
        )
        sim_p = col_s3.slider(
            "Phosphorus (P) (mg/kg)", 
            0.0, 120.0, float(latest_vals["phosphorus"]), 1.0,
            help=f"Target: {opt_vals['phosphorus'][0]} - {opt_vals['phosphorus'][1]} mg/kg"
        )
        sim_k = col_s4.slider(
            "Potassium (K) (mg/kg)", 
            0.0, 300.0, float(latest_vals["potassium"]), 1.0,
            help=f"Target: {opt_vals['potassium'][0]} - {opt_vals['potassium'][1]} mg/kg"
        )
        sim_ph = col_s5.slider(
            "Soil pH", 
            3.0, 10.0, float(latest_vals["ph"]), 0.1,
            help=f"Target: {opt_vals['ph'][0]} - {opt_vals['ph'][1]}"
        )
        
        # Sim custom date to allow retroactively building history if desired
        sim_date = nn.checkbox("Modify simulation timestamp?")
        sim_timestamp = None
        if sim_date:
            sim_d = nn.date_input("Date", datetime.now())
            sim_t = nn.time_input("Time", datetime.now().time())
            sim_timestamp = datetime.combine(sim_d, sim_t).strftime("%Y-%m-%d %H:%M:%S")
            
        if nn.button("Transmit Sensor Telemetry", type="primary"):
            db.add_soil_reading(
                selected_field["id"], 
                round(sim_moist, 1), 
                round(sim_n, 1), 
                round(sim_p, 1), 
                round(sim_k, 1), 
                round(sim_ph, 2),
                timestamp=sim_timestamp
            )
            nn.success("Telemetry log saved to database history!")
            nn.rerun()
            
        nn.markdown("</div>", unsafe_allow_html=True)

# ==========================================
# TAB 3: AI TWIN ADVISOR
# ==========================================
with tab3:
    nn.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    nn.markdown("<h3 class='section-header'>💬 AgriTwin AI Agent Chat</h3>", unsafe_allow_html=True)
    
    if not selected_field:
        nn.info("Please select or register a field in the sidebar to activate the AI Agent chat context.")
    else:
        # Load messages
        chat_log = db.get_chat_history()
        
        # Display chat interface
        for msg in chat_log:
            with nn.chat_message(msg["role"]):
                nn.markdown(msg["content"])
                
        # Ask question
        user_input = nn.chat_input("Ask AgriTwin AI about soil, watering, fertilizers, or diseases...")
        
        if user_input:
            # 1. Display user query
            with nn.chat_message("user"):
                nn.markdown(user_input)
            db.add_chat_message("user", user_input)
            
            # 2. Get active field stats to supply context to the LLM model
            latest_read = db.get_latest_reading(selected_field["id"])
            w_data = weather_api.fetch_weather(city_name=nn.session_state["weather_city"])
            
            context_data = {
                "field_name": selected_field["name"],
                "crop": selected_field["crop_type"],
                "weather_desc": w_data["current"]["description"],
                "weather_temp": w_data["current"]["temp"]
            }
            
            if latest_read:
                context_data.update({
                    "moisture": latest_read["moisture"],
                    "nitrogen": latest_read["nitrogen"],
                    "phosphorus": latest_read["phosphorus"],
                    "potassium": latest_read["potassium"],
                    "ph": latest_read["ph"]
                })
                # Include diagnostics score
                analysis = rec_engine.analyze_soil(
                    selected_field["crop_type"],
                    latest_read["moisture"],
                    latest_read["nitrogen"],
                    latest_read["phosphorus"],
                    latest_read["potassium"],
                    latest_read["ph"]
                )
                context_data.update({
                    "health_score": analysis["health_score"],
                    "status": analysis["status"]
                })
            
            # 3. Request LLM response
            with nn.chat_message("assistant"):
                message_placeholder = nn.empty()
                message_placeholder.markdown("🔍 *AgriTwin is reading field sensors and consulting agronomy manuals...*")
                
                # Fetch model interface
                with nn.spinner("Thinking..."):
                    model = llm_model.get_advisor_model(nn.session_state["model_choice"])
                    response = model.generate_response(user_input, context_data)
                
                # Render answer
                message_placeholder.markdown(response)
                
            db.add_chat_message("assistant", response)
            nn.rerun()
            
        # Add clear log button at base
        nn.markdown("---")
        col_clear, _ = nn.columns([1, 4])
        if col_clear.button("Clear Chat Logs", type="secondary"):
            db.clear_chat_history()
            nn.rerun()
            
    nn.markdown("</div>", unsafe_allow_html=True)

# ==========================================
# TAB 4: SYSTEM SETTINGS
# ==========================================
with tab4:
    nn.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    nn.markdown("<h3 class='section-header'>⚙️ System Configuration</h3>", unsafe_allow_html=True)
    
    col_settings_left, col_settings_right = nn.columns(2)
    
    with col_settings_left:
        nn.markdown("##### 🌤️ OpenWeather Configuration")
        api_val = nn.text_input(
            "OpenWeather API Key", 
            value=weather_api.OPENWEATHER_API_KEY, 
            type="password",
            help="Get your key at https://openweathermap.org"
        )
        city_val = nn.text_input("Active Farm City", value=nn.session_state["weather_city"])
        
        # Save Button
        if nn.button("Apply API Settings"):
            os.environ["OPENWEATHER_API_KEY"] = api_val
            weather_api.OPENWEATHER_API_KEY = api_val
            nn.session_state["weather_city"] = city_val
            nn.success("Weather settings updated successfully!")
            nn.rerun()
            
    with col_settings_right:
        nn.markdown("##### 🧠 AI Model Engine")
        
        model_options = ["Simulator (Instant, Offline)", "TinyLlama Local Model (Requires Hugging Face Setup)"]
        default_index = 0 if nn.session_state["model_choice"] == "Simulator" else 1
        
        model_choice_select = nn.radio(
            "Select Inference Core",
            options=model_options,
            index=default_index,
            help="Running the TinyLlama model locally requires a download (~2.2GB) and around 4GB of free RAM/VRAM."
        )
        
        model_choice_key = "Simulator" if "Simulator" in model_choice_select else "TinyLlama"
        
        if nn.button("Apply Model Settings"):
            nn.session_state["model_choice"] = model_choice_key
            nn.success(f"Inference core switched to **{model_choice_key}**!")
            nn.rerun()
            
    # Technical specs check
    nn.markdown("---")
    nn.markdown("##### 💻 Local Environment Diagnostics")
    
    diag_col1, diag_col2, diag_col3 = nn.columns(3)
    
    # 1. Transformers check
    if llm_model.HAS_TRANSFORMERS:
        import torch
        diag_col1.metric("HF Transformers & PyTorch", "Installed", help="Ready to run local models")
        
        # 2. CUDA check
        if torch.cuda.is_available():
            diag_col2.metric("GPU Acceleration (CUDA)", "Active ✅", torch.cuda.get_device_name(0))
        else:
            diag_col2.metric("GPU Acceleration (CUDA)", "Inactive ❌", "CPU Fallback Mode")
            
        # 3. Torch Device
        device_str = "CPU Threading" if not torch.cuda.is_available() else "VRAM Allocation"
        diag_col3.metric("Execution Target", device_str, f"Torch v{torch.__version__}")
    else:
        diag_col1.metric("HF Transformers & PyTorch", "Missing ❌", "Install via requirements.txt")
        diag_col2.metric("GPU Acceleration (CUDA)", "Unavailable", "N/A")
        diag_col3.metric("Execution Target", "Rules-Based Simulator Only", "N/A")
        nn.info("💡 Run `pip install -r requirements.txt` to install local TinyLlama requirements.")
        
    nn.markdown("</div>", unsafe_allow_html=True)

# ----------------- FOOTER -----------------
nn.markdown(
    f"""
    <div class="footer-text">
        AgriTwin AI Dashboard • Created in 2026 • Local Time: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    </div>
    """,
    unsafe_allow_html=True
)
