# *****************************************************************************
#           mariadb2sqlitedb.py
# -----------------------------------------------
# Uwe Berger; 2026 (vibe coding via copilot.com!)
#
# Kopiert alle Tabellen und Inhalte von einer MariaDB-Datenbank in eine 
# SQLite-Datenbank (inkl. Primärschlüssel, Indizes, Fremdschlüssel und 
# erweiterten Datentypen, wie z.B. json).
#
# Aufrufparameter siehe Quelltext bzw. Hilfeausgabe bei Script-Aufruf.
#
#
# ---------
# Have fun!
#
#
# *****************************************************************************
import mysql.connector
import sqlite3
import argparse
import sys
import os
import re
from tqdm import tqdm

# Mapping von MariaDB/MySQL-Datentypen zu SQLite-Datentypen
TYPE_MAPPING = {
    "int": "INTEGER",
    "bigint": "INTEGER",
    "smallint": "INTEGER",
    "tinyint": "INTEGER",
    "decimal": "REAL",
    "float": "REAL",
    "double": "REAL",
    "varchar": "TEXT",
    "char": "TEXT",
    "text": "TEXT",
    "mediumtext": "TEXT",
    "longtext": "TEXT",
    "date": "TEXT",
    "datetime": "TEXT",
    "timestamp": "TEXT",
    "blob": "BLOB",
    "mediumblob": "BLOB",
    "longblob": "BLOB",
    "enum": "TEXT",
    "json": "JSON",   # explizit JSON
    "geometry": "TEXT",
    "set": "TEXT"
}

# *****************************************************************************
def convert_type(mysql_type: str) -> str:
    mysql_type = mysql_type.lower()
    if mysql_type == "json":
        return "JSON"
    for key, val in TYPE_MAPPING.items():
        if mysql_type.startswith(key):
            return val
    return "TEXT"

# *****************************************************************************
def detect_json_columns(create_stmt: str) -> set:
    """
    Parst das CREATE TABLE Statement und erkennt Spalten,
    die über CHECK(json_valid(...)) als JSON deklariert sind.
    """
    json_cols = set()
    # Regex sucht nach CHECK (json_valid(`spaltenname`))
    matches = re.findall(r"json_valid\(`(\w+)`\)", create_stmt, re.IGNORECASE)
    json_cols.update(matches)
    return json_cols

