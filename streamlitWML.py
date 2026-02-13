import streamlit as st
import pandas as pd
import numpy as np
from sklearn.tree import DecisionTreeRegressor
from datetime import datetime, timedelta
import os

BOOKED_FILE = "booked_coolies.csv"

def load_booked_ids():
    if not os.path.exists(BOOKED_FILE):
        return pd.DataFrame(columns=["coolie_id", "booking_time"])
    df = pd.read_csv(BOOKED_FILE)
    df["booking_time"] = pd.to_datetime(df["booking_time"])
    # Remove expired bookings
    now = datetime.now()
    df = df[df["booking_time"] + timedelta(minutes=15) > now]
    df.to_csv(BOOKED_FILE, index=False)
    return df

def save_booked_id(coolie_id):
    df = load_booked_ids()
    new_entry = pd.DataFrame({"coolie_id": [coolie_id], "booking_time": [datetime.now()]})
    df = pd.concat([df, new_entry], ignore_index=True)
    df.to_csv(BOOKED_FILE, index=False)

def calculate_efficiency(data):
    df = pd.DataFrame(data)
    df.iloc[:, 1:] += np.random.choice([-1, 1], size=df.iloc[:, 1:].shape)

    X_train = df.drop(columns=['coolie_id'])
    y_train = df['coolie_id']
    weights = np.random.dirichlet(np.ones(len(X_train.columns)), size=1)[0] * 100

    efficiency_scores = {}
    for coolie_id in df['coolie_id']:
        X_train_excluded = X_train[X_train.index != coolie_id - 1]
        y_train_excluded = y_train[X_train.index != coolie_id - 1]
        model = DecisionTreeRegressor(random_state=42)
        model.fit(X_train_excluded, y_train_excluded)
        efficiency = model.predict(X_train.iloc[coolie_id - 1:coolie_id])
        weighted_efficiency = sum(weight * eff for weight, eff in zip(weights, efficiency))
        efficiency_scores[coolie_id] = max(0, min(100, weighted_efficiency))

    # Remove booked coolies within 15 minutes
    booked_df = load_booked_ids()
    booked_ids = set(booked_df["coolie_id"].astype(int))
    efficiency_scores = {k: v for k, v in efficiency_scores.items() if k not in booked_ids}

    efficiency_above_90 = {coolie_id: efficiency for coolie_id, efficiency in efficiency_scores.items() if efficiency > 90}
    random_5_coolie_ids = np.random.choice(list(efficiency_above_90.keys()), size=min(5, len(efficiency_above_90)), replace=False)
    random_5_results = [(coolie_id, efficiency_above_90[coolie_id]) for coolie_id in random_5_coolie_ids]

    return random_5_results

def calculate_charge(weight_of_bags):
    return weight_of_bags * 20

def main():
    st.title("Coolie Booking Form")

    if "step" not in st.session_state:
        st.session_state.step = 1

    if st.session_state.step == 1:
        with st.form("user_info_form"):
            name = st.text_input("Name")
            age = st.number_input("Age", min_value=1, max_value=120, step=1)
            email = st.text_input("Email")
            gender = st.radio("Gender", options=["Male", "Female", "Other"])
            numbags = st.number_input("Number of Bags", min_value=0, step=1)
            webags = st.number_input("Approx Weight of Bags (in kg)", min_value=0.0, step=0.1)
            date = st.date_input("Date for Booking")
            platformno = st.number_input("Platform Number", min_value=1, step=1)
            traino = st.number_input("Train Number", min_value=1, step=1)
            submitted = st.form_submit_button("Find Coolies")

        if submitted:
            st.session_state.user_data = {
                "name": name, "age": age, "email": email, "gender": gender,
                "numbags": numbags, "webags": webags, "date": date,
                "platformno": platformno, "traino": traino
            }
            data = pd.read_csv(r"D:/CoolieBookingSystem-main/CBS-OL-PE2-1C/CBS-OL-PE2-1C/data.csv")
            st.session_state.coolie_results = calculate_efficiency(data)
            if not st.session_state.coolie_results:
                st.error("No coolies available with high efficiency right now. Please try again later.")
            else:
                st.session_state.step = 2
                st.rerun()

    elif st.session_state.step == 2:
        st.write("Coolies with best performance available right now!")
        df_results = pd.DataFrame(st.session_state.coolie_results, columns=["Coolie ID", "Efficiency"])
        st.table(df_results)

        coolie_ids = [str(row[0]) for row in st.session_state.coolie_results]
        selected_id = st.selectbox("Choose Coolie ID", coolie_ids)
        if st.button("Confirm Booking"):
            st.session_state.selected_coolie = selected_id
            save_booked_id(int(selected_id))
            st.session_state.step = 3
            st.rerun()

    elif st.session_state.step == 3:
        data = st.session_state.user_data
        charge = calculate_charge(data["webags"])

        details = {
            "Details": ["Name", "Age", "Email", "Gender", "Number of Bags", "Approx Weight of Bags (kg)",
                        "Approx Cost", "Date", "Platform No", "Train No", "Coolie ID"],
            "Data": [data["name"], data["age"], data["email"], data["gender"], data["numbags"], data["webags"],
                     charge, data["date"], data["platformno"], data["traino"], st.session_state.selected_coolie]
        }
        df_details = pd.DataFrame(details)
        st.write("Booking Summary:")
        st.table(df_details)

        if st.button("Finalize Booking"):
            st.success("✅ Booking Successful! Your coolie has been booked.")
            st.session_state.step = 4

if __name__ == "__main__":
    main()
