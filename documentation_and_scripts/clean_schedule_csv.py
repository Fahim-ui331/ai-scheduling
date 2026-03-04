import pandas as pd
import re

def clean_schedule_csv(input_path="class_schedule_combined.csv", output_path="class_schedule_clean.csv"):

    # Read raw CSV
    df = pd.read_csv(input_path, skip_blank_lines=True, header=0)

    # Fix broken/multi-line headers by normalizing
    df.columns = [
        "SL", "Program", "Course Code", "Title", "Section", "Room1", "Room2",
        "Day1", "Day2", "Time1", "Time2", "Faculty Name", "Faculty Initial", "Credit"
    ]

    # Remove header-like duplicated rows
    df = df[df["SL"].astype(str).str.lower() != "sl"]

    # Convert Credit safely
    df["Credit"] = pd.to_numeric(df["Credit"], errors="coerce")

    # Clean any commas inside parentheses (lab rooms)
    df["Room1"] = df["Room1"].apply(lambda x: re.sub(r"\(.*?\)", "", str(x)))
    df["Room2"] = df["Room2"].apply(lambda x: re.sub(r"\(.*?\)", "", str(x)))

    # Export cleaned CSV
    df.to_csv(output_path, index=False)
    print(f"✅ Cleaned CSV saved as {output_path} with {len(df)} rows")

    # Generate RF training base
    rf_history = df.groupby(["Program", "Course Code"]).size().reset_index(name="Enrollment")
    rf_history.insert(0, "Semester", "Spring2025")
    rf_history.to_csv("rf_history_from_combined.csv", index=False)
    print("✅ Random Forest training base created!")

if __name__ == "__main__":
    clean_schedule_csv()
