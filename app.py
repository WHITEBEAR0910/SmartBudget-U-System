"""SmartBudget U: local-only educational SQLite expense tracking demo.

Run: python -m pip install -r requirements.txt && python app.py
"""
from __future__ import annotations

import calendar
import os
import sqlite3
from datetime import date, datetime
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
from flask import Flask, abort, flash, redirect, render_template, request, url_for

BASE = Path(__file__).resolve().parent
DB = BASE / 'SmartBudget.db'
app = Flask(__name__)
app.secret_key = os.environ.get('SMARTBUDGET_SECRET', os.urandom(32))


@contextmanager
def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys = ON')
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def current_user(db):
    user = db.execute("SELECT user_id, username FROM Users WHERE username='test001'").fetchone()
    if not user:
        user = db.execute('SELECT user_id, username FROM Users ORDER BY user_id LIMIT 1').fetchone()
    if user is None:
        raise RuntimeError('No demo user in database. Please restore the included SmartBudget.db.')
    return user


def month_value(raw):
    try:
        datetime.strptime(raw, '%Y-%m')
        if len(raw) != 7:
            raise ValueError()
        return raw
    except (ValueError, TypeError):
        return date.today().strftime('%Y-%m')


def valid_date(raw):
    try:
        return date.fromisoformat(raw).isoformat()
    except (ValueError, TypeError):
        raise ValueError('日期格式不正確。')


def positive_amount(raw, allow_zero=False):
    try:
        result = int(raw)
    except (ValueError, TypeError):
        raise ValueError('金額必須是整數（新臺幣元）。')
    if result < 0 or (result == 0 and not allow_zero) or result > 100000000:
        raise ValueError('請輸入有效金額（最多一億元）。')
    return result


def month_data(db, uid, month):
    entries = db.execute('''
       SELECT t.transaction_id, t.category_id, t.amount, t.date, t.note,
              c.category_name, c.type
       FROM Transactions t JOIN Categories c ON c.category_id=t.category_id
       WHERE t.user_id=? AND substr(t.date,1,7)=?
       ORDER BY t.date DESC,t.transaction_id DESC
    ''', (uid, month)).fetchall()
    incomes = sum(t['amount'] for t in entries if t['type']=='收入')
    expenses = sum(t['amount'] for t in entries if t['type']=='支出')
    categories = db.execute('SELECT category_id,category_name,type FROM Categories ORDER BY category_id').fetchall()
    category_totals = []
    for c in categories:
        if c['type'] != '支出':
            continue
        total = sum(t['amount'] for t in entries if t['category_id']==c['category_id'])
        if total:
            category_totals.append({'name':c['category_name'], 'amount':total, 'percent':round(total*100/expenses,1) if expenses else 0})
    category_totals.sort(key=lambda v:v['amount'],reverse=True)
    budgets = db.execute('''SELECT b.budget_id,b.category_id,b.limit_amount,c.category_name
       FROM Budgets b JOIN Categories c ON c.category_id=b.category_id
       WHERE b.user_id=? AND b.month=? AND c.type='支出'
       ORDER BY c.category_id''',(uid,month)).fetchall()
    budget_list=[]
    for b in budgets:
        spent = sum(t['amount'] for t in entries if t['type']=='支出' and t['category_id']==b['category_id'])
        limit=b['limit_amount']
        ratio=round(spent*100/limit,1) if limit else None
        status='zero' if not limit else 'red' if spent>=limit else 'yellow' if spent>=limit*.8 else 'green'
        budget_list.append({'id':b['budget_id'],'name':b['category_name'],'limit':limit,'spent':spent,'remaining':limit-spent,'ratio':ratio,'status':status})
    return entries,incomes,expenses,category_totals,budget_list,categories




def shift_month(month, delta):
    year, mon = map(int, month.split('-'))
    n = year * 12 + mon - 1 + delta
    return f'{n // 12:04d}-{n % 12 + 1:02d}'


