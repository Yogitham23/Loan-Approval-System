from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from flask_mail import Mail, Message
import pickle
import numpy as np
import random
import string
import json
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this'  # Change this to a secure key

# Flask-Mail Configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'mekalachinnarajanna08@gmail.com'
app.config['MAIL_PASSWORD'] = 'baqr whrg iuqk izjd'
app.config['MAIL_DEFAULT_SENDER'] = 'mekalachinnarajanna08@gmail.com'

mail = Mail(app)

# Load trained model & scaler
loaded_model = pickle.load(open("loan_model.pkl", "rb"))
loaded_scaler = pickle.load(open("scaler.pkl", "rb"))

# Store OTP codes temporarily (in production, use database)
otp_storage = {}

def generate_otp():
    """Generate a 6-digit OTP"""
    return ''.join(random.choices(string.digits, k=6))

def send_verification_email(email, otp):
    """
    Send verification email with OTP using Flask-Mail
    """
    try:
        subject = 'LoanFlow - Email Verification Code'
        
        html_body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; background-color: #f4f4f4; padding: 20px;">
                <div style="max-width: 600px; margin: 0 auto; background-color: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                    <div style="text-align: center; margin-bottom: 30px;">
                        <h1 style="color: #667eea; margin: 0;">LoanFlow</h1>
                        <p style="color: #666; font-size: 14px; margin: 5px 0;">Instant Loan Prediction System</p>
                    </div>
                    
                    <h2 style="color: #333; text-align: center; margin-bottom: 20px;">Email Verification</h2>
                    
                    <p style="color: #666; font-size: 16px; margin-bottom: 20px;">
                        Hi there,
                    </p>
                    
                    <p style="color: #666; font-size: 16px; margin-bottom: 20px;">
                        Your verification code for LoanFlow is:
                    </p>
                    
                    <div style="text-align: center; margin: 30px 0;">
                        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; border-radius: 10px; display: inline-block;">
                            <h1 style="color: white; letter-spacing: 5px; margin: 0; font-size: 32px;">{otp}</h1>
                        </div>
                    </div>
                    
                    <p style="color: #999; font-size: 14px; text-align: center; margin: 20px 0;">
                        This code expires in 5 minutes
                    </p>
                    
                    <hr style="border: none; border-top: 1px solid #eee; margin: 30px 0;">
                    
                    <p style="color: #999; font-size: 13px; text-align: center; margin: 0;">
                        If you didn't request this code, please ignore this email.
                    </p>
                    <p style="color: #999; font-size: 13px; text-align: center; margin: 10px 0;">
                        © 2026 LoanFlow. All rights reserved.
                    </p>
                </div>
            </body>
        </html>
        """
        
        msg = Message(
            subject=subject,
            recipients=[email],
            html=html_body
        )
        
        mail.send(msg)
        print(f"\n✅ Verification email sent to {email}")
        print(f"OTP Code: {otp}\n")
        return True
        
    except Exception as e:
        print(f"\n❌ Error sending email: {e}\n")
        # Fallback to console print if email fails
        print(f"EMAIL VERIFICATION CODE")
        print(f"To: {email}")
        print(f"Verification Code: {otp}")
        print(f"Code expires in 5 minutes\n")
        return True

@app.route('/')
def home():
    """Home page with project introduction"""
    return render_template('home.html')

@app.route('/email-verify')
def email_verify():
    """Email verification page"""
    return render_template('email_verify.html')

@app.route('/eligibility')
def eligibility_check():
    """Loan eligibility checker page"""
    return render_template('eligibility.html')

@app.route('/send-verification-code', methods=['POST'])
def send_verification_code():
    """Send OTP to user's email"""
    try:
        data = request.get_json()
        email = data.get('email', '').strip()
        
        if not email:
            return jsonify({'error': 'Email is required'}), 400
        
        # Validate email format
        if '@' not in email or '.' not in email:
            return jsonify({'error': 'Please enter a valid email'}), 400
        
        # Generate OTP
        otp = generate_otp()
        
        # Store OTP with expiration (5 minutes)
        otp_storage[email] = {
            'code': otp,
            'expires': datetime.now() + timedelta(minutes=5),
            'attempts': 0
        }
        
        # Send email (demo: prints to console)
        send_verification_email(email, otp)
        
        # Store email in session temporarily
        session['verification_email'] = email
        session.modified = True
        
        return jsonify({'success': True, 'message': 'Verification code sent'}), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/verify-email-code', methods=['POST'])
