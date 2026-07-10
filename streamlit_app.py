import os
import sys
import tempfile
import streamlit as st

# ── Ensure backend directory is in path for imports ───────────────────
backend_path = os.path.join(os.path.dirname(__file__), "backend")
if backend_path not in sys.path:
    sys.path.append(backend_path)

from services.parser import parse_resume
from services.ats_checker import check_ats_compatibility
from services.keyword_matcher import analyze_keyword_match
from services.grammar_checker import check_grammar
from services.scorer import calculate_score
from services.suggestions import generate_suggestions
from services.report_generator import generate_pdf_report

# ── Streamlit Page Configuration ──────────────────────────────────────
st.set_page_config(
    page_title="AI Resume Analyzer — Executive Suite",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Custom Obsidian & Teal Executive CSS ──────────────────────────────
st.markdown("""
<style>
    /* Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Outfit:wght@500;600;700;800&display=swap');
    
    /* Root Theme */
    :root {
        --bg-main: #0B0F19;
        --bg-surface: rgba(20, 28, 46, 0.75);
        --border-color: rgba(255, 255, 255, 0.08);
        --accent-teal: #0D9488;
        --accent-cyan: #06B6D4;
    }
    
    /* Background & App Container */
    .stApp {
        background-color: #0B0F19 !important;
        color: #F8FAFC;
        font-family: 'Inter', sans-serif;
        background-image: 
            radial-gradient(circle at 15% 20%, rgba(13, 148, 136, 0.15) 0%, transparent 45%),
            radial-gradient(circle at 85% 25%, rgba(99, 102, 241, 0.12) 0%, transparent 45%),
            radial-gradient(circle at 50% 80%, rgba(6, 182, 212, 0.10) 0%, transparent 50%);
        background-attachment: fixed;
    }
    
    /* Typography */
    h1, h2, h3, h4 {
        font-family: 'Outfit', sans-serif !important;
        font-weight: 700 !important;
        letter-spacing: -0.02em !important;
    }
    
    /* Gradient Headings */
    .hero-heading {
        font-size: 3rem;
        font-weight: 800;
        background: linear-gradient(135deg, #2DD4BF, #06B6D4, #818CF8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    
    /* Cards & Containers */
    div[data-testid="stVerticalBlock"] > div[style*="background-color"] {
        background: rgba(20, 28, 46, 0.75) !important;
        backdrop-filter: blur(20px);
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 1.25rem !important;
        padding: 1.5rem !important;
        box-shadow: 0 20px 40px rgba(0, 0, 0, 0.4);
    }
    
    /* Buttons */
    div.stButton > button {
        background: linear-gradient(135deg, #0D9488, #06B6D4) !important;
        color: white !important;
        border: none !important;
        border-radius: 0.75rem !important;
        padding: 0.75rem 1.5rem !important;
        font-weight: 700 !important;
        font-size: 1.05rem !important;
        width: 100%;
        box-shadow: 0 10px 25px -5px rgba(13, 148, 136, 0.5);
        transition: all 0.3s ease;
    }
    div.stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 15px 30px -5px rgba(6, 182, 212, 0.6);
    }
    
    /* Download Button */
    div.stDownloadButton > button {
        background: rgba(13, 148, 136, 0.2) !important;
        color: #2DD4BF !important;
        border: 1px solid rgba(45, 212, 191, 0.4) !important;
        border-radius: 0.75rem !important;
        font-weight: 700 !important;
        width: 100%;
    }
    div.stDownloadButton > button:hover {
        background: #0D9488 !important;
        color: white !important;
    }
    
    /* Metrics */
    div[data-testid="stMetricValue"] {
        color: #2DD4BF !important;
        font-family: 'Outfit', sans-serif !important;
        font-weight: 800 !important;
    }
    
    /* Tags / Badges */
    .tag-match {
        display: inline-block;
        padding: 0.35rem 0.75rem;
        border-radius: 9999px;
        background: rgba(34, 197, 94, 0.15);
        color: #4ADE80;
        border: 1px solid rgba(34, 197, 94, 0.3);
        font-size: 0.85rem;
        font-weight: 600;
        margin: 0.25rem;
    }
    .tag-missing {
        display: inline-block;
        padding: 0.35rem 0.75rem;
        border-radius: 9999px;
        background: rgba(239, 68, 68, 0.15);
        color: #F87171;
        border: 1px solid rgba(239, 68, 68, 0.3);
        font-size: 0.85rem;
        font-weight: 600;
        margin: 0.25rem;
    }
    
    /* Hide Streamlit Header & Footer */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# ── Sidebar Navigation & Branding ─────────────────────────────────────
with st.sidebar:
    st.markdown("### ✨ Executive AI Suite")
    st.markdown("Powered by **PyMuPDF**, **spaCy**, **LanguageTool**, & **scikit-learn**.")
    st.markdown("---")
    st.markdown("#### ⚡ System Status")
    st.success("✔ Local NLP Engine Active")
    st.success("✔ TF-IDF Semantic Matcher Ready")
    st.success("✔ Offline Grammar JVM Loaded")
    st.markdown("---")
    st.markdown("#### 🔒 Privacy & Security")
    st.info("All files are processed in-memory or in isolated ephemeral containers. No resumes are permanently stored.")

# ── Hero Banner ───────────────────────────────────────────────────────
st.markdown('<div style="text-align: center; padding: 1rem 0 2rem 0;">'
            '<span style="padding: 0.35rem 0.9rem; border-radius: 9999px; background: rgba(99, 102, 241, 0.12); border: 1px solid rgba(99, 102, 241, 0.3); color: #818CF8; font-size: 0.75rem; font-weight: 700; text-transform: uppercase;">⚡ 100% Free Worldwide Cloud Deployment</span>'
            '<h1 class="hero-heading">Elevate Your Resume To<br>A+ ATS Perfection</h1>'
            '<p style="color: #94A3B8; font-size: 1.15rem; max-width: 700px; margin: 0 auto;">Instantly audit your resume for structural layout traps, semantic keyword gaps, and passive phrasing. Get an executive letter-graded report in seconds.</p>'
            '</div>', unsafe_allow_html=True)

# ── 2-Column Workspace Grid ───────────────────────────────────────────
col1, col2 = st.columns([1, 1], gap="large")

with col1:
    st.markdown("### 📁 1. Upload Resume Document")
    uploaded_file = st.file_uploader("Upload PDF or DOCX file (Max 5MB)", type=["pdf", "docx"], label_visibility="collapsed")
    if uploaded_file:
        file_size_kb = len(uploaded_file.getvalue()) / 1024
        st.markdown(f"**📎 Selected File:** `{uploaded_file.name}` ({file_size_kb:.1f} KB)")

with col2:
    st.markdown("### 🎯 2. Target Job Description")
    job_description = st.text_area("Paste target job requirements for semantic keyword gap matching:", height=160, placeholder="Paste job responsibilities, required skills, and qualifications here. Our TF-IDF cosine similarity engine will calculate skill alignment...", label_visibility="collapsed")
    st.markdown(f"<div style='text-align: right; font-size: 0.8rem; color: #64748B;'>{len(job_description)} characters</div>", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Audit Trigger Button ──────────────────────────────────────────────
if st.button("⚡ Run 360° Executive Audit"):
    if not uploaded_file:
        st.error("⚠️ Please upload a resume file (PDF or DOCX) in Column 1 before running the audit.")
    else:
        # Save uploaded file to temp path for parser
        file_ext = uploaded_file.name.split(".")[-1].lower()
        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_ext}") as tmp:
            tmp.write(uploaded_file.getvalue())
            tmp_path = tmp.name

        try:
            with st.status("✨ Running 360° Executive Audit...", expanded=True) as status:
                st.write("📄 1. Extracting text structure & geometry via PyMuPDF...")
                parsed_data = parse_resume(tmp_path, file_ext)
                raw_text = parsed_data.get("raw_text", "")
                
                st.write("🤖 2. Auditing ATS parser compatibility & layout traps...")
                ats_result = check_ats_compatibility(tmp_path, file_ext, parsed_data)
                
                st.write("🎯 3. Running TF-IDF semantic keyword gap analysis...")
                keyword_result = analyze_keyword_match(raw_text, job_description.trim() if hasattr(job_description, 'trim') else job_description.strip())
                
                st.write("✍️ 4. Checking grammar & professional tone via LanguageTool...")
                grammar_result = check_grammar(raw_text)
                
                st.write("📈 5. Computing final letter grade & generating recommendations...")
                score = calculate_score(parsed_data, ats_result, keyword_result)
                suggestions = generate_suggestions(parsed_data, ats_result.get("issues", []), grammar_result.get("issues", []))
                
                st.write("📥 6. Generating branded PDF report...")
                pdf_bytes = generate_pdf_report(
                    parsed_data=parsed_data,
                    score=score,
                    ats_result=ats_result,
                    keyword_result=keyword_result,
                    grammar_result=grammar_result,
                    suggestions=suggestions
                )
                
                status.update(label="✨ Executive Audit Complete!", state="complete", expanded=False)

            # Store in session state
            st.session_state["results"] = {
                "parsed": parsed_data,
                "ats": ats_result,
                "kw": keyword_result,
                "grammar": grammar_result,
                "score": score,
                "sugg": suggestions,
                "pdf": pdf_bytes,
                "filename": uploaded_file.name
            }
        except Exception as e:
            st.error(f"❌ Error during analysis: {str(e)}")
        finally:
            if os.path.exists(tmp_path):
                try: os.remove(tmp_path)
                except Exception: pass

# ── Render Results Dashboard ──────────────────────────────────────────
if "results" in st.session_state:
    res = st.session_state["results"]
    score_data = res["score"]
    
    st.markdown("---")
    st.markdown("## 📊 Executive Audit Score Dashboard")
    
    # Top Metrics Bar
    mcol1, mcol2, mcol3, mcol4 = st.columns(4)
    with mcol1:
        st.metric("🏆 Overall Score", f"{score_data.get('overall', 0)} / 100", f"Grade {score_data.get('grade', '--')}")
    with mcol2:
        st.metric("🤖 ATS Formatting", f"{score_data.get('formatting_score', 0)}%")
    with mcol3:
        st.metric("🎯 Keyword Match", f"{score_data.get('keyword_score', 0)}%")
    with mcol4:
        st.metric("✍️ Content Quality", f"{score_data.get('content_score', 0)}%")
        
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Download PDF Button
    st.download_button(
        label="📥 Download Branded PDF Report",
        data=res["pdf"],
        file_name=f"Executive_Audit_{res['filename']}.pdf",
        mime="application/pdf"
    )
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # 4 Expandable Section Cards
    tab1, tab2, tab3, tab4 = st.tabs([
        "🤖 ATS Structural Audit", 
        "🎯 Semantic Keyword Gaps", 
        "✍️ Grammar & Professional Tone", 
        "💡 Executive Recommendations"
    ])
    
    with tab1:
        ats_issues = res["ats"].get("issues", [])
        st.markdown(f"#### Found {len(ats_issues)} Structural Layout Issues")
        if not ats_issues:
            st.success("✔ No structural ATS issues detected! Your resume formatting is clean.")
        else:
            for issue in ats_issues:
                sev = issue.get("severity", "info").upper()
                st.markdown(f"- **[{sev}] {issue.get('message')}**  \n  💡 *Fix:* {issue.get('suggestion')}")
                
    with tab2:
        kw_data = res["kw"]
        if not kw_data or kw_data.get("total_jd_keywords", 0) == 0:
            st.info("ℹ️ No job description was provided. Paste a target job description on the upload screen to enable TF-IDF semantic keyword matching.")
        else:
            st.markdown(f"#### 🎯 {kw_data.get('similarity_score', 0)}% Semantic Similarity Match")
            
            st.markdown("**✔ Matched Job Keywords:**")
            matched_html = "".join([f'<span class="tag-match">✔ {k}</span>' for k in kw_data.get("matched_keywords", [])])
            st.markdown(matched_html or "*None found*", unsafe_allow_html=True)
            
            st.markdown("<br>**✖ Missing High-Priority Keywords:**", unsafe_allow_html=True)
            missing_html = "".join([f'<span class="tag-missing">✖ {k}</span>' for k in kw_data.get("missing_keywords", [])])
            st.markdown(missing_html or "*All keywords matched!*", unsafe_allow_html=True)
            
    with tab3:
        gram_issues = res["grammar"].get("issues", [])
        st.markdown(f"#### Found {len(gram_issues)} Grammatical & Tone Issues")
        if not gram_issues:
            st.success("✔ No grammatical errors or passive tone issues found!")
        else:
            for gi in gram_issues[:10]:
                reps = gi.get("replacements", [])
                rep_str = f" → Replace with: **{reps[0]}**" if reps else ""
                st.markdown(f"- **{gi.get('message')}**{rep_str}  \n  *Context:* \"...*{gi.get('context')}*...\"")
                
    with tab4:
        sugg = res["sugg"]
        p_fixes = sugg.get("priority_fixes", [])
        if p_fixes:
            st.markdown("#### 🔥 Priority Action Items")
            for pf in p_fixes:
                st.markdown(f"- **[Priority {pf.get('priority')}]** {pf.get('action')}")
        
        verbs = sugg.get("action_verbs", {})
        weak_verbs = verbs.get("weak_verbs_found", [])
        if weak_verbs:
            st.markdown("#### ⚡ Action Verb Enhancements")
            st.markdown(f"Found weak passive verbs: `{', '.join(weak_verbs)}`. Try replacing them with high-impact alternatives:")
            rec_verbs = verbs.get("recommended_verbs", [])[:12]
            st.markdown(" · ".join([f"**{v}**" for v in rec_verbs]))
        
        if not p_fixes and not weak_verbs:
            st.success("✔ Your resume has strong action verbs and no priority structural defects!")
