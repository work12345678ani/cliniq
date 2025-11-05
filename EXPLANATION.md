# Backend:

## Tech Stack: 

**Language**: Python
**Stack**: FastAPI 
**Database**: SQLite3

The backend server is divided into two parts - one for the patient and one for the doctor. The routes used by patients and doctors respectively are as follows:

Patient:

`GET /available-slots?date=X&duration=Y` - View available appointment slots
`POST /appointments - Book an appointment`

Doctor - requires auth:

`POST /doctor/login` - Authenticate and get token
`POST /doctor/availability` - Set availability with multiple time slots
`GET /doctor/appointments` - View all appointments
`PATCH /doctor/appointments/{id}/status` - Update appointment status


The database contains 3 tables - `availability`, `appointments` and `doctor_auth`.  The `availability` table is used to store the doctor's available slots for a particular day. 

The `appointments` table contains the appointments registered by the patients, as well as the status of the appointment (whether the appointment is successfully completed or the patient is a no show)

The `doctor_auth` table just stores the username and the hashed password.

## Availability Slot calculation:

Availability slots are calculated by subtracting booked appointments from availability blocks.
Input: Date, desired duration (e.g., 30 minutes)
Process:

Fetch availability blocks for the date (e.g., 9:00-12:00, 14:00-17:00)
Fetch scheduled appointments for the date
For each availability block:

Convert times to minutes since midnight for easier math
Find all appointments that overlap with this block
Subtract occupied times to find free ranges:

Start with the full block as "free"
For each appointment, split the free time around it
Result: List of free time ranges (e.g., [9:00-9:30], [10:00-12:00])




Generate discrete slots from free ranges:

Walk through each free range in requested duration increments
Create slot only if full duration fits (e.g., 9:00-9:30, 9:30-10:00)


Return all available slots sorted by time


While the above approach might seem like a computationally intensive one, it is not so as we're dealing with just a single doctor here. Over-optimizing the scheduling algorithm would not bring much results in a small one-person run clinic. 

On a similar note, this is also why SQLite is used as a database engine instead of an external database source like MySQL or Postgres.


If there's something I'd like to add if given time, I'd add proper client management - the ability for clients to manage appointments and keep track of their previous appointments, including their prescription as prescribed by the doctor.