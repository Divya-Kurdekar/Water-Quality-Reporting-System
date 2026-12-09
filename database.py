
import os
import sqlite3
from urllib.parse import urlparse, unquote

import pg8000.dbapi


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

DATABASE_URL = (
    os.environ.get("NEON_DATABASE_URL")
    or os.environ.get("DATABASE_URL")
)

# Keep compatibility with existing SQL queries using ?
pg8000.dbapi.paramstyle = "qmark"


# --------------------------------------------------
# ROW COMPATIBILITY
# Supports row["column"], row[0], and dict(row)
# --------------------------------------------------

class DatabaseRow:

    def __init__(self, columns, values):
        self._columns = list(columns)
        self._values = tuple(values)
        self._data = dict(zip(self._columns, self._values))

    def __getitem__(self, key):
        if isinstance(key, int):
            return self._values[key]

        return self._data[key]

    def __iter__(self):
        return iter(self._columns)

    def __len__(self):
        return len(self._columns)

    def keys(self):
        return self._columns

    def items(self):
        return self._data.items()


# --------------------------------------------------
# CURSOR COMPATIBILITY
# --------------------------------------------------

class DatabaseCursor:

    def __init__(self, cursor):
        self.cursor = cursor
        self.lastrowid = None

    def execute(self, sql, params=None):

        self.lastrowid = None

        sql_check = sql.strip().lower()

        # PostgreSQL uses RETURNING instead of SQLite lastrowid.
        if (
            sql_check.startswith("insert")
            and "insert into complaints" in sql_check
            and "returning" not in sql_check
        ):
            sql = sql.rstrip().rstrip(";") + " RETURNING id"

        try:
            if params is None:
                self.cursor.execute(sql)
            else:
                self.cursor.execute(sql, params)

            # Retrieve the generated complaint ID.
            if (
                sql_check.startswith("insert")
                and "insert into complaints" in sql_check
                and "returning" not in sql_check
            ):
                result = self.cursor.fetchone()

                if result:
                    self.lastrowid = result[0]

            return self

        except Exception as error:
            raise translate_database_error(error) from error

    def executemany(self, sql, params):

        try:
            self.cursor.executemany(sql, params)
            return self

        except Exception as error:
            raise translate_database_error(error) from error

    def fetchone(self):

        row = self.cursor.fetchone()

        if row is None:
            return None

        columns = [item[0] for item in self.cursor.description]

        return DatabaseRow(columns, row)

    def fetchall(self):

        rows = self.cursor.fetchall()

        if not rows:
            return []

        columns = [item[0] for item in self.cursor.description]

        return [
            DatabaseRow(columns, row)
            for row in rows
        ]

    def fetchmany(self, size=None):

        rows = (
            self.cursor.fetchmany()
            if size is None
            else self.cursor.fetchmany(size)
        )

        columns = [item[0] for item in self.cursor.description]

        return [
            DatabaseRow(columns, row)
            for row in rows
        ]

    @property
    def rowcount(self):
        return self.cursor.rowcount

    @property
    def description(self):
        return self.cursor.description

    def close(self):
        self.cursor.close()

    def __getattr__(self, name):
        return getattr(self.cursor, name)


# --------------------------------------------------
# DATABASE ERROR COMPATIBILITY
# --------------------------------------------------

def translate_database_error(error):

    sqlstate = getattr(error, "sqlstate", None)

    if sqlstate is None and getattr(error, "args", None):
        for argument in error.args:
            if isinstance(argument, dict):
                sqlstate = argument.get("C")
                break

    if sqlstate == "23505":
        return sqlite3.IntegrityError(str(error))

    return sqlite3.DatabaseError(str(error))


# --------------------------------------------------
# CONNECTION COMPATIBILITY
# --------------------------------------------------

class DatabaseConnection:

    def __init__(self, connection):
        self.connection = connection

    def cursor(self):
        return DatabaseCursor(self.connection.cursor())

    def execute(self, sql, params=None):
        cursor = self.cursor()
        return cursor.execute(sql, params)

    def commit(self):
        self.connection.commit()

    def rollback(self):
        self.connection.rollback()

    def close(self):
        self.connection.close()

    def __getattr__(self, name):
        return getattr(self.connection, name)


# --------------------------------------------------
# CONNECT TO NEON POSTGRESQL
# --------------------------------------------------

def get_db_connection():

    if not DATABASE_URL:
        raise RuntimeError(
            "Database connection URL not found. "
            "Set NEON_DATABASE_URL locally or DATABASE_URL on Render."
        )

    parsed = urlparse(DATABASE_URL)

    if parsed.scheme not in ("postgresql", "postgres"):
        raise RuntimeError(
            "Invalid database URL. Use a PostgreSQL connection string."
        )

    try:
        connection = pg8000.dbapi.connect(
            host=parsed.hostname,
            port=parsed.port or 5432,
            database=unquote(parsed.path.lstrip("/")),
            user=unquote(parsed.username or ""),
            password=unquote(parsed.password or ""),
            ssl_context=True
        )

        return DatabaseConnection(connection)

    except Exception as error:
        raise RuntimeError(
            "Could not connect to Neon PostgreSQL. "
            "Check your database environment variable and connection."
        ) from error


# --------------------------------------------------
# DATABASE INITIALIZATION
# Do not recreate or overwrite migrated records.
# --------------------------------------------------

REQUIRED_TABLES = {
    "users",
    "wards",
    "water_sources",
    "complaints",
    "complaint_updates",
    "water_tests",
    "notifications",
    "sms_logs",
    "government_water_tests",
    "government_test_parameters",
    "karnataka_districts",
    "karnataka_taluks",
    "karnataka_villages"
}


def initialize_database():

    connection = get_db_connection()

    try:
        cursor = connection.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
              AND table_type = 'BASE TABLE'
        """)

        existing_tables = {
            row["table_name"]
            for row in cursor.fetchall()
        }

        missing_tables = REQUIRED_TABLES - existing_tables

        if missing_tables:
            raise RuntimeError(
                "Some migrated database tables are missing: "
                + ", ".join(sorted(missing_tables))
            )

        print("Neon PostgreSQL connected successfully.")
        print("All 13 migrated application tables are available.")

    finally:
        connection.close()
