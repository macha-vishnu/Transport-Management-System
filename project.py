from flask import Flask, request, redirect, jsonify, url_for, render_template, send_from_directory, session, flash
import mysql.connector
import requests
from werkzeug.utils import secure_filename
import os
import random
import smtplib
from email.message import EmailMessage
from flask_mail import Mail, Message 
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import socket
import stripe


app = Flask(__name__)

app.secret_key = 'your secret key'


# Flask-Mail configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = '21svdc2079@svdegreecollege.ac.in'  # Replace with your email
app.config['MAIL_PASSWORD'] = 'bcjcejkokwxbjkpl'  # Replace with your App Password
mail=Mail(app)

from dotenv import load_dotenv
import os

load_dotenv()

stripe_secret_key = os.getenv("STRIPE_SECRET_KEY")

# Set your secret key. Remember to switch to your live secret key in production!
# See your keys here: https://dashboard.stripe.com/apikeys



# Directory to save uploaded files
UPLOAD_FOLDER = 'static/uploads/'
ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

def send_otp(email, otp):
    msg = Message('Your OTP', sender='21svdc2079@svdegreecollege.ac.in', recipients=[email])
    msg.body = f'Your OTP is {otp}'
    mail.send(msg)
    return otp

# Function to validate file extensions
def allowed_file(filename, allowed_extensions):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions

ITEMS_PER_PAGE = 3

try:
    conn = mysql.connector.connect(
        host='localhost',
        user="root",
        password='9949237758',
        database='project'
    )
    cursor = conn.cursor(dictionary=True)
