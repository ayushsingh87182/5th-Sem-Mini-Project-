import streamlit as st

def init_state():
    defaults={"selected_link":"pe1-p1","time_window":"1h","chat_history":[],"last_alert_ids":set(),"feedback_comment":""}
    for key,value in defaults.items():
        if key not in st.session_state:
            st.session_state[key]=value
