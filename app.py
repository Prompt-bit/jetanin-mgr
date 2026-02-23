from flask import Flask, render_template, redirect, url_for, request, flash
from models import db, User, Record
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
from sqlalchemy import inspect, text

app = Flask(__name__)
app.config["SECRET_KEY"] = "supersecretkey"
import os
basedir = os.path.abspath(os.path.dirname(__file__))

app.config["SQLALCHEMY_DATABASE_URI"] = \
    "sqlite:///" + os.path.join(basedir, "database.db")
app.config["UPLOAD_FOLDER"] = "static/uploads"

db.init_app(app)

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

with app.app_context():
    db.create_all()
    inspector = inspect(db.engine)
    record_columns = [col["name"] for col in inspector.get_columns("record")]
    if "image" not in record_columns:
        db.session.execute(text("ALTER TABLE record ADD COLUMN image VARCHAR(500)"))
        db.session.commit()

    if not User.query.filter_by(username="admin").first():
        admin = User(
            username="admin",
            password=generate_password_hash("StrongAdminPass123"),
            role="admin"
        )
        db.session.add(admin)
        db.session.commit()

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# LOGIN
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(username=request.form["username"]).first()

        if user and check_password_hash(user.password, request.form["password"]):
            login_user(user)
            if user.role == "admin":
                return redirect(url_for("admin"))
            return redirect(url_for("patient"))

        flash("Invalid credentials")

    return render_template("login.html")

# ADMIN
@app.route("/admin", methods=["GET", "POST"])
@login_required
def admin():
    if current_user.role != "admin":
        return redirect(url_for("login"))

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        new_patient = User(
            username=username,
            password=generate_password_hash(password),
            role="patient"
        )
        db.session.add(new_patient)
        db.session.commit()
        return redirect(url_for("admin"))

    patients = User.query.filter_by(role="patient").all()
    return render_template("admin.html", patients=patients)

# ADD RECORD
@app.route("/add_record/<int:patient_id>", methods=["POST"])
@login_required
def add_record(patient_id):
    if current_user.role != "admin":
        return redirect(url_for("login"))

    embryo_grade = request.form.get("embryo_grade")
    notes = request.form.get("notes")
    file = request.files.get("pdf")

    filename = None

    if file and file.filename.endswith(".pdf"):
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

    new_record = Record(
        embryo_grade=embryo_grade,
        notes=notes,
        pdf_file=filename,
        patient_id=patient_id
    )

    db.session.add(new_record)
    db.session.commit()

    return redirect(url_for("admin"))

# DELETE PATIENT
@app.route("/delete_patient/<int:patient_id>", methods=["POST"])
@login_required
def delete_patient(patient_id):
    if current_user.role != "admin":
        return redirect(url_for("login"))

    patient = User.query.filter_by(id=patient_id, role="patient").first()
    if not patient:
        flash("Patient not found")
        return redirect(url_for("admin"))

    Record.query.filter_by(patient_id=patient.id).delete()
    db.session.delete(patient)
    db.session.commit()
    flash("Patient deleted")

    return redirect(url_for("admin"))

# PATIENT VIEW
@app.route("/patient")
@login_required
def patient():
    if current_user.role != "patient":
        return redirect(url_for("login"))

    records = Record.query.filter_by(patient_id=current_user.id).all()
    return render_template("patient.html", records=records)

# LOGOUT
@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)