except mysql.connector.Error as e:                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           
    print("Error connecting to MySQL database:", e)

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    msg = ''
    if request.method == 'POST':
        user_type = request.form['userType']
        login_id = request.form['loginId']
        password = request.form['password']
        confirm_password = request.form['confirmPassword']
        account_type = request.form['accountType']
        full_name = request.form['fullName']
        email = request.form['email']
        mobile = request.form['mobile']
        date_of_birth = request.form['date']
        address_line1 = request.form['add']
        address_line2 = request.form['add2']
        city = request.form['userCity']
        state = request.form['userState']
        country = request.form['userCountry']
        profile_picture = request.files['profile']

        # Debugging: Print form data
        print("Form Data:", request.form)

        # Check if login ID already exists
        cursor.execute("SELECT * FROM users WHERE login_id = %s and password=%s", (login_id,password))
        existing_user = cursor.fetchone()
        cursor.fetchall()  # Ensure all results are read
        if existing_user:
            msg = "User already registered. Please use a different username."
            return render_template('register.html', msg=msg)

        # Save the profile picture
        if profile_picture and allowed_file(profile_picture.filename, ALLOWED_IMAGE_EXTENSIONS):
            filename = secure_filename(profile_picture.filename)
            image_upload_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            profile_picture.save(image_upload_path)
        else:
            filename = None

        # Insert user data into the database
        cursor.execute("""
            INSERT INTO users (login_id, password, confirm_password, role)
            VALUES (%s, %s, %s, %s)
        """, (login_id, password, confirm_password, user_type))
        conn.commit()
        user_id = cursor.lastrowid  # Get the auto-generated user_id

        # Insert into the user_info table
        cursor.execute("""
            INSERT INTO user_info (user_id, account_type, full_name, email, mobile, date_of_birth, address_line_1, address_line_2, city, state, country, profile_picture_path)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (user_id, account_type, full_name, email, mobile, date_of_birth, address_line1, address_line2, city, state, country, filename))
        conn.commit()
        print("User registered successfully")  # Debugging
        msg = "Registered successfully!!!"
        return redirect(url_for('login'))

    return render_template('register.html', msg=msg)

@app.route('/login', methods=['GET', 'POST'])
def login():
    msg = ''
    if request.method == 'POST':
        login_id = request.form['loginId']
        password = request.form['password']
        try:
            cursor.execute("""
                SELECT u.user_id, u.login_id, u.role, ui.email FROM users u
                JOIN user_info ui ON u.user_id = ui.user_id
                WHERE u.login_id = %s AND u.password = %s
            """, (login_id, password))
            user = cursor.fetchone()
            cursor.fetchall()  # Ensure all results are read
            if user:
                otp = str(random.randint(100000, 999999))  # Generate a 6-digit OTP
                send_otp(user['email'], otp)  # Send OTP to user's email
                session['otp'] = otp
                session['temp_user_id'] = user['user_id']
                session['temp_login_id'] = user['login_id']
                session['temp_user_type'] = user['role']
                flash('OTP sent to your email address', 'info')
                print(f"OTP sent to {user['email']}: {otp}")  # Debugging
                return redirect(url_for('verify_login_otp'))
            else:
                msg = "Invalid credentials. Please try again."
        except mysql.connector.Error as e:
            print("Error fetching data from MySQL table:", e)
            msg = "An error occurred while logging in."
    return render_template('login.html', msg=msg)

@app.route('/verify_login_otp', methods=['GET', 'POST'])
def verify_login_otp():
    if request.method == 'POST':
        entered_otp = request.form['otp']
        print(f"Entered OTP: {entered_otp}, Session OTP: {session.get('otp')}")  # Debugging
        if 'otp' in session and int(entered_otp) == int(session['otp']):
            session.pop('otp', None)  # Remove OTP from session
            session['loggedin'] = True
            session['user_id'] = session.pop('temp_user_id')
            session['login_id'] = session.pop('temp_login_id')
            session['user_type'] = session.pop('temp_user_type')
            if session['user_type'] == 'forwarder':
                return redirect(url_for('dashboard'))
            elif session['user_type'] == 'carrier':
                return redirect(url_for('user_dashboard'))
        else:
            flash('Invalid OTP. Please try again.', 'danger')
    return render_template('verify_login_otp.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/index')
def index():
    return render_template('index.html')

@app.route('/details/<int:transport_id>')
def details(transport_id):
    error = None
    if 'loggedin' in session and session['loggedin']:
        cursor = conn.cursor(dictionary=True)
        try:
            print("Fetching details for transport_id:", transport_id)  # Debugging
            query="""SELECT f.*, u.full_name, u.email, u.mobile
                FROM freight_details f
                JOIN user_info u ON f.user_id = u.user_id
                WHERE f.transport_id = %s
            """ 
            cursor.execute(query, (transport_id,))
            details = cursor.fetchone()
            cursor.fetchall()  # Ensure all results are read
            print("Fetched details:--------------------------", details)  # Debugging
            cursor.close()

            if details:
                return render_template('user_details.html', transport_details=details)
            else:
                print("Transport details not found for transport_id:", transport_id)  # Debugging
                error = "Transport details not found."
        except mysql.connector.Error as e:
            print("Error executing query:", e)
            error = "An error occurred while fetching the details."
    else:
        return redirect(url_for('login'),error=error)

@app.route('/PlaceOrder_page/<int:transport_id>')
def PlaceOrder_page(transport_id):
    error = None
    try:
        cursor.execute('''
            SELECT t.transport_id, t.transport_title, t.date_of_publishing, t.from_city, t.to_city, t.transport_quantity, t.pickup_date, t.delivery_date, t.pickup_country, t.delivery_country, t.length_cm, t.width_cm, t.height_cm, t.price, t.transport_weight_kg, t.transport_image, t.pickup_address, t.drop_address, t.description
            FROM freight_details t
            JOIN user_info u ON t.user_id = u.user_id
            WHERE t.transport_id = %s
        ''', (transport_id,))
        transport = cursor.fetchone()
        cursor.fetchall()  # Ensure all results are read
        print(f"Transport details: ---------------------{transport}")
        if not transport:
            error = 'Transport not found.'
            return render_template('user_offer.html', error=error)
        
        # Create a Stripe checkout session
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price_data': {
                    'currency': 'usd',
                    'product_data': {
                        'name': transport['transport_title'],
                    },
                    'unit_amount': int(transport['price'] * 100),  # Amount in cents
                },
                'quantity': 1,
            }],
            mode='payment',
            success_url=url_for('payment_success', _external=True) + '?session_id={CHECKOUT_SESSION_ID}',
            cancel_url=url_for('payment_cancel', _external=True),
        )
        
        return render_template('user_offer.html', transport=transport, checkout_session_id=checkout_session.id)
    except Exception as e:
        print(f"Error: {e}")
        error = 'Failed to load transport details.'
        return render_template('user_offer.html', error=error)

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/report')
def report():
    error = None
    if 'loggedin' in session:
        user_id = session['user_id']
        if not user_id:
            print("User ID not found in session.")
            return redirect(url_for('login'))
        
        print(f"User ID: {user_id}")
        
        # Get the current page number from the query parameter, default to 1
        page = int(request.args.get('page', 1))
        offset = (page - 1) * ITEMS_PER_PAGE
        cursor = conn.cursor(dictionary=True)
        
        # Query to get the total number of items
        cursor.execute('SELECT COUNT(*) AS count FROM freight_details WHERE user_id = %s', (user_id,))
        total_items = cursor.fetchone()['count']
        total_pages = (total_items + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
        cursor.fetchall()  # Ensure all results are read
        print(f"Total items: {total_items}, Total pages: {total_pages}")
        
        # Query to get the items for the current page
        cursor.execute('''
            SELECT f.*, u.full_name 
            FROM freight_details f 
            JOIN user_info u ON f.user_id = u.user_id 
            WHERE f.user_id = %s AND f.archive = 0 
            LIMIT %s OFFSET %s
        ''', (user_id, ITEMS_PER_PAGE, offset))
        value = cursor.fetchall()
        cursor.fetchall()  # Ensure all results are read
        print(f"Data fetched: {value}")
        
        return render_template("tr_report.html", story=value, page=page, total_pages=total_pages)
    else:
        print("User not logged in.")
        return redirect(url_for('login'))

    return render_template("tr_report.html", error=error)

@app.route('/user_report')
def user_report():
    error = None
    if 'loggedin' in session:
        user_id = session['user_id']
        if not user_id:
            print("User ID not found in session.")
            return redirect(url_for('login'))
        
        print(f"User ID: {user_id}")
        
        # Get the current page number from the query parameter, default to 1
        page = int(request.args.get('page', 1))
        offset = (page - 1) * ITEMS_PER_PAGE
        cursor = conn.cursor(dictionary=True)
        
        # Query to get the total number of items
        cursor.execute('SELECT COUNT(*) AS count FROM freight_details')
        total_items = cursor.fetchone()['count']
        total_pages = (total_items + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
        cursor.fetchall()  # Ensure all results are read
        print(f"Total items: {total_items}, Total pages: {total_pages}")
        
        # Query to get the items for the current page
        cursor.execute('SELECT f.*,u.full_name FROM freight_details f join user_info u on f.user_id=u.user_id LIMIT %s OFFSET %s', (ITEMS_PER_PAGE, offset))
        value = cursor.fetchall()
        cursor.fetchall()  # Ensure all results are read
        print(f"Data fetched: {value}")
        
        return render_template("user_report.html", story=value, page=page, total_pages=total_pages)
    else:
        print("User not logged in.")
        return redirect(url_for('login'))

    return render_template("user_report.html", error=error)

@app.route('/archive')
def archive():
    error = None
    if 'loggedin' in session:
        user_id = session['user_id']
        if not user_id:
            print("User ID not found in session.")
            return redirect(url_for('login'))
        
        print(f"User ID: {user_id}")
        
        # Get the current page number from the query parameter, default to 1
        page = int(request.args.get('page', 1))
        offset = (page - 1) * ITEMS_PER_PAGE
        cursor = conn.cursor(dictionary=True)
        
        # Query to get the total number of archived items
        cursor.execute('SELECT COUNT(*) AS count FROM freight_details WHERE user_id = %s AND archive = 1', (user_id,))
        total_items = cursor.fetchone()['count']
        total_pages = (total_items + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
        cursor.fetchall()  # Ensure all results are read
        print(f"Total items: {total_items}, Total pages: {total_pages}")
        
        # Query to get the archived items for the current page
        cursor.execute('''SELECT f.*, u.full_name 
            FROM freight_details f 
            JOIN user_info u ON f.user_id = u.user_id 
            WHERE f.user_id = %s AND f.archive = 1 
            LIMIT %s OFFSET %s'''
            , (user_id, ITEMS_PER_PAGE, offset))
        value = cursor.fetchall()
        cursor.fetchall()  # Ensure all results are read
        print(f"Data fetched: {value}")
        
        return render_template("archive.html", story=value, page=page, total_pages=total_pages)
    else:
        print("User not logged in.")
        return redirect(url_for('login'))

    return render_template("archive.html", error=error)

@app.route('/offers')
def offers():
    error = None
    if 'loggedin' in session:
        user_id = session['user_id']
        cursor = conn.cursor(dictionary=True)
        try:
            print("Fetching offers for user_id:", user_id)  # Debugging
            cursor.execute("""
                SELECT * from offers
                WHERE user_id = %s
            """, (user_id,))
            offers = cursor.fetchall()
            cursor.fetchall()  # Ensure all results are read
            print("Fetched offers:", offers)  # Debugging
            cursor.close()
            if not offers:
                print("No offers found for user_id:", user_id)  # Debugging
            return render_template('offers.html', offers=offers)
        except mysql.connector.Error as e:
            print("Error fetching offers from MySQL table:", e)  # Debugging
            error = "An error occurred while fetching the offers."
    else:
        return redirect(url_for('login'))

    return render_template('offers.html', error=error)

@app.route('/account', methods=['GET', 'POST'])
def account():
    error = None
    if 'loggedin' in session:
        user_id = session['user_id']
        cursor = conn.cursor(dictionary=True)

        if request.method == 'POST':
            # Handle form submission to create or update account details
            account_type = request.form['accountType']
            full_name = request.form['fullName']
            email = request.form['email']
            mobile = request.form['mobile']
            date_of_birth = request.form['date']
            address_line1 = request.form['add']
            address_line2 = request.form['add2']
            city = request.form['userCity']
            state = request.form['userState']
            country = request.form['userCountry']
            profile_picture = request.files['profile']

            # Save the profile picture
            if profile_picture and allowed_file(profile_picture.filename, ALLOWED_IMAGE_EXTENSIONS):
                filename = secure_filename(profile_picture.filename)
                image_upload_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
                profile_picture.save(image_upload_path)
            else:
                filename = None
            
            # Check if account details already exist
            cursor.execute("SELECT * FROM user_info WHERE user_id = %s", (user_id,))
            account_data = cursor.fetchone()
            cursor.fetchall()  # Ensure all results are read

            print("Account data:---------------------------------", account_data)
            print("===========================",country)

            if account_data:
                # Update existing account details
                cursor.execute("""
                    UPDATE user_info SET account_type = %s, full_name = %s, email = %s, mobile = %s, date_of_birth = %s, 
                    address_line_1 = %s, address_line_2 = %s, city = %s, state = %s, country = %s, profile_picture_path = %s
                    WHERE user_id = %s
                """, (account_type, full_name, email, mobile, date_of_birth, address_line1, address_line2, city, state, country, filename, user_id))
            else:
                # Insert new account details
                cursor.execute("""
                    INSERT INTO user_info (user_id, account_type, full_name, email, mobile, date_of_birth, address_line_1, address_line_2, city, state, country, profile_picture_path)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (user_id, account_type, full_name, email, mobile, date_of_birth, address_line1, address_line2, city, state, country, filename))
            conn.commit()

            print("%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%",account_data['profile_picture_path'])
        # Fetch account details to display
        cursor.execute("""
            SELECT ui.*, u.login_id, u.role
            FROM user_info ui
            JOIN users u ON ui.user_id = u.user_id
            WHERE ui.user_id = %s
        """, (user_id,))
        account_data = cursor.fetchone()
        cursor.fetchall()  # Ensure all results are read
        # cursor.close()

        cursor.execute("select distinct country from user_info")
        countries = cursor.fetchall()
        cursor.fetchall()  # Ensure all results are read
        cursor.execute("select distinct state from user_info")
        states = cursor.fetchall()
        cursor.fetchall()  # Ensure all results are read
        cursor.execute("select distinct city from user_info")
        cities = cursor.fetchall()
        cursor.fetchall()  # Ensure all results are read

        cursor.close()
        
        return render_template('account.html', account_data=account_data, countries=countries, states=states, cities=cities)
    else:
        return redirect(url_for('login'))

    return render_template('account.html', error=error)

