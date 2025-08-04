from flask import Flask,render_template,request,session,redirect,url_for,flash,send_file,make_response
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash,check_password_hash
from flask_login import login_user,logout_user,login_manager,LoginManager
from flask_login import login_required,current_user
import datetime
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from io import BytesIO
from reportlab.lib.colors import black
from reportlab.lib.enums import TA_CENTER
from flask import jsonify
#from datetime import datetime
# from reportlab.pdfgen import canvas
# from reportlab.lib.pagesizes import letter

# ... your existing code ...

#my db connection
local_server=True
app = Flask(__name__)
app.secret_key='sakshishinde'

#unique user access
login_manager=LoginManager(app)
login_manager.login_view='login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))



#app.config['SQLALCHEMY_DATABASE_URL']='mysql://username:password@localhost/database_table_name'

app.config['SQLALCHEMY_DATABASE_URI']='mysql://root:root123@localhost/dbms'

# print("Flask App Configuration:")
# for key, value in app.config.items():
#     print(f"{key}: {value}")

db=SQLAlchemy(app)

#here we will create db models 
class User(UserMixin,db.Model):
    id=db.Column(db.Integer,primary_key=True)
    username=db.Column(db.String(50))
    email=db.Column(db.String(50),unique=True)
    password=db.Column(db.String(1000))

class Sponsor(db.Model):
    SponsorID = db.Column(db.Integer, primary_key=True)
    Name = db.Column(db.String(100), nullable=False)  
    Address = db.Column(db.Text)
    Email = db.Column(db.String(100)) 
    C_Phone = db.Column(db.String(20))
    ContactPerson = db.Column(db.String(100)) 

    def __repr__(self):
        return f"<Sponsor {self.SponsorID}>"

class Event(db.Model):
    EventID = db.Column(db.Integer, primary_key=True)
    Name = db.Column(db.String(100), nullable=False) # Changed from 255 to 100
    Description = db.Column(db.Text)
    Venue = db.Column(db.String(200)) # Changed from 255 to 200
    EventDate = db.Column(db.Date)
    SponsorID = db.Column(db.Integer, db.ForeignKey('sponsor.SponsorID')) # Corrected ForeignKey reference

    sponsor = db.relationship('Sponsor', backref=db.backref('events', lazy=True))

    def __repr__(self):
        return f"<Event {self.Name} (ID: {self.EventID})>"

class SponsorshipPackage(db.Model):
    __tablename__ = 'sponsorshippackage'
    PackageID = db.Column(db.Integer, primary_key=True)
    Name = db.Column(db.String(100), nullable=False) # Changed from 255 to 100
    Price = db.Column(db.DECIMAL(10, 2), nullable=False)
    Description = db.Column(db.Text)

class SponsorshipAgreement(db.Model):
    __tablename__ = 'sponsorshipagreement'
    AgreementID = db.Column(db.Integer, primary_key=True)
    AgreementDate = db.Column(db.Date)
    StartDate = db.Column(db.Date)
    EndDate = db.Column(db.Date)
    Status = db.Column(db.String(50))
    Deliverables = db.Column(db.Text)
    SponsorID = db.Column(db.Integer, db.ForeignKey('sponsor.SponsorID'))
    EventID = db.Column(db.Integer, db.ForeignKey('event.EventID'))
    PackageID = db.Column(db.Integer, db.ForeignKey('sponsorshippackage.PackageID'))

    sponsor = db.relationship('Sponsor', backref='agreements')
    event = db.relationship('Event', backref='agreements')
    package = db.relationship('SponsorshipPackage', backref='agreements')

class Payment(db.Model):
    PaymentID = db.Column(db.Integer, primary_key=True)
    Amount = db.Column(db.DECIMAL(10, 2), nullable=False)
    PaymentDate = db.Column(db.Date)
    PaymentMethod = db.Column(db.String(50))
    TransactionID = db.Column(db.String(100))
    AgreementID = db.Column(db.Integer, db.ForeignKey('sponsorshipagreement.AgreementID'))

    agreement = db.relationship('SponsorshipAgreement', backref='payments')


#endpoints and run the functions
@app.route('/sponsor')
@login_required
def sponsor():
    if not User.is_authenticated:
        return render_template('login.html')
    else:
        return render_template('sponsor.html',username=current_user.username)
    return render_template('sponsor.html')

