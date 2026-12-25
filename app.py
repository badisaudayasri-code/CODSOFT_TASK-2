
from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "restaurant_secret_key"

DATABASE = "restaurant.db"

menu_items = [
    {"id": 1, "name": "Veg Biryani", "category": "Main Course", "price": 120},
    {"id": 2, "name": "Chicken Biryani", "category": "Main Course", "price": 180},
    {"id": 3, "name": "Paneer Pizza", "category": "Pizza", "price": 200},
    {"id": 4, "name": "Margherita Pizza", "category": "Pizza", "price": 170},
    {"id": 5, "name": "Veg Burger", "category": "Burger", "price": 90},
    {"id": 6, "name": "Cheese Burger", "category": "Burger", "price": 130},
    {"id": 7, "name": "Cold Coffee", "category": "Drinks", "price": 70},
    {"id": 8, "name": "Fresh Lime Soda", "category": "Drinks", "price": 50}
]


def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    connection = get_db()
    connection.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            address TEXT NOT NULL,
            items TEXT NOT NULL,
            total REAL NOT NULL
        )
    """)
    connection.commit()
    connection.close()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/menu")
def menu():
    category = request.args.get("category", "All")
    if category == "All":
        items = menu_items
    else:
        items = [item for item in menu_items if item["category"] == category]

    return render_template("menu.html", items=items, category=category)


@app.route("/add-to-cart/<int:item_id>")
def add_to_cart(item_id):
    item = next((i for i in menu_items if i["id"] == item_id), None)

    if item:
        cart = session.get("cart", {})
        key = str(item_id)
        cart[key] = cart.get(key, 0) + 1
        session["cart"] = cart
        flash(item["name"] + " added to cart!")

    return redirect(url_for("menu"))


@app.route("/cart")
def cart():
    cart_data = []
    total = 0

    cart_items = session.get("cart", {})

    for item in menu_items:
        quantity = cart_items.get(str(item["id"]), 0)

        if quantity > 0:
            subtotal = item["price"] * quantity
            cart_data.append({
                "id": item["id"],
                "name": item["name"],
                "price": item["price"],
                "quantity": quantity,
                "subtotal": subtotal
            })
            total += subtotal

    return render_template("cart.html", cart=cart_data, total=total)


@app.route("/update-cart/<int:item_id>", methods=["POST"])
def update_cart(item_id):
    quantity = request.form.get("quantity", type=int)
    cart = session.get("cart", {})
    key = str(item_id)

    if key in cart:
        if quantity and quantity > 0:
            cart[key] = min(quantity, 50)
        else:
            cart.pop(key)

    session["cart"] = cart
    return redirect(url_for("cart"))


@app.route("/remove-from-cart/<int:item_id>")
def remove_from_cart(item_id):
    cart = session.get("cart", {})
    cart.pop(str(item_id), None)
    session["cart"] = cart
    return redirect(url_for("cart"))


@app.route("/place-order", methods=["POST"])
def place_order():
    cart_items = session.get("cart", {})
    if not cart_items:
        flash("Your cart is empty!")
        return redirect(url_for("menu"))

    customer_name = request.form.get("customer_name", "").strip()
    phone = request.form.get("phone", "").strip()
    address = request.form.get("address", "").strip()

    if not customer_name or not phone or not address:
        flash("Please fill in all customer details.")
        return redirect(url_for("cart"))

    order_details = []
    total = 0

    for item in menu_items:
        quantity = cart_items.get(str(item["id"]), 0)
        if quantity > 0:
            order_details.append(f'{item["name"]} x {quantity}')
            total += item["price"] * quantity

    connection = get_db()
    cursor = connection.execute(
        "INSERT INTO orders (customer_name, phone, address, items, total) VALUES (?, ?, ?, ?, ?)",
        (customer_name, phone, address, ", ".join(order_details), total)
    )
    order_id = cursor.lastrowid
    connection.commit()
    connection.close()

    session.pop("cart", None)

    return render_template("order_success.html",
                           order_id=order_id,
                           customer_name=customer_name,
                           total=total)


if __name__ == "__main__":
    initialize_database()
    print("Database initialized successfully!")
    app.run(debug=True)