def verify_email_code():
    """Verify OTP code"""
    try:
        data = request.get_json()
        email = data.get('email', '').strip()
        otp = data.get('otp', '').strip()
        
        if not email or not otp:
            return jsonify({'error': 'Email and code are required'}), 400
        
        # Check if OTP exists
        if email not in otp_storage:
            return jsonify({'error': 'No verification code sent for this email. Please request a new one'}), 400
        
        otp_data = otp_storage[email]
        
        # Check if expired
        if datetime.now() > otp_data['expires']:
            del otp_storage[email]
            return jsonify({'error': 'Verification code expired. Please request a new one'}), 400
        
        # Check if too many attempts
        if otp_data['attempts'] >= 3:
            del otp_storage[email]
            return jsonify({'error': 'Too many failed attempts. Please request a new code'}), 400
        
        # Verify code - remove any spaces and compare
        entered_otp = otp.replace(' ', '').replace('-', '').strip()
        stored_otp = otp_data['code'].replace(' ', '').replace('-', '').strip()
        
        print(f"Comparing OTP: entered='{entered_otp}' vs stored='{stored_otp}'")
        
        if entered_otp != stored_otp:
            otp_data['attempts'] += 1
            attempts_left = 3 - otp_data['attempts']
            return jsonify({
                'error': f'Invalid code. {attempts_left} attempts remaining' if attempts_left > 0 else 'Too many failed attempts'
            }), 400
        
        # Code is valid - store in session
        session['verified_email'] = email
        session.modified = True
        
        # Clean up
        del otp_storage[email]
        if 'verification_email' in session:
            del session['verification_email']
        
        print(f"✅ Email verified successfully for {email}")
        return jsonify({'success': True, 'message': 'Email verified successfully'}), 200
    
    except Exception as e:
        print(f"Error in verify_email_code: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/form')
def form():
    """Loan application form page - requires verified email"""
    if 'verified_email' not in session:
        return redirect('/email-verify')
    
    return render_template('form.html', verified_email=session['verified_email'])

def generate_rejection_reasons(applicant_income, coapplicant_income, loan_amount, 
                               cibil_score, loan_term, dependents, education, 
                               self_employed, married):
    """
    Generate specific rejection reasons based on applicant data
    """
    reasons = []
    total_income = applicant_income + coapplicant_income
    debt_to_income_ratio = loan_amount / total_income if total_income > 0 else float('inf')
    
    # Check CIBIL Score
    if cibil_score < 600:
        reasons.append({
            'title': 'Low CIBIL Score',
            'description': f'Your CIBIL score is {cibil_score}, which is below the minimum threshold of 600.',
            'suggestion': 'Work on improving your credit score by paying bills on time and reducing existing debt.'
        })
    elif cibil_score < 700:
        reasons.append({
            'title': 'Moderate CIBIL Score',
            'description': f'Your CIBIL score of {cibil_score} is below our preferred level of 750+.',
            'suggestion': 'Try to improve your credit score before reapplying.'
        })
    
    # Check Income
    if applicant_income < 30000:
        reasons.append({
            'title': 'Low Applicant Income',
            'description': f'Your annual income (${applicant_income:,.2f}) is below our minimum requirement of $30,000.',
            'suggestion': 'Increase your income or include additional income sources in your application.'
        })
    
    # Check Debt-to-Income Ratio
    if debt_to_income_ratio > 0.5:
        reasons.append({
            'title': 'High Debt-to-Income Ratio',
            'description': f'The loan amount (${loan_amount:,.2f}) is too high relative to your income (${total_income:,.2f}), with a ratio of {debt_to_income_ratio:.2f}.',
            'suggestion': 'Request a lower loan amount or increase your income.'
        })
    
    # Check Loan Term
    if loan_term < 12:
        reasons.append({
            'title': 'Loan Term Too Short',
            'description': f'Your requested loan term of {loan_term} months is too short.',
            'suggestion': 'Request a longer loan term to reduce monthly payment burden.'
        })
    
    # Check Co-applicant Income
    if coapplicant_income == 0 and applicant_income < 50000:
        reasons.append({
            'title': 'No Co-applicant Support',
            'description': 'You have no co-applicant, which increases risk when primary income is modest.',
            'suggestion': 'Add a co-applicant with a good credit history to strengthen your application.'
        })
    
    # Check Employment Status
    if self_employed == 1 and education == 0:
        reasons.append({
            'title': 'Self-Employment Without Graduate Degree',
            'description': 'Self-employed applicants without a graduate degree have lower approval rates.',
            'suggestion': 'Provide additional business documentation or proof of consistent income.'
        })
    
    # Check Dependents
    if dependents >= 3 and total_income < 100000:
        reasons.append({
            'title': 'High Number of Dependents',
            'description': f'You have {dependents} dependents with an income of ${total_income:,.2f}, which may indicate tight finances.',
            'suggestion': 'Demonstrate additional savings or assets to support your dependents.'
        })
    
    return reasons if reasons else [{
        'title': 'Model Decision',
        'description': 'Your application did not meet our approval criteria based on the machine learning model assessment.',
        'suggestion': 'Improve your financial profile and reapply after 6 months.'
    }]

@app.route('/predict', methods=['POST'])
def predict():
    """Process loan application and make prediction"""
    # Check if email is verified
    if 'verified_email' not in session:
        return redirect('/email-verify')
    
    try:
        # Form values fetch (11 features)
        gender = int(request.form['gender'])
        married = int(request.form['married'])
        dependents = int(request.form['dependents'])
        education = int(request.form['education'])
        self_employed = int(request.form['self_employed'])
        applicant_income = float(request.form['applicant_income'])
        coapplicant_income = float(request.form['coapplicant_income'])
        loan_amount = float(request.form['loan_amount'])
        loan_term = float(request.form['loan_term'])
        cibil_score = float(request.form['cibil_score'])
        property_area = int(request.form['property_area'])

        # Features array (11 columns)
        features = np.array([[gender, married, dependents, education,
                              self_employed, applicant_income,
                              coapplicant_income, loan_amount,
                              loan_term, cibil_score, property_area]])

        # Scale features
        features_scaled = loaded_scaler.transform(features)

        # Predict
        prediction = loaded_model.predict(features_scaled)[0]

        # Redirect to appropriate result page
        if prediction == 1:
            return render_template('approved.html', 
                                 verified_email=session['verified_email'],
                                 applicant_income=f"${applicant_income:,.2f}",
                                 loan_amount=f"${loan_amount:,.2f}",
                                 loan_term=int(loan_term),
                                 cibil_score=int(cibil_score))
        else:
            return render_template('rejected.html',
                                 verified_email=session['verified_email'],
                                 applicant_income_display=f"${applicant_income:,.2f}",
                                 applicant_income=applicant_income,
                                 coapplicant_income_display=f"${coapplicant_income:,.2f}",
                                 coapplicant_income=coapplicant_income,
                                 loan_amount_display=f"${loan_amount:,.2f}",
                                 loan_amount=loan_amount,
                                 loan_term=int(loan_term),
                                 cibil_score=int(cibil_score),
                                 gender=gender,
                                 married=married,
                                 dependents=dependents,
                                 education=education,
                                 self_employed=self_employed,
                                 property_area=property_area)

    except Exception as e:
        return f"Error occurred: {e}", 400

@app.route('/rejection_reasons', methods=['POST', 'GET'])
def rejection_reasons():
    """Display detailed rejection reasons"""
    try:
        if request.method == 'POST':
            # Get data from form submission
            applicant_income = float(request.form.get('applicant_income', 0))
            coapplicant_income = float(request.form.get('coapplicant_income', 0))
            loan_amount = float(request.form.get('loan_amount', 0))
            cibil_score = float(request.form.get('cibil_score', 0))
            loan_term = float(request.form.get('loan_term', 0))
            dependents = int(request.form.get('dependents', 0))
            education = int(request.form.get('education', 0))
            self_employed = int(request.form.get('self_employed', 0))
            married = int(request.form.get('married', 0))
            gender = int(request.form.get('gender', 0))
            property_area = int(request.form.get('property_area', 0))
        else:
            # Fallback for GET requests (backward compatibility)
            applicant_income = float(request.args.get('income', 0))
            coapplicant_income = float(request.args.get('coapplicant_income', 0))
            loan_amount = float(request.args.get('loan_amount', 0))
            cibil_score = float(request.args.get('cibil', 0))
            loan_term = float(request.args.get('loan_term', 0))
            dependents = int(request.args.get('dependents', 0))
            education = int(request.args.get('education', 0))
            self_employed = int(request.args.get('self_employed', 0))
            married = int(request.args.get('married', 0))
            gender = int(request.args.get('gender', 0))
            property_area = int(request.args.get('property_area', 0))
        
        # Generate rejection reasons based on actual application data
        reasons = generate_rejection_reasons(applicant_income, coapplicant_income, 
                                            loan_amount, cibil_score, loan_term, 
                                            dependents, education, self_employed, married)
        
        return render_template('rejection_reasons.html', reasons=reasons)
    
    except Exception as e:
        return f"Error: {e}", 400

@app.route('/logout')
def logout():
    """Clear session and redirect to home"""
    session.clear()
    return redirect('/')

if __name__ == "__main__":
    app.run(debug=True)
