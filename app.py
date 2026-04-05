from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import mysql.connector
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = 'crocodile_cafe_super_secret_2026'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=30)
app.config['SESSION_PERMANENT'] = True

# MySQL Configuration
db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': '',  # Update with your MySQL password
    'database': 'coffee_shop'
}

def init_sqlite_db(conn):
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON")
    with open('schema.sql', 'r') as f:
        schema = f.read()
        statements = schema.split(';')
        for stmt in statements:
            stmt = stmt.strip()
            if stmt:
                try:
                    cursor.execute(stmt)
                except sqlite3.Error as e:
                    if "already exists" not in str(e).lower():
                        print(f"Migration error: {e}")
    conn.commit()

def get_db_connection():
    try:
        # Try MySQL
        conn = mysql.connector.connect(**db_config)
        return conn, "mysql"
    except mysql.connector.Error:
        # Fallback to SQLite
        conn = sqlite3.connect('coffee_shop.db')
        conn.row_factory = sqlite3.Row
        # Check if table exists
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='menu'")
        if not cursor.fetchone():
            init_sqlite_db(conn)
        return conn, "sqlite"

# Helper for unified cursor
def get_cursor(conn, type):
    if type == "mysql":
        return conn.cursor(dictionary=True)
    return conn.cursor()

# --- Routes ---

@app.route('/')
def index():
    category = request.args.get('category', 'All')
    search = request.args.get('search', '')
    
    conn, db_type = get_db_connection()
    cursor = get_cursor(conn, db_type)
    
    query = "SELECT * FROM menu WHERE 1=1"
    params = []
    
    if category != 'All':
        query += " AND category = ?" if db_type == "sqlite" else " AND category = %s"
        params.append(category)
    
    if search:
        query += " AND item_name LIKE ?" if db_type == "sqlite" else " AND item_name LIKE %s"
        params.append(f"%{search}%")
        
    cursor.execute(query, params)
    menu_items = cursor.fetchall()
    
    # Get categories for filter (distinct)
    cursor.execute("SELECT DISTINCT category FROM menu")
    categories = [row['category'] for row in cursor.fetchall()]
    
    cursor.close()
    conn.close()
    
    # Render index without SQLite diagnostic flash
    return render_template('index.html', menu_items=menu_items, categories=categories, current_category=category)

@app.route('/api/search')
def api_search():
    query_str = request.args.get('q', '')
    if not query_str:
        return jsonify([])
    
    conn, db_type = get_db_connection()
    cursor = get_cursor(conn, db_type)
    
    q = "SELECT id, item_name, price, image_url, category FROM menu WHERE LOWER(item_name) LIKE LOWER(?)" if db_type == "sqlite" else "SELECT id, item_name, price, image_url, category FROM menu WHERE LOWER(item_name) LIKE LOWER(%s)"
    cursor.execute(q, (f"%{query_str}%",))
    items = cursor.fetchall()
    
    results = []
    for item in items:
        # Extract filename for images
        img_url = item['image_url'].split('/')[-1] if item['image_url'] else None
        results.append({
            'id': item['id'],
            'name': item['item_name'],
            'price': float(item['price']),
            'image': img_url,
            'category': item['category']
        })
        
    cursor.close()
    conn.close()
    return jsonify(results)

# --- Admin Menu CRUD (Add/Update/Delete) ---

@app.route('/admin/menu/add', methods=['POST'])
def add_menu_item():
    if session.get('role') != 'admin': return redirect(url_for('index'))
    
    name = request.form['item_name']
    category = request.form['category']
    price = float(request.form['price'])
    stock = int(request.form['stock'])
    image_url = request.form['image_url']
    description = request.form['description']
    
    conn, db_type = get_db_connection()
    cursor = conn.cursor()
    p = "?" if db_type == "sqlite" else "%s"
    cursor.execute(f"INSERT INTO menu (item_name, category, price, stock, image_url, description) VALUES ({p}, {p}, {p}, {p}, {p}, {p})",
                   (name, category, price, stock, image_url, description))
    conn.commit()
    cursor.close()
    conn.close()
    flash('New menu item added!', 'success')
    return redirect(url_for('admin_menu'))

