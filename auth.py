import streamlit as st
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash

DB_PATH = "users.db"

# --- DB Initialization ---
def init_auth_db():
    """Create users table if it doesn't exist."""
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                profile_pic TEXT
            )
            """
        )
        conn.commit()

init_auth_db()

class AuthManager:
    """Handles user authentication and profile management."""

    # ------------------- SIGNUP -------------------
    def signup(self):
        """Render signup form and create a new user in DB."""
        with st.form("signup_form"):
            st.subheader("Create an Account")
            first_name = st.text_input("First Name",placeholder="Enter your first name")
            last_name = st.text_input("Last Name",placeholder="Enter your last name")
            email = st.text_input("Email",placeholder="Enter your email")
            password = st.text_input("Password", type="password",placeholder="Enter your password")
            password2 = st.text_input("Confirm Password", type="password",placeholder="Confirm your password")
            submit = st.form_submit_button("Sign Up")

        if submit:
            if password != password2:
                st.error("Passwords do not match.")
                return False

            # Store user in DB
            try:
                with sqlite3.connect(DB_PATH) as conn:
                    c = conn.cursor()
                    c.execute(
                        """
                        INSERT INTO users (first_name, last_name, email, password_hash)
                        VALUES (?, ?, ?, ?)
                        """,
                        (
                            first_name,
                            last_name,
                            email.lower(),
                            generate_password_hash(password),
                        ),
                    )
                    conn.commit()
                    user_id = c.lastrowid  # get new user id
                # Auto-login
                st.session_state.user_id = user_id
                st.session_state.user_name = f"{first_name} {last_name}"
                st.rerun()
                return True

            except sqlite3.IntegrityError:
                st.error("This email is already registered.")
        return False
    
    def update_email(self, user_id: int, new_email: str):
        """
        Update user email in the database.
        """
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute("UPDATE users SET email=? WHERE id=?", (new_email, user_id))
            conn.commit()

    def update_name(self, user_id: int, new_first: str, new_last: str):
        """Update user first and last name."""
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute("UPDATE users SET first_name=?, last_name=? WHERE id=?", (new_first, new_last, user_id))
            conn.commit()

    def update_password(self, user_id: int, old_password: str, new_password: str):
        """Update user password after verifying old password."""
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute("SELECT password FROM users WHERE id=?", (user_id,))
            row = c.fetchone()
            if not row:
                raise Exception("User not found.")
            current_hashed = row[0]

            # verify old password
            if not check_password_hash(current_hashed, old_password):
                raise Exception("Old password is incorrect.")

            # update with new password hash
            new_hashed = generate_password_hash(new_password)
            c.execute("UPDATE users SET password=? WHERE id=?", (new_hashed, user_id))
            conn.commit()

    # ------------------- LOGIN -------------------
    def login(self):
        """Render login form and return user data if successful."""
        with st.form("login_form"):

            st.subheader("Log in to continue")
            email = st.text_input("Email",placeholder="Enter your email")
            password = st.text_input("Password", type="password",placeholder="Enter your password")
            submit = st.form_submit_button("Log In")

        if submit:
            with sqlite3.connect(DB_PATH) as conn:
                c = conn.cursor()
                c.execute("SELECT id, first_name, last_name, password_hash FROM users WHERE email=?", (email.lower(),))
                row = c.fetchone()

            if row and check_password_hash(row[3], password):
                # return (user_id, first_name, last_name)
                return row[0], row[1], row[2]
            else:
                st.error("Invalid email or password.")
        return None

    # ------------------- LOGOUT -------------------
    def logout(self):
        """Log the user out by clearing session_state."""
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.success("You have been logged out.")
        st.rerun()

    # ------------------- PROFILE PIC -------------------
    def get_user_profile_picture(self, user_id: int):
        """Return stored profile picture path or None."""
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute("SELECT profile_pic FROM users WHERE id=?", (user_id,))
            row = c.fetchone()
            return row[0] if row and row[0] else None

    # ------------------- PROFILE PAGE -------------------
    def show_profile_page(self, user_id: int):
        """Show profile page with upload option for profile picture."""
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute("SELECT first_name, last_name, email, profile_pic FROM users WHERE id=?", (user_id,))
            row = c.fetchone()

        if not row:
            st.error("User not found.")
            return

        first_name, last_name, email, profile_pic = row

        st.subheader("Your Profile")
        st.divider()
        st.write(f"NAME :  {first_name} {last_name}")
        st.write(f"EMAIL :  {email}")

        st.markdown("""
        <style>
                    .st-emotion-cache-tn0cau  {
        border: 2px solid black;
    padding: 20px;
    margin-top: 60px;
    align-items: center;
    border-radius: 8px;
    box-shadow: -1px -1px 11px 1px black;
    background-color: #BCAAA4;
    color: white;
}
                    button[data-testid="stBaseButton-secondary"] {
  
    color: black;
                    }
                    .st-emotion-cache-gf1xsr>h3{
        text-align: center;
        
        font-weight: 800;
                    }
                    .st-emotion-cache-r44huj>p,.st-emotion-cache-ne3lcw{
                    text-align: center;
                    font-size: 19px;
                    font-weight: 600;
                    }
                    .st-emotion-cache-7czcpc>img {
                        margin-left: 315px;
                    width:180px;
                    }
                    button[data-testid="stBaseButton-secondaryFormSubmit"] {

                    color: black;
                    }
        </style>
                    """,unsafe_allow_html=True)

        if profile_pic:
            st.image(profile_pic, width=150)
        else:
            st.info("No profile picture uploaded.")
        

        st.divider()

    #--Update Profile Details Section--
        st.subheader("Update Profile Details")

        st.divider()
    # --- Update Name ---
        st.markdown(""" <h4>Update Name</h4> """,unsafe_allow_html=True)
        with st.form("update_name_form"):
            new_first = st.text_input("First Name", value=first_name)
            new_last = st.text_input("Last Name", value=last_name)
            if st.form_submit_button("Update Name"):
                self.update_name(user_id, new_first, new_last)
                st.success("Name updated successfully!")
                st.rerun()

        st.divider()

    # --- Update Email ---
        st.markdown(""" <h4>Update Email</h4> """,unsafe_allow_html=True)
        with st.form("update_email_form"):
            new_email = st.text_input("Email", value=email)
            if st.form_submit_button("Update Email"):
                self.update_email(user_id, new_email)
                st.success("Email updated successfully!")

                st.rerun()

        st.divider()

    # --- Update Password ---
        st.markdown(""" <h4>Update Password</h4> """,unsafe_allow_html=True)
        with st.form("update_password_form"):
            old_pwd = st.text_input("Old Password", type="password")
            new_pwd = st.text_input("New Password", type="password")
            confirm_pwd = st.text_input("Confirm New Password", type="password")
            if st.form_submit_button("Update Password"):
                if new_pwd != confirm_pwd:
                    st.error("New passwords do not match!")
                else:
                    self.update_password(user_id, old_pwd, new_pwd)
                    st.success("Password updated successfully!")
                    st.rerun()

        st.divider()
    # --- Update Profile Picture ---
        st.markdown(""" <h4>Update Profile Picture</h4> """,unsafe_allow_html=True)
        uploaded_file = st.file_uploader("Upload Profile Picture", type=["png", "jpg", "jpeg"])
        if uploaded_file:
            # Save uploaded file to local storage
            save_dir = "profile_pics"
            os.makedirs(save_dir, exist_ok=True)
            file_path = os.path.join(save_dir, f"user_{user_id}.png")
            with open(file_path, "wb") as f:
                f.write(uploaded_file.getbuffer())

            with sqlite3.connect(DB_PATH) as conn:
                c = conn.cursor()
                c.execute("UPDATE users SET profile_pic=? WHERE id=?", (file_path, user_id))
                conn.commit()

            st.success("Profile picture updated!")
            st.rerun()
