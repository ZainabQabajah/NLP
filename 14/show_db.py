# Prints what is stored in the database. It works while the bot is closed too,
# because the appointments are in a file, not in the program's memory
import sys

import db

sys.stdout.reconfigure(encoding="utf-8")
db.init_db()   # so that it also works before the first run of the bot
rows = db.run("""SELECT appointments.id, doctors.name, slot, patient_name, email, status
                 FROM appointments JOIN doctors ON doctors.id = doctor_id ORDER BY appointments.id""")
for row in rows:
    print(row)
print(len(rows), "appointments in", db.DB_PATH.name)
