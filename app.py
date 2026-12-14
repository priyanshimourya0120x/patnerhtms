"""Panther TMS Flask + MySQL application."""
import os, sys, re, secrets
from datetime import datetime, date, timedelta
from functools import wraps
from flask import Flask, request, redirect, url_for, session, jsonify, send_from_directory, render_template, flash
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
import mysql.connector
from mysql.connector import Error

load_dotenv()
BASE=os.path.dirname(os.path.abspath(__file__))
app=Flask(__name__,static_folder='assets',static_url_path='/assets')
app.secret_key=os.getenv('SECRET_KEY') or secrets.token_urlsafe(48)
app.config.update(SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax',
 SESSION_COOKIE_SECURE=os.getenv('COOKIE_SECURE','false').lower()=='true',
 PERMANENT_SESSION_LIFETIME=timedelta(hours=8))
DB_CONFIG={'host':os.getenv('DB_HOST','127.0.0.1'),'port':int(os.getenv('DB_PORT','3306')),
 'user':os.getenv('DB_USER','root'),'password':os.getenv('DB_PASSWORD',''),
 'database':os.getenv('DB_NAME','panther_tms'),'autocommit':True,'connection_timeout':8}

def db(): return mysql.connector.connect(**DB_CONFIG)

def init_db():
    conn=db(); cur=conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS users (
      id BIGINT PRIMARY KEY AUTO_INCREMENT,name VARCHAR(120) NOT NULL,
      email VARCHAR(190) NOT NULL UNIQUE,password_hash VARCHAR(255) NOT NULL,
      role VARCHAR(30) NOT NULL DEFAULT 'client',is_active TINYINT(1) NOT NULL DEFAULT 1,
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""")
    cur.execute("""CREATE TABLE IF NOT EXISTS demo_enquiries (
      id BIGINT PRIMARY KEY AUTO_INCREMENT,name VARCHAR(120) NOT NULL,
      contact VARCHAR(190) NOT NULL,company VARCHAR(160) NULL,
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,status VARCHAR(30) NOT NULL DEFAULT 'new',
      INDEX idx_demo_created(created_at)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""")
    cur.execute("""CREATE TABLE IF NOT EXISTS tms_records (
      id BIGINT PRIMARY KEY AUTO_INCREMENT, record_type ENUM('trip','vehicle','driver','finance') NOT NULL,
      record_date DATE NOT NULL, title VARCHAR(180) NOT NULL, reference_no VARCHAR(100) NULL,
      status VARCHAR(50) NOT NULL DEFAULT 'Pending', amount DECIMAL(14,2) NOT NULL DEFAULT 0,
      details TEXT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
      INDEX idx_type_date(record_type,record_date), INDEX idx_record_date(record_date)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""")
    cur.execute("""CREATE TABLE IF NOT EXISTS activity_logs (
      id BIGINT PRIMARY KEY AUTO_INCREMENT,user_id BIGINT NULL,action VARCHAR(80) NOT NULL,
      record_type VARCHAR(30),record_id BIGINT,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      INDEX idx_activity_created(created_at)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""")
    cur.close(); conn.close()
    ensure_demo_account()

def ensure_demo_account():
    conn=db(); cur=conn.cursor()
    cur.execute('SELECT id FROM users WHERE email=%s LIMIT 1',('demo@panthertms.local',))
    if not cur.fetchone():
        cur.execute('INSERT INTO users(name,email,password_hash,role,is_active) VALUES(%s,%s,%s,%s,1)',
          ('Panther Demo','demo@panthertms.local',generate_password_hash('PantherDemo2026!'),'demo'))
    cur.close(); conn.close()

def csrf_token():
    if not session.get('_csrf'): session['_csrf']=secrets.token_urlsafe(32)
    return session['_csrf']
app.jinja_env.globals['csrf_token']=csrf_token

def check_csrf():
    token=request.form.get('_csrf') or request.headers.get('X-CSRF-Token')
    return bool(token and secrets.compare_digest(token,session.get('_csrf','')))

def signed_in(fn):
    @wraps(fn)
    def wrapped(*a,**kw):
        if not session.get('user_id'): return redirect(url_for('login'))
        return fn(*a,**kw)
    return wrapped

def admin_required(fn):
    @wraps(fn)
    def wrapped(*a,**kw):
        if session.get('role')!='admin':
            if request.path.startswith('/api/'): return jsonify(ok=False,message='Administrator access required.'),403
            return redirect(url_for('admin_login'))
        return fn(*a,**kw)
    return wrapped

def log_action(action,typ=None,rid=None):
    conn=db(); cur=conn.cursor()
    cur.execute('INSERT INTO activity_logs(user_id,action,record_type,record_id) VALUES(%s,%s,%s,%s)',
      (session.get('user_id'),action,typ,rid))
    cur.close(); conn.close()

@app.get('/')
def home():
    # Open the public Panther TMS website first; admin access remains available at /admin.
    return send_from_directory(BASE, 'index.html')
@app.get('/website')
def public_website(): return send_from_directory(BASE,'index.html')
@app.get('/<page>.html')
def pages(page):
    if page not in {'index','features','modules','api-solutions','about','blog','login'}: return ('Not found',404)
    return send_from_directory(BASE,page+'.html')

@app.get('/login')
@app.get('/login.html')
def login(): return render_template('login.html',error=None)
@app.post('/login')
def login_post():
    if not check_csrf(): return render_template('login.html',error='Session expired. Refresh and try again.'),400
    identity=request.form.get('username','').strip().lower(); password=request.form.get('password','')
    try:
        conn=db(); cur=conn.cursor(dictionary=True)
        cur.execute('SELECT id,name,email,password_hash,role,is_active FROM users WHERE email=%s LIMIT 1',(identity,))
        user=cur.fetchone(); cur.close(); conn.close()
    except Error:
        app.logger.exception('Login database error')
        return render_template('login.html',error='Login service is unavailable. Check database connection.'),503
    if not user or not user['is_active'] or not check_password_hash(user['password_hash'],password):
        return render_template('login.html',error='Email or password is incorrect.'),401
    session.clear(); session.update(user_id=user['id'],name=user['name'],email=user['email'],role=user['role']); session.permanent=True
    return redirect(url_for('admin_dashboard') if user['role']=='admin' else url_for('portal'))

@app.get('/admin')
def admin_login():
    if session.get('role')=='admin': return redirect(url_for('admin_dashboard'))
    return render_template('admin_login.html',error=None)
@app.post('/admin/login')
def admin_login_post():
    if not check_csrf(): return render_template('admin_login.html',error='Session expired. Refresh and try again.'),400
    identity=request.form.get('username','').strip().lower(); password=request.form.get('password','')
    try:
        conn=db(); cur=conn.cursor(dictionary=True)
        cur.execute("SELECT id,name,email,password_hash,role,is_active FROM users WHERE email=%s AND role='admin' LIMIT 1",(identity,))
        user=cur.fetchone(); cur.close(); conn.close()
    except Error:
        app.logger.exception('Admin login error')
        return render_template('admin_login.html',error='Database connection failed. Please try again.'),503
    if not user or not user['is_active'] or not check_password_hash(user['password_hash'],password):
        return render_template('admin_login.html',error='Invalid admin username or password.'),401
    session.clear(); session.update(user_id=user['id'],name=user['name'],email=user['email'],role='admin'); session.permanent=True
    return redirect(url_for('admin_dashboard'))

@app.get('/admin/forgot-password')
def admin_forgot():
    return render_template('admin_forgot.html')
@app.post('/admin/forgot-password')
def admin_forgot_post():
    # No mail provider is configured in this project; do not pretend a reset email was sent.
    if not check_csrf(): return render_template('admin_forgot.html',message='Session expired. Please refresh.'),400
    return render_template('admin_forgot.html',message='Password reset email is not configured yet. Contact support@pantherdigitalsolutions.com to verify the admin account and reset access securely.'),503

@app.get('/portal')
@signed_in
def portal():
    return render_template('portal.html',name=session.get('name'),email=session.get('email'),role=session.get('role'))

@app.get('/admin/dashboard')
@signed_in
@admin_required
def admin_dashboard():
    filters=read_filters()
    conn=db(); cur=conn.cursor(dictionary=True)
    cur.execute('SELECT COUNT(*) total FROM tms_records WHERE record_type="trip"'); trips=cur.fetchone()['total']
    cur.execute('SELECT COUNT(*) total FROM tms_records WHERE record_type="trip" AND status IN ("Active","In Progress")'); active=cur.fetchone()['total']
    cur.execute('SELECT COUNT(*) total FROM tms_records WHERE record_type="vehicle"'); vehicles=cur.fetchone()['total']
    cur.execute('SELECT COUNT(*) total FROM tms_records WHERE record_type="driver"'); drivers=cur.fetchone()['total']
    cur.execute('SELECT COALESCE(SUM(amount),0) total FROM tms_records WHERE record_type="finance" AND status="Income"'); revenue=cur.fetchone()['total']
    cur.execute('SELECT COALESCE(SUM(amount),0) total FROM tms_records WHERE record_type="finance" AND status="Expense"'); expenses=cur.fetchone()['total']
    cur.execute('SELECT COUNT(*) total FROM demo_enquiries'); enquiries=cur.fetchone()['total']
    cur.execute('SELECT id,record_type,record_date,title,reference_no,status,amount FROM tms_records ORDER BY record_date DESC,id DESC LIMIT 8'); recent=cur.fetchall()
    cur.close(); conn.close()
    return render_template('admin.html',name=session.get('name'),trips=trips,active=active,vehicles=vehicles,drivers=drivers,
      revenue=float(revenue),expenses=float(expenses),profit=float(revenue)-float(expenses),enquiries=enquiries,
      recent=recent,filters=filters)
@app.get('/admin/records')
@signed_in
@admin_required
def admin_records_page():
    filters=read_filters(); typ=request.args.get('type','trip')
    if typ not in {'trip','vehicle','driver','finance'}: typ='trip'
    where,params=filter_sql(filters,typ)
    conn=db(); cur=conn.cursor(dictionary=True)
    cur.execute('SELECT * FROM tms_records '+where+' ORDER BY record_date DESC,id DESC LIMIT 500',params)
    records=cur.fetchall(); cur.close(); conn.close()
    return render_template('admin_records.html',records=records,filters=filters,record_type=typ,name=session.get('name'))

def read_filters():
    today=date.today()
    fy_start=today.year if today.month>=4 else today.year-1
    return {'year':request.args.get('year',str(fy_start)),'month':request.args.get('month',''),
      'week':request.args.get('week',''),'date':request.args.get('date','')}

def filter_sql(filters,typ):
    clauses=['record_type=%s']; params=[typ]
    if filters['year'].isdigit():
        fy=int(filters['year']); clauses.append('record_date >= %s AND record_date < %s'); params.extend([f'{fy}-04-01',f'{fy+1}-04-01'])
    if filters['month'].isdigit() and 1<=int(filters['month'])<=12: clauses.append('MONTH(record_date)=%s'); params.append(int(filters['month']))
    if filters['date']:
        try: date.fromisoformat(filters['date']); clauses.append('record_date=%s'); params.append(filters['date'])
        except ValueError: pass
    if filters['week'].isdigit() and 1<=int(filters['week'])<=5:
        # Calendar week buckets: days 1-7, 8-14, 15-21, 22-28, and 29-end.
        w=int(filters['week']); clauses.append('CEIL(DAY(record_date)/7)=%s'); params.append(w)
    return 'WHERE '+' AND '.join(clauses),params

@app.post('/api/admin/records')
@signed_in
@admin_required
def create_record():
    if not check_csrf(): return jsonify(ok=False,message='Invalid session token.'),400
    data=request.get_json(silent=True) or request.form
    typ=str(data.get('record_type','')).lower()
    if typ not in {'trip','vehicle','driver','finance'}: return jsonify(ok=False,message='Choose a valid module.'),400
    title=str(data.get('title','')).strip(); ref=str(data.get('reference_no','')).strip()
    status=str(data.get('status','Pending')).strip(); details=str(data.get('details','')).strip()
    try: record_date=date.fromisoformat(str(data.get('record_date','')))
    except ValueError: return jsonify(ok=False,message='Select a valid record date.'),400
    try: amount=float(data.get('amount') or 0)
    except (TypeError,ValueError): return jsonify(ok=False,message='Enter a valid amount.'),400
    if not title or len(title)>180 or len(ref)>100 or len(details)>5000 or amount<0:
        return jsonify(ok=False,message='Check the title, reference, details and amount.'),400
    conn=db(); cur=conn.cursor()
    cur.execute('INSERT INTO tms_records(record_type,record_date,title,reference_no,status,amount,details) VALUES(%s,%s,%s,%s,%s,%s,%s)',
      (typ,record_date,title,ref or None,status,amount,details or None))
    rid=cur.lastrowid; cur.close(); conn.close(); log_action('created',typ,rid)
    return jsonify(ok=True,id=rid,message='Record added successfully.'),201

@app.put('/api/admin/records/<int:rid>')
@signed_in
@admin_required
def edit_record(rid):
    if not check_csrf(): return jsonify(ok=False,message='Invalid session token.'),400
    data=request.get_json(silent=True) or {}
    try: d=date.fromisoformat(str(data.get('record_date','')))
    except ValueError: return jsonify(ok=False,message='Select a valid date.'),400
    title=str(data.get('title','')).strip(); typ=str(data.get('record_type','')).lower()
    if typ not in {'trip','vehicle','driver','finance'} or not title: return jsonify(ok=False,message='Invalid record data.'),400
    try: amount=float(data.get('amount') or 0)
    except (ValueError,TypeError): return jsonify(ok=False,message='Invalid amount.'),400
    conn=db(); cur=conn.cursor()
    cur.execute('UPDATE tms_records SET record_type=%s,record_date=%s,title=%s,reference_no=%s,status=%s,amount=%s,details=%s WHERE id=%s',
      (typ,d,title,str(data.get('reference_no',''))[:100] or None,str(data.get('status','Pending'))[:50],amount,str(data.get('details',''))[:5000],rid))
    changed=cur.rowcount; cur.close(); conn.close()
    if not changed: return jsonify(ok=False,message='Record not found.'),404
    log_action('updated',typ,rid); return jsonify(ok=True,message='Record updated.')

@app.delete('/api/admin/records/<int:rid>')
@signed_in
@admin_required
def delete_record(rid):
    if not check_csrf(): return jsonify(ok=False,message='Invalid session token.'),400
    conn=db(); cur=conn.cursor()
    cur.execute('DELETE FROM tms_records WHERE id=%s',(rid,)); changed=cur.rowcount
    cur.close(); conn.close()
    if not changed: return jsonify(ok=False,message='Record not found.'),404
    log_action('deleted',None,rid); return jsonify(ok=True,message='Record deleted.')

@app.get('/admin/users')
@signed_in
@admin_required
def admin_users():
    conn=db(); cur=conn.cursor(dictionary=True)
    cur.execute('SELECT id,name,email,role,is_active,created_at FROM users ORDER BY created_at DESC LIMIT 200')
    rows=cur.fetchall(); cur.close(); conn.close()
    return render_template('users.html',users=rows)

@app.get('/admin/enquiries')
@signed_in
@admin_required
def admin_enquiries():
    conn=db(); cur=conn.cursor(dictionary=True)
    cur.execute('SELECT id,name,contact,company,created_at,status FROM demo_enquiries ORDER BY created_at DESC LIMIT 200')
    rows=cur.fetchall(); cur.close(); conn.close()
    return render_template('enquiries.html',enquiries=rows,name=session.get('name'))

@app.post('/admin/enquiries/<int:eid>/status')
@signed_in
@admin_required
def update_enquiry_status(eid):
    if not check_csrf(): return ('Invalid session token',400)
    status=request.form.get('status','new')
    if status not in {'new','contacted','closed'}: return ('Invalid status',400)
    conn=db(); cur=conn.cursor(); cur.execute('UPDATE demo_enquiries SET status=%s WHERE id=%s',(status,eid))
    cur.close(); conn.close(); return redirect(url_for('admin_enquiries'))

@app.post('/logout')
@signed_in
def logout():
    if not check_csrf(): return ('Invalid session token',400)
    session.clear(); return redirect(url_for('login'))

@app.post('/api/demo')
def demo_enquiry():
    data=request.get_json(silent=True) or request.form
    name=str(data.get('name','')).strip(); contact=str(data.get('contact','')).strip(); company=str(data.get('company','')).strip()
    if len(name)<2 or len(name)>120 or len(contact)<5 or len(contact)>190 or len(company)>160 or not re.search(r'@|[0-9]',contact):
        return jsonify(ok=False,message='Please enter a valid name and contact detail.'),400
    conn=db(); cur=conn.cursor()
    cur.execute('INSERT INTO demo_enquiries(name,contact,company) VALUES(%s,%s,%s)',(name,contact,company or None))
    cur.close(); conn.close(); return jsonify(ok=True,message='Thanks! Your demo request has been received.'),201

@app.get('/health')
def health():
    try:
        conn=db(); conn.ping(reconnect=False,attempts=1,delay=0); conn.close()
        return jsonify(status='ok',database='connected')
    except Error: return jsonify(status='error',database='unavailable'),503

def create_admin():
    if len(sys.argv)<5:
        print('Usage: py app.py create-admin "Full Name" admin@email.com "StrongPassword"'); return
    _,_,name,email,password,*_=sys.argv
    if len(password)<12: print('Use at least 12 characters for the admin password.'); return
    init_db(); conn=db(); cur=conn.cursor()
    try:
        cur.execute('INSERT INTO users(name,email,password_hash,role) VALUES(%s,%s,%s,"admin")',
          (name,email.lower(),generate_password_hash(password)))
        print('Admin account created:',email)
    except mysql.connector.IntegrityError: print('This email already exists.')
    finally: cur.close(); conn.close()

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='create-admin': create_admin()
    else:
        try: init_db(); print('Panther TMS database ready.')
        except Error as exc: print('Database connection failed:',exc); print('Check .env and run schema.sql first.')
        app.run(host='0.0.0.0',port=int(os.getenv('PORT','5000')),debug=os.getenv('FLASK_DEBUG','false').lower()=='true')
