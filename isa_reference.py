"""
ISA-5.1 Reference Tables
=========================
Standard instrument identification codes used across process industries.
This is baked-in domain knowledge the agent uses as a prior.
"""

# ISA first-letter meanings
FIRST_LETTER = {
    "A": "Analysis / Composition (pH, O2, conductivity, moisture analyzer)",
    "B": "Burner / Combustion",
    "C": "Conductivity (or user-defined)",
    "D": "Density / Specific Gravity",
    "E": "Voltage / EMF",
    "F": "Flow Rate",
    "G": "Gauging / Position / Length / Displacement",
    "H": "Hand / Manual Operation",
    "I": "Current (electrical)",
    "J": "Power",
    "K": "Time / Schedule / Program",
    "L": "Level",
    "M": "Moisture / Humidity",
    "N": "User-defined",
    "O": "User-defined",
    "P": "Pressure / Vacuum",
    "Q": "Quantity / Totalization / Event Count",
    "R": "Radiation / Nuclear",
    "S": "Speed / Frequency / RPM",
    "T": "Temperature",
    "U": "Multivariable",
    "V": "Vibration / Mechanical Analysis",
    "W": "Weight / Force / Torque",
    "X": "Unclassified / Special",
    "Y": "Event / State / Presence / Relay / Solenoid",
    "Z": "Position / Dimension / Travel",
}

# ISA succeeding-letter meanings (function modifiers)
SUCCEEDING_LETTERS = {
    "A": "Alarm",
    "C": "Controller",
    "D": "Differential",
    "E": "Sensor / Primary Element",
    "G": "Glass / Gauge / Viewing",
    "H": "High",
    "I": "Indicating",
    "K": "Control Station",
    "L": "Low / Light",
    "Q": "Integrate / Totalize",
    "R": "Recording",
    "S": "Switch",
    "T": "Transmitter",
    "V": "Valve / Damper / Louver",
    "W": "Well / Probe",
    "X": "Unclassified accessory",
    "Y": "Relay / Compute / Convert",
    "Z": "Driver / Actuator / Final Element",
}

# Common signal suffixes across DCS/PLC systems
SIGNAL_SUFFIXES = {
    "PV":   "Process Variable (measured value)",
    "SP":   "Setpoint",
    "OP":   "Output / Controller Output %",
    "CV":   "Control Variable",
    "MV":   "Manipulated Variable",
    "SV":   "Secondary Variable",
    "HI":   "High Alarm Limit",
    "LO":   "Low Alarm Limit",
    "HIHI": "High-High Alarm Limit",
    "LOLO": "Low-Low Alarm Limit",
    "ALM":  "Alarm Status",
    "STS":  "Status",
    "CMD":  "Command",
    "FB":   "Feedback",
    "RAW":  "Raw / Unscaled Value",
    "EU":   "Engineering Units Value",
    "AUTO": "Auto/Manual Mode Status",
    "MODE": "Operating Mode",
    "RUN":  "Run Status",
    "FLT":  "Fault",
    "ERR":  "Error",
    "TOT":  "Totalizer",
    "AVG":  "Average",
    "RATE": "Rate of Change",
}

# Common measurement words found in non-ISA tag names
MEASUREMENT_KEYWORDS = {
    # Temperature
    "TEMP": "temperature", "TMP": "temperature", "TEMPERATURE": "temperature",
    "THERMO": "temperature", "RTD": "temperature", "TC": "temperature",
    # Pressure
    "PRESS": "pressure", "PRES": "pressure", "PRESSURE": "pressure", "PSI": "pressure",
    "BAR": "pressure", "VACUUM": "pressure", "VAC": "pressure",
    # Flow
    "FLOW": "flow", "FLW": "flow", "RATE": "flow", "GPM": "flow", "LPM": "flow",
    # Level
    "LEVEL": "level", "LVL": "level", "HEIGHT": "level", "DEPTH": "level",
    # Speed
    "SPEED": "speed", "SPD": "speed", "RPM": "speed", "FREQ": "speed",
    "FREQUENCY": "speed", "HZ": "speed",
    # Vibration
    "VIB": "vibration", "VIBRATION": "vibration", "ACCEL": "vibration",
    "VELOCITY": "vibration",
    # Electrical
    "AMP": "current", "AMPS": "current", "CURRENT": "current",
    "VOLT": "voltage", "VOLTAGE": "voltage",
    "POWER": "power", "WATT": "power", "KW": "power", "MW": "power",
    # Weight/Force
    "WEIGHT": "weight", "WGT": "weight", "LOAD": "weight", "FORCE": "weight",
    "TORQUE": "weight",
    # Position
    "POS": "position", "POSITION": "position", "STROKE": "position",
    "OPEN": "position", "CLOSE": "position",
    # Status
    "STATUS": "status", "STATE": "status", "RUNNING": "status", "FAULT": "status",
    "ALARM": "status", "ON": "status", "OFF": "status",
    # Analysis
    "PH": "analysis", "O2": "analysis", "CO2": "analysis", "MOISTURE": "analysis",
    "HUMIDITY": "analysis", "CONDUCTIVITY": "analysis",
    # Count
    "COUNT": "count", "CNT": "count", "TOTAL": "count", "QTY": "count",
}

