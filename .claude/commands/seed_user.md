description: Seed a single user into the SQLite3 database.

Please seed a single user into the project's SQLite3 database using Python.

1. Database Schema Reference

Ensure the user is inserted into the table with the following structure (check the codebase or existing .db/.sqlite files to confirm the exact table name, typically users or user, and database file path):

id            INTEGER PRIMARY KEY AUTOINCREMENT,
name          TEXT NOT NULL,
email         TEXT NOT NULL UNIQUE,
password_hash TEXT NOT NULL,
created_at    TEXT DEFAULT (datetime('now'))


2. Seeding Requirements

Name: Pick a realistic Pakistani full name (e.g., Ahmed Raza, Fatima Noor, Muhammad Usman, Ayesha Siddiqui, Bilal Tariq, Zainab Malik, Hamza Qureshi, Sanaullah Khan, Hina Javed, Omar Farooq, Mariam Abbas, Saad Mahmood, Maham Shah, Tariq Aziz, Nimra Ilyas).

Email Generation (Must be Unique):

Generate the email directly from the chosen name with some radom 3 digit number. (e.g., ahmed.raza123@example.com).

Query the database to check if that email already exists.

If it already exists, either append an incrementing number/suffix (e.g., ahmed.raza234@example.com, ahmed.raza564@example.com) or pick another name and repeat until a unique email is found.

Password Hash (Consistent):

Always use the password "password123".

Generate the hash using werkzeug.security.generate_password_hash("password123").

Important: To ensure all seeded users receive the exact same password_hash string, first check if there is already an existing user in the table and reuse their password_hash. Only generate a new hash via werkzeug if the table is empty (since Werkzeug generates a random salt by default on each call).

Timestamp: Let SQLite handle created_at via its DEFAULT (datetime('now')) constraint.

3. Execution Steps

Locate the SQLite3 database file and the exact users table name in this repository.

Execute a one-off Python command (python3 -c "...") using sqlite3 and werkzeug.security that fulfills all the requirements above.

Verify the insertion by printing the newly created row (id, name, email, password_hash).