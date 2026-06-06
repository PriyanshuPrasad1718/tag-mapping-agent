"""
Output Generator
=================
Produces the final deliverables: Excel, JSON, and summary report.
"""

import json
import logging
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from schemas import EnrichedTag, PipelineResult

logger = logging.getLogger(__name__)


# Color palette
HEADER_FILL = PatternFill(start_color="1a1a2e", end_color="1a1a2e", fill_type="solid")
HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
GROUP_FILLS = [
    PatternFill(start_color="f0f4ff", end_color="f0f4ff", fill_type="solid"),
    PatternFill(start_color="fff4f0", end_color="fff4f0", fill_type="solid"),
    PatternFill(start_color="f0fff4", end_color="f0fff4", fill_type="solid"),
    PatternFill(start_color="fff9f0", end_color="fff9f0", fill_type="solid"),
    PatternFill(start_color="f4f0ff", end_color="f4f0ff", fill_type="solid"),
    PatternFill(start_color="f0ffff", end_color="f0ffff", fill_type="solid"),
]
HIGH_IMPORTANCE_FONT = Font(name="Calibri", bold=True, size=10, color="c0392b")
MEDIUM_IMPORTANCE_FONT = Font(name="Calibri", size=10, color="2c3e50")
LOW_IMPORTANCE_FONT = Font(name="Calibri", size=10, color="95a5a6")
THIN_BORDER = Border(
    left=Side(style="thin", color="d5d8dc"),
    right=Side(style="thin", color="d5d8dc"),
    top=Side(style="thin", color="d5d8dc"),
    bottom=Side(style="thin", color="d5d8dc"),
)


