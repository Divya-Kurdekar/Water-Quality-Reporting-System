
import sqlite3
import csv
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CSV_FILE = os.path.join(BASE_DIR, "karnataka_villages.csv")
DB_FILE = os.path.join(BASE_DIR, "database.db")

# Read CSV
with open(CSV_FILE, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)
    villages = list(reader)

print("CSV FILE CHECK")
print("Total village records:", len(villages))
print("CSV columns:", reader.fieldnames)

# Connect to database
connection = sqlite3.connect(DB_FILE)
connection.row_factory = sqlite3.Row

cursor = connection.cursor()

# Check district table
cursor.execute("SELECT * FROM karnataka_districts LIMIT 5")
districts = cursor.fetchall()

# Check taluk table
cursor.execute("SELECT * FROM karnataka_taluks LIMIT 5")
taluks = cursor.fetchall()

print("\nEXISTING DISTRICT RECORDS:")
for row in districts:
    print(dict(row))

print("\nEXISTING TALUK RECORDS:")
for row in taluks:
    print(dict(row))

# Compare district codes
cursor.execute("SELECT district_code FROM karnataka_districts")
db_district_codes = {
    str(row["district_code"]).strip()
    for row in cursor.fetchall()
}

csv_district_codes = {
    str(row["District Code"]).strip()
    for row in villages
}

# Compare taluk codes
cursor.execute("SELECT subdistrict_code FROM karnataka_taluks")
db_taluk_codes = {
    str(row["subdistrict_code"]).strip()
    for row in cursor.fetchall()
}

csv_taluk_codes = {
    str(row["Mandal Code"]).strip()
    for row in villages
}

print("\nCODE MATCHING RESULTS")

print(
    "District codes matching:",
    len(csv_district_codes & db_district_codes),
    "out of",
    len(csv_district_codes)
)

print(
    "Taluk codes matching:",
    len(csv_taluk_codes & db_taluk_codes),
    "out of",
    len(csv_taluk_codes)
)

print("\nDistrict codes not found:")
print(sorted(csv_district_codes - db_district_codes)[:20])

print("\nTaluk codes not found:")
print(sorted(csv_taluk_codes - db_taluk_codes)[:20])

connection.close()