@app.route('/admin/menu/delete/<int:item_id>')
def delete_menu_item(item_id):
    if session.get('role') != 'admin': return redirect(url_for('index'))
    conn, db_type = get_db_connection()
    cursor = conn.cursor()
    p = "?" if db_type == "sqlite" else "%s"
    cursor.execute(f"DELETE FROM menu WHERE id = {p}", (item_id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Item deleted!', 'danger')
    return redirect(url_for('admin_menu'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        conn, db_type = get_db_connection()
        cursor = get_cursor(conn, db_type)
        q = "SELECT * FROM users WHERE email = ?" if db_type == "sqlite" else "SELECT * FROM users WHERE email = %s"
        cursor.execute(q, (email,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if user and check_password_hash(user['password'], password):
            session.permanent = True
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['role'] = user['role']
            flash('Successfully Logged In!', 'success')
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('index'))
        else:
            flash('Invalid credentials.', 'danger')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        
        conn, db_type = get_db_connection()
        cursor = conn.cursor()
        try:
            q = "INSERT INTO users (name, email, password) VALUES (?, ?, ?)" if db_type == "sqlite" else "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)"
            cursor.execute(q, (name, email, password))
            conn.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except Exception:
            flash('Email already registered!', 'danger')
        finally:
            cursor.close()
            conn.close()
            
    return render_template('register.html')

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn, db_type = get_db_connection()
    cursor = get_cursor(conn, db_type)
    
    # Get user info
    q_user = "SELECT * FROM users WHERE id = ?" if db_type == "sqlite" else "SELECT * FROM users WHERE id = %s"
    cursor.execute(q_user, (session['user_id'],))
    user = cursor.fetchone()
    
    # Get order stats
    q_orders = "SELECT COUNT(*) as count, SUM(total_amount) as total FROM orders WHERE user_id = ? AND status != 'Pending Payment'" if db_type == "sqlite" else "SELECT COUNT(*) as count, SUM(total_amount) as total FROM orders WHERE user_id = %s AND status != 'Pending Payment'"
    cursor.execute(q_orders, (session['user_id'],))
    stats = cursor.fetchone()
    
    cursor.close()
    conn.close()
    return render_template('profile.html', user=user, stats=stats)

@app.route('/logout')
def logout():
    session.clear()
    flash('Signed out successfully. See you again!', 'success')
    return redirect(url_for('index'))

# --- Cart System ---

@app.route('/add_to_cart/<int:item_id>')
def add_to_cart(item_id):
    if 'cart' not in session:
        session['cart'] = {}
    cart = session.get('cart', {})
    item_id_str = str(item_id)
    cart[item_id_str] = cart.get(item_id_str, 0) + 1
    session['cart'] = cart
    session.modified = True

    # AJAX support — return JSON if called via fetch
    if request.args.get('ajax'):
        conn, db_type = get_db_connection()
        cursor = get_cursor(conn, db_type)
        p = "?" if db_type == "sqlite" else "%s"
        cursor.execute(f"SELECT item_name FROM menu WHERE id = {p}", (item_id,))
        item = cursor.fetchone()
        cursor.close()
        conn.close()
        return jsonify({
            'cart_count': len(cart),
            'item_name': item['item_name'] if item else 'Item'
        })

    flash('Added to cart!', 'success')
    return redirect(url_for('index'))

@app.route('/cart')
def view_cart():
    if 'cart' not in session or not session['cart']:
        return render_template('cart.html', cart_items=[], total=0)
    
    conn, db_type = get_db_connection()
    cursor = get_cursor(conn, db_type)
    
    cart_items = []
    total = 0
    
    for item_id, quantity in session['cart'].items():
        q = "SELECT * FROM menu WHERE id = ?" if db_type == "sqlite" else "SELECT * FROM menu WHERE id = %s"
        cursor.execute(q, (item_id,))
        item = cursor.fetchone()
        if item:
            item = dict(item) if db_type == "sqlite" else item
            item['quantity'] = quantity
            item['subtotal'] = item['price'] * quantity
            total += item['subtotal']
            cart_items.append(item)
            
    cursor.close()
    conn.close()
    return render_template('cart.html', cart_items=cart_items, total=total)

@app.route('/update_cart/<int:item_id>', methods=['POST'])
def update_cart(item_id):
    quantity = int(request.form.get('quantity', 1))
    cart = session.get('cart', {})
    if quantity > 0: cart[str(item_id)] = quantity
    else: cart.pop(str(item_id), None)
    session['cart'] = cart
    return redirect(url_for('view_cart'))

@app.route('/remove_from_cart/<int:item_id>')
def remove_from_cart(item_id):
    cart = session.get('cart', {})
    cart.pop(str(item_id), None)
    session['cart'] = cart
    session.modified = True
    
    if request.args.get('ajax'):
        return jsonify({
            'success': True,
            'cart_count': len(cart)
        })

    flash('Removed from cart!', 'success')
    return redirect(url_for('view_cart'))

# --- Checkout & Orders ---

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'user_id' not in session:
        flash('Please login to place an order', 'warning')
        return redirect(url_for('login'))
        
    if 'cart' not in session or not session['cart']: return redirect(url_for('index'))
        
    if request.method == 'POST':
        user_id = session['user_id']
        conn, db_type = get_db_connection()
        cursor = get_cursor(conn, db_type)
        
        total_amount = 0
        for item_id, quantity in session['cart'].items():
            q = "SELECT price FROM menu WHERE id = ?" if db_type == "sqlite" else "SELECT price FROM menu WHERE id = %s"
            cursor.execute(q, (item_id,))
            item = cursor.fetchone()
            if item:
                total_amount += item['price'] * quantity
        
        # Create order in 'Pending' status
        p = "?" if db_type == "sqlite" else "%s"
        cursor.execute(f"INSERT INTO orders (user_id, total_amount, status) VALUES ({p}, {p}, 'Pending Payment')", 
                       (user_id, total_amount))
        order_id = cursor.lastrowid
        
        for item_id, quantity in session['cart'].items():
            cursor.execute(f"SELECT price FROM menu WHERE id = {p}", (item_id,))
            price = cursor.fetchone()['price']
            subtotal = price * quantity
            cursor.execute(f"INSERT INTO order_items (order_id, item_id, quantity, subtotal) VALUES ({p}, {p}, {p}, {p})",
                           (order_id, item_id, quantity, subtotal))
            
        conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for('payment_gateway', order_id=order_id))
        
    return render_template('checkout.html')

@app.route('/payment/<int:order_id>', methods=['GET', 'POST'])
def payment_gateway(order_id):
    if 'user_id' not in session: return redirect(url_for('login'))
    
    conn, db_type = get_db_connection()
    cursor = get_cursor(conn, db_type)
    p = "?" if db_type == "sqlite" else "%s"
    cursor.execute(f"SELECT * FROM orders WHERE id = {p} AND user_id = {p}", (order_id, session['user_id']))
    order = cursor.fetchone()
    
    if not order:
        cursor.close()
        conn.close()
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        method = request.form.get('payment_method', 'Card')
        cursor.execute(f"UPDATE orders SET status = 'Placed', payment_method = {p} WHERE id = {p}", (method, order_id))
        cursor.execute(f"INSERT INTO payments (order_id, method, amount) VALUES ({p}, {p}, {p})", 
                       (order_id, method, order['total_amount']))
        
        # Reduced stock
        cursor.execute(f"SELECT * FROM order_items WHERE order_id = {p}", (order_id,))
        items = cursor.fetchall()
        for itm in items:
            cursor.execute(f"UPDATE menu SET stock = stock - {p} WHERE id = {p}", (itm['quantity'], itm['item_id']))
            
        conn.commit()
        cursor.close()
        conn.close()
        session.pop('cart', None)
        flash('Payment Successful!', 'success')
        return redirect(url_for('receipt', order_id=order_id))
        
    cursor.close()
    conn.close()
    return render_template('payment.html', order=order)

@app.route('/receipt/<int:order_id>')
def receipt(order_id):
    if 'user_id' not in session: return redirect(url_for('login'))
    
    conn, db_type = get_db_connection()
    cursor = get_cursor(conn, db_type)
    p = "?" if db_type == "sqlite" else "%s"
    
    cursor.execute(f"""
        SELECT orders.*, users.name as user_name, users.email as user_email
        FROM orders 
        JOIN users ON orders.user_id = users.id 
        WHERE orders.id = {p} AND orders.user_id = {p}
    """, (order_id, session['user_id']))
    order = cursor.fetchone()
    
    if not order:
        cursor.close()
        conn.close()
        return redirect(url_for('index'))
        
    cursor.execute(f"""
        SELECT order_items.*, menu.item_name, menu.price
        FROM order_items 
        JOIN menu ON order_items.item_id = menu.id 
        WHERE order_items.order_id = {p}
    """, (order_id,))
    items = cursor.fetchall()
    
    order = dict(order) if db_type == "sqlite" else order
    # Fix date
    if isinstance(order['date'], str):
        order['date'] = datetime.strptime(order['date'], '%Y-%m-%d %H:%M:%S')
        
    cursor.close()
    conn.close()
    return render_template('receipt.html', order=order, items=items)

@app.route('/order_status')
def order_status():
    if 'user_id' not in session: return redirect(url_for('login'))
    conn, db_type = get_db_connection()
    cursor = get_cursor(conn, db_type)
    q = "SELECT * FROM orders WHERE user_id = ? ORDER BY date DESC" if db_type == "sqlite" else "SELECT * FROM orders WHERE user_id = %s ORDER BY date DESC"
    cursor.execute(q, (session['user_id'],))
    orders = cursor.fetchall()
    
    # Fix dates for SQLite
    formatted_orders = []
    for order in orders:
        order = dict(order) if db_type == "sqlite" else order
        if isinstance(order['date'], str):
            order['date'] = datetime.strptime(order['date'], '%Y-%m-%d %H:%M:%S')
        formatted_orders.append(order)
        
    cursor.close()
    conn.close()
    return render_template('status.html', orders=formatted_orders)

# --- Admin Routes ---

@app.route('/admin')
def admin_dashboard():
    if session.get('role') != 'admin': return redirect(url_for('index'))
    conn, db_type = get_db_connection()
    cursor = get_cursor(conn, db_type)
    
    # Stats
    cursor.execute("SELECT COUNT(*) as count FROM orders WHERE DATE(date) = DATE('now')" if db_type == "sqlite" else "SELECT COUNT(*) as count FROM orders WHERE DATE(date) = CURDATE()")
    today_orders = cursor.fetchone()['count']
    
    cursor.execute("SELECT SUM(total_amount) as total FROM orders WHERE DATE(date) = DATE('now')" if db_type == "sqlite" else "SELECT SUM(total_amount) as total FROM orders WHERE DATE(date) = CURDATE()")
    res = cursor.fetchone()['total']
    today_sales = res if res else 0
    
    q_cust = "SELECT COUNT(*) as total FROM users WHERE role = 'customer'"
    cursor.execute(q_cust)
    total_customers = cursor.fetchone()['total']

    cursor.execute("SELECT * FROM menu WHERE stock < 10")
    low_stock = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return render_template('admin/dashboard.html', today_orders=today_orders, today_sales=today_sales, total_customers=total_customers, low_stock=low_stock)

@app.route('/admin/menu', methods=['GET', 'POST'])
def admin_menu():
    if session.get('role') != 'admin': return redirect(url_for('index'))
    conn, db_type = get_db_connection()
    cursor = get_cursor(conn, db_type)
    cursor.execute("SELECT * FROM menu")
    items = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin/menu_manage.html', items=items)

@app.route('/admin/orders')
def admin_orders():
    if session.get('role') != 'admin': return redirect(url_for('index'))
    conn, db_type = get_db_connection()
    cursor = get_cursor(conn, db_type)
    cursor.execute("""
        SELECT orders.*, users.name as user_name 
        FROM orders 
        JOIN users ON orders.user_id = users.id 
        ORDER BY date DESC
    """)
    orders = cursor.fetchall()
    
    formatted_orders = []
    for order in orders:
        order = dict(order) if db_type == "sqlite" else order
        if isinstance(order['date'], str):
            order['date'] = datetime.strptime(order['date'], '%Y-%m-%d %H:%M:%S')
        formatted_orders.append(order)
        
    cursor.close()
    conn.close()
    return render_template('admin/orders.html', orders=formatted_orders)

@app.route('/admin/update_order/<int:order_id>', methods=['POST'])
def update_order_status(order_id):
    if session.get('role') != 'admin': return redirect(url_for('index'))
    new_status = request.form.get('status')
    conn, db_type = get_db_connection()
    cursor = conn.cursor()
    p = "?" if db_type == "sqlite" else "%s"
    cursor.execute(f"UPDATE orders SET status = {p} WHERE id = {p}", (new_status, order_id))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for('admin_orders'))

if __name__ == '__main__':
    # Use port 5001 to avoid conflicts with previous apps
    app.run(debug=True, port=5001)
