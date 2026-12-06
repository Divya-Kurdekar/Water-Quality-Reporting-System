
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "database.db")


# ==========================================
# 1. DATABASE CONNECTION
# ==========================================

def get_db_connection():

    connection = sqlite3.connect(DATABASE_PATH)

    connection.execute("PRAGMA foreign_keys = ON")

    connection.row_factory = sqlite3.Row

    return connection


# ==========================================
# 2. ADD COLUMN IF IT DOES NOT EXIST
# ==========================================

def add_column_if_missing(
    cursor,
    table_name,
    column_name,
    definition
):

    cursor.execute(f"PRAGMA table_info({table_name})")

    existing_columns = [
        row["name"]
        for row in cursor.fetchall()
    ]

    if column_name not in existing_columns:

        cursor.execute(
            f"ALTER TABLE {table_name} ADD COLUMN {column_name} {definition}"
        )

        print(f"Added column: {table_name}.{column_name}")


# ==========================================
# 3. DATABASE INITIALIZATION
# ==========================================

def initialize_database():

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        # --------------------------------------
        # USERS TABLE
        # --------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                phone TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'citizen'
                    CHECK (role IN ('citizen', 'admin', 'officer')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # --------------------------------------
        # SECURITY QUESTION FIELDS
        # --------------------------------------

        add_column_if_missing(
            cursor, "users", "security_question", "TEXT"
        )

        add_column_if_missing(
            cursor, "users", "security_answer_hash", "TEXT"
        )

        # --------------------------------------
        # WARDS TABLE
        # --------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS wards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ward_name TEXT NOT NULL UNIQUE,
                village_name TEXT NOT NULL,
                district TEXT NOT NULL,
                state TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # --------------------------------------
        # WATER SOURCES TABLE
        # --------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS water_sources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_name TEXT NOT NULL,
                source_type TEXT NOT NULL,
                location TEXT NOT NULL,
                ward_id INTEGER,
                latitude REAL,
                longitude REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (ward_id) REFERENCES wards(id)
            )
        """)

        # --------------------------------------
        # QR-BASED WATER SOURCE FIELDS
        # --------------------------------------

        add_column_if_missing(
            cursor, "water_sources", "village_name", "TEXT"
        )

        add_column_if_missing(
            cursor, "water_sources", "ward_name", "TEXT"
        )

        add_column_if_missing(
            cursor, "water_sources", "qr_token", "TEXT"
        )

        add_column_if_missing(
            cursor, "water_sources", "qr_image", "TEXT"
        )

        cursor.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_water_sources_qr_token
            ON water_sources(qr_token)
            WHERE qr_token IS NOT NULL
        """)

        # --------------------------------------
        # COMPLAINTS TABLE
        # --------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_number TEXT NOT NULL UNIQUE,
                citizen_id INTEGER NOT NULL,
                source_id INTEGER,
                issue_type TEXT NOT NULL,
                description TEXT NOT NULL,
                location TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending'
                    CHECK (status IN (
                        'Pending',
                        'Assigned',
                        'Testing',
                        'In Progress',
                        'Resolved',
                        'Rejected'
                    )),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (citizen_id) REFERENCES users(id),
                FOREIGN KEY (source_id) REFERENCES water_sources(id)
            )
        """)

        # --------------------------------------
        # COMPLAINT REPORTING FIELDS
        # --------------------------------------

        add_column_if_missing(
            cursor, "complaints", "village_name", "TEXT"
        )

        add_column_if_missing(
            cursor, "complaints", "ward_name", "TEXT"
        )

        add_column_if_missing(
            cursor, "complaints", "source_name", "TEXT"
        )

        add_column_if_missing(
            cursor, "complaints", "source_type", "TEXT"
        )

        add_column_if_missing(
            cursor, "complaints", "photo_path", "TEXT"
        )

        add_column_if_missing(
            cursor,
            "complaints",
            "ward_id",
            "INTEGER REFERENCES wards(id)"
        )

        # --------------------------------------
        # COMPLAINT UPDATES TABLE
        # --------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS complaint_updates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_id INTEGER NOT NULL,
                updated_by INTEGER NOT NULL,
                status TEXT NOT NULL,
                remarks TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (complaint_id) REFERENCES complaints(id),
                FOREIGN KEY (updated_by) REFERENCES users(id)
            )
        """)

        # --------------------------------------
        # NOTIFICATIONS TABLE
        # --------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                citizen_id INTEGER NOT NULL,
                complaint_id INTEGER NOT NULL,
                message_en TEXT NOT NULL,
                message_kn TEXT NOT NULL,
                is_read INTEGER NOT NULL DEFAULT 0
                    CHECK (is_read IN (0, 1)),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (citizen_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE,
                FOREIGN KEY (complaint_id)
                    REFERENCES complaints(id)
                    ON DELETE CASCADE
            )
        """)

        # --------------------------------------
        # NOTIFICATION INDEXES
        # --------------------------------------

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_notifications_citizen
            ON notifications(citizen_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_notifications_unread
            ON notifications(citizen_id, is_read)
        """)

        # --------------------------------------
        # AUTOMATIC RESOLUTION NOTIFICATION
        # --------------------------------------

        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS
            notify_citizen_when_complaint_resolved

            AFTER UPDATE OF status ON complaints

            FOR EACH ROW

            WHEN NEW.status = 'Resolved'
                 AND OLD.status != 'Resolved'

            BEGIN

                INSERT INTO notifications (
                    citizen_id,
                    complaint_id,
                    message_en,
                    message_kn
                )

                VALUES (
                    NEW.citizen_id,
                    NEW.id,

                    'Your complaint ' || NEW.complaint_number ||
                    ' has been marked as resolved.',

                    'ನಿಮ್ಮ ದೂರು ' || NEW.complaint_number ||
                    ' ಪರಿಹರಿಸಲಾಗಿದೆ ಎಂದು ಗುರುತಿಸಲಾಗಿದೆ.'
                );

            END;
        """)

        # --------------------------------------
        # WATER TESTS TABLE
        # --------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS water_tests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_id INTEGER NOT NULL,
                officer_id INTEGER NOT NULL,
                ph_value REAL,
                turbidity REAL,
                tds REAL,
                result TEXT,
                remarks TEXT,
                tested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (source_id) REFERENCES water_sources(id),
                FOREIGN KEY (officer_id) REFERENCES users(id)
            )
        """)

        add_column_if_missing(
            cursor, "water_tests", "chlorine", "REAL"
        )

        # --------------------------------------
        # GOVERNMENT WATER QUALITY RECORDS
        # --------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS government_water_tests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_agency TEXT NOT NULL,
                source_dataset TEXT NOT NULL,
                source_record_id TEXT,
                state TEXT DEFAULT 'Karnataka',
                district TEXT,
                taluk TEXT,
                block TEXT,
                village TEXT,
                location TEXT,
                water_source TEXT,
                sample_date TEXT,
                tested_date TEXT,
                laboratory_name TEXT,
                overall_result TEXT,
                source_url TEXT,
                data_period_start TEXT,
                data_period_end TEXT,
                raw_data_json TEXT,
                imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (
                    source_agency,
                    source_dataset,
                    source_record_id
                )
            )
        """)

        # --------------------------------------
        # GOVERNMENT TEST PARAMETERS
        # --------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS government_test_parameters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                government_test_id INTEGER NOT NULL,
                parameter_name TEXT NOT NULL,
                parameter_value REAL,
                unit TEXT,
                reference_limit TEXT,
                FOREIGN KEY (government_test_id)
                    REFERENCES government_water_tests(id)
                    ON DELETE CASCADE
            )
        """)

        # --------------------------------------
        # KARNATAKA VILLAGES MASTER TABLE
        # --------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS karnataka_villages (

                village_id INTEGER PRIMARY KEY AUTOINCREMENT,

                village_lgd_code TEXT UNIQUE,

                village_name TEXT NOT NULL,

                district_code TEXT NOT NULL,

                district_name TEXT NOT NULL,

                subdistrict_code TEXT NOT NULL,

                subdistrict_name TEXT NOT NULL,

                state_code TEXT DEFAULT '29',

                state_name TEXT DEFAULT 'Karnataka',

                imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

            )
        """)

        # --------------------------------------
        # VILLAGE TABLE INDEXES
        # --------------------------------------

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_villages_taluk
            ON karnataka_villages(subdistrict_code)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_villages_district
            ON karnataka_villages(district_code)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_villages_name
            ON karnataka_villages(village_name)
        """)

        # --------------------------------------
        # SIMULATED SMS HISTORY TABLE
        # --------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sms_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                citizen_id INTEGER NOT NULL,
                complaint_id INTEGER NOT NULL,
                phone_number TEXT NOT NULL,
                event_type TEXT NOT NULL,
                message TEXT NOT NULL,
                delivery_status TEXT NOT NULL DEFAULT 'Demo - Not sent',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (citizen_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (complaint_id)
                    REFERENCES complaints(id)
                    ON DELETE CASCADE
            )
        """)

        # --------------------------------------
        # SMS HISTORY INDEXES
        # --------------------------------------

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_sms_citizen
            ON sms_logs(citizen_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_sms_complaint
            ON sms_logs(complaint_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_sms_created
            ON sms_logs(created_at)
        """)

        # --------------------------------------
        # DATABASE INDEXES
        # --------------------------------------

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_users_email
            ON users(email)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_complaints_citizen
            ON complaints(citizen_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_complaints_status
            ON complaints(status)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_complaints_number
            ON complaints(complaint_number)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_complaints_ward
            ON complaints(ward_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_water_tests_source
            ON water_tests(source_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_gov_tests_district
            ON government_water_tests(district)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_gov_tests_village
            ON government_water_tests(village)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_gov_tests_date
            ON government_water_tests(tested_date)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_gov_parameters_test
            ON government_test_parameters(government_test_id)
        """)

        # --------------------------------------
        # SAVE DATABASE CHANGES
        # --------------------------------------

        connection.commit()

        print("Database initialized successfully!")
        print("Existing database tables and records are preserved.")
        print("Citizen notification table is ready.")
        print("Automatic resolution notification trigger is ready.")
        print("Simulated SMS history table is ready.")
        print("Karnataka villages master table is ready.")
        print("Database location:", DATABASE_PATH)

    except sqlite3.Error as error:

        connection.rollback()

        print("Database initialization error:", error)

        raise

    finally:

        connection.close()


# ==========================================
# 4. RUN DATABASE
# ==========================================

if __name__ == "__main__":

    initialize_database()
