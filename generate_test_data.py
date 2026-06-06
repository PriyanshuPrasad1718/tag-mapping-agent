"""
Generate a synthetic 500-tag dataset for testing.
Covers multiple industries and naming conventions.
"""

import csv
import random

random.seed(42)


def generate_tags():
    tags = []

    # ──────────────────────────────────────────
    # STYLE 1: ISA Standard (Oil & Gas / Refinery)
    # Format: {Area}-{InstrumentCode}{LoopNum}{Suffix}_{Signal}
    # ~150 tags
    # ──────────────────────────────────────────
    areas = ["21", "22", "23", "24", "25"]
    isa_codes = ["TT", "TI", "TIC", "PT", "PI", "PIC", "FT", "FI", "FIC",
                 "LT", "LI", "LIC", "AT", "AI", "PDT", "PDIC", "VT", "ST"]
    signals = ["PV", "SP", "OP", "HI", "LO", "HIHI", "LOLO", "STS", "EU", "RAW"]
    suffixes = ["A", "B", "C", ""]

    for _ in range(150):
        area = random.choice(areas)
        code = random.choice(isa_codes)
        loop = str(random.randint(100, 999))
        suffix = random.choice(suffixes)
        signal = random.choice(signals)
        tag = f"{area}-{code}{loop}{suffix}_{signal}"
        desc = ""  # no description — agent should infer
        tags.append((tag, desc))

    # ──────────────────────────────────────────
    # STYLE 2: Equipment-Based (Manufacturing)
    # Format: {Equipment}_{Zone/Location}_{Measurement}
    # ~100 tags
    # ──────────────────────────────────────────
    equipment = [
        ("BM1", "Banbury Mixer 1"), ("BM2", "Banbury Mixer 2"),
        ("EXT01", "Extruder 01"), ("EXT02", "Extruder 02"),
        ("MILL01", "Mill 01"), ("MILL02", "Mill 02"),
        ("PRESS01", "Press 01"), ("PRESS02", "Press 02"),
        ("OVEN01", "Curing Oven 01"), ("OVEN02", "Curing Oven 02"),
        ("CONV01", "Conveyor 01"), ("CONV02", "Conveyor 02"),
    ]
    zones = ["ZONE1", "ZONE2", "ZONE3", "ZONE4", "INLET", "OUTLET",
             "DISCHARGE", "FEED", "TOP", "BOTTOM", "LEFT", "RIGHT"]
    measurements = ["TEMP", "PRESS", "SPEED", "AMP", "TORQUE", "FLOW",
                    "LEVEL", "VIB", "POSITION", "STATUS", "FAULT",
                    "RPM", "LOAD", "POWER"]

    for _ in range(100):
        equip, equip_desc = random.choice(equipment)
        zone = random.choice(zones)
        meas = random.choice(measurements)
        tag = f"{equip}_{zone}_{meas}"
        tags.append((tag, ""))

    # ──────────────────────────────────────────
    # STYLE 3: DCS-Style with dots (Power Plant)
    # Format: {Unit}.{System}.{Equipment}.{Point}
    # ~80 tags
    # ──────────────────────────────────────────
    units = ["U1", "U2", "U3"]
    systems = ["STM", "FW", "CW", "FLG", "AIR", "FUEL", "ASH", "ELC"]
    dcs_equipment = ["BLR", "TRB", "GEN", "PMP", "FAN", "HTR",
                     "COND", "DEMI", "TNK", "VLV"]
    points = ["TEMP", "PRES", "FLOW", "LVL", "SPD", "VIB_X", "VIB_Y",
              "AMPS_R", "AMPS_Y", "AMPS_B", "KW", "MW", "MVAR",
              "FREQ", "BRG_TEMP_DE", "BRG_TEMP_NDE", "OIL_TEMP",
              "OIL_PRES", "COOL_TEMP", "EXH_TEMP"]

    for _ in range(80):
        unit = random.choice(units)
        sys_ = random.choice(systems)
        equip = random.choice(dcs_equipment)
        point = random.choice(points)
        num = random.randint(1, 5)
        tag = f"{unit}.{sys_}.{equip}{num}.{point}"
        tags.append((tag, ""))

    # ──────────────────────────────────────────
    # STYLE 4: PLC-Style (Water Treatment / Simple)
    # Format: {AreaPrefix}{Number}_{Descriptor}
    # ~70 tags
    # ──────────────────────────────────────────
    plc_prefixes = [
        ("RWT", "Raw Water Tank"),
        ("CWT", "Clear Water Tank"),
        ("FLT", "Filter"),
        ("CLR", "Clarifier"),
        ("AER", "Aerator"),
        ("SLG", "Sludge"),
        ("CHL", "Chlorination"),
        ("PMP", "Pump"),
        ("BLW", "Blower"),
    ]
    plc_descriptors = ["LVL_HI", "LVL_LO", "LVL_PV", "FLOW_IN", "FLOW_OUT",
                       "PH_PV", "TURB_PV", "CHLOR_PV", "DO_PV", "TEMP_PV",
                       "PRESS_PV", "RUN_STS", "FAULT", "AUTO_MAN",
                       "SPEED_PV", "SPEED_SP", "VLV_POS", "VLV_CMD",
                       "AMPS", "HOURS"]

    for _ in range(70):
        prefix, prefix_desc = random.choice(plc_prefixes)
        num = random.randint(1, 6)
        desc_tag = random.choice(plc_descriptors)
        tag = f"{prefix}{num}_{desc_tag}"
        tags.append((tag, ""))

    # ──────────────────────────────────────────
    # STYLE 5: Hybrid / Messy (Real-world mixed)
    # Various non-standard formats
    # ~50 tags
    # ──────────────────────────────────────────
    messy_tags = [
        ("M01_AMP_R_PHASE", "Motor 01 current R phase"),
        ("M01_AMP_Y_PHASE", "Motor 01 current Y phase"),
        ("M01_AMP_B_PHASE", "Motor 01 current B phase"),
        ("M01_RUN_FB", "Motor 01 running feedback"),
        ("M01_TRIP", "Motor 01 trip status"),
        ("AMBIENT_TEMP", "Ambient temperature"),
        ("STACK_TEMP", "Stack temperature"),
        ("STACK_O2", "Stack O2 percentage"),
        ("STACK_CO", "Stack CO level"),
        ("STACK_NOX", "Stack NOx level"),
        ("COOLING_TWR_FAN1_STS", "Cooling tower fan 1 status"),
        ("COOLING_TWR_FAN2_STS", "Cooling tower fan 2 status"),
        ("COOLING_TWR_BASIN_TEMP", "Cooling tower basin temp"),
        ("COMP_K2301_SUCT_PRESS", "Compressor K-2301 suction pressure"),
        ("COMP_K2301_DISCH_PRESS", "Compressor K-2301 discharge pressure"),
        ("COMP_K2301_DISCH_TEMP", "Compressor K-2301 discharge temperature"),
        ("COMP_K2301_VIB_DE", "Compressor K-2301 vibration drive end"),
        ("COMP_K2301_VIB_NDE", "Compressor K-2301 vibration non-drive end"),
        ("COMP_K2301_BRG_TEMP_DE", "Compressor K-2301 bearing temp drive end"),
        ("COMP_K2301_BRG_TEMP_NDE", "Compressor K-2301 bearing temp non-drive end"),
        ("COMP_K2301_LUBE_OIL_TEMP", "Compressor K-2301 lube oil temperature"),
        ("COMP_K2301_LUBE_OIL_PRESS", "Compressor K-2301 lube oil pressure"),
        ("COMP_K2301_SPEED", "Compressor K-2301 speed"),
        ("COMP_K2301_POWER", "Compressor K-2301 power consumption"),
        ("BOILER_FD_FAN_SPEED", "Boiler FD fan speed"),
        ("BOILER_ID_FAN_SPEED", "Boiler ID fan speed"),
        ("BOILER_DRUM_LEVEL", "Boiler drum level"),
        ("BOILER_DRUM_PRESS", "Boiler drum pressure"),
        ("BOILER_STEAM_TEMP", "Boiler steam temperature"),
        ("BOILER_STEAM_FLOW", "Boiler steam flow"),
        ("BOILER_FEED_WATER_TEMP", "Boiler feed water temperature"),
        ("BOILER_FEED_WATER_FLOW", "Boiler feed water flow"),
        ("CHILLER1_EVAP_TEMP", "Chiller 1 evaporator temperature"),
        ("CHILLER1_COND_TEMP", "Chiller 1 condenser temperature"),
        ("CHILLER1_COMP_AMPS", "Chiller 1 compressor amps"),
        ("CHILLER1_COOL_WATER_IN", "Chiller 1 cooling water inlet temp"),
        ("CHILLER1_COOL_WATER_OUT", "Chiller 1 cooling water outlet temp"),
        ("WH01_TEMP_SETPOINT", "Warehouse 01 temperature setpoint"),
        ("WH01_HUMIDITY", "Warehouse 01 humidity"),
        ("WH01_HVAC_STATUS", "Warehouse 01 HVAC status"),
        ("LINE3_SPEED_REF", "Production line 3 speed reference"),
        ("LINE3_SPEED_ACT", "Production line 3 speed actual"),
        ("LINE3_TENSION", "Production line 3 tension"),
        ("LINE3_WIDTH", "Production line 3 width"),
        ("LINE3_THICKNESS", "Production line 3 thickness"),
        ("LINE3_REJECT_COUNT", "Production line 3 reject count"),
        ("QC_HARDNESS_LAB", "QC hardness lab result"),
        ("QC_VISCOSITY_LAB", "QC viscosity lab result"),
        ("QC_DENSITY_LAB", "QC density lab result"),
        ("ENERGY_METER_KWH_TOTAL", "Energy meter total kWh"),
        ("WATER_METER_M3_TOTAL", "Water meter total m3"),
    ]
    tags.extend(messy_tags)

    # ──────────────────────────────────────────
    # STYLE 6: Siemens/Yokogawa style (short numeric)
    # Format: {InstrCode}-{AreaLoop}
    # ~50 tags
    # ──────────────────────────────────────────
    for _ in range(50):
        code = random.choice(["TI", "PI", "FI", "LI", "TT", "PT", "FT",
                              "TIC", "PIC", "FIC", "LIC", "AT"])
        area_loop = f"{random.randint(10, 99)}{random.randint(1, 99):02d}"
        tag = f"{code}-{area_loop}"
        tags.append((tag, ""))

    # Shuffle to mix styles
    random.shuffle(tags)

    return tags[:500]  # cap at 500


