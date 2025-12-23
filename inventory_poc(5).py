import sqlite3
import csv
from datetime import datetime
from flask import Flask, render_template_string, request, redirect, url_for, send_file
from io import StringIO, BytesIO

app = Flask(__name__)

# データベース初期化
def init_db():
    conn = sqlite3.connect('inventory.db')
    c = conn.cursor()
    
    # 獣医師マスター
    c.execute('''CREATE TABLE IF NOT EXISTS veterinarians (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL
    )''')
    
    # 薬品・消耗品マスター
    c.execute('''CREATE TABLE IF NOT EXISTS items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        type TEXT NOT NULL,
        unit TEXT NOT NULL
    )''')
    
    # 入庫履歴
    c.execute('''CREATE TABLE IF NOT EXISTS inbound (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        datetime TEXT NOT NULL,
        item_id INTEGER NOT NULL,
        quantity REAL NOT NULL,
        FOREIGN KEY (item_id) REFERENCES items(id)
    )''')
    
    # 出庫履歴
    c.execute('''CREATE TABLE IF NOT EXISTS outbound (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        datetime TEXT NOT NULL,
        vet_id INTEGER NOT NULL,
        item_id INTEGER NOT NULL,
        quantity REAL NOT NULL,
        FOREIGN KEY (vet_id) REFERENCES veterinarians(id),
        FOREIGN KEY (item_id) REFERENCES items(id)
    )''')
    
    conn.commit()
    conn.close()

# トップページ
@app.route('/')
def index():
    return render_template_string(INDEX_TEMPLATE)

# 獣医師マスター一覧・登録
@app.route('/veterinarians', methods=['GET', 'POST'])
def veterinarians():
    conn = sqlite3.connect('inventory.db')
    c = conn.cursor()
    
    if request.method == 'POST':
        vet_id = request.form['id']
        name = request.form['name']
        
        # IDの検証（5桁以下の整数）
        try:
            vet_id = int(vet_id)
            if vet_id < 1 or vet_id > 99999:
                conn.close()
                return "エラー: 獣医師コードは1〜99999の範囲で入力してください", 400
        except ValueError:
            conn.close()
            return "エラー: 獣医師コードは整数で入力してください", 400
        
        c.execute('INSERT INTO veterinarians (id, name) VALUES (?, ?)', (vet_id, name))
        conn.commit()
        conn.close()
        return redirect(url_for('veterinarians'))
    
    c.execute('SELECT * FROM veterinarians ORDER BY id')
    vets = c.fetchall()
    conn.close()
    
    return render_template_string(VETERINARIANS_TEMPLATE, vets=vets)

# 獣医師マスター編集
@app.route('/veterinarians/edit/<int:vet_id>', methods=['GET', 'POST'])
def edit_veterinarian(vet_id):
    conn = sqlite3.connect('inventory.db')
    c = conn.cursor()
    
    if request.method == 'POST':
        name = request.form['name']
        c.execute('UPDATE veterinarians SET name = ? WHERE id = ?', (name, vet_id))
        conn.commit()
        conn.close()
        return redirect(url_for('veterinarians'))
    
    c.execute('SELECT * FROM veterinarians WHERE id = ?', (vet_id,))
    vet = c.fetchone()
    conn.close()
    
    if not vet:
        return "獣医師が見つかりません", 404
    
    return render_template_string(EDIT_VETERINARIAN_TEMPLATE, vet=vet)

# 薬品・消耗品マスター一覧・登録
@app.route('/items', methods=['GET', 'POST'])
def items():
    conn = sqlite3.connect('inventory.db')
    c = conn.cursor()
    
    if request.method == 'POST':
        item_id = request.form['id']
        name = request.form['name']
        item_type = request.form['type']
        unit = request.form['unit']
        
        # IDの検証（5桁以下の整数）
        try:
            item_id = int(item_id)
            if item_id < 1 or item_id > 99999:
                conn.close()
                return "エラー: 薬品コードは1〜99999の範囲で入力してください", 400
        except ValueError:
            conn.close()
            return "エラー: 薬品コードは整数で入力してください", 400
        
        c.execute('INSERT INTO items (id, name, type, unit) VALUES (?, ?, ?, ?)', 
                  (item_id, name, item_type, unit))
        conn.commit()
        conn.close()
        return redirect(url_for('items'))
    
    c.execute('SELECT * FROM items ORDER BY id')
    items_list = c.fetchall()
    conn.close()
    
    return render_template_string(ITEMS_TEMPLATE, items=items_list)

