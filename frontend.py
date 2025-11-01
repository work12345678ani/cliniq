import streamlit as st
import requests
from datetime import datetime, date, time

# API Base URL
API_URL = "http://localhost:8001"

# Page config
st.set_page_config(page_title="Clinic Scheduling", layout="wide")

# Helper function
def format_time(time_str):
    """Format time string for display"""
    return datetime.strptime(time_str, "%H:%M:%S").strftime("%I:%M %p")

def appointments_page():
    """Patient appointment booking page"""
    st.title("🏥 Book an Appointment")
    st.markdown("---")
    
    st.subheader("Select Date and Duration")
    
    col1, col2 = st.columns(2)
    
    with col1:
        appointment_date = st.date_input(
            "Select Date",
            min_value=date.today(),
            value=date.today()
        )
        
        duration = st.selectbox(
            "Appointment Duration",
            [15, 30, 45, 60],
            index=1,
            format_func=lambda x: f"{x} minutes"
        )
    
    with col2:
        patient_name = st.text_input("Your Name")
        email = st.text_input("Email")
        phone = st.text_input("Phone Number")
    
    if st.button("Check Available Slots", type="primary"):
        try:
            response = requests.get(
                f"{API_URL}/available-slots",
                params={"date": str(appointment_date), "duration": duration}
            )
            
            if response.status_code == 200:
                slots = response.json()
                
                if slots:
                    st.success(f"Found {len(slots)} available slots")
                    st.session_state.available_slots = slots
                    st.session_state.selected_date = appointment_date
                    st.session_state.selected_duration = duration
                else:
                    st.warning("No available slots for this date")
                    st.session_state.available_slots = []
            else:
                st.error("Doctor has no availability on this date")
                st.session_state.available_slots = []
                
        except Exception as e:
            st.error(f"Error: {str(e)}")
    
    # Display available slots
    if hasattr(st.session_state, 'available_slots') and st.session_state.available_slots:
        st.markdown("### Available Time Slots")
        
        cols = st.columns(4)
        for idx, slot in enumerate(st.session_state.available_slots):
            with cols[idx % 4]:
                slot_time = format_time(slot['start_time'])
                if st.button(slot_time, key=f"slot_{idx}", use_container_width=True):
                    st.session_state.selected_slot = slot
        
        # Book appointment form
        if hasattr(st.session_state, 'selected_slot'):
            st.markdown("---")
            st.markdown("### Confirm Booking")
            
            selected = st.session_state.selected_slot
            st.info(f"**Selected Time:** {format_time(selected['start_time'])} - {format_time(selected['end_time'])}")
            
            if st.button("Confirm Booking", type="primary"):
                if not patient_name or not email or not phone:
                    st.error("Please fill in all your details")
                else:
                    try:
                        booking_data = {
                            "date": str(st.session_state.selected_date),
                            "start_time": selected['start_time'],
                            "duration": st.session_state.selected_duration,
                            "patient_name": patient_name,
                            "email": email,
                            "phone": phone
                        }
                        
                        response = requests.post(
                            f"{API_URL}/appointments",
                            json=booking_data
                        )
                        
                        if response.status_code == 200:
                            result = response.json()
                            st.success("✅ Appointment booked successfully!")
                            st.balloons()
                            st.info(f"Your appointment ID: **{result['id']}**")
                            
                            # Clear session
                            del st.session_state.selected_slot
                            del st.session_state.available_slots
                        else:
                            st.error("Slot is no longer available")
                            
                    except Exception as e:
                        st.error(f"Booking failed: {str(e)}")