@app.route('/forgot_pswd', methods=['GET', 'POST'])
def forgot_pswd():
    if request.method == 'POST':
        email = request.form['email']
        # Check if the email exists in the database
        cursor.execute('SELECT * FROM user_info WHERE email = %s', (email,))
        user = cursor.fetchone()
        cursor.fetchall()  # Ensure all results are read
        if user:
            otp = str(random.randint(100000, 999999))  # Generate a 6-digit OTP
            send_otp(email, otp)  # Pass both `email` and `otp`
            session['otp'] = otp
            session['email'] = email
            flash('OTP sent to your email address', 'info')
            return redirect(url_for('verify_otp'))
        else:
            flash('Email is not registered', 'danger')
            return redirect(url_for('forgot_pswd'))
    return render_template('forgot_pswd.html')

@app.route('/verify_otp', methods=['GET', 'POST'])
def verify_otp():
    if request.method == 'POST':
        entered_otp = request.form['otp']
        if 'otp' in session and int(entered_otp) == int(session['otp']):
            return jsonify({'success': True})
        else:
            return jsonify({'success': False})
    return render_template('verify_otp.html')

@app.route('/reset_password', methods=['GET', 'POST'])
def reset_password():
    if request.method == 'POST':
        new_password = request.form['newPassword']
        confirm_password = request.form['confirmPassword']
        email = session.get('email')

        print(f"Received form data: new_password={new_password}, confirm_password={confirm_password}, email={email}")  # Debugging

        if new_password != confirm_password:
            flash('Passwords do not match. Please try again.', 'danger')
            return redirect(url_for('reset_password'))

        if not email:
            flash('Email not found in session. Please try again.', 'danger')
            return redirect(url_for('forgot_pswd'))

        # Check if multiple users have the same email
        cursor.execute('SELECT COUNT(*) AS count FROM user_info WHERE email = %s', (email,))
        count_result = cursor.fetchone()
        cursor.fetchall()  # Ensure all results are read

        print(f"Count result: {count_result}")  # Debugging

        if count_result['count'] > 1:
            flash('Multiple accounts found with the same email. Please contact support.', 'danger')
            return redirect(url_for('reset_password'))

        # Ensure only one user is updated by using a JOIN with a subquery that limits to one row
        cursor.execute('''
            UPDATE users 
            SET password = %s, confirm_password = %s 
            WHERE user_id = (
                SELECT user_id 
                FROM user_info 
                WHERE email = %s 
                LIMIT 1
            )
        ''', (new_password, confirm_password, email))
        conn.commit()
        flash('Password reset successfully. Please log in with your new password.', 'success')
        return redirect(url_for('login'))
    return render_template('reset_password.html')