class OutputGenerator:
    """Generates output files from pipeline results."""

    def __init__(self, output_dir: str = "./output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_all(self, result: PipelineResult) -> dict[str, str]:
        """Generate all output files. Returns dict of {format: filepath}."""
        paths = {}
        paths["excel"] = self.generate_excel(result)
        paths["json"] = self.generate_json(result)
        paths["summary"] = self.generate_summary(result)
        return paths

    def generate_excel(self, result: PipelineResult) -> str:
        """Generate a formatted Excel tag dictionary."""
        wb = Workbook()

        # ----- Sheet 1: Tag Dictionary -----
        ws = wb.active
        ws.title = "Tag Dictionary"

        headers = [
            "Tag Name", "Description", "Measurement Category",
            "Instrument Code", "Signal Type", "Area Code",
            "Equipment", "Unit Operation", "Likely Unit",
            "Importance", "Is Control", "Is Status",
            "Parse Confidence", "LLM Confidence", "Group",
            "Original Description", "Notes",
        ]

        # Write headers
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = HEADER_FONT
            cell.fill = HEADER_FILL
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = THIN_BORDER

        # Write data (sorted by group, then tag name)
        sorted_tags = sorted(result.tags, key=lambda t: (t.group.group_id, t.tag_name))

        for row_idx, tag in enumerate(sorted_tags, 2):
            p = tag.parsed
            e = tag.enriched
            g = tag.group

            values = [
                tag.tag_name,
                e.description,
                e.measurement_category.value,
                p.instrument_code or "",
                p.signal_type.value if p.signal_type.value != "UNKNOWN" else "",
                p.area_code or "",
                e.equipment_guess or "",
                e.unit_operation or "",
                e.likely_unit or "",
                e.importance,
                "Yes" if e.is_control_tag else "",
                "Yes" if e.is_status else "",
                f"{p.parse_confidence:.0%}",
                f"{e.confidence:.0%}",
                g.group_label or "",
                tag.original_description or "",
                e.notes or "",
            ]

            for col, value in enumerate(values, 1):
                cell = ws.cell(row=row_idx, column=col, value=value)
                cell.border = THIN_BORDER
                cell.alignment = Alignment(vertical="top", wrap_text=True)

                # Color by group
                if g.group_id < len(GROUP_FILLS):
                    cell.fill = GROUP_FILLS[g.group_id % len(GROUP_FILLS)]

                # Font by importance
                if e.importance == "high":
                    cell.font = HIGH_IMPORTANCE_FONT
                elif e.importance == "low":
                    cell.font = LOW_IMPORTANCE_FONT
                else:
                    cell.font = MEDIUM_IMPORTANCE_FONT

        # Auto-width columns
        for col in range(1, len(headers) + 1):
            max_length = len(headers[col - 1])
            for row in range(2, min(len(sorted_tags) + 2, 50)):
                cell_value = ws.cell(row=row, column=col).value
                if cell_value:
                    max_length = max(max_length, min(len(str(cell_value)), 40))
            ws.column_dimensions[get_column_letter(col)].width = max_length + 3

        # Freeze top row
        ws.freeze_panes = "A2"
        # Auto filter
        ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(sorted_tags) + 1}"

        # ----- Sheet 2: Summary -----
        ws2 = wb.create_sheet("Summary")
        summary_data = [
            ("Total Tags", result.total_tags),
            ("Parse Success Rate", f"{result.parse_success_rate:.1%}"),
            ("LLM Enriched", result.llm_enriched_count),
            ("Groups Found", result.group_count),
            ("", ""),
            ("Discovered Patterns", ""),
        ]
        for pat in result.discovered_patterns:
            summary_data.append(("  " + pat, ""))

        summary_data.append(("", ""))
        summary_data.append(("Delimiters Found", ", ".join(result.discovered_delimiters)))

        for row_idx, (key, value) in enumerate(summary_data, 1):
            ws2.cell(row=row_idx, column=1, value=key).font = Font(bold=True, name="Calibri")
            ws2.cell(row=row_idx, column=2, value=value)

        ws2.column_dimensions["A"].width = 30
        ws2.column_dimensions["B"].width = 50

        # ----- Sheet 3: Group Summary -----
        ws3 = wb.create_sheet("Groups")
        group_headers = ["Group ID", "Group Label", "Type", "Tag Count", "Sample Tags"]
        for col, header in enumerate(group_headers, 1):
            cell = ws3.cell(row=1, column=col, value=header)
            cell.font = HEADER_FONT
            cell.fill = HEADER_FILL
            cell.border = THIN_BORDER

        # Aggregate group info
        groups = {}
        for tag in result.tags:
            gid = tag.group.group_id
            if gid not in groups:
                groups[gid] = {
                    "label": tag.group.group_label,
                    "type": tag.group.group_type,
                    "count": 0,
                    "samples": [],
                }
            groups[gid]["count"] += 1
            if len(groups[gid]["samples"]) < 5:
                groups[gid]["samples"].append(tag.tag_name)

        for row_idx, (gid, info) in enumerate(sorted(groups.items()), 2):
            ws3.cell(row=row_idx, column=1, value=gid).border = THIN_BORDER
            ws3.cell(row=row_idx, column=2, value=info["label"]).border = THIN_BORDER
            ws3.cell(row=row_idx, column=3, value=info["type"]).border = THIN_BORDER
            ws3.cell(row=row_idx, column=4, value=info["count"]).border = THIN_BORDER
            ws3.cell(row=row_idx, column=5, value=", ".join(info["samples"])).border = THIN_BORDER

        for col in range(1, 6):
            ws3.column_dimensions[get_column_letter(col)].width = 25

        filepath = str(self.output_dir / "tag_dictionary.xlsx")
        wb.save(filepath)
        logger.info(f"Excel saved to {filepath}")
        return filepath

    def generate_json(self, result: PipelineResult) -> str:
        """Generate JSON tag dictionary."""
        output = {
            "metadata": {
                "total_tags": result.total_tags,
                "parse_success_rate": result.parse_success_rate,
                "llm_enriched_count": result.llm_enriched_count,
                "group_count": result.group_count,
                "discovered_patterns": result.discovered_patterns,
                "discovered_delimiters": result.discovered_delimiters,
            },
            "tags": [tag.model_dump(mode="json") for tag in result.tags],
        }

        filepath = str(self.output_dir / "tag_dictionary.json")
        with open(filepath, "w") as f:
            json.dump(output, f, indent=2, default=str)
        logger.info(f"JSON saved to {filepath}")
        return filepath

    def generate_summary(self, result: PipelineResult) -> str:
        """Generate a text summary report."""
        lines = [
            "=" * 60,
            "TAG INTELLIGENCE AGENT — ANALYSIS REPORT",
            "=" * 60,
            "",
            f"Total tags analyzed:     {result.total_tags}",
            f"Parse success rate:      {result.parse_success_rate:.1%}",
            f"LLM-enriched tags:       {result.llm_enriched_count}",
            f"Groups discovered:       {result.group_count}",
            "",
            "DISCOVERED NAMING PATTERNS:",
            "-" * 40,
        ]

        for pat in result.discovered_patterns:
            lines.append(f"  {pat}")

        lines.extend([
            "",
            f"Delimiters found: {', '.join(result.discovered_delimiters) or 'none'}",
            "",
            "MEASUREMENT BREAKDOWN:",
            "-" * 40,
        ])

        # Count by measurement category
        cat_counts = {}
        for tag in result.tags:
            cat = tag.enriched.measurement_category.value
            cat_counts[cat] = cat_counts.get(cat, 0) + 1
        for cat, count in sorted(cat_counts.items(), key=lambda x: -x[1]):
            max_count = max(cat_counts.values()) if cat_counts else 1
            bar = "█" * (count * 40 // max(max_count, 1))
            lines.append(f"  {cat:<15} {count:>4}  {bar}")

        lines.extend([
            "",
            "IMPORTANCE BREAKDOWN:",
            "-" * 40,
        ])
        imp_counts = {}
        for tag in result.tags:
            imp = tag.enriched.importance
            imp_counts[imp] = imp_counts.get(imp, 0) + 1
        for imp in ["high", "medium", "low"]:
            count = imp_counts.get(imp, 0)
            lines.append(f"  {imp:<10} {count:>4}")

        lines.extend([
            "",
            "GROUP SUMMARY:",
            "-" * 40,
        ])
        groups = {}
        for tag in result.tags:
            gid = tag.group.group_id
            if gid not in groups:
                groups[gid] = {"label": tag.group.group_label, "count": 0}
            groups[gid]["count"] += 1

        for gid, info in sorted(groups.items()):
            lines.append(f"  [{gid}] {info['label']} ({info['count']} tags)")

        lines.append("")
        lines.append("=" * 60)

        report = "\n".join(lines)
        filepath = str(self.output_dir / "analysis_report.txt")
        with open(filepath, "w") as f:
            f.write(report)
        logger.info(f"Summary saved to {filepath}")
        return filepath