# *****************************************************************************
def copy_mariadb_to_sqlite(maria_config, sqlite_file):
    mariadb_conn = mysql.connector.connect(**maria_config)
    mariadb_cursor = mariadb_conn.cursor(dictionary=True)

    sqlite_conn = sqlite3.connect(sqlite_file)
    sqlite_cursor = sqlite_conn.cursor()

    # Fremdschlüssel in SQLite aktivieren
    sqlite_cursor.execute("PRAGMA foreign_keys = ON")

    mariadb_cursor.execute("SHOW TABLES")
    tables = [row[list(row.keys())[0]] for row in mariadb_cursor.fetchall()]

    for table in tqdm(tables, desc="Tabellen werden kopiert"):
        # CREATE TABLE Statement holen
        mariadb_cursor.execute(f"SHOW CREATE TABLE `{table}`")
        create_stmt = mariadb_cursor.fetchone()["Create Table"]
        json_cols = detect_json_columns(create_stmt)

        # Spalteninformationen inkl. Keys über INFORMATION_SCHEMA
        mariadb_cursor.execute("""
            SELECT COLUMN_NAME, COLUMN_TYPE, COLUMN_KEY
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
        """, (maria_config["database"], table))
        columns_info = mariadb_cursor.fetchall()

        col_defs = []
        pk_cols = []
        for col in columns_info:
            col_name = col["COLUMN_NAME"]
            col_type = col["COLUMN_TYPE"].lower()

            # Wenn Spalte in CREATE TABLE als JSON erkannt wurde → JSON
            if col_name in json_cols:
                sqlite_type = "JSON"
            else:
                sqlite_type = convert_type(col_type)

            col_defs.append(f"{col_name} {sqlite_type}")
            if col["COLUMN_KEY"] == "PRI":
                pk_cols.append(col_name)

        # Primärschlüssel hinzufügen
        if pk_cols:
            col_defs.append(f"PRIMARY KEY ({', '.join(pk_cols)})")

        # Fremdschlüssel-Constraints abfragen
        mariadb_cursor.execute("""
            SELECT 
                COLUMN_NAME, 
                REFERENCED_TABLE_NAME, 
                REFERENCED_COLUMN_NAME 
            FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE 
            WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s AND REFERENCED_TABLE_NAME IS NOT NULL
        """, (maria_config["database"], table))
        fks = mariadb_cursor.fetchall()

        for fk in fks:
            col_defs.append(
                f"FOREIGN KEY ({fk['COLUMN_NAME']}) REFERENCES {fk['REFERENCED_TABLE_NAME']}({fk['REFERENCED_COLUMN_NAME']})"
            )

        create_stmt_sqlite = f"CREATE TABLE {table} ({', '.join(col_defs)})"

        sqlite_cursor.execute(f"DROP TABLE IF EXISTS {table}")
        sqlite_cursor.execute(create_stmt_sqlite)

        # Indizes kopieren
        mariadb_cursor.execute(f"SHOW INDEX FROM `{table}`")
        indexes = mariadb_cursor.fetchall()
        for idx in indexes:
            if idx["Key_name"] != "PRIMARY":
                unique = "UNIQUE" if idx["Non_unique"] == 0 else ""
                sqlite_cursor.execute(
                    f"CREATE {unique} INDEX {idx['Key_name']} ON {table} ({idx['Column_name']})"
                )

        # Daten kopieren
        mariadb_cursor.execute(f"SELECT * FROM `{table}`")
        rows = mariadb_cursor.fetchall()
        columns = [desc[0] for desc in mariadb_cursor.description]

        placeholders = ",".join(["?"] * len(columns))
        insert_stmt = f"INSERT INTO {table} ({','.join(columns)}) VALUES ({placeholders})"

        for i in tqdm(range(0, len(rows), 1000), desc=f"Tabelle {table}", leave=False):
            batch = [tuple(row[col] for col in columns) for row in rows[i:i+1000]]
            sqlite_cursor.executemany(insert_stmt, batch)
            sqlite_conn.commit()

    mariadb_cursor.close()
    mariadb_conn.close()
    sqlite_cursor.close()
    sqlite_conn.close()
    print("Kopie abgeschlossen mit Primärschlüsseln, Indizes, Fremdschlüsseln und erweiterten Datentypen!")

# *****************************************************************************
# *****************************************************************************
# *****************************************************************************
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Kopiert alle Tabellen und Inhalte von einer MariaDB-Datenbank in eine SQLite-Datenbank (inkl. Primärschlüssel, Indizes, Fremdschlüssel und erweiterten Datentypen).",
        epilog=f"Beispiel: python {os.path.split(os.path.abspath(__file__))[0]} --host localhost --user root --password geheim --database meine_db --sqlite kopie.sqlite"
    )
    parser.add_argument("--host", required=True, help="MariaDB Host (z. B. localhost oder IP-Adresse)")
    parser.add_argument("--user", required=True, help="MariaDB Benutzername")
    parser.add_argument("--password", required=True, help="MariaDB Passwort")
    parser.add_argument("--database", required=True, help="Name der MariaDB-Datenbank")
    parser.add_argument("--sqlite", required=True, help="Zieldatei für die SQLite-Datenbank (z. B. kopie.sqlite)")

    if len(sys.argv) == 1:
        parser.print_help(sys.stderr)
        sys.exit(1)

    args = parser.parse_args()

    maria_config = {
        "host": args.host,
        "user": args.user,
        "password": args.password,
        "database": args.database
    }

    copy_mariadb_to_sqlite(maria_config, args.sqlite)
