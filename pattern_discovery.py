"""
Pattern Discovery Engine
=========================
Discovers naming conventions from an arbitrary tag list.
No hardcoded plant-specific rules — learns structure from the data.
"""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from isa_reference import (
    FIRST_LETTER,
    SIGNAL_SUFFIXES,
    MEASUREMENT_KEYWORDS,
    EQUIPMENT_KEYWORDS,
)
from schemas import (
    ParsedTag,
    InstrumentType,
    SignalType,
)


@dataclass
class DiscoveredPattern:
    """A naming pattern discovered from the tag list."""
    template: str           # e.g. "{AREA}-{INST}{LOOP}-{SIGNAL}"
    example: str            # e.g. "21-FIC-2301A_PV"
    match_count: int = 0    # how many tags match this pattern
    regex: str = ""         # compiled regex for matching


@dataclass
class PatternDiscoveryResult:
    """Output of the pattern discovery phase."""
    primary_delimiter: str = ""
    all_delimiters: list[str] = field(default_factory=list)
    delimiter_counts: dict[str, int] = field(default_factory=dict)
    positional_analysis: dict[int, dict] = field(default_factory=dict)
    discovered_patterns: list[DiscoveredPattern] = field(default_factory=list)
    token_frequency: Counter = field(default_factory=Counter)
    likely_area_codes: set[str] = field(default_factory=set)
    likely_instrument_codes: set[str] = field(default_factory=set)
    likely_signal_suffixes: set[str] = field(default_factory=set)
    likely_equipment_prefixes: set[str] = field(default_factory=set)