def main():
    tags = generate_tags()

    output_path = "data/sample_tags_500.csv"
    with open(output_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["tag_name", "description"])
        for tag_name, desc in tags:
            writer.writerow([tag_name, desc])

    print(f"Generated {len(tags)} tags → {output_path}")

    # Print style distribution
    styles = {
        "ISA Standard": sum(1 for t, _ in tags if "-" in t and "_" in t and any(
            c in t.split("-")[1][:3] if len(t.split("-")) > 1 else False
            for c in ["TT", "PT", "FT", "FI", "TI", "PI", "LT", "LI", "AT"]
        )),
        "Equipment-Based": sum(1 for t, _ in tags if t.startswith(("BM", "EXT", "MILL", "PRESS0", "OVEN", "CONV0"))),
        "DCS-Dots": sum(1 for t, _ in tags if t.count(".") >= 2),
        "PLC-Style": sum(1 for t, _ in tags if any(t.startswith(p) for p in ["RWT", "CWT", "FLT", "CLR", "AER", "SLG", "CHL", "PMP", "BLW"])),
        "Messy/Hybrid": sum(1 for t, _ in tags if t.startswith(("M01", "AMBIENT", "STACK", "COOLING", "COMP_K", "BOILER", "CHILLER", "WH0", "LINE", "QC_", "ENERGY", "WATER"))),
    }
    print("\nStyle distribution:")
    for style, count in styles.items():
        print(f"  {style}: {count}")


if __name__ == "__main__":
    main()
