"""
LLM Enrichment Layer
=====================
Uses a free LLM (Groq or Ollama) to interpret parsed tags and generate
human-readable descriptions, equipment guesses, and groupings.

Designed for OpenAI-compatible APIs so switching providers is a config change.
"""

import json
import time
import logging
from dataclasses import dataclass

from openai import OpenAI

from schemas import (
    EnrichedTag,
    LLMEnrichment,
    MeasurementCategory,
    ParsedTag,
)
from isa_reference import get_isa_reference_text

logger = logging.getLogger(__name__)


@dataclass
class LLMConfig:
    """LLM provider configuration."""
    provider: str = "groq"              # "groq" or "ollama"
    model: str = "llama-3.3-70b-versatile"  # groq model
    api_key: str = ""
    base_url: str = "https://api.groq.com/openai/v1"
    batch_size: int = 25                # tags per LLM call
    max_retries: int = 3
    retry_delay: float = 2.0           # seconds between retries
    temperature: float = 0.1           # low temp for consistent structured output

    @classmethod
    def for_groq(cls, api_key: str) -> "LLMConfig":
        return cls(
            provider="groq",
            model="llama-3.3-70b-versatile",
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
        )

    @classmethod
    def for_ollama(cls, model: str = "llama3.1:8b") -> "LLMConfig":
        return cls(
            provider="ollama",
            model=model,
            api_key="ollama",  # ollama doesn't need a real key
            base_url="http://localhost:11434/v1",
        )

    @classmethod
    def for_gemini(cls, api_key: str) -> "LLMConfig":
        return cls(
            provider="gemini",
            model="gemini-2.0-flash",
            api_key=api_key,
            base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        )


SYSTEM_PROMPT = """You are an industrial instrumentation expert with deep knowledge of:
- ISA-5.1 tag naming conventions
- DCS/PLC/SCADA systems across all major vendors (Honeywell, Yokogawa, ABB, Siemens, Emerson)
- Process industries: oil & gas, chemicals, power, cement, steel, pharma, food & beverage,
  tyre/rubber, pulp & paper, mining, water treatment
- Equipment types: pumps, compressors, heat exchangers, reactors, tanks, conveyors, extruders,
  mixers, kilns, boilers, turbines, etc.

{isa_reference}

## Your Task

You will receive a batch of industrial tag names along with what has already been parsed from
their names. For each tag, provide an enrichment with:

1. **description**: A clear, human-readable description of what this tag measures/controls.
   Be specific — "Discharge pressure of compressor K-2301" not just "pressure measurement."

2. **measurement_category**: One of: temperature, pressure, flow, level, speed, vibration,
   current, voltage, power, weight, position, analysis, humidity, density, status, count,
   time, other, unknown

3. **equipment_guess**: Your best guess at the equipment this tag belongs to.
   Use the area code, loop number, and naming patterns to infer this.

4. **unit_operation**: What process section this likely belongs to (e.g., "Reaction Section",
   "Distillation Column", "Mixing Area", "Boiler House", "Cooling Water System")

5. **likely_unit**: The probable engineering unit (°C, bar, m³/hr, RPM, mm/s, A, V, %, etc.)

6. **is_control_tag**: true if this is a controller output, setpoint, or manipulated variable

7. **is_calculated**: true if this appears to be a derived/calculated value rather than a direct measurement

8. **is_status**: true if this is a binary/discrete status or alarm

9. **importance**: "high" / "medium" / "low" — how critical is this tag for typical analytics use cases

10. **confidence**: 0.0-1.0 — how confident you are in your interpretation

## Important Rules

- If you're unsure, say so in the notes field and give low confidence
- Look for patterns across tags in the batch — they likely come from the same plant
- Area codes often group tags by physical location or process section
- Loop numbers often indicate related instruments on the same process variable
- Use context from other tags in the batch to improve your guesses
- Respond ONLY with the JSON array, no markdown fences, no preamble
"""

USER_PROMPT_TEMPLATE = """Here are {n_tags} industrial tags to interpret.
The plant context (if discoverable from the tags): {plant_context}

Discovered naming patterns: {patterns}

Tags to enrich:
{tag_data}

Respond with a JSON array of objects, one per tag, in the same order. Each object must have these exact keys:
tag_name, description, measurement_category, equipment_guess, unit_operation, likely_unit,
is_control_tag, is_calculated, is_status, importance, confidence, notes

JSON array:"""


