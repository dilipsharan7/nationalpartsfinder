from flask import Flask, render_template, request, redirect, url_for, jsonify
import requests
import sqlite3
import re
import time

app = Flask(__name__)

# ---------------- DATABASE ----------------

def get_db():
    return sqlite3.connect("leads.db")

def create_table():

    conn=get_db()
    cur=conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS leads(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vin TEXT,
    year TEXT,
    make TEXT,
    model TEXT,
    engine_displacement TEXT,
    cylinders TEXT,
    transmission_style TEXT,
    fuel_type TEXT,
    drive_type TEXT,
    part TEXT,
    firstname TEXT,
    lastname TEXT,
    email TEXT,
    phone TEXT,
    zip TEXT,
    lead_score TEXT,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()
    conn.close()

create_table()

# ---------------- VIN CACHE ----------------

VIN_CACHE={}
CACHE_TIME=86400

# ---------------- VIN DECODER ----------------

@app.route("/api/decode-vin/<vin>")
def decode_vin(vin):

    vin=vin.upper()

    if vin in VIN_CACHE:

        cached,time_stamp=VIN_CACHE[vin]

        if time.time()-time_stamp<CACHE_TIME:
            return jsonify(cached)

    url=f"https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValuesExtended/{vin}?format=json"

    r=requests.get(url)

    data=r.json()["Results"][0]

    result={

        "year":data.get("ModelYear"),
        "make":data.get("Make"),
        "model":data.get("Model"),

        "engine_displacement":data.get("DisplacementL"),
        "cylinders":data.get("EngineCylinders"),
        "transmission_style":data.get("TransmissionStyle"),
        "fuel_type":data.get("FuelTypePrimary"),
        "drive_type":data.get("DriveType")

    }

    VIN_CACHE[vin]=(result,time.time())

    return jsonify(result)

# ---------------- STEP 1 ----------------

@app.route("/",methods=["GET","POST"])
def step1():

    if request.method=="POST":

        vin=request.form.get("vin","")
        year=request.form.get("year","")
        make=request.form.get("make","")
        model=request.form.get("model","")

        firstname=request.form.get("firstname","")
        phone=re.sub(r'\D','',request.form.get("phone",""))

        return redirect(url_for("step2",
        vin=vin,
        year=year,
        make=make,
        model=model,
        firstname=firstname,
        phone=phone))

    return render_template("step1.html")

# ---------------- STEP2 ----------------

@app.route("/step2")
def step2():

    return render_template("step2.html",

    vin=request.args.get("vin"),
    year=request.args.get("year"),
    make=request.args.get("make"),
    model=request.args.get("model"),
    firstname=request.args.get("firstname"),
    phone=request.args.get("phone"))

# ---------------- LEAD SCORE ----------------

def lead_score(vin,phone):

    score=0

    if len(vin)==17:
        score+=3

    if len(phone)>=10:
        score+=2

    if score>=5:
        return "HIGH"

    if score>=3:
        return "MEDIUM"

    return "LOW"

# ---------------- SUBMIT ----------------

@app.route("/submit",methods=["POST"])
def submit():

    data=request.form

    vin=data.get("vin")
    phone=data.get("phone")

    score=lead_score(vin,phone)

    conn=get_db()
    cur=conn.cursor()

    cur.execute("""
    INSERT INTO leads(
    vin,year,make,model,
    engine_displacement,cylinders,transmission_style,fuel_type,drive_type,
    part,firstname,lastname,email,phone,zip,lead_score
    )
    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """,(

    data.get("vin"),
    data.get("year"),
    data.get("make"),
    data.get("model"),

    data.get("engine_displacement"),
    data.get("cylinders"),
    data.get("transmission_style"),
    data.get("fuel_type"),
    data.get("drive_type"),

    data.get("part"),
    data.get("firstname"),
    data.get("lastname"),
    data.get("email"),
    data.get("phone"),
    data.get("zip"),
    score

    ))

    conn.commit()
    conn.close()

    return redirect("/thankyou")

# ---------------- ADMIN DASHBOARD ----------------

@app.route("/admin")
def admin():

    conn=get_db()
    cur=conn.cursor()

    cur.execute("SELECT * FROM leads ORDER BY created DESC")

    leads=cur.fetchall()

    conn.close()

    return render_template("admin.html",leads=leads)

# ---------------- THANK YOU ----------------

@app.route("/thankyou")
def thankyou():
    return render_template("thankyou.html")

if __name__=="__main__":
    app.run(debug=True)