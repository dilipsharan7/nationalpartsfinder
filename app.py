from flask import Flask, render_template, request, redirect, session, jsonify
import sqlite3
import requests
from datetime import datetime

app = Flask(__name__)
app.secret_key = "nationalparts_secret"

# ---------------- DATABASE ----------------
def init_db():
    conn = sqlite3.connect('leads.db')
    c = conn.cursor()

    c.execute('''
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vin TEXT,
            year TEXT,
            make TEXT,
            model TEXT,
            engine_capacity TEXT,
            transmission_type TEXT,
            part TEXT,
            zip TEXT,
            firstname TEXT,
            lastname TEXT,
            email TEXT,
            phone TEXT,
            created_at TEXT,
            UNIQUE(vin, part, phone)
        )
    ''')

    conn.commit()
    conn.close()

init_db()

# ---------------- NHTSA VIN DECODER ----------------
@app.route('/decode_vin/<vin>')
def decode_vin(vin):
    url = f"https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValues/{vin}?format=json"
    response = requests.get(url).json()

    if response["Results"]:
        data = response["Results"][0]
        return jsonify({
            "year": data.get("ModelYear", ""),
            "make": data.get("Make", ""),
            "model": data.get("Model", ""),
            "engine": data.get("EngineModel", ""),
            "transmission": data.get("TransmissionStyle", "")
        })
    return jsonify({})

# ---------------- GET MAKES ----------------
@app.route('/get_makes/<year>')
def get_makes(year):
    url = f"https://vpic.nhtsa.dot.gov/api/vehicles/GetMakesForModelYear/modelyear/{year}?format=json"
    data = requests.get(url).json()
    makes = sorted(set([m["MakeName"] for m in data["Results"]]))
    return jsonify(makes)

# ---------------- GET MODELS ----------------
@app.route('/get_models/<year>/<make>')
def get_models(year, make):
    url = f"https://vpic.nhtsa.dot.gov/api/vehicles/GetModelsForMakeYear/make/{make}/modelyear/{year}?format=json"
    data = requests.get(url).json()
    models = sorted(set([m["Model_Name"] for m in data["Results"]]))
    return jsonify(models)

# ---------------- STEP 1 ----------------
@app.route('/', methods=['GET', 'POST'])
def step1():
    if request.method == 'POST':
        session['vin'] = request.form.get('vin')
        session['year'] = request.form.get('year')
        session['make'] = request.form.get('make')
        session['model'] = request.form.get('model')
        session['part'] = request.form.get('part')
        session['firstname'] = request.form.get('firstname')
        session['phone'] = request.form.get('phone')
        return redirect('/details')
    return render_template('step1.html')

# ---------------- STEP 2 ----------------
@app.route('/details', methods=['GET', 'POST'])
def step2():

    if request.method == 'POST':

        vin = session.get('vin')
        year = session.get('year')
        make = session.get('make')
        model = session.get('model')
        part = session.get('part')
        firstname = session.get('firstname')
        phone = session.get('phone')

        engine_capacity = request.form['engine_capacity']
        transmission_type = request.form['transmission_type']
        lastname = request.form['lastname']
        email = request.form['email']
        zip_code = request.form['zip']

        conn = sqlite3.connect('leads.db')
        c = conn.cursor()

        c.execute('SELECT id FROM leads WHERE vin=? AND part=? AND phone=?',
                  (vin, part, phone))
        if c.fetchone():
            conn.close()
            return "<h2 style='margin-top:120px;text-align:center;'>Request already submitted.</h2>"

        c.execute('''
            INSERT INTO leads (
                vin, year, make, model,
                engine_capacity, transmission_type,
                part, zip, firstname, lastname,
                email, phone, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            vin, year, make, model,
            engine_capacity, transmission_type,
            part, zip_code, firstname, lastname,
            email, phone,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        conn.commit()
        conn.close()

        return "<h2 style='margin-top:120px;text-align:center;'>Thank you! We'll contact you shortly.</h2>"

    return render_template(
        'step2.html',
        vin=session.get('vin'),
        year=session.get('year'),
        make=session.get('make'),
        model=session.get('model'),
        part=session.get('part'),
        firstname=session.get('firstname'),
        phone=session.get('phone')
    )

if __name__ == '__main__':
    app.run(debug=True)