@app.route('/addsponsor', methods=['GET', 'POST'])
def addsponsor():
    if request.method == 'POST':
        name = request.form.get('name')
        address = request.form.get('address')
        email = request.form.get('email')
        c_phone = request.form.get('c_phone')
        contact_person = request.form.get('contact_person')

        sponsorID = current_user.id

        new_sponsor = Sponsor(SponsorID=sponsorID,Name=name,Address=address,Email=email,C_Phone=c_phone,ContactPerson=contact_person)
        db.session.add(new_sponsor)
        db.session.commit()
    return render_template('sponsor.html',username=current_user.username)

@app.route('/event')
@login_required
def event():
    today = datetime.date.today()
    user_sponsor_id = current_user.id
    ongoing_events = Event.query.filter(Event.SponsorID == user_sponsor_id, Event.EventDate == today).all()
    upcoming_events = Event.query.filter(Event.SponsorID == user_sponsor_id, Event.EventDate > today).order_by(Event.EventDate).all()
    past_events = Event.query.filter(Event.SponsorID == user_sponsor_id, Event.EventDate < today).order_by(Event.EventDate.desc()).all()

    # ongoing_events = Event.query.filter(Event.EventDate == today).all()
    # upcoming_events = Event.query.filter(Event.EventDate > today).order_by(Event.EventDate).all()
    # past_events = Event.query.filter(Event.EventDate < today).order_by(Event.EventDate.desc()).all()
    return render_template('event.html', ongoing_events=ongoing_events, upcoming_events=upcoming_events, past_events=past_events)

@app.route('/manageevent',methods=['POST','GET'])
@login_required
def manageevent():
    if request.method=="POST":
        name=request.form.get('name')
        description=request.form.get('description')
        venue=request.form.get('venue')
        date=request.form.get('date')
        sponsorID = current_user.id

        newevent=Event(Name=name,Description=description,Venue=venue,SponsorID=sponsorID,EventDate=date)
        db.session.add(newevent)
        db.session.commit()
        
    return render_template('manageevent.html')

@app.route('/delete_event/<int:event_id>', methods=['POST'])
@login_required
def delete_event(event_id):
    """
    Deletes an event from the database.  Handles cases where the event
    does not exist or cannot be deleted.
    """
    event = Event.query.get_or_404(event_id)  # Get event, or 404 if not found

    # Ensure that the current user is the sponsor of the event
    if event.SponsorID != current_user.id:
        flash('You do not have permission to delete this event.', 'danger')
        return redirect(url_for('event'))  # Redirect to the event list

    try:
        db.session.delete(event)
        db.session.commit()
        flash('Event deleted successfully.', 'success')
    except Exception as e:
        db.session.rollback()  # Rollback on error
        flash(f'Error deleting event: {e}', 'danger')  # Detailed error
    return redirect(url_for('event'))  # Redirect to the event list

@app.route('/event_details/<int:event_id>')
def event_details(event_id):
    event = Event.query.get(event_id)  # Or get_or_404(event_id)
    if event:
        return jsonify({
            'Name': event.Name,
            'Venue': event.Venue,
            'EventDate': str(event.EventDate),  # Convert date to string for JSON
            'Description': event.Description,
            # Add other event details as needed
        })
    else:
        return jsonify({'error': 'Event not found'}), 404

@app.route('/agreement')
@login_required #added login_required
def agreement():
    user_sponsor_id = current_user.id
    events = Event.query.filter_by(SponsorID=user_sponsor_id).all() # Only show events for the logged in sponsor.
    agreements = SponsorshipAgreement.query.filter_by(SponsorID=user_sponsor_id).all()
    return render_template('agreement.html', events=events,agreements=agreements)

@app.route('/signup',methods=['POST','GET'])
def signup():
    if request.method == "POST":
        username=request.form.get('username')
        email=request.form.get('email')
        password=request.form.get('password')
        user=User.query.filter_by(email=email).first()
        if user:
            flash("Email already exists","warning")
            return render_template('signup.html')
        encpassword=generate_password_hash(password)
        newuser=User(username=username,email=email,password=encpassword)
        db.session.add(newuser)
        db.session.commit()
        flash("Signup success, Please Login","success")
        return render_template('login.html')


    return render_template('signup.html')

