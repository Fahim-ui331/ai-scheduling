# prediction_engine.py
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from joblib import dump, load
from database import SessionLocal
from data_models import Section

def train_rf(historical_df: pd.DataFrame, model_path="rf_demand.joblib"):
    X = historical_df[['semester', 'course_id']]
    y = historical_df['enrollment'].astype(float)

    ct = ColumnTransformer(
        transformers=[
            ('ohe', OneHotEncoder(handle_unknown='ignore'), ['semester','course_id'])
        ],
        remainder='drop'
    )
    rf = RandomForestRegressor(n_estimators=200, random_state=42)
    pipe = Pipeline(steps=[('prep', ct), ('rf', rf)])
    pipe.fit(X, y)
    dump(pipe, model_path)
    return pipe

def load_rf(model_path="rf_demand.joblib"):
    """Loads the pre-trained Random Forest model."""
    try:
        return load(model_path)
    except:
        return None

def predict_demand(model, upcoming_df: pd.DataFrame) -> np.ndarray:
    """Predict demand per course based on semester and course_id."""
    return model.predict(upcoming_df[['semester','course_id']])

def get_all_demand_predictions(model_path="rf_demand.joblib"):
    """
    Main integration function: 
    1. Finds all unique courses in the current 'Section' table.
    2. Uses the ML model to predict demand for the current semester.
    3. Returns a dictionary of {course_id: weight} for the GA.
    """
    model = load_rf(model_path)
    if model is None:
        print("⚠️ Prediction Engine: No model found. Returning empty weights.")
        return {}

    sess = SessionLocal()
    try:
        # Get all unique course codes currently offered this semester
        unique_courses = sess.query(Section.course_code).distinct().all()
        course_list = [c[0] for c in unique_courses]
        
        if not course_list:
            return {}

        # Create a temporary DataFrame for prediction
        # We assume the current semester label matches your training data (e.g., 'Spring 2024')
        upcoming_df = pd.DataFrame({
            'semester': ['Current'] * len(course_list),
            'course_id': course_list
        })

        # Run the Random Forest Prediction
        predictions = predict_demand(model, upcoming_df)
        
        # Normalize weights (0.0 to 1.0 scale) to prevent skewing the GA fitness too much
        max_p = np.max(predictions) if len(predictions) > 0 else 1
        normalized_weights = {
            cid: float(pred / max_p) for cid, pred in zip(course_list, predictions)
        }
        
        return normalized_weights

    except Exception as e:
        print(f"❌ ML Prediction Error: {e}")
        return {}
    finally:
        sess.close()