@app.route('/change_password', methods=['GET', 'POST'])
def change_password():
    if 'loggedin' in session:
        user_id = session['user_id']
        error = None
        success = None

        if request.method == 'POST':
            old_password = request.form['old_password']
            new_password = request.form['new_password']
            confirm_password = request.form['confirm_password']

            print(f"Received form data: old_password={old_password}, new_password={new_password}, confirm_password={confirm_password}")

            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT password FROM users WHERE user_id = %s", (user_id,))
            user = cursor.fetchone()
            cursor.fetchall()  # Ensure all results are read

            if not user:
                error = 'User not found.'
                print("Error: User not found.")
            elif user['password'] != old_password:
                error = 'Old password is incorrect!'
                print("Error: Old password is incorrect!")
            elif new_password != confirm_password:
                error = 'New password and confirm password do not match!'
                print("Error: New password and confirm password do not match!")
            elif len(new_password) < 8 or not any(char.isdigit() for char in new_password) or not any(char.isalpha() for char in new_password):
                error = 'New password must be at least 8 characters long and include letters and numbers.'
                print("Error: New password does not meet criteria.")
            else:
                cursor.execute("UPDATE users SET password = %s,confirm_password = %s WHERE user_id = %s", (new_password,confirm_password, user_id))
                conn.commit()
                success = 'Password updated successfully!'
                print("Success: Password updated successfully!")
            
            cursor.close()
        
        return render_template('change_password.html', error=error, success=success)
    else:
        return redirect(url_for('login'))