# 薬品・消耗品マスター編集
@app.route('/items/edit/<int:item_id>', methods=['GET', 'POST'])
def edit_item(item_id):
    conn = sqlite3.connect('inventory.db')
    c = conn.cursor()
    
    if request.method == 'POST':
        name = request.form['name']
        item_type = request.form['type']
        unit = request.form['unit']
        c.execute('UPDATE items SET name = ?, type = ?, unit = ? WHERE id = ?', 
                  (name, item_type, unit, item_id))
        conn.commit()
        conn.close()
        return redirect(url_for('items'))
    
    c.execute('SELECT * FROM items WHERE id = ?', (item_id,))
    item = c.fetchone()
    conn.close()
    
    if not item:
        return "薬品・消耗品が見つかりません", 404
    
    return render_template_string(EDIT_ITEM_TEMPLATE, item=item)

# 入庫入力
@app.route('/inbound', methods=['GET', 'POST'])
def inbound():
    conn = sqlite3.connect('inventory.db')
    c = conn.cursor()
    
    if request.method == 'POST':
        item_id = request.form['item_id']
        quantity = request.form['quantity']
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        c.execute('INSERT INTO inbound (datetime, item_id, quantity) VALUES (?, ?, ?)',
                  (now, item_id, quantity))
        conn.commit()
        conn.close()
        return redirect(url_for('history'))
    
    c.execute('SELECT * FROM items ORDER BY name')
    items_list = c.fetchall()
    conn.close()
    
    return render_template_string(INBOUND_TEMPLATE, items=items_list)

# 出庫入力
@app.route('/outbound', methods=['GET', 'POST'])
def outbound():
    conn = sqlite3.connect('inventory.db')
    c = conn.cursor()
    
    if request.method == 'POST':
        vet_id = request.form['vet_id']
        item_id = request.form['item_id']
        quantity = request.form['quantity']
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        c.execute('INSERT INTO outbound (datetime, vet_id, item_id, quantity) VALUES (?, ?, ?, ?)',
                  (now, vet_id, item_id, quantity))
        conn.commit()
        conn.close()
        return redirect(url_for('history'))
    
    c.execute('SELECT * FROM veterinarians ORDER BY name')
    vets = c.fetchall()
    c.execute('SELECT * FROM items ORDER BY name')
    items_list = c.fetchall()
    conn.close()
    
    return render_template_string(OUTBOUND_TEMPLATE, vets=vets, items=items_list)

# 履歴表示
@app.route('/history')
def history():
    conn = sqlite3.connect('inventory.db')
    c = conn.cursor()
    
    # 入庫履歴
    c.execute('''SELECT i.datetime, it.name, i.quantity, it.unit
                 FROM inbound i
                 JOIN items it ON i.item_id = it.id
                 ORDER BY i.datetime DESC''')
    inbound_list = c.fetchall()
    
    # 出庫履歴
    c.execute('''SELECT o.datetime, v.name, it.name, o.quantity, it.unit
                 FROM outbound o
                 JOIN veterinarians v ON o.vet_id = v.id
                 JOIN items it ON o.item_id = it.id
                 ORDER BY o.datetime DESC''')
    outbound_list = c.fetchall()
    
    conn.close()
    
    return render_template_string(HISTORY_TEMPLATE, 
                                   inbound=inbound_list, 
                                   outbound=outbound_list)

# 入庫履歴CSV出力
@app.route('/export/inbound')
def export_inbound():
    conn = sqlite3.connect('inventory.db')
    c = conn.cursor()
    
    c.execute('''SELECT i.datetime, it.name, it.type, i.quantity, it.unit
                 FROM inbound i
                 JOIN items it ON i.item_id = it.id
                 ORDER BY i.datetime''')
    rows = c.fetchall()
    conn.close()
    
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(['日時', '品名', '種別', '数量', '単位'])
    writer.writerows(rows)
    
    mem = BytesIO()
    mem.write(output.getvalue().encode('utf-8-sig'))
    mem.seek(0)
    
    return send_file(mem, mimetype='text/csv', 
                     as_attachment=True, 
                     download_name=f'inbound_{datetime.now().strftime("%Y%m%d")}.csv')

