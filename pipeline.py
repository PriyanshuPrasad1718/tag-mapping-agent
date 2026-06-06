"""
Tag Intelligence Pipeline
==========================
Orchestrates the full tag analysis flow:
  1. Load input CSV
  2. Discover patterns
  3. Parse tags
  4. Enrich with LLM
  5. Group tags
  6. Generate outputs
"""

import csv
import logging
import sys
from pathlib import Path

from schemas import EnrichedTag, PipelineResult
from pattern_discovery import PatternDiscoveryEngine, TagParser
from llm_enricher import LLMConfig, LLMEnricher, GroupingEngine
from output_generator import OutputGenerator

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("pipeline")


def load_tags_from_csv(filepath: str) -> list[dict]:
    """
    Load tags from a CSV. Flexible: detects which columns exist.
    Expects at least a column that contains tag names.
    """
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {filepath}")

    tags = []
    with open(path, "r", encoding="utf-8-sig") as f:
        # Sniff delimiter
        sample = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        except csv.Error:
            dialect = csv.excel  # default to comma

        reader = csv.DictReader(f, dialect=dialect)
        headers = [h.strip().lower() for h in (reader.fieldnames or [])]

        # Find the tag name column (flexible matching)
        tag_col = None
        for h in reader.fieldnames or []:
            hl = h.strip().lower()
            if hl in ("tag_name", "tagname", "tag", "name", "point_name", "pointname",
                       "point", "tag_id", "tagid", "signal", "signal_name", "variable"):
                tag_col = h
                break

        # If no known column name, use the first column
        if tag_col is None and reader.fieldnames:
            tag_col = reader.fieldnames[0]
            logger.warning(f"No standard tag column found, using first column: '{tag_col}'")

        if tag_col is None:
            raise ValueError("Cannot determine tag name column from CSV headers")

        # Find optional description column
        desc_col = None
        for h in reader.fieldnames or []:
            hl = h.strip().lower()
            if hl in ("description", "desc", "tag_description", "point_desc",
                       "label", "comment", "remarks"):
                desc_col = h
                break

        for row in reader:
            tag_name = row.get(tag_col, "").strip()
            if tag_name:
                entry = {"tag_name": tag_name}
                if desc_col and row.get(desc_col):
                    entry["description"] = row[desc_col].strip()
                tags.append(entry)

    logger.info(f"Loaded {len(tags)} tags from {filepath}")
    return tags


def run_pipeline(
    input_file: str,
    llm_config: LLMConfig,
    output_dir: str = "./output",
    skip_llm: bool = False,
) -> PipelineResult:
    """Run the full tag intelligence pipeline."""

    # ── Step 1: Load tags ──
    logger.info("=" * 50)
    logger.info("STEP 1: Loading tags")
    raw_tags = load_tags_from_csv(input_file)
    tag_names = [t["tag_name"] for t in raw_tags]

    # ── Step 2: Discover patterns ──
    logger.info("=" * 50)
    logger.info("STEP 2: Discovering naming patterns")
    discovery_engine = PatternDiscoveryEngine(tag_names)
    discovery = discovery_engine.discover()

    logger.info(f"  Primary delimiter: '{discovery.primary_delimiter}'")
    logger.info(f"  Patterns found: {len(discovery.discovered_patterns)}")
    for pat in discovery.discovered_patterns[:10]:
        logger.info(f"    {pat.template}  ({pat.match_count} tags, e.g. {pat.example})")
    logger.info(f"  Likely area codes: {discovery.likely_area_codes or 'none'}")
    logger.info(f"  Likely instrument codes: {discovery.likely_instrument_codes or 'none'}")
    logger.info(f"  Likely signal suffixes: {discovery.likely_signal_suffixes or 'none'}")

    # ── Step 3: Parse tags ──
    logger.info("=" * 50)
    logger.info("STEP 3: Parsing tags")
    parser = TagParser(discovery)

    enriched_tags = []
    parse_success = 0
    for raw in raw_tags:
        parsed = parser.parse_tag(raw["tag_name"])
        tag = EnrichedTag(
            tag_name=raw["tag_name"],
            original_description=raw.get("description"),
            parsed=parsed,
        )
        enriched_tags.append(tag)
        if parsed.parse_confidence > 0.3:
            parse_success += 1

    parse_rate = parse_success / max(len(enriched_tags), 1)
    logger.info(f"  Parsed {parse_success}/{len(enriched_tags)} tags (>{30}% confidence)")

    # ── Step 4: LLM Enrichment ──
    if not skip_llm:
        logger.info("=" * 50)
        logger.info("STEP 4: LLM enrichment")
        enricher = LLMEnricher(llm_config)
        pattern_strs = [p.template for p in discovery.discovered_patterns[:5]]
        enriched_tags = enricher.enrich_batch(
            enriched_tags,
            plant_context="",  # auto-infer from tags
            discovered_patterns=pattern_strs,
        )
        llm_count = sum(1 for t in enriched_tags if t.enriched.description)
        logger.info(f"  LLM enriched {llm_count} tags")
    else:
        llm_count = 0
        logger.info("STEP 4: Skipped (--skip-llm)")

    # ── Step 5: Grouping ──
    logger.info("=" * 50)
    logger.info("STEP 5: Grouping tags")
    grouper = GroupingEngine()
    enriched_tags = grouper.assign_groups(enriched_tags)

    groups = set(t.group.group_id for t in enriched_tags)
    logger.info(f"  Assigned {len(groups)} groups")

    # ── Step 6: Generate outputs ──
    logger.info("=" * 50)
    logger.info("STEP 6: Generating outputs")
    result = PipelineResult(
        total_tags=len(enriched_tags),
        parse_success_rate=parse_rate,
        llm_enriched_count=llm_count,
        group_count=len(groups),
        discovered_patterns=[p.template for p in discovery.discovered_patterns],
        discovered_delimiters=discovery.all_delimiters,
        tags=enriched_tags,
    )

    output_gen = OutputGenerator(output_dir)
    paths = output_gen.generate_all(result)

    logger.info("=" * 50)
    logger.info("DONE! Output files:")
    for fmt, path in paths.items():
        logger.info(f"  {fmt}: {path}")

    return result


if __name__ == "__main__":
    import argparse

    arg_parser = argparse.ArgumentParser(description="Tag Intelligence Agent")
    arg_parser.add_argument("input_file", help="CSV file with tag names")
    arg_parser.add_argument("--output-dir", default="./output", help="Output directory")
    arg_parser.add_argument("--provider", default="groq", choices=["groq", "ollama", "gemini"])
    arg_parser.add_argument("--api-key", default="", help="API key (for groq/gemini)")
    arg_parser.add_argument("--model", default="", help="Model name override")
    arg_parser.add_argument("--skip-llm", action="store_true", help="Skip LLM enrichment")
    arg_parser.add_argument("--batch-size", type=int, default=25, help="Tags per LLM call")

    args = arg_parser.parse_args()

    # Configure LLM
    if args.provider == "groq":
        llm_conf = LLMConfig.for_groq(args.api_key)
    elif args.provider == "ollama":
        llm_conf = LLMConfig.for_ollama(args.model or "llama3.1:8b")
    elif args.provider == "gemini":
        llm_conf = LLMConfig.for_gemini(args.api_key)

    if args.model:
        llm_conf.model = args.model
    llm_conf.batch_size = args.batch_size

    run_pipeline(args.input_file, llm_conf, args.output_dir, args.skip_llm)
