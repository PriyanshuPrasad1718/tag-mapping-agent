"""
Tag Intelligence Agent - Output Schemas
========================================
Pydantic models defining the enriched tag dictionary structure.
Every layer of the pipeline fills specific fields in these models.
"""

from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class InstrumentType(str, Enum):
    """ISA-5.1 first-letter instrument types."""
    A = "A"  # Analysis (composition, pH, conductivity)
    B = "B"  # Burner / Combustion
    C = "C"  # Conductivity (user's choice)
    D = "D"  # Density / Specific Gravity
    E = "E"  # Voltage / EMF
    F = "F"  # Flow
    G = "G"  # Gauging / Position / Length
    H = "H"  # Hand (manual)
    I = "I"  # Current
    J = "J"  # Power
    K = "K"  # Time / Schedule
    L = "L"  # Level
    M = "M"  # Moisture / Humidity
    N = "N"  # User's Choice
    O = "O"  # User's Choice
    P = "P"  # Pressure / Vacuum
    Q = "Q"  # Quantity / Event
    R = "R"  # Radiation
    S = "S"  # Speed / Frequency
    T = "T"  # Temperature
    U = "U"  # Multivariable
    V = "V"  # Vibration
    W = "W"  # Weight / Force
    X = "X"  # Unclassified
    Y = "Y"  # Event / State / Presence
    Z = "Z"  # Position / Dimension
    UNKNOWN = "UNKNOWN"


class SignalType(str, Enum):
    """Common DCS/PLC signal suffixes."""
    PV = "PV"      # Process Variable (measured value)
    SP = "SP"      # Setpoint
    OP = "OP"      # Output (controller output)
    CV = "CV"      # Control Variable
    MV = "MV"      # Manipulated Variable
    SV = "SV"      # Secondary Variable
    HI = "HI"      # High alarm
    LO = "LO"      # Low alarm
    HIHI = "HIHI"  # High-High alarm
    LOLO = "LOLO"  # Low-Low alarm
    ALM = "ALM"    # Alarm
    STS = "STS"    # Status
    CMD = "CMD"    # Command
    FB = "FB"      # Feedback
    RAW = "RAW"    # Raw value
    EU = "EU"      # Engineering Units
    AUTO = "AUTO"  # Auto/Manual status
    UNKNOWN = "UNKNOWN"


class MeasurementCategory(str, Enum):
    """High-level measurement categories."""
    TEMPERATURE = "temperature"
    PRESSURE = "pressure"
    FLOW = "flow"
    LEVEL = "level"
    SPEED = "speed"
    VIBRATION = "vibration"
    CURRENT = "current"
    VOLTAGE = "voltage"
    POWER = "power"
    WEIGHT = "weight"
    POSITION = "position"
    ANALYSIS = "analysis"
    HUMIDITY = "humidity"
    DENSITY = "density"
    STATUS = "status"
    COUNT = "count"
    TIME = "time"
    OTHER = "other"
    UNKNOWN = "unknown"


class ParsedTag(BaseModel):
    """Result of deterministic tag name parsing (Layer 1-2)."""
    tokens: list[str] = Field(default_factory=list, description="Tag name split into tokens")
    delimiter: str = Field(default="", description="Detected delimiter")
    instrument_code: Optional[str] = Field(None, description="Detected ISA instrument letter(s)")
    instrument_type: InstrumentType = Field(InstrumentType.UNKNOWN)
    signal_type: SignalType = Field(SignalType.UNKNOWN)
    area_code: Optional[str] = Field(None, description="Area/unit number")
    loop_number: Optional[str] = Field(None, description="Loop/tag number")
    suffix: Optional[str] = Field(None, description="Suffix (A, B, etc.)")
    matched_pattern: Optional[str] = Field(None, description="Which pattern template matched")
    parse_confidence: float = Field(0.0, description="0-1 confidence in parsing accuracy")


class LLMEnrichment(BaseModel):
    """Result of LLM reasoning (Layer 3)."""
    description: str = Field("", description="Human-readable tag description")
    measurement_category: MeasurementCategory = Field(MeasurementCategory.UNKNOWN)
    equipment_guess: Optional[str] = Field(None, description="Likely equipment name")
    unit_operation: Optional[str] = Field(None, description="Process section / unit operation")
    likely_unit: Optional[str] = Field(None, description="Probable engineering unit (°C, bar, m³/hr)")
    is_control_tag: bool = Field(False, description="Is this a controller output/setpoint?")
    is_calculated: bool = Field(False, description="Is this a calculated/derived value?")
    is_status: bool = Field(False, description="Is this a binary/discrete status?")
    importance: str = Field("medium", description="low/medium/high for typical use cases")
    notes: Optional[str] = Field(None, description="Any caveats or observations")
    confidence: float = Field(0.0, description="LLM's self-assessed confidence 0-1")


class TagGroup(BaseModel):
    """Grouping/clustering result (Layer 4)."""
    group_id: int = Field(0)
    group_label: Optional[str] = Field(None, description="LLM-generated group name")
    group_type: str = Field("unknown", description="area / equipment / section / unknown")
    member_count: int = Field(0)


class EnrichedTag(BaseModel):
    """Complete enriched tag — the final output per tag."""
    tag_name: str
    original_description: Optional[str] = Field(None, description="Description from input file if provided")
    parsed: ParsedTag = Field(default_factory=ParsedTag)
    enriched: LLMEnrichment = Field(default_factory=LLMEnrichment)
    group: TagGroup = Field(default_factory=TagGroup)


class PipelineResult(BaseModel):
    """Full pipeline output."""
    total_tags: int
    parse_success_rate: float = Field(description="% of tags successfully parsed by pattern engine")
    llm_enriched_count: int
    group_count: int
    discovered_patterns: list[str] = Field(default_factory=list, description="Naming patterns found")
    discovered_delimiters: list[str] = Field(default_factory=list)
    tags: list[EnrichedTag]
