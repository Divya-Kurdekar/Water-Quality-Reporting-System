
import csv
import sqlite3
from pathlib import Path

# Project folder and file paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "location_data"
DATABASE = BASE_DIR / "database.db"

STATE_CODE = "29"  # Karnataka


def read_csv_file(filename):
    """Read CSV using a suitable encoding."""

    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    encodings = ["utf-8-sig", "utf-8", "cp1252"]

    for encoding in encodings:
        try:
            with open(file_path, "r", encoding=encoding, newline="") as file:
                sample = file.read(4096)
                file.seek(0)

                try:
                    dialect = csv.Sniffer().sniff(sample)
                except csv.Error:
                    dialect = csv.excel

                reader = csv.DictReader(file, dialect=dialect)

                # Clean column headings
                reader.fieldnames = [
                    heading.strip().lstrip("\ufeff")
                    for heading in reader.fieldnames
                ]

                rows = []

                for row in reader:
                    cleaned_row = {
                        key.strip().lstrip("\ufeff"): (
                            value.strip() if value else ""
                        )
                        for key, value in row.items()
                        if key is not None
                    }
                    rows.append(cleaned_row)

                return rows

        except UnicodeDecodeError:
            continue

    raise ValueError(f"Could not read {filename}. Check its encoding.")


def main():
    # Read all three CSV files
    state_rows = read_csv_file("state.csv")
    district_rows = read_csv_file("district.csv")
    taluk_rows = read_csv_file("sub-district.csv")

    # Verify required columns
    required_district_columns = {
        "state_code",
        "district_code",
        "district_name_english"
    }

    required_taluk_columns = {
        "state_code",
        "district_code",
        "subdistrict_code",
        "subdistrict_name_english"
    }

    if not state_rows:
        raise ValueError("The state.csv file is empty.")

    if not required_district_columns.issubset(district_rows[0]):
        raise ValueError("Required columns are missing from district.csv.")

    if not required_taluk_columns.issubset(taluk_rows[0]):
        raise ValueError("Required columns are missing from sub-district.csv.")

    # Confirm Karnataka exists in the state dataset
    karnataka_found = any(
        row.get("state_code", "").strip() == STATE_CODE
        and row.get("state_name_english", "").strip().lower() == "karnataka"
        for row in state_rows
    )

    if not karnataka_found:
        raise ValueError("Karnataka (state code 29) was not found in state.csv.")

    # Select only Karnataka districts
    districts = [
        row for row in district_rows
        if row.get("state_code", "").strip() == STATE_CODE
        and row.get("district_code", "").strip()
        and row.get("district_name_english", "").strip()
    ]

    # Select only Karnataka taluks
    taluks = [
        row for row in taluk_rows
        if row.get("state_code", "").strip() == STATE_CODE
        and row.get("district_code", "").strip()
        and row.get("subdistrict_code", "").strip()
        and row.get("subdistrict_name_english", "").strip()
    ]

    if not districts:
        raise ValueError("No Karnataka districts were found.")

    if not taluks:
        raise ValueError("No Karnataka taluks were found.")

    # Connect to the existing database
    connection = sqlite3.connect(DATABASE)

    try:
        cursor = connection.cursor()

        # Create new tables without deleting existing tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS karnataka_districts (
                district_code TEXT PRIMARY KEY,
                district_name TEXT NOT NULL,
                state_code TEXT NOT NULL DEFAULT '29'
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS karnataka_taluks (
                subdistrict_code TEXT PRIMARY KEY,
                district_code TEXT NOT NULL,
                subdistrict_name TEXT NOT NULL,
                FOREIGN KEY (district_code)
                    REFERENCES karnataka_districts(district_code)
            )
        """)

        # Import districts
        for row in districts:
            cursor.execute("""
                INSERT INTO karnataka_districts
                    (district_code, district_name, state_code)
                VALUES (?, ?, ?)
                ON CONFLICT(district_code) DO UPDATE SET
                    district_name = excluded.district_name,
                    state_code = excluded.state_code
            """, (
                row["district_code"].strip(),
                row["district_name_english"].strip(),
                STATE_CODE
            ))

        # Import taluks
        for row in taluks:
            cursor.execute("""
                INSERT INTO karnataka_taluks
                    (subdistrict_code, district_code, subdistrict_name)
                VALUES (?, ?, ?)
                ON CONFLICT(subdistrict_code) DO UPDATE SET
                    district_code = excluded.district_code,
                    subdistrict_name = excluded.subdistrict_name
            """, (
                row["subdistrict_code"].strip(),
                row["district_code"].strip(),
                row["subdistrict_name_english"].strip()
            ))

        connection.commit()

        print("\nLocation data imported successfully!")
        print("State: Karnataka")
        print("Districts imported:", len(districts))
        print("Taluks imported:", len(taluks))
        print("Database:", DATABASE)

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    main()