def analytics_data(db, uid, view, month, requested_year, start_input, end_input):
    # Query only the demo user's expense entries.
    year = str(requested_year or month[:4])
    if not (year.isdigit() and len(year) == 4 and 2000 <= int(year) <= 2100):
        year = month[:4]
    if view == 'year':
        start, end = f'{year}-01-01', f'{year}-12-31'
        label = f'{year} 年'
    elif view == 'range':
        try:
            start = date.fromisoformat(start_input).isoformat()
            end = date.fromisoformat(end_input).isoformat()
            if end < start or (date.fromisoformat(end)-date.fromisoformat(start)).days > 3660:
                raise ValueError()
        except (TypeError, ValueError):
            view = 'month'
    if view == 'month':
        y, m = map(int, month.split('-'))
        start, end = f'{month}-01', f'{month}-{calendar.monthrange(y,m)[1]:02d}'
        label = f'{y} 年 {m} 月'
    elif view == 'range':
        label = f'{start} ～ {end}'
    totals = db.execute('''
        SELECT c.category_id, c.category_name, SUM(t.amount) AS amount, COUNT(*) AS count
        FROM Transactions t JOIN Categories c ON c.category_id = t.category_id
        WHERE t.user_id = ? AND c.type = '支出' AND t.date >= ? AND t.date <= ?
        GROUP BY c.category_id, c.category_name ORDER BY amount DESC, c.category_id
    ''', (uid,start,end)).fetchall()
    grand = sum(x['amount'] for x in totals)
    categories = [{'name':r['category_name'],'amount':r['amount'],'count':r['count'],
                   'percent':round(r['amount'] * 100 / grand,1) if grand else 0} for r in totals]
    colors=['#4778e8','#f66d85','#ffa943','#27c5c0','#94a0f1','#8dbe52','#b684d8','#f1c558']
    stops=[]
    total_so_far = 0
    for idx, r in enumerate(categories):
        end_pct = total_so_far + (r['amount'] * 100 / grand if grand else 0)
        stops.append(f'{colors[idx % len(colors)]} {total_so_far:.3f}% {end_pct:.3f}%')
        total_so_far = end_pct
    donut = 'conic-gradient('+', '.join(stops)+')' if stops else 'conic-gradient(#e3eafa 0% 100%)'
    by_month = db.execute('''
        SELECT substr(t.date, 1, 7) AS ym, SUM(t.amount) AS amount
        FROM Transactions t JOIN Categories c ON c.category_id=t.category_id
        WHERE t.user_id=? AND c.type='支出' AND t.date BETWEEN ? AND ?
        GROUP BY ym ORDER BY ym
    ''',(uid,start,end)).fetchall()
    peak=max((r['amount'] for r in by_month), default=0)
    monthly=[{'month':r['ym'], 'amount':r['amount'],
              'height': round(r['amount']*100/peak,1) if peak else 0} for r in by_month]
    return {'view':view,'year':year,'start':start,'end':end,'label':label,
            'total':grand,'categories':categories,'donut':donut,'colors':colors,
            'months':monthly,'count':sum(x['count'] for x in categories)}

@app.get('/')
def home():
    month=month_value(request.args.get('month') or date.today().strftime('%Y-%m'))
    with connect() as db:
        user=current_user(db)
        entries,incomes,expenses,totals,budgets,categories=month_data(db,user['user_id'],month)
    colors=['#6366f1','#14b8a6','#f59e0b','#f472b6','#64748b','#38bdf8']
    acc=0
    pieces=[]
    for i,c in enumerate(totals):
        to=acc+(c['amount']/expenses*100 if expenses else 0)
        pieces.append(f'{colors[i%len(colors)]} {acc:.3f}% {to:.3f}%')
        acc=to
    donut='conic-gradient('+', '.join(pieces)+')' if pieces else 'conic-gradient(#e2e8f0 0% 100%)'
    with connect() as db:
        analysis = analytics_data(db,user['user_id'],request.args.get('view','month'),month,
                                  request.args.get('year'),request.args.get('start'),request.args.get('end'))
    prev_month = shift_month(month,-1)
    next_month = shift_month(month,1)
    return render_template('index.html', month=month, user=user,entries=entries,incomes=incomes,expenses=expenses,
                           totals=totals,budgets=budgets,categories=categories,donut=donut,colors=colors,
                           today=date.today().isoformat(), analysis=analysis, prev_month=prev_month, next_month=next_month)


@app.post('/transactions/add')
def add_transaction():
    month=month_value(request.form.get('return_month'))
    try:
        amount=positive_amount(request.form.get('amount'))
        txn_date=valid_date(request.form.get('date'))
        category_id=int(request.form.get('category_id'))
        note=(request.form.get('note') or '').strip()[:120]
        with connect() as db:
            uid=current_user(db)['user_id']
            if not db.execute('SELECT 1 FROM Categories WHERE category_id=?',(category_id,)).fetchone():
                raise ValueError('請選擇有效分類。')
            db.execute('INSERT INTO Transactions (user_id,category_id,amount,date,note) VALUES (?,?,?,?,?)',
                       (uid,category_id,amount,txn_date,note))
        flash('已成功新增一筆收支紀錄。','success')
    except (ValueError,sqlite3.Error) as e:
        flash(f'新增失敗：{e}','error')
    return redirect(url_for('home',month=month)+'#transactions')