class LLMEnricher:
    """Enriches parsed tags using an LLM."""

    def __init__(self, config: LLMConfig):
        self.config = config
        self.client = OpenAI(
            api_key=config.api_key,
            base_url=config.base_url,
        )
        self.isa_ref = get_isa_reference_text()

    def enrich_batch(
        self,
        tags: list[EnrichedTag],
        plant_context: str = "",
        discovered_patterns: list[str] | None = None,
    ) -> list[EnrichedTag]:
        """Enrich a batch of tags. Handles chunking and rate limiting."""
        all_enriched = []
        batch_size = self.config.batch_size

        for i in range(0, len(tags), batch_size):
            batch = tags[i : i + batch_size]
            logger.info(f"Enriching batch {i // batch_size + 1} ({len(batch)} tags)")

            enriched_batch = self._call_llm(batch, plant_context, discovered_patterns or [])
            all_enriched.extend(enriched_batch)

            # Rate limiting for Groq free tier
            if self.config.provider == "groq" and i + batch_size < len(tags):
                time.sleep(self.config.retry_delay)

        return all_enriched

    def _call_llm(
        self,
        batch: list[EnrichedTag],
        plant_context: str,
        patterns: list[str],
    ) -> list[EnrichedTag]:
        """Make a single LLM call for a batch of tags."""
        # Format tag data for the prompt
        tag_lines = []
        for tag in batch:
            p = tag.parsed
            info = {
                "tag_name": tag.tag_name,
                "tokens": p.tokens,
                "instrument_code": p.instrument_code,
                "instrument_type": p.instrument_type.value if p.instrument_type else None,
                "signal_type": p.signal_type.value if p.signal_type else None,
                "area_code": p.area_code,
                "loop_number": p.loop_number,
                "parse_confidence": p.parse_confidence,
            }
            if tag.original_description:
                info["original_description"] = tag.original_description
            tag_lines.append(json.dumps(info))

        tag_data = "\n".join(tag_lines)
        pattern_str = ", ".join(patterns[:5]) if patterns else "unknown"

        system_msg = SYSTEM_PROMPT.format(isa_reference=self.isa_ref)
        user_msg = USER_PROMPT_TEMPLATE.format(
            n_tags=len(batch),
            plant_context=plant_context or "Unknown — infer from tag names",
            patterns=pattern_str,
            tag_data=tag_data,
        )

        for attempt in range(self.config.max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.config.model,
                    messages=[
                        {"role": "system", "content": system_msg},
                        {"role": "user", "content": user_msg},
                    ],
                    temperature=self.config.temperature,
                    max_tokens=4096,
                )

                content = response.choices[0].message.content.strip()
                enrichments = self._parse_response(content, batch)
                return enrichments

            except Exception as e:
                logger.warning(f"LLM call failed (attempt {attempt + 1}): {e}")
                if attempt < self.config.max_retries - 1:
                    time.sleep(self.config.retry_delay * (attempt + 1))
                else:
                    logger.error("All retries exhausted, returning unenriched tags")
                    return batch

    def _parse_response(self, content: str, batch: list[EnrichedTag]) -> list[EnrichedTag]:
        """Parse LLM JSON response and merge into tag objects."""
        # Clean common LLM output artifacts
        content = content.strip()
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()

        try:
            results = json.loads(content)
        except json.JSONDecodeError:
            # Try to find JSON array in the response
            start = content.find("[")
            end = content.rfind("]") + 1
            if start >= 0 and end > start:
                try:
                    results = json.loads(content[start:end])
                except json.JSONDecodeError:
                    logger.error(f"Failed to parse LLM response as JSON")
                    return batch
            else:
                logger.error(f"No JSON array found in LLM response")
                return batch

        # Merge enrichments into tag objects
        for i, tag in enumerate(batch):
            if i < len(results):
                r = results[i]
                try:
                    # Map measurement_category string to enum
                    meas_cat = r.get("measurement_category", "unknown")
                    try:
                        meas_enum = MeasurementCategory(meas_cat.lower())
                    except ValueError:
                        meas_enum = MeasurementCategory.UNKNOWN

                    tag.enriched = LLMEnrichment(
                        description=r.get("description", ""),
                        measurement_category=meas_enum,
                        equipment_guess=r.get("equipment_guess"),
                        unit_operation=r.get("unit_operation"),
                        likely_unit=r.get("likely_unit"),
                        is_control_tag=bool(r.get("is_control_tag", False)),
                        is_calculated=bool(r.get("is_calculated", False)),
                        is_status=bool(r.get("is_status", False)),
                        importance=r.get("importance", "medium"),
                        notes=r.get("notes"),
                        confidence=float(r.get("confidence", 0.5)),
                    )
                except Exception as e:
                    logger.warning(f"Failed to parse enrichment for tag {tag.tag_name}: {e}")

        return batch


class GroupingEngine:
    """Groups enriched tags into a hierarchy based on LLM enrichments + patterns."""

    def assign_groups(self, tags: list[EnrichedTag]) -> list[EnrichedTag]:
        """Assign group IDs and labels to tags based on their enriched data."""
        # Group by unit_operation (primary) or area_code (fallback)
        group_map: dict[str, int] = {}
        group_counter = 0

        for tag in tags:
            # Determine group key
            group_key = (
                tag.enriched.unit_operation
                or tag.parsed.area_code
                or "ungrouped"
            )
            group_key = group_key.strip().lower()

            if group_key not in group_map:
                group_map[group_key] = group_counter
                group_counter += 1

            gid = group_map[group_key]
            tag.group.group_id = gid
            tag.group.group_label = tag.enriched.unit_operation or f"Area {tag.parsed.area_code or 'Unknown'}"
            tag.group.group_type = "unit_operation" if tag.enriched.unit_operation else "area"

        # Count members per group
        group_counts = {}
        for tag in tags:
            gid = tag.group.group_id
            group_counts[gid] = group_counts.get(gid, 0) + 1
        for tag in tags:
            tag.group.member_count = group_counts[tag.group.group_id]

        return tags