class PatternDiscoveryEngine:
    """
    Analyzes a list of tag names to discover naming conventions.
    Works with any plant, any industry, any naming standard.
    """

    # Common delimiters in industrial tag names
    DELIMITER_CANDIDATES = ["-", "_", ".", "/", "\\", ":"]

    # Known ISA instrument codes (1-3 letters)
    ISA_CODES = set(FIRST_LETTER.keys())

    # Multi-letter ISA combos (first + succeeding letters)
    ISA_COMBOS = {
        "TT", "TI", "TIC", "TR", "TE", "TS", "TV", "TY",
        "PT", "PI", "PIC", "PR", "PE", "PS", "PV", "PY", "PDT", "PDIC",
        "FT", "FI", "FIC", "FR", "FE", "FS", "FV", "FY", "FQ",
        "LT", "LI", "LIC", "LR", "LE", "LS", "LV", "LY",
        "AT", "AI", "AIC", "AR", "AE", "AS", "AV", "AY",
        "ST", "SI", "SIC", "SR", "SE", "SS", "SV", "SY",
        "VT", "VI", "VIC", "VR", "VE", "VS",
        "WT", "WI", "WIC", "WR", "WE", "WS",
        "JT", "JI", "JIC", "JR",
        "ZT", "ZI", "ZIC", "ZR", "ZE", "ZS", "ZV",
        "HV", "HS",
        "XV", "XS", "XY",
        "YV", "YS", "YY",
    }

    def __init__(self, tag_names: list[str]):
        self.tag_names = [t.strip() for t in tag_names if t.strip()]
        self.n_tags = len(self.tag_names)

    def discover(self) -> PatternDiscoveryResult:
        """Run the full discovery pipeline."""
        result = PatternDiscoveryResult()

        # Step 1: Detect delimiters
        self._detect_delimiters(result)

        # Step 2: Tokenize all tags
        tokenized = self._tokenize_all(result.primary_delimiter)

        # Step 3: Analyze token positions
        self._analyze_positions(tokenized, result)

        # Step 4: Identify structural tokens
        self._identify_structural_tokens(tokenized, result)

        # Step 5: Discover pattern templates
        self._discover_patterns(tokenized, result)

        return result

    def _detect_delimiters(self, result: PatternDiscoveryResult):
        """Figure out what characters separate tokens in these tag names."""
        counts = Counter()
        for tag in self.tag_names:
            for d in self.DELIMITER_CANDIDATES:
                if d in tag:
                    counts[d] += 1

        result.delimiter_counts = dict(counts.most_common())
        result.all_delimiters = [d for d, c in counts.most_common() if c > self.n_tags * 0.1]

        if counts:
            result.primary_delimiter = counts.most_common(1)[0][0]
        else:
            # No delimiter found — try CamelCase or pure concatenation
            result.primary_delimiter = ""

    def _tokenize_all(self, delimiter: str) -> list[list[str]]:
        """
        Split all tags into tokens using ALL detected delimiters.
        Handles mixed-delimiter tags like '24-FT835_STS' or 'U2.STM.BLR1.TEMP'.
        """
        tokenized = []
        for tag in self.tag_names:
            tokens = self._smart_tokenize(tag)
            tokenized.append(tokens)
        return tokenized

    def _smart_tokenize(self, tag: str) -> list[str]:
        """
        Smart tokenizer that splits by any common delimiter, then
        handles remaining alpha-numeric boundaries where useful.
        """
        # Split by ALL known delimiters at once
        # This handles mixed cases like "24-FT835_STS" → ['24', 'FT835', 'STS']
        # and "U2.STM.BLR1.TEMP" → ['U2', 'STM', 'BLR1', 'TEMP']
        tokens = re.split(r'[-_./\\:]+', tag)
        tokens = [t for t in tokens if t]  # remove empties

        if not tokens:
            return [tag]

        return tokens

    def _analyze_positions(self, tokenized: list[list[str]], result: PatternDiscoveryResult):
        """Analyze what appears at each token position across all tags."""
        max_positions = max(len(t) for t in tokenized) if tokenized else 0

        for pos in range(max_positions):
            values_at_pos = []
            for tokens in tokenized:
                if pos < len(tokens):
                    values_at_pos.append(tokens[pos].upper())

            value_counts = Counter(values_at_pos)
            n_unique = len(value_counts)
            n_total = len(values_at_pos)

            # Classify this position
            is_numeric = sum(1 for v in values_at_pos if v.isdigit()) / max(n_total, 1)
            is_alpha = sum(1 for v in values_at_pos if v.isalpha()) / max(n_total, 1)
            is_mixed = sum(1 for v in values_at_pos if re.match(r'^[A-Z]+\d+', v)) / max(n_total, 1)
            cardinality_ratio = n_unique / max(n_total, 1)

            # Check if values match known ISA codes
            isa_match_rate = sum(1 for v in values_at_pos if v in self.ISA_CODES or v in self.ISA_COMBOS) / max(n_total, 1)

            # Check if values match known signal suffixes
            suffix_match_rate = sum(1 for v in values_at_pos if v in SIGNAL_SUFFIXES) / max(n_total, 1)

            result.positional_analysis[pos] = {
                "n_values": n_total,
                "n_unique": n_unique,
                "cardinality_ratio": round(cardinality_ratio, 3),
                "is_numeric_rate": round(is_numeric, 3),
                "is_alpha_rate": round(is_alpha, 3),
                "is_mixed_rate": round(is_mixed, 3),
                "isa_match_rate": round(isa_match_rate, 3),
                "suffix_match_rate": round(suffix_match_rate, 3),
                "top_values": value_counts.most_common(10),
                "likely_role": self._infer_position_role(
                    cardinality_ratio, is_numeric, is_alpha, is_mixed,
                    isa_match_rate, suffix_match_rate, n_unique
                ),
            }

    def _infer_position_role(
        self, cardinality: float, numeric: float, alpha: float,
        mixed: float, isa_rate: float, suffix_rate: float, n_unique: int
    ) -> str:
        """Infer what role a token position plays in the naming convention."""
        if suffix_rate > 0.5:
            return "signal_type"
        if isa_rate > 0.4:
            return "instrument_code"
        if numeric > 0.7 and cardinality < 0.15:
            return "area_code"
        if numeric > 0.7:
            return "loop_number"
        if mixed > 0.5:
            return "instrument_loop"  # e.g. "FIC2301"
        if alpha > 0.8 and cardinality < 0.05:
            return "constant_prefix"  # same value for most tags
        if alpha > 0.8 and n_unique < 20:
            return "equipment_or_section"
        if alpha > 0.8:
            return "descriptor"
        return "unknown"

    def _identify_structural_tokens(self, tokenized: list[list[str]], result: PatternDiscoveryResult):
        """Identify which tokens are area codes, instrument codes, etc."""
        all_tokens = Counter()
        for tokens in tokenized:
            for t in tokens:
                all_tokens[t.upper()] += 1

        result.token_frequency = all_tokens

        for token, count in all_tokens.items():
            # ISA instrument codes
            if token in self.ISA_CODES or token in self.ISA_COMBOS:
                if count >= 2:  # appears on at least 2 tags
                    result.likely_instrument_codes.add(token)

            # Signal suffixes
            if token in SIGNAL_SUFFIXES:
                result.likely_signal_suffixes.add(token)

            # Area codes (short numeric, appears frequently)
            if token.isdigit() and len(token) <= 3 and count >= self.n_tags * 0.02:
                result.likely_area_codes.add(token)

            # Equipment prefixes (from reference + frequency)
            if token in EQUIPMENT_KEYWORDS and count >= 2:
                result.likely_equipment_prefixes.add(token)

    def _discover_patterns(self, tokenized: list[list[str]], result: PatternDiscoveryResult):
        """Discover naming pattern templates from the data."""
        # Group tags by their structural signature
        signature_groups = defaultdict(list)

        for i, tokens in enumerate(tokenized):
            sig = self._compute_signature(tokens, result)
            signature_groups[sig].append(self.tag_names[i])

        for sig, tags in sorted(signature_groups.items(), key=lambda x: -len(x[1])):
            if len(tags) >= max(2, self.n_tags * 0.01):  # at least 1% of tags or 2 tags
                pattern = DiscoveredPattern(
                    template=sig,
                    example=tags[0],
                    match_count=len(tags),
                )
                result.discovered_patterns.append(pattern)

    def _compute_signature(self, tokens: list[str], result: PatternDiscoveryResult) -> str:
        """Compute a structural signature for a tokenized tag."""
        parts = []
        for t in tokens:
            tu = t.upper()
            if tu in result.likely_signal_suffixes or tu in SIGNAL_SUFFIXES:
                parts.append("{SIGNAL}")
            elif tu in result.likely_instrument_codes or tu in self.ISA_COMBOS:
                parts.append("{INST}")
            elif tu in result.likely_area_codes:
                parts.append("{AREA}")
            elif tu.isdigit():
                parts.append("{NUM}")
            elif re.match(r'^[A-Z]{1,3}\d+[A-Z]?$', tu):
                parts.append("{INST_LOOP}")
            elif tu in EQUIPMENT_KEYWORDS or tu in result.likely_equipment_prefixes:
                parts.append("{EQUIP}")
            elif tu in MEASUREMENT_KEYWORDS:
                parts.append("{MEAS}")
            elif tu.isalpha() and len(tu) <= 4:
                parts.append("{CODE}")
            elif tu.isalpha():
                parts.append("{LABEL}")
            else:
                parts.append("{OTHER}")

        delimiter = result.primary_delimiter or "_"
        return delimiter.join(parts)