@app.route('/logout')
def logout():
    # Clear the session data
    session.clear()
    # Redirect to the home page or login page
    return redirect(url_for('home'))

@app.route('/user_dashboard')
def user_dashboard():
    return render_template('user_dashboard.html')


@app.route('/non_archive_transport/<int:transport_id>', methods=['POST'])
def non_archive_transport(transport_id):
    error = None
    if 'loggedin' in session:
        user_id = session['user_id']
        try:
            cursor = conn.cursor()
            # Update the transport record to mark it as non-archived
            cursor.execute("""
                UPDATE freight_details SET archive = 0 WHERE transport_id = %s AND user_id = %s
            """, (transport_id, user_id))
            conn.commit()
            cursor.fetchall()  # Ensure all results are read
            cursor.close()
            return redirect(url_for('archive'))  # Redirect to the archive page
        except mysql.connector.Error as e:
            print("Error unarchiving transport:", e)
            error = "An error occurred while unarchiving the transport."
    else:
        return redirect(url_for('login'))

    return render_template('archive.html', error=error)

# Replace this with your actual API key
API_KEY = "STVDWmU1TW5jNlpuRnByUG1abDREbTRRYVR0bmxPbDMxQzRYb1pwUw=="
BASE_URL = "https://api.countrystatecity.in/v1"

@app.route('/countries', methods=['GET'])
def get_countries():
    error = None
    url = f"{BASE_URL}/countries"
    headers = {"X-CSCAPI-KEY": API_KEY}
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        print("API Response:", response.json())  # Debugging
        countries = [{"id": country["iso2"], "name": country["name"]} 
                     for country in response.json()]
        # countries = [{"name": country["name"]} for country in response.json()]

        return jsonify(countries)
    else:
        print("Error fetching countries:", response.status_code, response.text)  # Debugging
        error = "Failed to fetch countries"
        return jsonify({"error": error}), response.status_code

# Fetch states by country
@app.route('/countries/<country_code>/states', methods=['GET'])
def get_states(country_code):
    error = None
    url = f"{BASE_URL}/countries/{country_code}/states"
    headers = {"X-CSCAPI-KEY": API_KEY}
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        states = [{"id": state["iso2"], "name": state["name"]} 
                  for state in response.json()]
        return jsonify(states)
        # states = [{"name": state["name"]} for state in response.json()]

    else:
        error = "Failed to fetch states"
        return jsonify({"error": error}), response.status_code

# Fetch cities by state and country
@app.route('/countries/<country_code>/states/<state_code>/cities', methods=['GET'])
def get_cities(country_code, state_code):
    error = None
    url = f"{BASE_URL}/countries/{country_code}/states/{state_code}/cities"
    headers = {"X-CSCAPI-KEY": API_KEY}
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        cities = [{"id": city["id"], "name": city["name"]} for city in response.json()]
        return jsonify(cities)
        # cities = [{"name": city["name"]} for city in response.json()]

    else:
        error = "Failed to fetch cities"
        return jsonify({"error": error}), response.status_code

@app.route('/a_transport', methods=['GET', 'POST'])
def a_transport():
    error = None
    if 'loggedin' in session:
        if request.method == 'POST':
            transport_title = request.form['transportTitle']
            from_city = request.form['fromCity']
            to_city = request.form['toCity']
            transport_quantity = request.form['transportQuantity']
            pickup_date = request.form['pickupDate']
            delivery_date = request.form['deliveryDate']
            date_of_publishing = request.form['dateOfPublishing']
            pickup_country = request.form['pickupCountry']
            delivery_country = request.form['deliveryCountry']
            length = request.form['length']
            width = request.form['width']
            height = request.form['height']
            price = request.form['price1']
            weight = request.form['weight']
            pickup_address = request.form['pickupAddress']
            drop_address = request.form['dropAddress']
            transport_image = request.files['transportImage']
            description = request.form['description']
            # permission_check = 'permissionCheck' in request.form

            user_id = session['user_id']

            # Debugging: Print form data
            print("Form Data:", request.form)

            # Save the transport image
            if transport_image and allowed_file(transport_image.filename, ALLOWED_IMAGE_EXTENSIONS):
                filename = secure_filename(transport_image.filename)
                image_upload_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
                transport_image.save(image_upload_path)
            else:
                filename = None

            # Insert transport data into the database
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO freight_details (user_id, transport_title, from_city, to_city, transport_quantity, pickup_date, delivery_date, date_of_publishing, pickup_country, delivery_country, length_cm, width_cm, height_cm, price, Transport_weight_kg, pickup_address, drop_address, transport_image, description, archive)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (user_id, transport_title, from_city, to_city, transport_quantity, pickup_date, delivery_date, date_of_publishing, pickup_country, delivery_country, length, width, height, price, weight, pickup_address, drop_address, filename, description,0))
                conn.commit()
                cursor.fetchall()  # Ensure all results are read
                cursor.close()
                return redirect(url_for('report'))
            except mysql.connector.Error as e:
                print("Error inserting data into MySQL table:", e)
                error = "An error occurred while adding the transport."

    return render_template('a_transport.html', error=error)