# Common equipment abbreviations (cross-industry)
EQUIPMENT_KEYWORDS = {
    # Rotating equipment
    "PUMP": "Pump", "PMP": "Pump", "PP": "Pump",
    "COMP": "Compressor", "COMPR": "Compressor",
    "FAN": "Fan", "BLOWER": "Blower", "BLW": "Blower",
    "MOTOR": "Motor", "MOT": "Motor", "MTR": "Motor",
    "TURBINE": "Turbine", "TURB": "Turbine",
    "AGIT": "Agitator", "AGITATOR": "Agitator", "MIXER": "Mixer", "MIX": "Mixer",
    # Heat exchange
    "HX": "Heat Exchanger", "HEATER": "Heater", "HTR": "Heater",
    "COOLER": "Cooler", "CLR": "Cooler", "COND": "Condenser",
    "BOILER": "Boiler", "BLR": "Boiler", "FURNACE": "Furnace",
    # Vessels
    "TANK": "Tank", "TNK": "Tank", "TK": "Tank",
    "VESSEL": "Vessel", "REACTOR": "Reactor", "RX": "Reactor",
    "DRUM": "Drum", "HOPPER": "Hopper", "SILO": "Silo", "BIN": "Bin",
    # Separation
    "FILTER": "Filter", "FLT": "Filter", "SCREEN": "Screen",
    "CYCLONE": "Cyclone", "SEPARATOR": "Separator", "SEP": "Separator",
    # Valves
    "VALVE": "Valve", "VLV": "Valve", "CV": "Control Valve",
    "MOV": "Motor Operated Valve", "SOV": "Solenoid Valve",
    # Conveyors
    "CONV": "Conveyor", "CONVEYOR": "Conveyor", "BELT": "Belt",
    "FEEDER": "Feeder", "FDR": "Feeder",
    # Industry-specific
    "EXTRUDER": "Extruder", "EXT": "Extruder",
    "KILN": "Kiln", "MILL": "Mill", "CRUSHER": "Crusher",
    "PRESS": "Press", "DRYER": "Dryer", "OVEN": "Oven",
}


def get_isa_reference_text() -> str:
    """Generate a formatted ISA reference for inclusion in LLM prompts."""
    lines = ["## ISA-5.1 Instrument Identification Reference\n"]
    lines.append("### First Letter (Measured Variable):")
    for letter, meaning in FIRST_LETTER.items():
        lines.append(f"  {letter} = {meaning}")

    lines.append("\n### Succeeding Letters (Function):")
    for letter, meaning in SUCCEEDING_LETTERS.items():
        lines.append(f"  {letter} = {meaning}")

    lines.append("\n### Common Signal Suffixes:")
    for suffix, meaning in SIGNAL_SUFFIXES.items():
        lines.append(f"  {suffix} = {meaning}")

    lines.append("\n### Reading Examples:")
    lines.append("  FIC = Flow Indicating Controller")
    lines.append("  TT  = Temperature Transmitter")
    lines.append("  PT  = Pressure Transmitter")
    lines.append("  LIC = Level Indicating Controller")
    lines.append("  PV  = Process Variable (the measured value)")
    lines.append("  SP  = Setpoint (the target value)")
    lines.append("  OP  = Output (controller output percentage)")

    return "\n".join(lines)
