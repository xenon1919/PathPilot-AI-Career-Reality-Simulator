import streamlit as st
from openai import OpenAI
from dotenv import load_dotenv
import os
import json
import matplotlib.pyplot as plt

# Load environment variables
load_dotenv()

# Connect to OpenRouter
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENAI_API_KEY")
)

# Career Comparison Function
def compare_careers(careers_data, user_risk_tolerance):
    """
    Compares 3 career paths based on risk, salary, and growth potential.
    Returns a dictionary with comparison metrics for each career.
    """
    comparisons = []
    
    for idx, career in enumerate(careers_data):
        # Parse salary range
        salary_text = career.get('salary_range', '$0 - $0')
        salary_avg = 0
        try:
            # Extract numbers from salary string
            import re
            numbers = re.findall(r'\$([\d,]+)', salary_text)
            if len(numbers) >= 2:
                low = int(numbers[0].replace(',', ''))
                high = int(numbers[1].replace(',', ''))
                salary_avg = (low + high) / 2
        except:
            salary_avg = 50000  # default
        
        # Calculate risk score (1-10)
        risk_score = 5  # default medium
        job_outlook = career.get('job_outlook', '').lower()
        industry = career.get('industry', '').lower()
        
        # Risk indicators
        high_risk_words = ['startup', 'emerging', 'new', 'volatile', 'competitive', 'uncertain']
        low_risk_words = ['stable', 'established', 'government', 'healthcare', 'education', 'growing demand']
        
        high_risk_count = sum(1 for word in high_risk_words if word in job_outlook or word in industry)
        low_risk_count = sum(1 for word in low_risk_words if word in job_outlook or word in industry)
        
        risk_score = 5 + (high_risk_count * 1.5) - (low_risk_count * 1.5)
        risk_score = max(1, min(10, risk_score))  # clamp between 1-10
        
        # Calculate growth potential (1-10)
        growth_score = 5  # default
        growth_words = ['high demand', 'growing', 'expanding', 'increasing', 'strong outlook', 'rapid growth']
        decline_words = ['declining', 'saturated', 'limited', 'slow growth']
        
        growth_count = sum(1 for word in growth_words if word in job_outlook)
        decline_count = sum(1 for word in decline_words if word in job_outlook)
        
        growth_score = 5 + (growth_count * 2) - (decline_count * 2)
        growth_score = max(1, min(10, growth_score))
        
        # Time to proficiency (based on roadmap complexity)
        roadmap_length = len(career.get('roadmap', []))
        time_to_proficiency = "1-2 years" if roadmap_length <= 4 else "2-3 years"
        
        # Risk alignment with user preference
        risk_alignment = "Aligned"
        if user_risk_tolerance == "Low" and risk_score > 6:
            risk_alignment = "Higher than preference"
        elif user_risk_tolerance == "High" and risk_score < 4:
            risk_alignment = "Lower than preference"
        elif user_risk_tolerance == "Medium" and (risk_score < 3 or risk_score > 7):
            risk_alignment = "Outside preference range"
        
        comparisons.append({
            'role': career.get('role', f'Career {idx+1}'),
            'salary_avg': salary_avg,
            'risk_score': round(risk_score, 1),
            'growth_score': round(growth_score, 1),
            'time_to_proficiency': time_to_proficiency,
            'risk_alignment': risk_alignment,
            'skills_count': len(career.get('skills', []))
        })
    
    return comparisons

