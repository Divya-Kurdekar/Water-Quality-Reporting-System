
import sqlite3
import csv
import os

# ==========================================
# FILE PATHS
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CSV_FILE = os.path.join(BASE_DIR, "karnataka_villages.csv")
DB_FILE = os.path.join(BASE_DIR, "database.db")


# ==========================================
# IMPORT VILLAGE DATA
# ==========================================

def import_villages():

    if not os.path.exists(CSV_FILE):
        print("ERROR: Karnataka village CSV file not found.")
        return

    if not os.path.exists(DB_FILE):
        print("ERROR: Database file not found.")
        return

    connection = sqlite3.connect(DB_FILE)

    try:

        cursor = connection.cursor()

        # --------------------------------------
        # GET EXISTING DISTRICT CODES
        # --------------------------------------

        cursor.execute("""
            SELECT district_code
            FROM karnataka_districts
        """)

        district_codes = {
            str(row[0]).strip()
            for row in cursor.fetchall()
        }

        # --------------------------------------
        # GET EXISTING TALUK AND DISTRICT CODES
        # --------------------------------------

        cursor.execute("""
            SELECT subdistrict_code, district_code
            FROM karnataka_taluks
        """)

        taluk_records = {
            (
                str(row[0]).strip(),
                str(row[1]).strip()
            )
            for row in cursor.fetchall()
        }

        # --------------------------------------
        # READ CSV FILE
        # --------------------------------------

        imported = 0
        skipped = 0

        with open(
            CSV_FILE,
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            required_columns = [
                "District",
                "District Code",
                "Mandal",
                "Mandal Code",
                "Village",
                "Village Code"
            ]

            if not reader.fieldnames or not all(
                column in reader.fieldnames
                for column in required_columns
            ):
                raise ValueError(
                    "CSV file does not contain the expected columns."
                )

            # --------------------------------------
            # PROCESS EACH VILLAGE
            # --------------------------------------

            for row in reader:

                district_name = (
                    row["District"] or ""
                ).strip()

                district_code = (
                    row["District Code"] or ""
                ).strip()

                taluk_name = (
                    row["Mandal"] or ""
                ).strip()

                taluk_code = (
                    row["Mandal Code"] or ""
                ).strip()

                village_name = (
                    row["Village"] or ""
                ).strip()

                village_code = (
                    row["Village Code"] or ""
                ).strip()

                # Check required values
                if not all([
                    district_name,
                    district_code,
                    taluk_name,
                    taluk_code,
                    village_name,
                    village_code
                ]):
                    skipped += 1
                    continue

                # Check district code
                if district_code not in district_codes:
                    skipped += 1
                    continue

                # Check taluk belongs to selected district
                if (taluk_code, district_code) not in taluk_records:
                    skipped += 1
                    continue

                # --------------------------------------
                # INSERT OR UPDATE VILLAGE
                # --------------------------------------

                cursor.execute("""
                    INSERT INTO karnataka_villages (
                        village_lgd_code,
                        village_name,
                        district_code,
                        district_name,
                        subdistrict_code,
                        subdistrict_name,
                        state_code,
                        state_name
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)

                    ON CONFLICT(village_lgd_code)
                    DO UPDATE SET

                        village_name = excluded.village_name,
                        district_code = excluded.district_code,
                        district_name = excluded.district_name,
                        subdistrict_code = excluded.subdistrict_code,
                        subdistrict_name = excluded.subdistrict_name,
                        state_code = excluded.state_code,
                        state_name = excluded.state_name
                """, (
                    village_code,
                    village_name,
                    district_code,
                    district_name,
                    taluk_code,
                    taluk_name,
                    "29",
                    "Karnataka"
                ))

                imported += 1

                if imported % 5000 == 0:
                    print(imported, "village records processed...")

        # --------------------------------------
        # SAVE CHANGES
        # --------------------------------------

        connection.commit()

        # --------------------------------------
        # DISPLAY IMPORT RESULTS
        # --------------------------------------

        cursor.execute("""
            SELECT COUNT(*)
            FROM karnataka_villages
        """)

        total_villages = cursor.fetchone()[0]

        print("\n================================")
        print("VILLAGE IMPORT COMPLETED")
        print("================================")

        print("Records processed:", imported)
        print("Records skipped:", skipped)
        print("Total villages in database:", total_villages)

        print("\nKarnataka village data imported successfully!")

    except Exception as error:

        connection.rollback()

        print("\nVillage import failed!")
        print("Error:", error)

    finally:

        connection.close()


# ==========================================
# RUN IMPORT
# ==========================================

if __name__ == "__main__":

    import_villages()
