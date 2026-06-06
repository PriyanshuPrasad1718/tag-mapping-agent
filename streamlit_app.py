"""
Tag Intelligence Agent — Streamlit UI
=======================================
Upload any tag list CSV → get an enriched tag dictionary.
"""

import os
import sys
import tempfile
import zipfile
from pathlib import Path

import streamlit as st
import pandas as pd

from pipeline import run_pipeline, load_tags_from_csv
from llm_enricher import LLMConfig
from pattern_discovery import PatternDiscoveryEngine


st.set_page_config(
    page_title="Tag Intelligence Agent",
    page_icon="🏷️",
    layout="wide",
)

# ── Custom CSS ──
st.markdown("""
<style>
    .stApp {
        max-width: 1200px;
        margin: 0 auto;
    }
    .metric-card {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border-radius: 12px;
        padding: 20px;
        color: white;
        text-align: center;
    }
    .metric-card h3 {
        margin: 0;
        font-size: 2em;
        color: #e94560;
    }
    .metric-card p {
        margin: 5px 0 0;
        color: #a8a8b3;
        font-size: 0.9em;
    }
</style>
""", unsafe_allow_html=True)


def main():
    st.title("🏷️ Tag Intelligence Agent")
    st.markdown(
        "Upload a CSV of industrial tag names from **any plant, any industry**. "
        "The agent discovers naming patterns, parses tag structure, and uses an LLM "
        "to generate human-readable descriptions, equipment mappings, and groupings."
    )

    # ── Sidebar: LLM Configuration ──
    with st.sidebar:
        st.header("⚙️ Configuration")

        # Auto-detect provider from env
        default_provider = os.environ.get("LLM_PROVIDER", "groq")
        provider_options = ["groq", "ollama", "gemini"]
        default_idx = provider_options.index(default_provider) if default_provider in provider_options else 0

        provider = st.selectbox(
            "LLM Provider",
            provider_options,
            index=default_idx,
            help="Groq = free cloud (Llama 70B), Ollama = local, Gemini = free cloud"
        )

        if provider == "groq":
            env_key = os.environ.get("GROQ_API_KEY", "")
            if env_key:
                st.success("🔑 API key configured on server")
                api_key = env_key
            else:
                api_key = st.text_input(
                    "Groq API Key",
                    type="password",
                    help="Get free key at console.groq.com"
                )
            default_model = os.environ.get("LLM_MODEL", "llama-3.3-70b-versatile")
            model = st.text_input("Model", value=default_model)
            llm_config = LLMConfig.for_groq(api_key)
            llm_config.model = model

        elif provider == "ollama":
            default_model = os.environ.get("LLM_MODEL", "llama3.1:8b")
            model = st.text_input("Model", value=default_model)
            ollama_url = st.text_input(
                "Ollama URL",
                value=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1")
            )
            llm_config = LLMConfig.for_ollama(model)
            llm_config.base_url = ollama_url

        elif provider == "gemini":
            env_key = os.environ.get("GEMINI_API_KEY", "")
            if env_key:
                st.success("🔑 API key configured on server")
                api_key = env_key
            else:
                api_key = st.text_input(
                    "Gemini API Key",
                    type="password",
                    help="Get free key at aistudio.google.com"
                )
            default_model = os.environ.get("LLM_MODEL", "gemini-2.0-flash")
            model = st.text_input("Model", value=default_model)
            llm_config = LLMConfig.for_gemini(api_key)
            llm_config.model = model

        batch_size = st.slider("Batch Size", 5, 50, 25,
                               help="Tags per LLM call. Lower = more calls but more reliable.")
        llm_config.batch_size = batch_size

        skip_llm = st.checkbox("Skip LLM (parse only)", value=False,
                               help="Only run pattern discovery and parsing, no LLM enrichment")

        st.divider()
        st.markdown("""
        **Input format:** CSV with a column containing tag names.
        Column can be named: `tag_name`, `tagname`, `tag`, `name`, `point_name`, etc.
        Optionally include a `description` column.
        """)

    # ── Main: File Upload ──
    uploaded_file = st.file_uploader(
        "Upload tag list (CSV)",
        type=["csv", "tsv", "txt"],
        help="CSV with tag names. Any delimiter works — auto-detected."
    )

    if uploaded_file is not None:
        # Save to temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".csv", mode="wb") as tmp:
            tmp.write(uploaded_file.getvalue())
            tmp_path = tmp.name

        try:
            # Preview
            raw_tags = load_tags_from_csv(tmp_path)
            tag_names = [t["tag_name"] for t in raw_tags]

            st.subheader(f"📋 Loaded {len(tag_names)} tags")

            # Show sample
            with st.expander("Preview first 20 tags", expanded=True):
                preview_df = pd.DataFrame(raw_tags[:20])
                st.dataframe(preview_df, use_container_width=True)

            # Quick pattern preview (no LLM needed)
            with st.expander("🔍 Pattern Discovery Preview"):
                engine = PatternDiscoveryEngine(tag_names)
                discovery = engine.discover()

                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Primary Delimiter", f"'{discovery.primary_delimiter}'" or "none")
                with col2:
                    st.metric("Patterns Found", len(discovery.discovered_patterns))
                with col3:
                    st.metric("Unique Tokens", len(discovery.token_frequency))

                if discovery.discovered_patterns:
                    st.markdown("**Top patterns:**")
                    for pat in discovery.discovered_patterns[:8]:
                        st.code(f"{pat.template}  ({pat.match_count} tags)  e.g. {pat.example}")

                if discovery.likely_instrument_codes:
                    st.markdown(f"**Instrument codes found:** {', '.join(sorted(discovery.likely_instrument_codes))}")
                if discovery.likely_area_codes:
                    st.markdown(f"**Area codes found:** {', '.join(sorted(discovery.likely_area_codes))}")

            # Run pipeline
            st.divider()
            if st.button("🚀 Run Full Analysis", type="primary", use_container_width=True):
                if not skip_llm and provider in ("groq", "gemini") and not llm_config.api_key:
                    st.error(f"Please enter your {provider.capitalize()} API key in the sidebar.")
                    return

                with st.spinner("Running pipeline..."):
                    # Create temp output dir
                    with tempfile.TemporaryDirectory() as out_dir:
                        progress = st.progress(0, "Discovering patterns...")

                        result = run_pipeline(
                            input_file=tmp_path,
                            llm_config=llm_config,
                            output_dir=out_dir,
                            skip_llm=skip_llm,
                        )

                        progress.progress(100, "Done!")

                        # ── Results ──
                        st.subheader("📊 Results")

                        # Metrics
                        m1, m2, m3, m4 = st.columns(4)
                        with m1:
                            st.metric("Total Tags", result.total_tags)
                        with m2:
                            st.metric("Parse Rate", f"{result.parse_success_rate:.0%}")
                        with m3:
                            st.metric("LLM Enriched", result.llm_enriched_count)
                        with m4:
                            st.metric("Groups", result.group_count)

                        # Tag dictionary table
                        st.subheader("📖 Tag Dictionary")
                        rows = []
                        for tag in result.tags:
                            rows.append({
                                "Tag Name": tag.tag_name,
                                "Description": tag.enriched.description,
                                "Category": tag.enriched.measurement_category.value,
                                "Equipment": tag.enriched.equipment_guess or "",
                                "Unit Operation": tag.enriched.unit_operation or "",
                                "Unit": tag.enriched.likely_unit or "",
                                "Importance": tag.enriched.importance,
                                "Group": tag.group.group_label or "",
                                "Parse Conf.": f"{tag.parsed.parse_confidence:.0%}",
                                "LLM Conf.": f"{tag.enriched.confidence:.0%}",
                            })
                        df = pd.DataFrame(rows)
                        st.dataframe(df, use_container_width=True, height=500)

                        # Measurement category breakdown
                        if not skip_llm:
                            st.subheader("📈 Breakdown")
                            col_a, col_b = st.columns(2)

                            with col_a:
                                cat_counts = df["Category"].value_counts()
                                st.bar_chart(cat_counts)

                            with col_b:
                                group_counts = df["Group"].value_counts()
                                st.bar_chart(group_counts)

                        # Download
                        st.subheader("📥 Download Results")

                        # Create ZIP of all outputs
                        zip_path = os.path.join(out_dir, "tag_intelligence_output.zip")
                        with zipfile.ZipFile(zip_path, "w") as zf:
                            for f in Path(out_dir).glob("*"):
                                if f.name != "tag_intelligence_output.zip":
                                    zf.write(f, f.name)

                        with open(zip_path, "rb") as f:
                            st.download_button(
                                "⬇️ Download All Results (ZIP)",
                                data=f.read(),
                                file_name="tag_intelligence_output.zip",
                                mime="application/zip",
                                use_container_width=True,
                            )

        except Exception as e:
            st.error(f"Error: {e}")
            st.exception(e)

        finally:
            os.unlink(tmp_path)


if __name__ == "__main__":
    main()
