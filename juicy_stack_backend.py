from flask import Flask, jsonify, request, session
from flask_cors import CORS
from datetime import timedelta, datetime
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'juicy_stack_secret_key_2024'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)

CORS(app, supports_credentials=True)

# Database configuration
DATABASE = 'juicy_stack.db'

def init_db():
    """Initialize SQLite database with required tables"""
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    
    # Create cart table
    c.execute('''CREATE TABLE IF NOT EXISTS cart (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_id TEXT NOT NULL,
        qty INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Create orders table
    c.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        total REAL NOT NULL,
        payment_method TEXT NOT NULL,
        status TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Create order items table
    c.execute('''CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        item_id TEXT NOT NULL,
        qty INTEGER NOT NULL,
        price REAL NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(id)
    )''')
    
    conn.commit()
    conn.close()

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# Menu items data
MENU_ITEMS = [
    {"id": "veg-burger", "name": "Classic Veggie Burger", "price": 199, "img": "https://i.pinimg.com/1200x/95/ae/be/95aebe4f4f23854beb99bab1d64a4ee5.jpg", "desc": "Juicy patty"},
    {"id": "cheese-burger", "name": "Cheese Burger", "price": 229, "img": "https://i.pinimg.com/736x/8b/36/9f/8b369fefca44952ef36cc09f830c00e7.jpg", "desc": "Cheesy delight"},
    {"id": "chicken-burger", "name": "Chicken Burger", "price": 249, "img": "https://i.pinimg.com/736x/b9/4e/bd/b94ebd5dc27f53dc41df3b676bd65285.jpg", "desc": "Spicy grilled chicken"},
    {"id": "mango-chiller", "name": "Mango Chiller", "price": 99, "img": "https://i.pinimg.com/1200x/78/4e/4b/784e4b5150a434e91b5cb3e9de41a32a.jpg", "desc": "Refreshing mango drink"},
    {"id": "strawberry-chiller", "name": "Strawberry Chiller", "price": 109, "img": "https://i.pinimg.com/1200x/96/df/b5/96dfb5c3aefa0581c44b0360cba581ad.jpg", "desc": "Fresh strawberry flavor"},
    {"id": "cola", "name": "Cold Cola", "price": 49, "img": "https://i.pinimg.com/1200x/81/28/7a/81287a615d02631a898e869977759f50.jpg", "desc": "Chilled soft drink"},
    {"id": "coffee", "name": "Hot Coffee", "price": 79, "img": "https://i.pinimg.com/1200x/f1/4e/70/f14e7007806beed9f34ff9cf733e5e52.jpg", "desc": "Freshly brewed coffee"},
    {"id": "tea", "name": "Hot Tea", "price": 59, "img": "https://i.pinimg.com/736x/5b/18/21/5b18212fa9ef1936fccbac62a9ac81e1.jpg", "desc": "Traditional tea"},
    {"id": "fries", "name": "French Fries", "price": 89, "img": "https://i.pinimg.com/736x/73/7e/d9/737ed93987aae98a76fc2e5f12fc0ecc.jpg", "desc": "Crispy potato fries"},
    {"id": "nuggets", "name": "Chicken Nuggets", "price": 129, "img": "https://i.pinimg.com/1200x/11/a7/75/11a7750065240f069c9ecb57ffce22f6.jpg", "desc": "Golden fried nuggets"},
    {"id": "samosa", "name": "Veg Samosa", "price": 59, "img": "https://i.pinimg.com/736x/26/ee/d4/26eed4c6f388b50cb27ac919a0955669.jpg", "desc": "Spicy potato filling"},
]

def get_item_by_id(item_id):
    """Helper: Get menu item by ID"""
    return next((item for item in MENU_ITEMS if item['id'] == item_id), None)

def get_cart_from_db():
    """Helper: Get cart items from database"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('SELECT item_id, qty FROM cart')
    rows = c.fetchall()
    conn.close()
    
    cart = {}
    for row in rows:
        cart[row['item_id']] = row['qty']
    return cart

def save_cart_to_db(cart):
    """Helper: Save cart to database"""
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute('DELETE FROM cart')
    
    for item_id, qty in cart.items():
        c.execute('INSERT INTO cart (item_id, qty) VALUES (?, ?)', (item_id, qty))
    
    conn.commit()
    conn.close()

def calculate_cart_total(cart):
    """Helper: Calculate total price from cart"""
    total = 0
    for item_id, qty in cart.items():
        item = get_item_by_id(item_id)
        if item:
            total += item['price'] * qty
    return total

@app.route('/api/menu', methods=['GET'])
def get_menu():
    """Get all menu items"""
    return jsonify(MENU_ITEMS), 200

@app.route('/api/cart', methods=['GET'])
def get_cart_items():
    """Get current cart with items and total"""
    cart = get_cart_from_db()
    cart_items = []
    total = 0
    
    for item_id, qty in cart.items():
        item = get_item_by_id(item_id)
        if item:
            item_total = item['price'] * qty
            cart_items.append({
                'item': item,
                'qty': qty,
                'total_price': item_total,
            })
            total += item_total
    
    return jsonify({
        'items': cart_items,
        'total': total
    }), 200

@app.route('/api/cart/add', methods=['POST'])
def add_to_cart():
    """Add item to cart"""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    item_id = data.get('id')
    qty = data.get('qty', 1)
    
    if not item_id:
        return jsonify({'error': 'Missing item id'}), 400
    
    if qty < 1:
        return jsonify({'error': 'Invalid quantity'}), 400
    
    item = get_item_by_id(item_id)
    if not item:
        return jsonify({'error': 'Invalid item id'}), 404
    
    cart = get_cart_from_db()
    cart[item_id] = cart.get(item_id, 0) + qty
    save_cart_to_db(cart)
    
    return jsonify({
        'message': 'Item added to cart',
        'item_id': item_id,
        'new_qty': cart[item_id]
    }), 200

@app.route('/api/cart/update', methods=['POST'])
def update_cart():
    """Update item quantity in cart"""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    item_id = data.get('id')
    qty = data.get('qty')
    
    if not item_id or qty is None:
        return jsonify({'error': 'Missing item id or quantity'}), 400
    
    item = get_item_by_id(item_id)
    if not item:
        return jsonify({'error': 'Invalid item id'}), 404
    
    cart = get_cart_from_db()
    
    if qty <= 0:
        if item_id in cart:
            del cart[item_id]
    else:
        cart[item_id] = qty
    
    save_cart_to_db(cart)
    
    return jsonify({
        'message': 'Cart updated',
        'item_id': item_id
    }), 200

@app.route('/api/cart/clear', methods=['POST'])
def clear_cart():
    """Clear entire cart"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('DELETE FROM cart')
    conn.commit()
    conn.close()
    
    return jsonify({'message': 'Cart cleared'}), 200

@app.route('/api/checkout', methods=['POST'])
def checkout():
    """Process checkout"""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    cart = get_cart_from_db()
    
    if not cart:
        return jsonify({'error': 'Cart is empty'}), 400
    
    payment_method = data.get('payment_method', 'cod')
    
    if payment_method not in ['cod', 'online']:
        return jsonify({'error': 'Invalid payment method'}), 400
    
    total = calculate_cart_total(cart)
    
    conn = get_db_connection()
    c = conn.cursor()
    
    try:
        c.execute('INSERT INTO orders (total, payment_method, status) VALUES (?, ?, ?)',
                  (total, payment_method, 'completed'))
        order_id = c.lastrowid
        
        for item_id, qty in cart.items():
            item = get_item_by_id(item_id)
            if item:
                c.execute('INSERT INTO order_items (order_id, item_id, qty, price) VALUES (?, ?, ?, ?)',
                          (order_id, item_id, qty, item['price']))
        
        conn.commit()
        
        c.execute('DELETE FROM cart')
        conn.commit()
        conn.close()
        
        return jsonify({
            'message': f'Order placed successfully using {payment_method}!',
            'order_id': order_id,
            'total': total,
            'payment_method': payment_method,
            'status': 'completed'
        }), 200
        
    except Exception as e:
        conn.close()
        return jsonify({'error': f'Checkout failed: {str(e)}'}), 500

@app.route('/api/orders', methods=['GET'])
def get_orders():
    """Get all orders from database"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('SELECT * FROM orders ORDER BY created_at DESC')
    orders = c.fetchall()
    conn.close()
    
    orders_list = []
    for order in orders:
        orders_list.append({
            'id': order['id'],
            'total': order['total'],
            'payment_method': order['payment_method'],
            'status': order['status'],
            'created_at': order['created_at']
        })
    
    return jsonify({'orders': orders_list}), 200

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'ok'}), 200

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    if not os.path.exists(DATABASE):
        init_db()
        print(f"✅ Database '{DATABASE}' created successfully")
    
    print("🍔 Juicy Stack Cafe Backend running on http://localhost:5000")
    print("🎯 Make sure frontend is configured to use this API")
    print(f"💾 Using SQLite database: {DATABASE}")
    app.run(debug=True, host='localhost', port=5000)