@app.route('/login',methods=['POST','GET'])
def login():
    if request.method == "POST":
        email=request.form.get('email')
        password=request.form.get('password')
        user=User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password,password):
            login_user(user)
            flash("Login success","primary")
            return redirect(url_for('sponsor'))
        else:
            flash("Invalid credentials","danger")
            return render_template('login.html')

        
    return render_template('login.html')

@app.route('/logout')
@login_required
def logOut():
    logout_user()
    flash("LogOut Successfully.","warning")
    return redirect(url_for('login'))

@app.route('/newagreement/<int:event_id>')
@login_required
def newagreement(event_id):
    event = Event.query.get_or_404(event_id)
    sponsors = Sponsor.query.all()
    packages = SponsorshipPackage.query.all()
    return render_template('newagreement.html', event=event, sponsors=sponsors, packages=packages)

@app.route('/create_agreement/<int:event_id>', methods=['POST'])
@login_required
def create_agreement(event_id):
    sponsor_id = request.form.get('sponsor_id')
    package_id = request.form.get('package_id')
    start_date_str = request.form.get('start_date')
    end_date_str = request.form.get('end_date')
    deliverables = request.form.get('deliverables')

    sponsor = Sponsor.query.get_or_404(sponsor_id)
    package = SponsorshipPackage.query.get_or_404(package_id)
    event = Event.query.get_or_404(event_id)

    try:
        start_date = datetime.datetime.strptime(start_date_str, '%Y-%m-%d').date()
        end_date = datetime.datetime.strptime(end_date_str, '%Y-%m-%d').date()
    except ValueError:
        flash('Invalid date format. Please use YYYY-MM-DD.', 'danger')
        return redirect(url_for('newagreement', event_id=event_id))

    new_agreement = SponsorshipAgreement(
        SponsorID=sponsor.SponsorID,
        EventID=event.EventID,
        PackageID=package.PackageID,
        StartDate=start_date,
        EndDate=end_date,
        Status='Pending',  # Set an initial status
        Deliverables=deliverables,
        AgreementDate=datetime.date.today() #set the agreement date
    )

    db.session.add(new_agreement)
    db.session.commit()
    flash('Agreement created successfully!', 'success')
    return redirect(url_for('agreement'))


