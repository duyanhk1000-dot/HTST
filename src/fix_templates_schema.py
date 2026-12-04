import sqlite3
conn = sqlite3.connect('../data/database.sqlite')
cursor = conn.cursor()

# Add missing columns to templates table
cursor.execute('ALTER TABLE templates ADD COLUMN version INTEGER DEFAULT 1')
cursor.execute("ALTER TABLE templates ADD COLUMN fields_schema TEXT DEFAULT '[]'")
cursor.execute("ALTER TABLE templates ADD COLUMN original_filename TEXT DEFAULT ''")

conn.commit()
print('Columns added')

# Verify
cursor.execute('PRAGMA table_info(templates)')
for col in cursor.fetchall():
    print(col)

conn.close()