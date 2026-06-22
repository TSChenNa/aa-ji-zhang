from flask import Flask, jsonify, request, send_from_directory
import os
import json
from decimal import Decimal, ROUND_HALF_UP

BASE_DIR = os.path.dirname(__file__)
DATA_PATH = os.path.join(BASE_DIR, '..', 'output', 'data.json')

PURPOSES = [
    "单程车票/机票",
    "住宿",
    "吃",
    "纪念品",
    "市内交通",
    "其他",
]

# Serve built frontend from ../frontend/dist when available; fall back to frontend folder for dev
static_dist = os.path.join(BASE_DIR, '..', 'frontend', 'dist')
static_dev = os.path.join(BASE_DIR, '..', 'frontend')
if os.path.exists(static_dist):
    app = Flask(__name__, static_folder=static_dist, static_url_path='')
else:
    app = Flask(__name__, static_folder=static_dev, static_url_path='')


def load_data():
    dp = os.path.abspath(DATA_PATH)
    if not os.path.exists(dp):
        return {"projects": []}
    with open(dp, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_data(data):
    dp = os.path.abspath(DATA_PATH)
    os.makedirs(os.path.dirname(dp), exist_ok=True)
    with open(dp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def compute_settlements(project):
    participants = project.get('participants', [])
    if not participants:
        return [], {}
    paid = {p: 0.0 for p in participants}
    total = 0.0
    for e in project.get('expenses', []):
        amt = float(e['amount'])
        payer = e['payer']
        if payer not in paid:
            # ignore unknown payer for API, but assume data valid
            paid.setdefault(payer, 0.0)
        paid[payer] += amt
        total += amt
    share = total / len(participants) if participants else 0
    balance = {p: round(paid.get(p, 0.0) - share, 2) for p in participants}

    creditors = []
    debtors = []
    for p, b in balance.items():
        if b > 0:
            creditors.append([p, b])
        elif b < 0:
            debtors.append([p, -b])
    creditors.sort(key=lambda x: x[1], reverse=False)
    debtors.sort(key=lambda x: x[1], reverse=False)

    settlements = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        debtor, d_amt = debtors[i]
        creditor, c_amt = creditors[j]
        pay = round(min(d_amt, c_amt), 2)
        settlements.append({"from": debtor, "to": creditor, "amount": pay})
        debtors[i][1] -= pay
        creditors[j][1] -= pay
        if abs(debtors[i][1]) < 0.01:
            i += 1
        if abs(creditors[j][1]) < 0.01:
            j += 1

    return settlements, balance


@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    response.headers['Access-Control-Allow-Methods'] = 'GET,POST,OPTIONS'
    return response


@app.route('/api/projects', methods=['GET'])
def list_projects():
    data = load_data()
    return jsonify(data.get('projects', []))


@app.route('/api/projects', methods=['POST'])
def create_project():
    payload = request.json
    if not payload:
        return jsonify({'error': 'no json body'}), 400
    name = payload.get('name')
    participants = payload.get('participants', [])
    date = payload.get('date', '')
    place = payload.get('place', '')
    if not name or not participants:
        return jsonify({'error': 'name and participants required'}), 400
    data = load_data()
    pid = max([p.get('id', 0) for p in data['projects']] + [0]) + 1
    project = {
        'id': pid,
        'name': name,
        'date': date,
        'place': place,
        'participants': participants,
        'expenses': []
    }
    data['projects'].append(project)
    save_data(data)
    return jsonify(project), 201


@app.route('/api/projects/<int:pid>', methods=['GET'])
def get_project(pid):
    data = load_data()
    project = next((p for p in data['projects'] if p.get('id') == pid), None)
    if not project:
        return jsonify({'error': 'not found'}), 404
    settlements, balance = compute_settlements(project)
    resp = dict(project)
    resp['settlements'] = settlements
    resp['balance'] = balance
    return jsonify(resp)


@app.route('/api/projects/<int:pid>/expenses', methods=['POST'])
def add_expense(pid):
    payload = request.json
    if not payload:
        return jsonify({'error': 'no json body'}), 400
    purpose = payload.get('purpose')
    amount = payload.get('amount')
    payer = payload.get('payer')
    note = payload.get('note', '')
    if purpose not in PURPOSES:
        return jsonify({'error': f'purpose must be one of {PURPOSES}'}), 400
    data = load_data()
    project = next((p for p in data['projects'] if p.get('id') == pid), None)
    if not project:
        return jsonify({'error': 'project not found'}), 404
    eid = max([e.get('id', 0) for e in project.get('expenses', [])] + [0]) + 1
    expense = {'id': eid, 'purpose': purpose, 'amount': float(amount), 'payer': payer, 'note': note}
    project.setdefault('expenses', []).append(expense)
    save_data(data)
    return jsonify(expense), 201


@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve_frontend(path):
    # Serve built files if present, otherwise serve dev files
    target_folder = app.static_folder
    requested = path or 'index.html'
    full = os.path.join(target_folder, requested)
    if path != '' and os.path.exists(full):
        return send_from_directory(target_folder, path)
    # fallback to index.html
    index_path = os.path.join(target_folder, 'index.html')
    if os.path.exists(index_path):
        return send_from_directory(target_folder, 'index.html')
    # if not present, return 404
    return ("Frontend not built. Run `npm install` and `npm run build` in frontend.", 404)


if __name__ == '__main__':
    app.run(debug=True, port=5000)
