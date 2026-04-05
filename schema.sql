-- Users table
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    role VARCHAR(20) DEFAULT 'customer',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Menu table
CREATE TABLE IF NOT EXISTS menu (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_name VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,
    price REAL NOT NULL,
    stock INTEGER DEFAULT 0,
    image_url VARCHAR(255),
    description TEXT
);

-- Orders table
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    total_amount REAL NOT NULL,
    status VARCHAR(20) DEFAULT 'Pending',
    date DATETIME DEFAULT CURRENT_TIMESTAMP,
    payment_method VARCHAR(20),
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Order Items table
CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER,
    item_id INTEGER,
    quantity INTEGER NOT NULL,
    subtotal REAL NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES menu(id)
);

-- Payments table
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER,
    method VARCHAR(20) NOT NULL,
    amount REAL NOT NULL,
    date DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES orders(id)
);

-- Delete existing to ensure fresh seed
DELETE FROM menu;

-- Seed only items with available images
INSERT INTO menu (item_name, category, price, stock, image_url, description) VALUES
('Classic Espresso', 'Coffee', 120.0, 100, 'Classic Espresso.jpeg', 'Intense and pure double shot of our premium roast.'),
('Velvet Cappuccino', 'Coffee', 180.0, 100, 'Velvet Cappuccino.jpeg', 'Signature espresso with frothy micro-foam.'),
('Caramel Macchiato', 'Coffee', 220.0, 80, 'Caramel Macchiato.jpeg', 'Vanilla-flavored latte with a drizzle of caramel.'),
('Cold Brew Gold', 'Coffee', 160.0, 100, 'Cold Brew Gold.jpeg', '18-hour slow-steeped cold coffee, smooth and deep.'),
('Mocha Silk', 'Coffee', 200.0, 70, 'Mocha Silk.jpeg', 'Espresso mixed with premium dark chocolate and steamed milk.'),
('Flat White', 'Coffee', 190.0, 80, 'Flat White.jpeg', 'Ristretto shots with thin, velvety steamed milk.'),
('Americano Noir', 'Coffee', 140.0, 100, 'Americano Noir.jpeg', 'Bold espresso diluted with hot water for a smooth body.'),
('Iced Latte', 'Coffee', 190.0, 90, 'Iced Latte.jpeg', 'Chilled espresso and milk over crystal-clear ice.'),
('Hazelnut Frappe', 'Coffee', 250.0, 60, 'Hazelnut Frappe.jpeg', 'Blended iced coffee with hazelnut syrup and whipped cream.'),
('Earl Grey Special', 'Tea', 150.0, 100, 'Earl Grey Special.jpeg', 'Premium black tea with a hint of bergamot orange.'),
('Chai Tea Latte', 'Tea', 180.0, 90, 'Chai Tea Latte.jpeg', 'Spiced Indian black tea with milk and honey.'),
('Butter Croissant', 'Bakery', 140.0, 50, 'Butter Croissant.jpeg', 'Traditional French pastry, buttery and infinitely flaky.'),
('Choco Chip Cookie', 'Snacks', 90.0, 100, 'Choco Chip Cookie.jpeg', 'Giant, chewy cookie with semi-sweet chocolate chunks.'),
('Blueberry Muffin', 'Bakery', 130.0, 40, 'Blueberry Muffin.jpeg', 'Lightly spiced muffin bursting with juicy blueberries.'),
('Almond Tart', 'Bakery', 180.0, 30, 'Almond Tart.jpeg', 'Shortcrust pastry with almond cream and sliced nuts.'),
('Grilled Cheese', 'Snacks', 220.0, 25, 'Grilled Cheese.jpeg', 'Sourdough bread with triple-cheese melt and herbs.');


-- Create a default admin (password is 'admin123')
INSERT OR IGNORE INTO users (name, email, password, role) VALUES ('Admin', 'admin@cafe.com', 'pbkdf2:sha256:600000$QaSq80HDrFJZUxxq$41de26d76e9e7ebcf28a2321ae205fccb33401d888dedd0ca7285c532352691c', 'admin');