# 出庫履歴CSV出力
@app.route('/export/outbound')
def export_outbound():
    conn = sqlite3.connect('inventory.db')
    c = conn.cursor()
    
    c.execute('''SELECT o.datetime, v.name, it.name, it.type, o.quantity, it.unit
                 FROM outbound o
                 JOIN veterinarians v ON o.vet_id = v.id
                 JOIN items it ON o.item_id = it.id
                 ORDER BY o.datetime''')
    rows = c.fetchall()
    conn.close()
    
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(['日時', '獣医師', '品名', '種別', '数量', '単位'])
    writer.writerows(rows)
    
    mem = BytesIO()
    mem.write(output.getvalue().encode('utf-8-sig'))
    mem.seek(0)
    
    return send_file(mem, mimetype='text/csv', 
                     as_attachment=True, 
                     download_name=f'outbound_{datetime.now().strftime("%Y%m%d")}.csv')

# HTMLテンプレート
INDEX_TEMPLATE = '''
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <title>在庫管理PoC</title>
    <style>
        body { font-family: sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }
        h1 { color: #333; }
        .menu { list-style: none; padding: 0; }
        .menu li { margin: 10px 0; }
        .menu a { display: block; padding: 15px; background: #007bff; color: white; text-decoration: none; border-radius: 5px; }
        .menu a:hover { background: #0056b3; }
    </style>
</head>
<body>
    <h1>家畜診療所 在庫管理システム（PoC）</h1>
    <ul class="menu">
        <li><a href="/veterinarians">獣医師マスター管理</a></li>
        <li><a href="/items">薬品・消耗品マスター管理</a></li>
        <li><a href="/inbound">入庫入力</a></li>
        <li><a href="/outbound">出庫入力</a></li>
        <li><a href="/history">入出庫履歴表示</a></li>
    </ul>
</body>
</html>
'''

VETERINARIANS_TEMPLATE = '''
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <title>獣医師マスター</title>
    <style>
        body { font-family: sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }
        table { width: 100%; border-collapse: collapse; margin: 20px 0; }
        th, td { border: 1px solid #ddd; padding: 10px; text-align: left; }
        th { background: #f4f4f4; }
        form { margin: 20px 0; padding: 20px; background: #f9f9f9; border-radius: 5px; }
        input[type="text"], input[type="number"] { width: 300px; padding: 8px; margin: 5px 0; }
        button { padding: 10px 20px; background: #28a745; color: white; border: none; border-radius: 5px; cursor: pointer; }
        button:hover { background: #218838; }
        .back { margin: 20px 0; }
        .back a { color: #007bff; text-decoration: none; }
        .edit-btn { padding: 5px 10px; background: #ffc107; color: black; text-decoration: none; border-radius: 3px; font-size: 14px; }
        .edit-btn:hover { background: #e0a800; }
    </style>
</head>
<body>
    <h1>獣医師マスター</h1>
    <div class="back"><a href="/">← トップに戻る</a></div>
    
    <h2>登録</h2>
    <form method="POST">
        <label>獣医師コード（1〜99999）: <input type="number" name="id" min="1" max="99999" required></label><br>
        <label>氏名: <input type="text" name="name" required></label><br>
        <button type="submit">登録</button>
    </form>
    
    <h2>一覧</h2>
    <table>
        <thead>
            <tr><th>獣医師コード</th><th>氏名</th><th>操作</th></tr>
        </thead>
        <tbody>
            {% for vet in vets %}
            <tr>
                <td>{{ vet[0] }}</td>
                <td>{{ vet[1] }}</td>
                <td><a href="/veterinarians/edit/{{ vet[0] }}" class="edit-btn">編集</a></td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</body>
</html>
'''

EDIT_VETERINARIAN_TEMPLATE = '''
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <title>獣医師編集</title>
    <style>
        body { font-family: sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }
        form { margin: 20px 0; padding: 20px; background: #f9f9f9; border-radius: 5px; }
        input[type="text"] { width: 300px; padding: 8px; margin: 5px 0; }
        button { padding: 10px 20px; background: #007bff; color: white; border: none; border-radius: 5px; cursor: pointer; margin-right: 10px; }
        button:hover { background: #0056b3; }
        .back { margin: 20px 0; }
        .back a { color: #007bff; text-decoration: none; }
        .info { background: #e9ecef; padding: 10px; border-radius: 5px; margin: 10px 0; }
    </style>
</head>
<body>
    <h1>獣医師編集</h1>
    <div class="back"><a href="/veterinarians">← 獣医師マスター一覧に戻る</a></div>
    
    <div class="info">
        <strong>獣医師コード:</strong> {{ vet[0] }}（変更不可）
    </div>
    
    <form method="POST">
        <label>氏名: <input type="text" name="name" value="{{ vet[1] }}" required></label><br>
        <button type="submit">更新</button>
        <button type="button" onclick="location.href='/veterinarians'">キャンセル</button>
    </form>
</body>
</html>
'''

