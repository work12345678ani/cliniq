from fastapi import FastAPI, HTTPException, Depends, Header
from pydantic import BaseModel
from typing import List, Optional
from datetime import date, time
import os
import sqlite3
import hashlib
import secrets
from dotenv import load_dotenv

load_dotenv()

# Database setup
def get_db():
    conn = sqlite3.connect("clinic.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database tables if they do not exist."""
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS availability (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            patient_name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            status TEXT DEFAULT 'scheduled'
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS doctor_auth (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

init_db()

def setup_default_doctor():
    """Creates the default doctor user in the database if one does not exist."""
    conn = get_db()
    username = os.getenv('username')
    password = os.getenv('password')
    
    existing = conn.execute(
        "SELECT * FROM doctor_auth WHERE username = ?", 
        (username,)
    ).fetchone()
    
    if not existing:
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        conn.execute(
            "INSERT INTO doctor_auth (username, password_hash) VALUES (?, ?)", 
            (username, password_hash)
        )
        conn.commit()
    conn.close()
setup_default_doctor()

def verify_doctor_auth(authorization: Optional[str] = Header(None)):
    """Verify doctor authentication token"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing authorization header")
    
    try:
        # Expecting format: "Bearer username:password"
        token = authorization.replace("Bearer ", "")
        username, password = token.split(":")
        
        conn = get_db()
        doctor = conn.execute(
            "SELECT * FROM doctor_auth WHERE username = ?",
            (username,)
        ).fetchone()
        conn.close()
        
        if not doctor:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        if password_hash != doctor['password_hash']:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        return username
        
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid authorization format")
    except Exception as e:
        raise HTTPException(status_code=401, detail="Authentication failed")

# Request/Response Models
class TimeSlot(BaseModel):
    start_time: time
    end_time: time

class AvailabilityCreate(BaseModel):
    date: date
    time_slots: List[TimeSlot]

class AppointmentCreate(BaseModel):
    date: date
    start_time: time
    duration: int = 30  # minutes
    patient_name: str
    email: str
    phone: str

class AvailableSlot(BaseModel):
    start_time: time
    end_time: time

# Utility functions
def time_to_minutes(t: time) -> int:
    return t.hour * 60 + t.minute

def minutes_to_time(minutes: int) -> time:
    return time(hour=minutes // 60, minute=minutes % 60)

def compute_available_slots(availability_blocks, booked_appointments, duration):
    """Find available slots by subtracting bookings from availability"""
    available_slots = []
    
    for block in availability_blocks:
        block_start = time_to_minutes(time.fromisoformat(block['start_time']))
        block_end = time_to_minutes(time.fromisoformat(block['end_time']))
        
        # Find occupied times in this block
        occupied = []
        for apt in booked_appointments:
            apt_start = time_to_minutes(time.fromisoformat(apt['start_time']))
            apt_end = time_to_minutes(time.fromisoformat(apt['end_time']))
            if apt_end > block_start and apt_start < block_end:
                occupied.append((apt_start, apt_end))
        
        occupied.sort()
        
        # Find free times
        free_ranges = []
        current = block_start
        for occ_start, occ_end in occupied:
            if current < occ_start:
                free_ranges.append((current, occ_start))
            current = max(current, occ_end)
        if current < block_end:
            free_ranges.append((current, block_end))
        
        # Generate slots from free times
        for range_start, range_end in free_ranges:
            t = range_start
            while t + duration <= range_end:
                available_slots.append(
                    AvailableSlot(
                        start_time=minutes_to_time(t),
                        end_time=minutes_to_time(t + duration)
                    )
                )
                t += duration
    
    return available_slots

# API
app = FastAPI()

# Doctor Authentication Route
class DoctorLogin(BaseModel):
    username: str
    password: str

@app.post("/doctor/login")
def doctor_login(credentials: DoctorLogin):
    """Doctor login - returns credentials for authorization header"""
    conn = get_db()
    doctor = conn.execute(
        "SELECT * FROM doctor_auth WHERE username = ?",
        (credentials.username,)
    ).fetchone()
    conn.close()
    
    if not doctor:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    password_hash = hashlib.sha256(credentials.password.encode()).hexdigest()
    if password_hash != doctor['password_hash']:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Return token for frontend to use
    token = f"{credentials.username}:{credentials.password}"
    return {"message": "Login successful", "token": token}

@app.post("/doctor/availability", dependencies=[Depends(verify_doctor_auth)])
def create_availability(availability: AvailabilityCreate):
    """Doctor sets availability with multiple time slots for a date"""
    conn = get_db()
    for slot in availability.time_slots:
        conn.execute(
            "INSERT INTO availability (date, start_time, end_time) VALUES (?, ?, ?)",
            (str(availability.date), str(slot.start_time), str(slot.end_time))
        )
    conn.commit()
    conn.close()
    return {"message": "Availability created"}

@app.get("/available-slots")
def get_available_slots(date: date, duration: int = 30):
    """Get available slots for a date"""
    conn = get_db()
    
    availability = conn.execute(
        "SELECT * FROM availability WHERE date = ?",
        (str(date),)
    ).fetchall()
    
    if not availability:
        conn.close()
        raise HTTPException(status_code=404, detail="No availability")
    
    appointments = conn.execute(
        "SELECT * FROM appointments WHERE date = ? AND status = 'scheduled'",
        (str(date),)
    ).fetchall()
    
    conn.close()
    
    return compute_available_slots(availability, appointments, duration)

@app.post("/appointments")
def book_appointment(appointment: AppointmentCreate):
    """Book an appointment"""
    start_mins = time_to_minutes(appointment.start_time)
    end_time = minutes_to_time(start_mins + appointment.duration)
    
    conn = get_db()
    
    # Check for conflicts
    conflict = conn.execute(
        """SELECT * FROM appointments 
           WHERE date = ? AND status = 'scheduled'
           AND start_time < ? AND end_time > ?""",
        (str(appointment.date), str(end_time), str(appointment.start_time))
    ).fetchone()
    
    if conflict:
        conn.close()
        raise HTTPException(status_code=409, detail="Slot already booked")
    
    cursor = conn.execute(
        """INSERT INTO appointments (date, start_time, end_time, patient_name, email, phone)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (str(appointment.date), str(appointment.start_time), str(end_time),
         appointment.patient_name, appointment.email, appointment.phone)
    )
    conn.commit()
    appointment_id = cursor.lastrowid
    conn.close()
    
    return {"message": "Appointment booked", "id": appointment_id}

@app.get("/doctor/appointments", dependencies=[Depends(verify_doctor_auth)])
def get_appointments(date: date = None):
    """Get all appointments, optionally filtered by date"""
    conn = get_db()
    
    if date:
        appointments = conn.execute(
            "SELECT * FROM appointments WHERE date = ?",
            (str(date),)
        ).fetchall()
    else:
        appointments = conn.execute("SELECT * FROM appointments").fetchall()
    
    conn.close()
    
    return [dict(apt) for apt in appointments]

@app.patch("/doctor/appointments/{id}/status", dependencies=[Depends(verify_doctor_auth)])
def update_status(id: int, status: str):
    """Update appointment status"""
    conn = get_db()
    
    conn.execute(
        "UPDATE appointments SET status = ? WHERE id = ?",
        (status, id)
    )
    
    if conn.total_changes == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Not found")
    
    conn.commit()
    conn.close()
    
    return {"message": "Status updated"}