@app.route('/archive_transport/<int:transport_id>', methods=['POST'])
def archive_transport(transport_id):
    error = None
    if 'loggedin' in session:
        user_id = session['user_id']
        try:
            cursor = conn.cursor()
            # Update the transport record to mark it as archived
            cursor.execute("""
                UPDATE freight_details SET archive = 1 WHERE transport_id = %s AND user_id = %s
            """, (transport_id, user_id))
            conn.commit()
            cursor.fetchall()  # Ensure all results are read
            cursor.close()
            # return redirect(url_for('archive'))
            return redirect(url_for('report'))  # Redirect to the report page
        except mysql.connector.Error as e:
            print("Error archiving transport:", e)
            error = "An error occurred while archiving the transport."
    else:
        return redirect(url_for('login'))

    return render_template('archive.html', error=error)

@app.route('/search_user', methods=['GET', 'POST'])
def search_user():
    error = None
    if 'loggedin' in session:
        search_query = request.form.get('search_query', '')
        print(f"Search query: {search_query}")
        cursor = conn.cursor(dictionary=True)
        
        # Query to search for items based on the search query and fetch full name from user_info table
        cursor.execute("""
            SELECT f.*, u.full_name FROM freight_details f
            JOIN user_info u ON f.user_id = u.user_id
            WHERE f.transport_title LIKE %s OR f.from_city LIKE %s OR f.to_city LIKE %s
        """, (f"%{search_query}%", f"%{search_query}%", f"%{search_query}%"))
        value = cursor.fetchall()
        cursor.fetchall()  # Ensure all results are read
        print(f"Search results: {value}")
        cursor.close()
        
        return render_template("user_report.html", story=value, page=1, total_pages=1)
    else:
        return redirect(url_for('login'))

    return render_template("user_report.html", error=error)

@app.route('/search_report', methods=['GET', 'POST'])
def search_report():
    error = None
    if 'loggedin' in session:
        user_id = session['user_id']
        search_query = request.form.get('search_query', '')
        print(f"Search query: {search_query}")
        cursor = conn.cursor(dictionary=True)
        
        # Query to search for items based on the search query and user ID, and where archive is 0
        cursor.execute("""
            SELECT f.*,u.full_name FROM freight_details f join user_info u on f.user_id = u.user_id
            WHERE (transport_title LIKE %s OR from_city LIKE %s OR to_city LIKE %s) 
            AND f.user_id = %s AND archive = 0
        """, (f"%{search_query}%", f"%{search_query}%", f"%{search_query}%", user_id))
        value = cursor.fetchall()
        cursor.fetchall()  # Ensure all results are read
        print(f"Search results: {value}")
        cursor.close()
        
        return render_template("tr_report.html", story=value, page=1, total_pages=1)
    else:
        return redirect(url_for('login'))

    return render_template("tr_report.html", error=error)

@app.route('/search_archive', methods=['GET', 'POST'])
def search_archive():
    error = None
    if 'loggedin' in session:
        user_id = session['user_id']
        search_query = request.form.get('search_query', '')
        print(f"Search query: {search_query}")
        cursor = conn.cursor(dictionary=True)
        
        # Query to search for archived items based on the search query and user ID
        cursor.execute("""
            SELECT f.*, u.full_name FROM freight_details f 
            JOIN user_info u ON f.user_id = u.user_id
            WHERE (transport_title LIKE %s OR from_city LIKE %s OR to_city LIKE %s) 
            AND f.user_id = %s AND archive = 1
        """, (f"%{search_query}%", f"%{search_query}%", f"%{search_query}%", user_id))
        value = cursor.fetchall()
        cursor.fetchall()  # Ensure all results are read
        print(f"Search results: {value}")
        cursor.close()
        
        return render_template("archive.html", story=value, page=1, total_pages=1)
    else:
        return redirect(url_for('login'))

    return render_template("archive.html", error=error)

