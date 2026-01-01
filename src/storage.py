import os
import sqlite3
import pandas as pd
from datetime import datetime

class Historian:
    def __init__(self, db_path="data/sentinel.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    def _init_db(self):
        """
        Creates the history table if it doesn't exist.
        """
        query = """
        CREATE TABLE IF NOT EXISTS table_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_timestamp DATETIME,
            schema_name TEXT,
            table_name TEXT,
            row_count INTEGER,
            max_date_in_data TEXT,
            column_count INTEGER
        )
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(query)

    def save_report(self, report_list):
        """
        Saves a list of dictionary reports (from Profiler) into SQLite.
        """
        run_time = datetime.now()
        data_to_insert = []

        for row in report_list:
            # Handle Pandas NaT (Not a Time) or None for SQL safety
            max_date = row['last_updated']
            if pd.isnull(max_date):
                max_date = None
            else:
                max_date = str(max_date)

            data_to_insert.append((
                run_time,
                row['schema'],
                row['table'],
                row['row_count'],
                max_date,
                row['column_count']
            ))

        insert_query = """
        INSERT INTO table_stats 
        (run_timestamp, schema_name, table_name, row_count, max_date_in_data, column_count)
        VALUES (?, ?, ?, ?, ?, ?)
        """
        
        with sqlite3.connect(self.db_path) as conn:
            conn.executemany(insert_query, data_to_insert)
            
        print(f"💾 Historian saved {len(data_to_insert)} records to {self.db_path}")

    def get_history(self, schema, table, limit=10):
        """
        Retrieves the last N runs for a specific table (Useful for Phase 3)
        """
        query = """
        SELECT * FROM table_stats 
        WHERE schema_name = ? AND table_name = ?
        ORDER BY run_timestamp DESC
        LIMIT ?
        """
        with sqlite3.connect(self.db_path) as conn:
            return pd.read_sql(query, conn, params=(schema, table, limit))