@app.post('/transactions/<int:transaction_id>/delete')
def delete_transaction(transaction_id):
    month=month_value(request.form.get('return_month'))
    with connect() as db:
        uid=current_user(db)['user_id']
        db.execute('DELETE FROM Transactions WHERE transaction_id=? AND user_id=?',(transaction_id,uid))
    flash('已刪除交易紀錄。','success')
    return redirect(url_for('home',month=month)+'#transactions')


@app.post('/transactions/<int:transaction_id>/edit')
def edit_transaction(transaction_id):
    month=month_value(request.form.get('return_month'))
    try:
        amount=positive_amount(request.form.get('amount'))
        txn_date=valid_date(request.form.get('date'))
        category_id=int(request.form.get('category_id'))
        note=(request.form.get('note') or '').strip()[:120]
        with connect() as db:
            uid=current_user(db)['user_id']
            if not db.execute('SELECT 1 FROM Categories WHERE category_id=?',(category_id,)).fetchone():
                raise ValueError('請選擇有效分類。')
            cur=db.execute('''UPDATE Transactions SET category_id=?,amount=?,date=?,note=?
                              WHERE transaction_id=? AND user_id=?''',
                           (category_id,amount,txn_date,note,transaction_id,uid))
            if cur.rowcount == 0:
                abort(404)
        flash('已更新交易紀錄。','success')
    except (ValueError,sqlite3.Error) as e:
        flash(f'修改失敗：{e}','error')
    return redirect(url_for('home',month=month)+'#transactions')


@app.post('/budgets/save')
def save_budget():
    month=month_value(request.form.get('month'))
    try:
        category_id=int(request.form.get('category_id'))
        limit=positive_amount(request.form.get('limit_amount'),allow_zero=True)
        with connect() as db:
            uid=current_user(db)['user_id']
            if not db.execute("SELECT 1 FROM Categories WHERE category_id=? AND type='支出'",(category_id,)).fetchone():
                raise ValueError('預算只能設定支出分類。')
            db.execute('''INSERT INTO Budgets (user_id,category_id,month,limit_amount)
                VALUES (?,?,?,?) ON CONFLICT(user_id,category_id,month)
                DO UPDATE SET limit_amount=excluded.limit_amount''',(uid,category_id,month,limit))
        flash('每月分類預算已儲存。','success')
    except (ValueError,sqlite3.Error) as e:
        flash(f'預算儲存失敗：{e}','error')
    return redirect(url_for('home',month=month)+'#budgets')


@app.get('/health')
def health():
    with connect() as db:
        check=db.execute('PRAGMA integrity_check').fetchone()[0]
    return {'ok':check=='ok','database':DB.name}


def initialize():
    if DB.exists():
        return
    import tempfile
    with tempfile.TemporaryDirectory(dir=BASE) as folder:
        target = Path(folder) / DB.name
        db = sqlite3.connect(target)
        try:
            db.executescript((BASE / 'schema.sql').read_text(encoding='utf-8'))
            db.execute("INSERT INTO Users VALUES(1,'本機使用者','disabled')")
            for i, name in enumerate(['餐飲','交通','娛樂','日用品','生活費'], 1):
                db.execute('INSERT INTO Categories VALUES(?,?,?)',(i,name,'收入' if i==5 else '支出'))
            db.commit()
        finally:
            db.close()
        if not DB.exists():
            target.rename(DB)


if __name__ == '__main__':
    from werkzeug.serving import make_server
    import socket, threading, webbrowser
    from http.client import HTTPConnection
    host = '127.0.0.1'
    print('Checking SQLite...')
    initialize()
    with socket.socket() as probe:
        try:
            probe.bind((host,5000))
            port = 5000
        except OSError:
            port = 0
            print('Port 5000 unavailable. Selecting another port.')
    with make_server(host,port,app,threaded=True) as server:
        port = server.server_port
        url = f'http://{host}:{port}/'
        def launch():
            try:
                for path in ('/', '/static/style.css'):
                    conn = HTTPConnection(host, port, timeout=10)
                    try:
                        conn.request('GET',path)
                        response = conn.getresponse()
                        if response.status != 200 or not response.read():
                            raise RuntimeError(f'{path} HTTP {response.status}')
                    finally:
                        conn.close()
            except Exception as exc:
                print('Page check failed:',exc)
                server.shutdown()
                return
            print('READY:',url,flush=True)
            print('Keep this window open. Paste the READY URL in Chrome if needed.')
            try:
                if os.name == 'nt':
                    os.startfile(url)
                else:
                    webbrowser.open(url)
            except Exception:
                print('Open manually:',url)
        threading.Thread(target=launch,daemon=True).start()
        server.serve_forever()
        raise SystemExit(1)