# @app.route('/user_offer/<int:transport_id>', methods=['GET', 'POST'])
# def user_offer(transport_id):
#     if 'loggedin' in session:
#         if request.method == 'POST':
#             msg = request.form.get('msg')
#             user_id = session['user_id']
            
#             if not msg:
#                 print("Message is empty")  # Debugging
#                 return redirect(url_for('user_offer', transport_id=transport_id))
            
#             # Insert the offer into the database
#             try:
#                 cursor = conn.cursor()
#                 cursor.execute(
#                     "INSERT INTO offers (transport_id, user_id, message) VALUES (%s, %s, %s)",
#                     (transport_id, user_id, msg)
#                 )
#                 conn.commit()
#                 cursor.fetchall()  # Ensure all results are read
#                 cursor.close()
#                 print("Offer inserted successfully")  # Debugging
#                 # return redirect(url_for('offers'))
#             except mysql.connector.Error as e:
#                 print("Error inserting offer into MySQL table:", e)  # Debugging
#                 return "An error occurred while placing the offer."
        
#         return render_template('user_offer.html', transport_id=transport_id)
#     else:
#         return redirect(url_for('login'))

@app.route('/place_order', methods=['POST'])
def place_order():
    error = None
    if 'loggedin' not in session:
        error = 'User not logged in'
        return jsonify({'msg': error}), 401

    transport_id = request.form.get('transport_id')
    order_details = request.form.get('orderDetails')
    message = request.form.get('msg')
    print(f'=================={transport_id} {order_details} {message}')

    if not transport_id or not order_details:
        error = 'Transport ID and Order Details are required'
        return jsonify({'msg': error}), 400

    try:
        # Fetch transport details using a separate cursor
        cursor1 = conn.cursor(dictionary=True)
        cursor1.execute('''
            SELECT t.transport_image, t.transport_title AS freight_title,t.user_id, t.date_of_publishing, u.full_name AS requester_name, u.email, u.mobile AS contact_number
            FROM freight_details t
            JOIN user_info u ON t.user_id = u.user_id
            WHERE t.transport_id = %s
        ''', (transport_id,))
        transport = cursor1.fetchone()
        cursor1.fetchall()  # Ensure all results are read
        cursor1.close()
        print(f"transport detILES.....................{transport}")

        if not transport:
            error = 'Transport not found'
            return jsonify({'msg': error}), 404

        # Fetch carrier details using the logged-in user's ID
        cursor2 = conn.cursor(dictionary=True)
        cursor2.execute('''
            SELECT full_name, email, mobile
            FROM user_info
            WHERE user_id = %s
        ''', (session['user_id'],))
        carrier = cursor2.fetchone()
        cursor2.fetchall()  # Ensure all results are read
        cursor2.close()
        print(f"Carrier details:%%%%%%%%%%%%%%%%%%%%%%%%%%%%% {carrier}")

        if not carrier:
            error = 'Carrier not found'
            return jsonify({'msg': error}), 404

        # Insert into Offer table using the main cursor
        cursor.execute('''
            INSERT INTO offers (transport_id, image_path, freight_title, publish_date, requester_name, email, contact_number,user_id, message)  
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ''', (transport_id, transport['transport_image'], transport['freight_title'], transport['date_of_publishing'], carrier['full_name'], carrier['email'], carrier['mobile'],transport['user_id'] ,message))
        conn.commit()
        cursor.fetchall()  # Ensure all results are read
        # flash('Order placed successfully!', 'success')
        return redirect(url_for('user_report'))
    except mysql.connector.Error as err:
        print(f"Error: {err}")
        error = 'Failed to place order'
        # flash(error, 'danger')
        return redirect(url_for('user_report'))

# @app.route('/view_details/<int:transport_id>', methods=['GET'])
# def view_details(transport_id):
#     if 'loggedin' in session:
#         cursor = conn.cursor(dictionary=True)
#         try:
#             cursor.execute("""
#                 SELECT f.*, u.full_name, u.email, u.mobile, o.message
#                 FROM freight_details f
#                 JOIN user_info u ON f.user_id = u.user_id
#                 JOIN offers o ON f.transport_id = o.transport_id
#                 WHERE f.transport_id = %s
#             """, (transport_id,))
#             details = cursor.fetchone()
#             cursor.fetchall()  # Ensure all results are read
#             print("Fetched details:", details)  # Debugging
#             cursor.close()
#             if details:
#                 return render_template('view_details.html', details=details)
#             else:
#                 print("Details not found for transport_id:", transport_id)  # Debugging
#                 return "Details not found."
#         except mysql.connector.Error as e:
#             print("Error fetching details from MySQL table:", e)  # Debugging
#             return "An error occurred while fetching the details."
#     else:
#         return redirect(url_for('login'))