ITEMS_TEMPLATE = '''
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <title>薬品・消耗品マスター</title>
    <style>
        body { font-family: sans-serif; max-width: 900px; margin: 50px auto; padding: 20px; }
        table { width: 100%; border-collapse: collapse; margin: 20px 0; }
        th, td { border: 1px solid #ddd; padding: 10px; text-align: left; }
        th { background: #f4f4f4; }
        form { margin: 20px 0; padding: 20px; background: #f9f9f9; border-radius: 5px; }
        input, select { padding: 8px; margin: 5px; }
        button { padding: 10px 20px; background: #28a745; color: white; border: none; border-radius: 5px; cursor: pointer; }
        button:hover { background: #218838; }
        .back { margin: 20px 0; }
        .back a { color: #007bff; text-decoration: none; }
        .edit-btn { padding: 5px 10px; background: #ffc107; color: black; text-decoration: none; border-radius: 3px; font-size: 14px; }
        .edit-btn:hover { background: #e0a800; }
    </style>
</head>
<body>
    <h1>薬品・消耗品マスター</h1>
    <div class="back"><a href="/">← トップに戻る</a></div>
    
    <h2>登録</h2>
    <form method="POST">
        <label>薬品コード（1〜99999）: <input type="number" name="id" min="1" max="99999" required></label><br>
        <label>品名: <input type="text" name="name" required></label><br>
        <label>種別: 
            <select name="type" required>
                <option value="薬品">薬品</option>
                <option value="消耗品">消耗品</option>
            </select>
        </label><br>
        <label>単位: <input type="text" name="unit" required placeholder="例: 本, ml, 個"></label><br>
        <button type="submit">登録</button>
    </form>
    
    <h2>一覧</h2>
    <table>
        <thead>
            <tr><th>薬品コード</th><th>品名</th><th>種別</th><th>単位</th><th>操作</th></tr>
        </thead>
        <tbody>
            {% for item in items %}
            <tr>
                <td>{{ item[0] }}</td>
                <td>{{ item[1] }}</td>
                <td>{{ item[2] }}</td>
                <td>{{ item[3] }}</td>
                <td><a href="/items/edit/{{ item[0] }}" class="edit-btn">編集</a></td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</body>
</html>
'''

EDIT_ITEM_TEMPLATE = '''
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <title>薬品・消耗品編集</title>
    <style>
        body { font-family: sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }
        form { margin: 20px 0; padding: 20px; background: #f9f9f9; border-radius: 5px; }
        input[type="text"], select { width: 300px; padding: 8px; margin: 5px 0; }
        button { padding: 10px 20px; background: #007bff; color: white; border: none; border-radius: 5px; cursor: pointer; margin-right: 10px; }
        button:hover { background: #0056b3; }
        .back { margin: 20px 0; }
        .back a { color: #007bff; text-decoration: none; }
        .info { background: #e9ecef; padding: 10px; border-radius: 5px; margin: 10px 0; }
    </style>
</head>
<body>
    <h1>薬品・消耗品編集</h1>
    <div class="back"><a href="/items">← 薬品・消耗品マスター一覧に戻る</a></div>
    
    <div class="info">
        <strong>薬品コード:</strong> {{ item[0] }}（変更不可）
    </div>
    
    <form method="POST">
        <label>品名: <input type="text" name="name" value="{{ item[1] }}" required></label><br>
        <label>種別: 
            <select name="type" required>
                <option value="薬品" {% if item[2] == '薬品' %}selected{% endif %}>薬品</option>
                <option value="消耗品" {% if item[2] == '消耗品' %}selected{% endif %}>消耗品</option>
            </select>
        </label><br>
        <label>単位: <input type="text" name="unit" value="{{ item[3] }}" required></label><br>
        <button type="submit">更新</button>
        <button type="button" onclick="location.href='/items'">キャンセル</button>
    </form>
</body>
</html>
'''