class TagParser:
    """
    Parses individual tags using discovered patterns + ISA knowledge.
    """

    def __init__(self, discovery_result: PatternDiscoveryResult):
        self.discovery = discovery_result

    def parse_tag(self, tag_name: str) -> ParsedTag:
        """Parse a single tag name into structured components."""
        parsed = ParsedTag()
        delimiter = self.discovery.primary_delimiter

        # Tokenize using all delimiters (same as discovery engine)
        tokens = re.split(r'[-_./\\:]+', tag_name)
        tokens = [t for t in tokens if t]
        if not tokens:
            tokens = [tag_name]

        parsed.tokens = tokens
        parsed.delimiter = delimiter

        # Try to identify each token's role
        confidence_signals = 0
        total_tokens = len(tokens)

        for i, token in enumerate(tokens):
            tu = token.upper()

            # Check for signal suffix (usually last position)
            if tu in SIGNAL_SUFFIXES:
                parsed.signal_type = SignalType[tu] if tu in SignalType.__members__ else SignalType.UNKNOWN
                confidence_signals += 1
                continue

            # Check for ISA instrument code
            if tu in PatternDiscoveryEngine.ISA_COMBOS or tu in FIRST_LETTER:
                parsed.instrument_code = tu
                first_char = tu[0]
                if first_char in InstrumentType.__members__:
                    parsed.instrument_type = InstrumentType[first_char]
                confidence_signals += 1
                continue

            # Check for area code (short numeric at certain positions)
            if tu.isdigit() and len(tu) <= 3 and tu in self.discovery.likely_area_codes:
                parsed.area_code = tu
                confidence_signals += 1
                continue

            # Check for instrument+loop combo (e.g. "FIC2301A")
            combo_match = re.match(r'^([A-Z]{1,4})(\d+)([A-Z])?$', tu)
            if combo_match:
                inst_part = combo_match.group(1)
                loop_part = combo_match.group(2)
                suffix_part = combo_match.group(3)

                if inst_part in PatternDiscoveryEngine.ISA_COMBOS or inst_part in FIRST_LETTER:
                    parsed.instrument_code = inst_part
                    first_char = inst_part[0]
                    if first_char in InstrumentType.__members__:
                        parsed.instrument_type = InstrumentType[first_char]
                    parsed.loop_number = loop_part
                    if suffix_part:
                        parsed.suffix = suffix_part
                    confidence_signals += 2
                    continue

            # Check for loop number (numeric)
            if tu.isdigit() and not parsed.loop_number:
                parsed.loop_number = tu
                confidence_signals += 0.5
                continue

            # Check for measurement keywords
            if tu in MEASUREMENT_KEYWORDS:
                # Map to instrument type if not already found
                if parsed.instrument_type == InstrumentType.UNKNOWN:
                    meas_cat = MEASUREMENT_KEYWORDS[tu]
                    cat_to_inst = {
                        "temperature": "T", "pressure": "P", "flow": "F",
                        "level": "L", "speed": "S", "vibration": "V",
                        "current": "I", "voltage": "E", "power": "J",
                        "weight": "W", "position": "Z", "analysis": "A",
                    }
                    if meas_cat in cat_to_inst:
                        letter = cat_to_inst[meas_cat]
                        parsed.instrument_type = InstrumentType[letter]
                        confidence_signals += 0.5

        # Compute parse confidence
        if total_tokens > 0:
            parsed.parse_confidence = min(confidence_signals / total_tokens, 1.0)
        else:
            parsed.parse_confidence = 0.0

        # Find matching pattern
        sig = self._compute_tag_signature(tokens)
        for pattern in self.discovery.discovered_patterns:
            if pattern.template == sig:
                parsed.matched_pattern = pattern.template
                break

        return parsed

    def _compute_tag_signature(self, tokens: list[str]) -> str:
        """Compute pattern signature for a single tag (reuses discovery logic)."""
        parts = []
        for t in tokens:
            tu = t.upper()
            if tu in SIGNAL_SUFFIXES:
                parts.append("{SIGNAL}")
            elif tu in PatternDiscoveryEngine.ISA_COMBOS:
                parts.append("{INST}")
            elif tu in self.discovery.likely_area_codes:
                parts.append("{AREA}")
            elif tu.isdigit():
                parts.append("{NUM}")
            elif re.match(r'^[A-Z]{1,3}\d+[A-Z]?$', tu):
                parts.append("{INST_LOOP}")
            elif tu in EQUIPMENT_KEYWORDS:
                parts.append("{EQUIP}")
            elif tu in MEASUREMENT_KEYWORDS:
                parts.append("{MEAS}")
            elif tu.isalpha() and len(tu) <= 4:
                parts.append("{CODE}")
            elif tu.isalpha():
                parts.append("{LABEL}")
            else:
                parts.append("{OTHER}")

        delimiter = self.discovery.primary_delimiter or "_"
        return delimiter.join(parts)