@app.route('/view_details/<int:offer_id>', methods=['GET'])
def view_details(offer_id):
    error = None
    if 'loggedin' in session:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("""
                SELECT f.*, o.* 
                FROM freight_details f
                JOIN offers o ON f.transport_id = o.transport_id
                WHERE o.offer_id = %s
            """, (offer_id,))
            details = cursor.fetchone()
            cursor.fetchall()  # Ensure all results are read
            print("Fetched details:", details)  # Debugging
            cursor.close()
            if details:
                return render_template('view_details.html', details=details)
            else:
                print("Details not found for offer_id:", offer_id)  # Debugging
                error = "Details not found."
        except mysql.connector.Error as e:
            print("Error fetching details from MySQL table:", e)  # Debugging
            error = "An error occurred while fetching the details."
        except Exception as e:
            print(f"Unexpected error: {e}")  # Debugging
            error = "An unexpected error occurred."
    else:
        return redirect(url_for('login'))

    return render_template('view_details.html', error=error)

# Default admin email
ADMIN_EMAIL = "21svdc2079@svdegreecollege.ac.in"  # Replace with your admin email
ADMIN_PASSWORD = "bcjcejkokwxbjkpl"  # Replace with your email password

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    error = None
    success = None
    if request.method == 'POST':
        try:
            # Get form data
            name = request.form.get('name')
            user_email = request.form.get('email')  # User's email
            phone = request.form.get('phone', '')
            message = request.form.get('message')

            # Validate form inputs
            # if not name or not user_email or not message:
            #     error = 'Name, Email, and Message are required!'
            #     return render_template('contact.html', error=error)

            # Email to admin
            email_message = EmailMessage()
            email_message.set_content(f"Name: {name}\nEmail: {user_email}\nPhone: {phone}\nMessage: {message}")
            email_message["Subject"] = f"New Contact Form Submission from {name}"
            email_message["From"] = user_email
            email_message["To"] = ADMIN_EMAIL

            # Send email to admin
            with smtplib.SMTP("smtp.gmail.com", 587) as server:
                server.starttls()
                server.login(ADMIN_EMAIL, ADMIN_PASSWORD)
                server.send_message(email_message)

            # Confirmation email to the user
            confirmation_message = EmailMessage()
            confirmation_message.set_content(
                "Thank you for contacting Us.We have received your message and will get back to you shortly."
            )
            confirmation_message["Subject"] = "Transport Management System"
            confirmation_message["From"] = ADMIN_EMAIL
            confirmation_message["To"] = user_email

            with smtplib.SMTP("smtp.gmail.com", 587) as server:
            
                server.starttls()
                server.login(ADMIN_EMAIL, ADMIN_PASSWORD)
                server.send_message(confirmation_message)

            success = 'Email sent successfully!'
        except Exception as e:
            print(f"Error: {e}")
            error = 'Failed to send email. Please try again.'

    return render_template('contact.html', error=error, success=success)

# @app.route('/check_login_id', methods=['POST'])
# def check_login_id():
#     login_id = request.json.get('loginId')
#     cursor.execute("SELECT * FROM users WHERE login_id = %s", (login_id,))
#     existing_user = cursor.fetchone()
#     cursor.fetchall()  # Ensure all results are read
#     if existing_user:
#         return jsonify({'exists': True})
#     else:
#         return jsonify({'exists': False})

# @app.route('/create-checkout-session', methods=['POST'])
# def create_checkout_session():
#     try:
#         checkout_session = stripe.checkout.Session.create(
#             payment_method_types=['card'],
#             line_items=[{
#                 'price_data': {
#                     'currency': 'usd',
#                     'product_data': {
#                         'name': 'Transport Service',
#                     },
#                     'unit_amount': 2000,  # Amount in cents
#                 },
#                 'quantity': 1,
#             }],
#             mode='payment',
#             success_url=url_for('payment_success', _external=True) + '?session_id={CHECKOUT_SESSION_ID}',
#             cancel_url=url_for('payment_cancel', _external=True),
#         )
#         return jsonify({'id': checkout_session.id})
#     except Exception as e:
#         return jsonify(error=str(e)), 403

@app.route('/payment-success')
def payment_success():
    return render_template('payment_success.html')

@app.route('/payment-cancel')
def payment_cancel():    
    return render_template('payment_cancel.html')

@app.route('/search_offers', methods=['GET', 'POST'])
def search_offers():
    error = None
    if 'loggedin' in session:
        user_id = session['user_id']
        search_query = request.form.get('search_query', '')
        print(f"Search query: {search_query}")
        cursor = conn.cursor(dictionary=True)
        
        # Query to search for offers based on the search query and user ID, and fetch full name from user_info table
        cursor.execute("""
            SELECT o.*, ui.full_name FROM offers o
            JOIN user_info ui ON o.user_id = ui.user_id
            WHERE (o.freight_title LIKE %s OR o.requester_name LIKE %s) 
            AND o.user_id = %s
        """, (f"%{search_query}%", f"%{search_query}%", user_id))
        offers = cursor.fetchall()
        cursor.fetchall()  # Ensure all results are read
        print(f"Search results: {offers}")
        cursor.close()
        
        return render_template("offers.html", offers=offers)
    else:
        return redirect(url_for('login'))

    return render_template("offers.html", error=error)

if __name__ == '__main__':    
    app.run(debug=True)
