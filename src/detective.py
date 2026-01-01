import pandas as pd
from datetime import datetime, timedelta

class AnomalyDetector:
    def __init__(self, historian):
        self.historian = historian
        self.alerts = []

    def reset(self):
        """Clears old alerts before a new run"""
        self.alerts = []

    def check_freshness(self, current_stats, hours_threshold=24):
        """
        Checks if the data is older than the threshold.
        """
        table_name = current_stats['table']
        last_updated = current_stats['last_updated']
        
        # 1. Skip if no date column exists (e.g., dimension tables)
        if pd.isnull(last_updated):
            return

        # 2. Check time difference
        # last_updated is likely a Timestamp, ensure compatibility
        last_updated = pd.to_datetime(last_updated)
        time_diff = datetime.now() - last_updated
        
        if time_diff > timedelta(hours=hours_threshold):
            self.alerts.append({
                "type": "FRESHNESS_ERROR",
                "table": table_name,
                "message": f"Data is {time_diff.days} days and {time_diff.seconds//3600} hours old (Threshold: {hours_threshold}h)"
            })

    def check_volume(self, current_stats):
        """
        Checks if row count has dropped or deviated significantly (Z-Score).
        """
        schema = current_stats['schema']
        table = current_stats['table']
        current_rows = current_stats['row_count']

        # 1. Get History (Last 14 runs)
        history_df = self.historian.get_history(schema, table, limit=14)

        # We need at least 3 historical points to calculate a meaningful Z-score
        if len(history_df) < 3:
            return 

        # 2. Calculate Statistics
        avg_rows = history_df['row_count'].mean()
        std_rows = history_df['row_count'].std()

        # 3. Z-Score Logic
        # Z = (Current - Average) / Standard_Deviation
        # If Z is less than -2, it means we are 2 standard deviations BELOW normal (Significant Drop)
        
        if std_rows == 0:
            # If standard deviation is 0, row count has been constant. 
            # If it suddenly changes, that's an anomaly.
            if current_rows != avg_rows:
                z_score = -999 # Artificial high anomaly
            else:
                z_score = 0
        else:
            z_score = (current_rows - avg_rows) / std_rows

        # Threshold: -2.0 means we are significantly lower than usual
        if z_score < -2.0:
            self.alerts.append({
                "type": "VOLUME_ANOMALY",
                "table": table,
                "message": f"Row count {current_rows} is below normal range (Avg: {int(avg_rows)}, Z-Score: {z_score:.2f})"
            })

    def get_alerts(self):
        return self.alerts