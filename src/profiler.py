import os
import yaml
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
from src.storage import Historian
from src.detective import AnomalyDetector
from src.alerting import SlackNotifier 

# 1. Load Environment Variables (Credentials)
load_dotenv()

class DataProfiler:
    def __init__(self, config_path="config/config.yaml"):
        self.config = self._load_config(config_path)
        self.engine = self._get_db_connection()
        self.historian = Historian()
        self.detective = AnomalyDetector(self.historian)
        self.notifier = SlackNotifier()

    def _load_config(self, path):
        with open(path, "r") as f:
            return yaml.safe_load(f)

    def _get_db_connection(self):
        # Construct connection string
        db_url = f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@" \
                 f"{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
        return create_engine(db_url)

    def get_table_metadata(self, schema, table):
        """
        Fetches column names and data types from information_schema
        """
        query = text(f"""
            SELECT column_name, data_type 
            FROM information_schema.columns 
            WHERE table_schema = :schema AND table_name = :table
        """)
        
        with self.engine.connect() as conn:
            df = pd.read_sql(query, conn, params={"schema": schema, "table": table})
        
        return df.to_dict(orient="records")

    def get_table_stats(self, schema, table, date_col=None):
        """
        Fetches Row Count and Max Date (if date_col is provided)
        """
        # Note: We use f-strings for table names because they cannot be parameterized 
        # in standard SQL. Since this comes from our internal config, it's safe enough.
        
        if date_col:
            query = text(f'SELECT COUNT(*) as row_count, MAX("{date_col}") as last_updated FROM {schema}.{table}')
        else:
            query = text(f"SELECT COUNT(*) as row_count, NULL as last_updated FROM {schema}.{table}")

        with self.engine.connect() as conn:
            result = conn.execute(query).fetchone()
            
        return {
            "row_count": result[0],
            "last_updated": result[1]
        }

    def run(self):
        """
        Main execution loop
        """
        print("🔎 data pipeline health monitor is scanning targets...")
        self.detective.reset()
        results = []

        for target in self.config["tables"]:
            schema = target["schema"]
            table = target["table"]
            date_col = target.get("date_column")

            print(f"   Processing: {schema}.{table}...")

            # Get Basic Stats
            stats = self.get_table_stats(schema, table, date_col)
            
            # Get Schema Info (optional for now, but good for Phase 3 drift detection)
            columns = self.get_table_metadata(schema, table)
            column_count = len(columns)

            # Compile report
            report = {
                "schema": schema,
                "table": table,
                "row_count": stats["row_count"],
                "last_updated": stats["last_updated"],
                "column_count": column_count
            }
            results.append(report)

            # Run Detective Checks
            self.detective.check_freshness(report)
            self.detective.check_volume(report)

        print("\n📊 Phase 1 Report:")
        print(pd.DataFrame(results))

        print("\n📜 Archiving results...")
        self.historian.save_report(results)

        alerts = self.detective.get_alerts()
        if alerts:
            print(f"\n🚨 ALERTS DETECTED ({len(alerts)}):")
            for alert in alerts:
                print(f"   [{alert['type']}] {alert['table']}: {alert['message']}")
            self.notifier.send_alert(alerts)
        else:
            print("\n✅ System Healthy. No anomalies detected.")


if __name__ == "__main__":
    profiler = DataProfiler()
    profiler.run()