INBOUND_TEMPLATE = '''
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <title>入庫入力</title>
    <style>
        body { font-family: sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }
        form { padding: 20px; background: #f9f9f9; border-radius: 5px; }
        label { display: block; margin: 15px 0 5px; }
        select, input { width: 100%; padding: 8px; box-sizing: border-box; }
        button { margin-top: 20px; padding: 10px 20px; background: #007bff; color: white; border: none; border-radius: 5px; cursor: pointer; }
        button:hover { background: #0056b3; }
        .back { margin: 20px 0; }
        .back a { color: #007bff; text-decoration: none; }
    </style>
</head>
<body>
    <h1>入庫入力</h1>
    <div class="back"><a href="/">← トップに戻る</a></div>
    
    <form method="POST">
        <label>薬品・消耗品:
            <select name="item_id" required>
                <option value="">選択してください</option>
                {% for item in items %}
                <option value="{{ item[0] }}">{{ item[1] }} ({{ item[2] }}) [{{ item[3] }}]</option>
                {% endfor %}
            </select>
        </label>
        
        <label>数量:
            <input type="number" name="quantity" step="0.01" required>
        </label>
        
        <button type="submit">入庫登録</button>
    </form>
</body>
</html>
'''

OUTBOUND_TEMPLATE = '''
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <title>出庫入力</title>
    <style>
        body { font-family: sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }
        form { padding: 20px; background: #f9f9f9; border-radius: 5px; }
        label { display: block; margin: 15px 0 5px; }
        select, input { width: 100%; padding: 8px; box-sizing: border-box; }
        button { margin-top: 20px; padding: 10px 20px; background: #007bff; color: white; border: none; border-radius: 5px; cursor: pointer; }
        button:hover { background: #0056b3; }
        .back { margin: 20px 0; }
        .back a { color: #007bff; text-decoration: none; }
    </style>
</head>
<body>
    <h1>出庫入力</h1>
    <div class="back"><a href="/">← トップに戻る</a></div>
    
    <form method="POST">
        <label>獣医師:
            <select name="vet_id" required>
                <option value="">選択してください</option>
                {% for vet in vets %}
                <option value="{{ vet[0] }}">{{ vet[1] }}</option>
                {% endfor %}
            </select>
        </label>
        
        <label>薬品・消耗品:
            <select name="item_id" required>
                <option value="">選択してください</option>
                {% for item in items %}
                <option value="{{ item[0] }}">{{ item[1] }} ({{ item[2] }}) [{{ item[3] }}]</option>
                {% endfor %}
            </select>
        </label>
        
        <label>数量:
            <input type="number" name="quantity" step="0.01" required>
        </label>
        
        <button type="submit">出庫登録</button>
    </form>
</body>
</html>
'''

HISTORY_TEMPLATE = '''
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <title>入出庫履歴</title>
    <style>
        body { font-family: sans-serif; max-width: 1000px; margin: 50px auto; padding: 20px; }
        table { width: 100%; border-collapse: collapse; margin: 20px 0; }
        th, td { border: 1px solid #ddd; padding: 10px; text-align: left; }
        th { background: #f4f4f4; }
        .export { margin: 10px 0; }
        .export a { padding: 10px 15px; background: #28a745; color: white; text-decoration: none; border-radius: 5px; display: inline-block; }
        .export a:hover { background: #218838; }
        .back { margin: 20px 0; }
        .back a { color: #007bff; text-decoration: none; }
    </style>
</head>
<body>
    <h1>入出庫履歴</h1>
    <div class="back"><a href="/">← トップに戻る</a></div>
    
    <h2>入庫履歴</h2>
    <div class="export"><a href="/export/inbound">CSV出力</a></div>
    <table>
        <thead>
            <tr><th>日時</th><th>品名</th><th>数量</th><th>単位</th></tr>
        </thead>
        <tbody>
            {% for record in inbound %}
            <tr><td>{{ record[0] }}</td><td>{{ record[1] }}</td><td>{{ record[2] }}</td><td>{{ record[3] }}</td></tr>
            {% endfor %}
        </tbody>
    </table>
    
    <h2>出庫履歴</h2>
    <div class="export"><a href="/export/outbound">CSV出力</a></div>
    <table>
        <thead>
            <tr><th>日時</th><th>獣医師</th><th>品名</th><th>数量</th><th>単位</th></tr>
        </thead>
        <tbody>
            {% for record in outbound %}
            <tr><td>{{ record[0] }}</td><td>{{ record[1] }}</td><td>{{ record[2] }}</td><td>{{ record[3] }}</td><td>{{ record[4] }}</td></tr>
            {% endfor %}
        </tbody>
    </table>
</body>
</html>
'''

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)