# UI Setup
st.set_page_config(
    page_title="PathPilot - AI Career Advisor", 
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Header Section with improved styling
st.markdown("""
    <style>
    .main-header {
        text-align: center;
        padding: 2rem 0 1rem 0;
    }
    .subtitle {
        text-align: center;
        color: #666;
        font-size: 1.2rem;
        margin-bottom: 2rem;
    }
    </style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-header"><h1>🚀 PathPilot — AI Career Reality Simulator</h1></div>', unsafe_allow_html=True)
st.markdown('<p class="subtitle">Explore personalized career futures based on your unique profile</p>', unsafe_allow_html=True)

# Input Section with better organization
st.markdown("### 📝 Tell Us About Yourself")
st.markdown("")

col1, col2 = st.columns([2, 1])

with col1:
    confusion = st.text_area(
        "What's your biggest career confusion? 🤔",
        placeholder="e.g., Should I switch from marketing to tech? I'm not sure if my skills are transferable...",
        height=100,
        help="Be specific about your concerns or questions"
    )

with col2:
    risk = st.selectbox(
        "Risk Tolerance 🎯",
        ["Low", "Medium", "High"],
        help="Low: Prefer stable paths | Medium: Open to some risk | High: Ready for big changes"
    )
    st.markdown("")

col3, col4 = st.columns(2)

with col3:
    skills = st.text_input(
        "Your Current Skills 💪",
        placeholder="e.g., Python, Project Management, Communication",
        help="List your main skills separated by commas"
    )

with col4:
    interests = st.text_input(
        "What Excites You? ✨",
        placeholder="e.g., Problem solving, helping people, creative work",
        help="What activities or topics energize you?"
    )

st.markdown("")

# Button with better styling
col_button1, col_button2, col_button3 = st.columns([2, 1, 2])
with col_button2:
    generate_button = st.button("🔮 Generate Career Paths", type="primary", use_container_width=True)

if generate_button:

    if confusion.strip() == "":
        st.warning("⚠️ Please describe your career confusion first.")
    else:
        try:
            with st.spinner("🔮 Analyzing your profile and generating career paths..."):

                prompt = f"""
You are a career advisor AI. Based on the user's profile, generate 3 realistic and diverse career paths.

IMPORTANT:
- Return ONLY valid JSON (no markdown, no code blocks, no extra text)
- Each career should be distinct and tailored to the user's profile
- Consider their current skills as a starting point
- Align careers with their interests and risk tolerance
- Provide realistic, actionable roadmaps with specific timeframes
- Use real-world salary data (USD, annual)

USER PROFILE:
- Career Confusion: {confusion}
- Current Skills: {skills if skills else "None specified"}
- Interests: {interests if interests else "Open to various fields"}
- Risk Tolerance: {risk}

RISK INTERPRETATION:
- Low: Stable industries, traditional paths, gradual transitions
- Medium: Growing fields, some entrepreneurial options, moderate pivots
- High: Emerging tech, startups, significant career shifts

JSON STRUCTURE (return exactly this format):

{{
  "careers": [
    {{
      "role": "Specific Job Title",
      "industry": "Industry sector",
      "roadmap": [
        "Month 1-3: Specific first step with actionable detail",
        "Month 4-6: Next milestone with clear goal",
        "Month 7-12: Mid-term achievement",
        "Year 2: Advanced step with measurable outcome",
        "Year 3+: Expert level or leadership transition"
      ],
      "skills": ["Skill 1 aligned with user's current abilities", "New skill to develop", "Advanced skill to master"],
      "salary_range": "$XX,000 - $XX,000 (realistic range for entry to 3 years experience)",
      "day_in_life": "A realistic, detailed paragraph (100-150 words) describing a typical day in this role. Include: morning routine, key tasks, meetings/collaboration style, challenges faced, tools used, and how the day ends. Make it vivid and authentic.",
      "learning_resources": ["Specific online course or certification", "Book or learning platform", "Community or practice method"],
      "job_outlook": "Brief statement on market demand and growth (1-2 sentences)",
      "compatibility_score": 85,
      "regret_risk": "Low",
      "growth_confidence": "High"
    }}
  ]
}}

SCORING INSTRUCTIONS (CRITICAL):

1. **compatibility_score** (0-100):
   - Reflect how strongly the career aligns with user's interests, strengths, personality, goals, and current skills
   - 90-100: Exceptional fit, strong alignment across all factors
   - 75-89: Strong fit, good alignment with most factors
   - 60-74: Moderate fit, some alignment but requires development
   - 40-59: Weak fit, significant gaps or misalignment
   - 0-39: Poor fit, major misalignment

2. **regret_risk** ("Low", "Medium", "High"):
   - High: Weak alignment with user profile OR unstable industry OR unclear/risky path
   - Medium: Partial alignment OR moderate uncertainty OR requires significant pivot
   - Low: Strong fit AND clear trajectory AND stable/growing industry

3. **growth_confidence** ("Low", "Medium", "High"):
   - High: Strong market demand, future-proof skills, expanding industry, high scalability
   - Medium: Moderate demand, some uncertainty, steady industry growth
   - Low: Declining demand, automation risk, saturated market, limited scalability

Compatibility score should reflect how well the career matches the user's profile based on their stated confusion, skills, interests, and risk tolerance.
Regret risk should be estimated based on mismatch probability, industry stability, and career path clarity.
Growth confidence should be derived from industry demand, future relevance, skill scalability, and market expansion trends.

Generate exactly 3 career options with varying risk levels and pathways. Ensure all fields are filled with realistic, specific information and accurate scoring based on the user's profile."""

            # ==========================================
            # Robust API Call with Error Handling
            # ==========================================
            try:
                response = client.chat.completions.create(
                    model="openai/gpt-4o-mini",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.7,
                    max_tokens=3000,
                    timeout=30.0  # 30 second timeout
                )
                
                # Check if response is valid
                if not response or not response.choices:
                    st.error("❌ **API Error:** Received empty response from AI. Please try again.")
                    st.stop()
                
                result = response.choices[0].message.content
                
                if not result or result.strip() == "":
                    st.error("❌ **API Error:** Received empty content from AI. Please try again.")
                    st.stop()
                
            except TimeoutError:
                st.error("⏱️ **Timeout Error:** The request took too long. Please check your connection and try again.")
                st.stop()
            except Exception as api_error:
                error_msg = str(api_error).lower()
                
                # Handle specific error types
                if "api key" in error_msg or "authentication" in error_msg:
                    st.error("🔑 **Authentication Error:** Invalid API key. Please check your configuration.")
                elif "rate limit" in error_msg or "429" in error_msg:
                    st.error("⚠️ **Rate Limit:** Too many requests. Please wait a moment and try again.")
                elif "network" in error_msg or "connection" in error_msg:
                    st.error("🌐 **Network Error:** Unable to connect to the API. Please check your internet connection.")
                elif "model" in error_msg:
                    st.error("🤖 **Model Error:** The AI model is unavailable. Please try again later.")
                else:
                    st.error(f"❌ **API Error:** {api_error}")
                
                with st.expander("🔍 Technical Details"):
                    st.code(str(api_error))
                st.stop()

            # ==========================================
            # Robust JSON Parsing with Validation
            # ==========================================
            try:
                # Clean the response (remove markdown code blocks if present)
                cleaned_result = result.strip()
                if cleaned_result.startswith("```"):
                    # Remove markdown code block formatting
                    lines = cleaned_result.split('\n')
                    cleaned_result = '\n'.join([line for line in lines if not line.startswith('```')])
                    cleaned_result = cleaned_result.strip()
                
                # Try to find JSON in the response
                json_start = cleaned_result.find('{')
                json_end = cleaned_result.rfind('}') + 1
                
                if json_start == -1 or json_end == 0:
                    raise ValueError("No JSON found in response")
                
                json_str = cleaned_result[json_start:json_end]
                data = json.loads(json_str)
                
            except json.JSONDecodeError as json_error:
                st.error("❌ **JSON Parsing Error:** The AI response wasn't in the correct format.")
                with st.expander("🔍 Details"):
                    st.write(f"**Error:** {json_error}")
                    st.write("**Raw Response:**")
                    st.code(result, language="text")
                    st.info("💡 **Tip:** Try generating again. If the problem persists, the AI model may be experiencing issues.")
                st.stop()
            except Exception as parse_error:
                st.error(f"❌ **Parsing Error:** {parse_error}")
                with st.expander("🔍 Raw Response"):
                    st.code(result, language="text")
                st.stop()

            # ==========================================
            # Validate JSON Structure
            # ==========================================
            try:
                # Check if "careers" key exists
                if "careers" not in data:
                    raise KeyError("Missing 'careers' key in response")
                
                # Check if we have exactly 3 careers
                if not isinstance(data["careers"], list):
                    raise TypeError("'careers' should be a list")
                
                if len(data["careers"]) == 0:
                    raise ValueError("No career paths were generated")
                
                # Pad with default if less than 3 careers
                while len(data["careers"]) < 3:
                    st.warning(f"⚠️ Only {len(data['careers'])} career path(s) generated. Expected 3.")
                    data["careers"].append({
                        "role": f"Career Option {len(data['careers']) + 1}",
                        "industry": "General",
                        "roadmap": ["Information not available"],
                        "skills": ["To be determined"],
                        "salary_range": "Not specified",
                        "day_in_life": "Career details are being generated. Please try again.",
                        "learning_resources": [],
                        "job_outlook": "Please generate again for complete information."
                    })
                    if len(data["careers"]) >= 3:
                        break
                
                # Validate each career has required fields including new scoring fields
                required_fields = ["role", "roadmap", "skills", "salary_range", "day_in_life", "compatibility_score", "regret_risk", "growth_confidence"]
                for idx, career in enumerate(data["careers"][:3]):  # Only use first 3
                    for field in required_fields:
                        if field not in career or not career[field]:
                            # Provide default values
                            defaults = {
                                "role": f"Career Path {idx + 1}",
                                "industry": "Various",
                                "roadmap": ["Step 1: Begin exploration", "Step 2: Develop skills", "Step 3: Gain experience"],
                                "skills": ["To be determined"],
                                "salary_range": "Varies by location and experience",
                                "day_in_life": "Details to be provided upon regeneration.",
                                "learning_resources": [],
                                "job_outlook": "Market conditions vary.",
                                "compatibility_score": 50,
                                "regret_risk": "Medium",
                                "growth_confidence": "Medium"
                            }
                            career[field] = defaults[field]
                    
                    # Ensure fields are the correct type
                    if not isinstance(career.get("roadmap", []), list):
                        career["roadmap"] = [str(career["roadmap"])]
                    if not isinstance(career.get("skills", []), list):
                        career["skills"] = [str(career["skills"])]
                    if not isinstance(career.get("learning_resources", []), list):
                        career["learning_resources"] = []
                
                # Limit to 3 careers
                data["careers"] = data["careers"][:3]
                
            except Exception as validation_error:
                st.error(f"❌ **Data Validation Error:** {validation_error}")
                st.warning("⚠️ The AI response structure was unexpected. Please try generating again.")
                with st.expander("🔍 Response Data"):
                    st.json(data)
                st.stop()

            # =========================
            # Career Cards with Improved Layout
            # =========================
            st.markdown("---")
            st.markdown("## 🚀 Your Career Futures")
            st.markdown("Explore three personalized career paths tailored to your profile")
            st.markdown("")
            
            # Add custom CSS for better card styling
            st.markdown("""
                <style>
                .career-card {
                    padding: 1.5rem;
                    border-radius: 10px;
                    background-color: #f8f9fa;
                    margin-bottom: 1rem;
                }
                .skill-badge {
                    display: inline-block;
                    padding: 0.25rem 0.75rem;
                    margin: 0.25rem;
                    background-color: #e3f2fd;
                    border-radius: 15px;
                    font-size: 0.85rem;
                    color: #1976d2;
                }
                .roadmap-step {
                    padding: 0.5rem 0;
                    border-left: 3px solid #4caf50;
                    padding-left: 1rem;
                    margin-bottom: 0.5rem;
                }
                </style>
            """, unsafe_allow_html=True)

            col1, col2, col3 = st.columns(3, gap="large")

            for idx, (col, career) in enumerate(zip([col1, col2, col3], data["careers"])):
                with col:
                    # Career Header with Container
                    with st.container():
                        st.markdown(f"### 💼 {career['role']}")
                        st.caption(f"🏢 {career.get('industry', 'Various Industries')}")
                        st.markdown("")
                        
                        # Salary highlight in colored box
                        st.success(f"**💰 {career['salary_range']}**")
                        
                        st.markdown("---")
                        
                        # Career Metrics - Decision Intelligence
                        st.markdown("#### 📊 **Career Metrics**")
                        
                        # Compatibility Score with color coding
                        score = career.get('compatibility_score', 50)
                        if score >= 75:
                            st.metric("🎯 Compatibility Score", f"{score}%", delta="Strong Fit", delta_color="normal")
                        elif score >= 60:
                            st.metric("🎯 Compatibility Score", f"{score}%", delta="Good Fit", delta_color="normal")
                        else:
                            st.metric("🎯 Compatibility Score", f"{score}%", delta="Moderate Fit", delta_color="off")
                        
                        # Regret Risk with color-coded display
                        regret = career.get('regret_risk', 'Medium')
                        col_risk1, col_risk2 = st.columns([1, 2])
                        with col_risk1:
                            if regret == "Low":
                                st.success("✓ Low Risk")
                            elif regret == "High":
                                st.error("⚠ High Risk")
                            else:
                                st.warning("◐ Medium Risk")
                        with col_risk2:
                            st.caption("Regret Risk")
                        
                        # Growth Confidence
                        growth_conf = career.get('growth_confidence', 'Medium')
                        col_growth1, col_growth2 = st.columns([1, 2])
                        with col_growth1:
                            if growth_conf == "High":
                                st.success("📈 High")
                            elif growth_conf == "Low":
                                st.error("📉 Low")
                            else:
                                st.info("➡️ Medium")
                        with col_growth2:
                            st.caption("Growth Confidence")
                        
                        st.markdown("---")
                        
                        # Roadmap Section with better visual hierarchy
                        st.markdown("#### 🛣️ **Your Journey**")
                        roadmap_container = st.container()
                        with roadmap_container:
                            for i, step in enumerate(career["roadmap"], 1):
                                # Add timeline indicators
                                st.markdown(
                                    f'<div class="roadmap-step">**{i}.** {step}</div>', 
                                    unsafe_allow_html=True
                                )
                                if i < len(career["roadmap"]):
                                    st.markdown("↓")
                        
                        st.markdown("")
                        st.markdown("---")
                        
                        # Skills Section with pills/badges
                        st.markdown("#### 🧠 **Key Skills**")
                        skills_html = "".join([
                            f'<span class="skill-badge">{skill}</span>' 
                            for skill in career["skills"]
                        ])
                        st.markdown(skills_html, unsafe_allow_html=True)
                        st.markdown("")
                        
                        st.markdown("---")
                        
                        # Expandable sections with better icons and descriptions
                        with st.expander("📅 **A Day in the Life**", expanded=False):
                            st.write(career["day_in_life"])
                        
                        if "learning_resources" in career and career["learning_resources"]:
                            with st.expander("📚 **Learning Path**", expanded=False):
                                st.markdown("**Recommended Resources:**")
                                for resource in career["learning_resources"]:
                                    st.markdown(f"• {resource}")
                        
                        if "job_outlook" in career and career["job_outlook"]:
                            with st.expander("📈 **Market Outlook**", expanded=False):
                                st.info(career["job_outlook"])
                        
                        st.markdown("")

            # =========================
            # Career Comparison Analysis
            # =========================
            st.markdown("---")
            st.subheader("📊 Career Comparison Analysis")
            
            # Get comparison data with error handling
            try:
                comparison = compare_careers(data["careers"], risk)
                
                if not comparison or len(comparison) == 0:
                    st.warning("⚠️ Unable to generate comparison analysis. Displaying career information only.")
                else:
                    # Display comparison table
                    st.markdown("### Quick Comparison")
                    col1, col2, col3 = st.columns(3)
                    
                    for col, comp in zip([col1, col2, col3], comparison):
                        with col:
                            st.markdown(f"**{comp['role']}**")
                            st.metric("Avg Salary", f"${comp['salary_avg']:,.0f}")
                            st.metric("Risk Score", f"{comp['risk_score']}/10")
                            st.metric("Growth Score", f"{comp['growth_score']}/10")
                            st.caption(f"⏱️ {comp['time_to_proficiency']}")
                            
                            # Risk alignment indicator
                            if comp['risk_alignment'] == "Aligned":
                                st.success(f"✓ {comp['risk_alignment']}")
                            else:
                                st.warning(f"⚠️ {comp['risk_alignment']}")
                    
                    # Best match recommendation
                    st.markdown("### 🎯 Recommendation")
                    
                    # Find best match based on risk alignment and growth
                    best_match = max(comparison, key=lambda x: (
                        10 if x['risk_alignment'] == "Aligned" else 0,
                        x['growth_score'],
                        x['salary_avg']
                    ))
                    
                    st.info(f"**Best Match for Your Profile:** {best_match['role']}\n\n"
                           f"This career aligns with your {risk.lower()} risk tolerance and offers strong growth potential "
                           f"(score: {best_match['growth_score']}/10) with an average salary of ${best_match['salary_avg']:,.0f}.")
                    
            except Exception as comparison_error:
                st.warning("⚠️ **Comparison Analysis Unavailable:** Could not generate comparison metrics.")
                with st.expander("🔍 Error Details"):
                    st.write(f"Error: {comparison_error}")
                st.info("💡 Career paths are still available above. You can compare them manually.")

            # =========================
            # Compatibility Score Visualization
            # =========================
            st.markdown("---")
            st.subheader("📈 Compatibility Comparison")
            
            try:
                # Extract compatibility scores and roles
                scores = [c.get("compatibility_score", 50) for c in data["careers"]]
                roles = [c.get("role", f"Career {i+1}") for i, c in enumerate(data["careers"])]
                
                # Create bar chart
                fig, ax = plt.subplots(figsize=(10, 5))
                bars = ax.bar(roles, scores, color=['#4CAF50' if s >= 75 else '#FFC107' if s >= 60 else '#FF5722' for s in scores])
                
                ax.set_ylabel("Compatibility Score (%)", fontsize=12)
                ax.set_title("Career Fit Comparison - Decision Intelligence", fontsize=14, fontweight='bold')
                ax.set_ylim(0, 100)
                ax.axhline(y=75, color='green', linestyle='--', alpha=0.3, label='Strong Fit')
                ax.axhline(y=60, color='orange', linestyle='--', alpha=0.3, label='Good Fit')
                ax.grid(axis='y', alpha=0.3)
                ax.legend(loc='upper right')
                
                # Rotate x-axis labels for readability
                plt.xticks(rotation=15, ha='right')
                
                # Add value labels on bars
                for bar, score in zip(bars, scores):
                    height = bar.get_height()
                    ax.text(bar.get_x() + bar.get_width()/2., height,
                           f'{score}%',
                           ha='center', va='bottom', fontweight='bold')
                
                plt.tight_layout()
                st.pyplot(fig)
                plt.close(fig)
                
                # Add interpretation
                max_score_idx = scores.index(max(scores))
                max_role = roles[max_score_idx]
                max_score = scores[max_score_idx]
                
                st.info(f"🎯 **Highest Compatibility:** {max_role} with {max_score}% fit to your profile")
                
            except Exception as viz_error:
                st.warning("⚠️ Unable to generate compatibility visualization.")
                with st.expander("🔍 Error Details"):
                    st.write(f"Error: {viz_error}")

            # =========================
            # Skill Growth Projection
            # =========================
            st.markdown("---")
            st.subheader("📈 Skill Growth Projection")

            try:
                years = [1, 2, 3, 4, 5]
                growth = [20, 40, 60, 75, 90]

                fig, ax = plt.subplots(figsize=(10, 5))
                ax.plot(years, growth, marker='o', linewidth=2, markersize=8)
                ax.set_title("Projected Skill Growth Over Time")
                ax.set_xlabel("Years")
                ax.set_ylabel("Skill Level (%)")
                ax.grid(True, alpha=0.3)
                ax.set_ylim(0, 100)

                st.pyplot(fig)
                plt.close(fig)  # Clean up to prevent memory leaks
                
            except Exception as plot_error:
                st.warning("⚠️ Unable to generate skill growth chart.")
                with st.expander("🔍 Error Details"):
                    st.write(f"Error: {plot_error}")
            
            st.success("✅ **Career paths generated successfully!** Review the options above and take the first step today.")
            st.markdown("")
            st.info("💡 **Next Steps:** Choose a career path that resonates with you and start with the first item in the roadmap!")
        
        except Exception as unexpected_error:
            st.error("❌ **Unexpected Error:** Something went wrong while generating your career paths.")
            st.write("Please try again. If the problem persists, check your API configuration.")
            
            with st.expander("🔍 Technical Details"):
                st.code(str(unexpected_error))
                import traceback
                st.code(traceback.format_exc())
            
            st.info("💡 **Troubleshooting Tips:**\n"
                   "- Check that your API key is valid and has credits\n"
                   "- Try simplifying your input\n"
                   "- Refresh the page and try again\n"
                   "- Check your internet connection")