def doctor_page():
    """Doctor portal with authentication"""
    st.title("👨‍⚕️ Doctor Portal")
    st.markdown("---")
    
    # Check if logged in
    if 'doctor_token' not in st.session_state:
        st.subheader("Login Required")
        
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Login", type="primary")
            
            if submit:
                try:
                    response = requests.post(
                        f"{API_URL}/doctor/login",
                        json={"username": username, "password": password}
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        st.session_state.doctor_token = result['token']
                        st.success("✅ Login successful!")
                        st.rerun()
                    else:
                        st.error("Invalid credentials")
                except Exception as e:
                    st.error(f"Login failed: {str(e)}")
        
        return
    
    # Logged in - show doctor features
    col1, col2 = st.columns([6, 1])
    with col1:
        st.success("✅ Logged in as doctor")
    with col2:
        if st.button("Logout"):
            del st.session_state.doctor_token
            st.rerun()
    
    st.markdown("---")
    
    tab1, tab2, tab3 = st.tabs(["Set Availability", "View Appointments", "Manage Status"])
    
    # Get auth headers
    headers = {"Authorization": f"Bearer {st.session_state.doctor_token}"}
    
    # TAB 1: Set Availability
    with tab1:
        st.subheader("Set Your Availability")
        
        availability_date = st.date_input(
            "Select Date",
            min_value=date.today(),
            value=date.today()
        )
        
        st.markdown("#### Add Time Slots")
        st.info("You can add multiple time slots for the same day (e.g., morning and evening)")
        
        # Initialize slots in session state
        if 'time_slots' not in st.session_state:
            st.session_state.time_slots = []
        
        col1, col2, col3 = st.columns([2, 2, 1])
        
        with col1:
            start_time = st.time_input("Start Time", value=time(9, 0))
        
        with col2:
            end_time = st.time_input("End Time", value=time(17, 0))
        
        with col3:
            st.write("")
            st.write("")
            if st.button("Add Slot"):
                if start_time >= end_time:
                    st.error("End time must be after start time")
                else:
                    st.session_state.time_slots.append({
                        "start_time": str(start_time),
                        "end_time": str(end_time)
                    })
                    st.success("Slot added!")
        
        # Display added slots
        if st.session_state.time_slots:
            st.markdown("#### Slots to be created:")
            for idx, slot in enumerate(st.session_state.time_slots):
                col1, col2 = st.columns([4, 1])
                with col1:
                    st.write(f"🕐 {format_time(slot['start_time'])} - {format_time(slot['end_time'])}")
                with col2:
                    if st.button("Remove", key=f"remove_{idx}"):
                        st.session_state.time_slots.pop(idx)
                        st.rerun()
            
            if st.button("Create Availability", type="primary"):
                try:
                    data = {
                        "date": str(availability_date),
                        "time_slots": st.session_state.time_slots
                    }
                    
                    response = requests.post(
                        f"{API_URL}/doctor/availability",
                        json=data,
                        headers=headers
                    )
                    
                    if response.status_code == 200:
                        st.success("✅ Availability created successfully!")
                        st.session_state.time_slots = []
                        st.rerun()
                    else:
                        st.error("Failed to create availability")
                        
                except Exception as e:
                    st.error(f"Error: {str(e)}")
    
    # TAB 2: View Appointments
    with tab2:
        st.subheader("View Appointments")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            filter_date = st.date_input("Filter by Date (optional)", value=None)
        
        with col2:
            st.write("")
            st.write("")
            if st.button("Load Appointments", type="primary"):
                st.session_state.load_appointments = True
        
        if hasattr(st.session_state, 'load_appointments'):
            try:
                params = {}
                if filter_date:
                    params['date'] = str(filter_date)
                
                response = requests.get(
                    f"{API_URL}/doctor/appointments",
                    params=params,
                    headers=headers
                )
                
                if response.status_code == 200:
                    appointments = response.json()
                    
                    if appointments:
                        st.success(f"Found {len(appointments)} appointments")
                        
                        # Group by status
                        scheduled = [a for a in appointments if a['status'] == 'scheduled']
                        completed = [a for a in appointments if a['status'] == 'completed']
                        no_show = [a for a in appointments if a['status'] == 'no_show']
                        cancelled = [a for a in appointments if a['status'] == 'cancelled']
                        
                        # Display scheduled
                        if scheduled:
                            st.markdown("### 📅 Scheduled")
                            for apt in scheduled:
                                with st.container():
                                    col1, col2, col3, col4 = st.columns([2, 2, 2, 1])
                                    with col1:
                                        st.write(f"**{apt['patient_name']}**")
                                    with col2:
                                        st.write(f"📅 {apt['date']}")
                                    with col3:
                                        st.write(f"🕐 {format_time(apt['start_time'])}")
                                    with col4:
                                        st.write(f"ID: {apt['id']}")
                                    st.write(f"📧 {apt['email']} | 📞 {apt['phone']}")
                                    st.markdown("---")
                        
                        # Display completed
                        if completed:
                            with st.expander(f"✅ Completed ({len(completed)})"):
                                for apt in completed:
                                    st.write(f"**{apt['patient_name']}** - {apt['date']} at {format_time(apt['start_time'])}")
                        
                        # Display no-show
                        if no_show:
                            with st.expander(f"❌ No Show ({len(no_show)})"):
                                for apt in no_show:
                                    st.write(f"**{apt['patient_name']}** - {apt['date']} at {format_time(apt['start_time'])}")
                        
                        # Display cancelled
                        if cancelled:
                            with st.expander(f"🚫 Cancelled ({len(cancelled)})"):
                                for apt in cancelled:
                                    st.write(f"**{apt['patient_name']}** - {apt['date']} at {format_time(apt['start_time'])}")
                    else:
                        st.info("No appointments found")
                        
            except Exception as e:
                st.error(f"Error: {str(e)}")
    
    # TAB 3: Manage Status
    with tab3:
        st.subheader("Update Appointment Status")
        
        appointment_id = st.number_input("Appointment ID", min_value=1, step=1)
        
        new_status = st.selectbox(
            "New Status",
            ["completed", "no_show", "cancelled"]
        )
        
        if st.button("Update Status", type="primary"):
            try:
                response = requests.patch(
                    f"{API_URL}/doctor/appointments/{appointment_id}/status",
                    params={"status": new_status},
                    headers=headers
                )
                
                if response.status_code == 200:
                    st.success(f"✅ Appointment {appointment_id} marked as {new_status}")
                else:
                    st.error("Appointment not found")
                    
            except Exception as e:
                st.error(f"Error: {str(e)}")

# Main app routing
def main():
    # Get query params for routing
    query_params = st.query_params
    
    if "page" in query_params and query_params["page"] == "doctor":
        doctor_page()
    else:
        appointments_page()

if __name__ == "__main__":
    main()