@app.route('/generate_agreement_pdf/<int:agreement_id>')
@login_required
def generate_agreement_pdf(agreement_id):
    """Generates a PDF of the sponsorship agreement."""
    agreement = SponsorshipAgreement.query.get_or_404(agreement_id)
    event = agreement.event
    sponsor = agreement.sponsor
    package = agreement.package

    # Create a buffer to store the PDF data.
    buffer = BytesIO()

    # Create the PDF object.
    p = canvas.Canvas(buffer, pagesize=letter)
    p.setFont("Helvetica", 12)
    p.setStrokeColor(black)  # Set default stroke color

    # Define a style for paragraphs
    styles = getSampleStyleSheet()
    normal_style = styles['Normal']
    normal_style.leading = 16  # Adjust line spacing
    normal_style.fontName = 'Helvetica'

    # Define header style
    header_style = styles['Heading1']
    header_style.fontName = 'Helvetica-Bold'
    header_style.fontSize = 18
    header_style.alignment = TA_CENTER
    header_style.textColor = black

    # Define sub-header style
    subheader_style = styles['Heading2']
    subheader_style.fontName = 'Helvetica-Bold'
    subheader_style.fontSize = 14
    subheader_style.leading = 18
    subheader_style.textColor = black

    # Define detail text style
    detail_style = styles['Normal']
    detail_style.fontName = 'Helvetica'
    detail_style.fontSize = 12
    detail_style.leading = 16

     # Function to draw a centered image
    # def draw_centered_image(canvas, image_path, x, y, width, height):
    #     """Draws an image centered within a specified area."""
    #     img = ImageReader(image_path)
    #     img_width, img_height = img.getSize()
    #     x_center = x + (width - img_width) / 2
    #     y_center = y + (height - img_height) / 2
    #     canvas.drawImage(img, x_center, y_center, width=img_width, height=img_height)

    # Add logo (replace with your actual logo path)
    # logo_path = "path/to/your/logo.png"  # Example path, replace with your logo
    # logo_width = 100
    # logo_height = 1000=-p[p==]
    # draw_centered_image(p, logo_path, 50, 700, logo_width, logo_height)


    # Page Header
    p.setFont("Helvetica-Bold", 20)
    p.drawCentredString(300, 750, "Sponsorship Agreement")  # Centered title
    p.setFont("Helvetica", 12)
    p.drawCentredString(300, 730, f"Agreement ID: {agreement.AgreementID}")
    p.drawCentredString(300, 710, f"Date: {agreement.AgreementDate}")
    p.line(50, 700, 550, 700)  # Separating line

    # Event Details
    p.setFont("Helvetica-Bold", 16)
    p.drawString(100, 650, "Event Details:")

    p.setFont("Helvetica", 12)
    p.drawString(120, 630, f"Event: {event.Name}")
    p.drawString(120, 610, f"Venue: {event.Venue}")
    p.drawString(120, 590, f"Date: {event.EventDate}")
    event_description_para = Paragraph(f"Description: {event.Description}", normal_style)
    event_description_para.wrapOn(p, 450, 100)
    event_description_para.drawOn(p, 120, 550)

    # Sponsor Details
    p.setFont("Helvetica-Bold", 16)
    p.drawString(100, 500, "Sponsor Details:")
    p.setFont("Helvetica", 12)
    p.drawString(120, 480, f"Sponsor: {sponsor.Name}")
    p.drawString(120, 460, f"Address: {sponsor.Address}")
    p.drawString(120, 440, f"Email: {sponsor.Email}")
    p.drawString(120, 420, f"Contact Person: {sponsor.ContactPerson}")

    # Package Details
    p.setFont("Helvetica-Bold", 16)
    p.drawString(100, 390, "Package Details:")
    p.setFont("Helvetica", 12)
    p.drawString(120, 370, f"Package: {package.Name}")
    p.drawString(120, 350, f"Price: {package.Price}")
    package_description_para = Paragraph(f"Description: {package.Description}", normal_style)
    package_description_para.wrapOn(p, 450, 100)
    package_description_para.drawOn(p, 120, 310)

    # Agreement Terms
    p.setFont("Helvetica-Bold", 16)
    p.drawString(100, 280, "Agreement Terms:")
    p.setFont("Helvetica", 12)
    p.drawString(120, 260, f"Start Date: {agreement.StartDate}")
    p.drawString(120, 240, f"End Date: {agreement.EndDate}")
    p.drawString(120, 220, f"Status: {agreement.Status}")
    deliverables_para = Paragraph(f"Deliverables: {agreement.Deliverables}", normal_style)
    deliverables_para.wrapOn(p, 450, 100)
    deliverables_para.drawOn(p, 120, 180)

     # Add a signature section
    p.setFont("Helvetica-Bold", 14)
    p.drawString(100, 100, "Sponsor Signature:")
    p.drawString(400, 100, "Event Organizer Signature:")
    p.setFont("Helvetica", 12)
    p.drawString(100, 80, "(Print Name)")  # Added print name labels
    p.drawString(400, 80, "(Print Name)")
    p.line(100, 70, 300, 70)
    p.line(400, 70, 600, 70)

    # Close the PDF object.
    p.showPage()
    p.save()

    # Prepare the response.
    pdf_data = buffer.getvalue()
    response = make_response(pdf_data)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment;filename=agreement_{agreement.AgreementID}.pdf'

    return response


# @app.route('/generate_agreement/<int:agreement_id>')
# @login_required
# def generate_agreement(agreement_id):
#     agreement = SponsorshipAgreement.query.get_or_404(agreement_id)
#     sponsor = Sponsor.query.get_or_404(agreement.SponsorID)
#     event = Event.query.get_or_404(agreement.EventID)
#     package = SponsorshipPackage.query.get_or_404(agreement.PackageID)

#     agreement_data = {
#         'agreement_date': datetime.now().strftime("%Y-%m-%d"), # Or use agreement.AgreementDate if you want the agreement's date
#         'user': current_user, # If you need user details
#         'sponsor': sponsor,
#         'event': event,
#         'agreement': agreement,
#         'package': package,
#         'payment_terms': "[Payment terms to be added or fetched from config/DB]",  # Replace with your logic
#         'payment_method': "[Payment method to be added or fetched]", # Replace with your logic
#     }

#     rendered_agreement = render_template('agreement_template.txt', agreement_data=agreement_data)

#     return "<pre>" + rendered_agreement + "</pre>"

#     # Code to generate and download PDF (requires ReportLab - see previous response)
#     # ... (PDF generation code)


@app.route('/')
def index():
    return render_template('index.html')
    



app.run(debug=True)

#username=current_user.username