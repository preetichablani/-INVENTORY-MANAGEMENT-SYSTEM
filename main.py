import mysql.connector
from database import connect_db
from datetime import datetime
import hashlib
import os
import getpass

def hash_password(password, salt=None):
    if salt is None:
        salt = os.urandom(16).hex()
    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        200000
    ).hex()
    return salt + "$" + hashed
def verify_password(password, stored):
    try:
        salt, old_hash = stored.split("$")
        return hash_password(password, salt).split("$")[1] == old_hash
    except ValueError:
        return False

def admin_setup():
    conn = connect_db()
    if conn is None:
        return False
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT user_id FROM users WHERE username = %s",
            ("admin",)
        )
        user = cursor.fetchone()
        new_password = hash_password("1234")
        if user:
            cursor.execute(
                "UPDATE users SET password_hash = %s WHERE username = %s",
                (new_password, "admin")
            )
        else:
            cursor.execute(
                "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                ("admin", new_password)
            )
        conn.commit()
    except mysql.connector.Error as e:
        print("Error:", e)
        return False
    finally:
        cursor.close()
        conn.close()
    return True

def admin_login():
    if not admin_setup():
        return False
    conn = connect_db()
    if conn is None:
        return False
    cursor = conn.cursor()
    try:
        for attempt in range(3):
            print("\n========== ADMIN LOGIN ==========")
            username = input("Username: ").strip()
            password = input("Password: ")
            cursor.execute(
                "SELECT password_hash FROM users WHERE username=%s",
                (username,)
            )
            result = cursor.fetchone()
            if result and verify_password(password, result[0]):
                print("\nLogin Successful!")
                return True
            print("Invalid Username or Password!")
        print("Maximum login attempts reached.")
    except mysql.connector.Error as e:
        print("Login Error:", e)
    finally:
        cursor.close()
        conn.close()
    return False

def get_int(message, minimum=None):
    while True:
        try:
            value = int(input(message))
            if minimum is not None and value < minimum:
                print("Value must be at least", minimum)
                continue
            return value
        except ValueError:
            print("Please enter a valid number!")

def get_float(message, minimum=0):
    while True:
        try:
            value = float(input(message))
            if value < minimum:
                print("Enter a valid amount!")
                continue
            return value
        except ValueError:
            print("Please enter a valid price!")

def get_product(product_id):
    conn = connect_db()
    if conn is None:
        return None
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT * FROM products WHERE product_id=%s",
            (product_id,)
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()

def add_product():
    print("\n========== ADD PRODUCT ==========")
    name = input("Product Name: ").strip()
    category = input("Category: ").strip()
    price = get_float("Price: ")
    quantity = get_int("Quantity: ", 0)
    expiry = input("Expiry Date (YYYY-MM-DD, Enter to skip): ").strip()
    if not name:
        print("Product name is required!")
        return
    if expiry:
        try:
            datetime.strptime(expiry, "%Y-%m-%d")
        except ValueError:
            print("Invalid date format!")
            return
    else:
        expiry = None
    conn = connect_db()
    if conn is None:
        return
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO products
            (product_name, category, price, quantity, expiry_date)
            VALUES (%s, %s, %s, %s, %s)
        """, (name, category, price, quantity, expiry))
        conn.commit()
        print("\nProduct Added Successfully!")
        print("Product ID:", cursor.lastrowid)
    except mysql.connector.Error as e:
        print("Error:", e)
    finally:
        cursor.close()
        conn.close()

def show_products():
    print("\n========== ALL PRODUCTS ==========")
    conn = connect_db()
    if conn is None:
        return
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM products ORDER BY product_id")
        records = cursor.fetchall()
        if not records:
            print("No Products Found!")
            return
        print("-" * 105)
        print(f"{'ID':<5}{'NAME':<22}{'CATEGORY':<18}{'PRICE':<12}{'QTY':<8}{'EXPIRY':<15}")
        print("-" * 105)
        for row in records:
            print(
                f"{row[0]:<5}"
                f"{str(row[1])[:20]:<22}"
                f"{str(row[2])[:16]:<18}"
                f"{row[3]:<12}"
                f"{row[4]:<8}"
                f"{str(row[5] or '-'):<15}"
            )
        print("-" * 105)
    except mysql.connector.Error as e:
        print("Error:", e)
    finally:
        cursor.close()
        conn.close()

def search_product():
    print("\n========== SEARCH PRODUCT ==========")
    print("1. Search By ID")
    print("2. Search By Name")
    choice = input("Enter Choice: ").strip()
    conn = connect_db()
    if conn is None:
        return
    cursor = conn.cursor()
    try:
        if choice == "1":
            pid = get_int("Enter Product ID: ", 1)
            cursor.execute(
                "SELECT * FROM products WHERE product_id=%s",
                (pid,)
            )
        elif choice == "2":
            name = input("Enter Product Name: ").strip()
            cursor.execute(
                "SELECT * FROM products WHERE product_name LIKE %s",
                ("%" + name + "%",)
            )
        else:
            print("Invalid Choice!")
            return
        records = cursor.fetchall()
        if records:
            for row in records:
                print("\nProduct ID:", row[0])
                print("Name:", row[1])
                print("Category:", row[2])
                print("Price:", row[3])
                print("Quantity:", row[4])
                print("Expiry:", row[5])
                print("-" * 35)
        else:
            print("Product Not Found!")
    except mysql.connector.Error as e:
        print("Error:", e)
    finally:
        cursor.close()
        conn.close()

def update_product():
    print("\n========== UPDATE PRODUCT ==========")
    pid = get_int("Enter Product ID: ", 1)
    record = get_product(pid)
    if not record:
        print("Product Not Found!")
        return
    print("Press Enter to keep the existing value.")
    name = input(f"Name [{record[1]}]: ").strip() or record[1]
    category = input(f"Category [{record[2]}]: ").strip() or record[2]
    price_text = input(f"Price [{record[3]}]: ").strip()
    quantity_text = input(f"Quantity [{record[4]}]: ").strip()
    expiry_text = input(f"Expiry [{record[5] or ''}]: ").strip()
    try:
        price = float(price_text) if price_text else float(record[3])
        quantity = int(quantity_text) if quantity_text else record[4]
        if price < 0 or quantity < 0:
            print("Price and quantity cannot be negative!")
            return
        if expiry_text:
            expiry = datetime.strptime(
                expiry_text, "%Y-%m-%d"
            ).date()
        else:
            expiry = record[5]
    except ValueError:
        print("Invalid input or date format!")
        return
    conn = connect_db()
    if conn is None:
        return
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE products
            SET product_name=%s, category=%s,
                price=%s, quantity=%s, expiry_date=%s
            WHERE product_id=%s
        """, (name, category, price, quantity, expiry, pid))
        conn.commit()
        print("Product Updated Successfully!")
    except mysql.connector.Error as e:
        print("Error:", e)
    finally:
        cursor.close()
        conn.close()

def delete_product():
    print("\n========== DELETE PRODUCT ==========")
    pid = get_int("Enter Product ID: ", 1)
    if not get_product(pid):
        print("Product Not Found!")
        return
    confirm = input("Are you sure? (yes/no): ").lower()
    if confirm != "yes":
        print("Delete Cancelled!")
        return
    conn = connect_db()
    if conn is None:
        return
    cursor = conn.cursor()
    try:
        cursor.execute(
            "DELETE FROM products WHERE product_id=%s",
            (pid,)
        )
        conn.commit()
        print("Product Deleted Successfully!")
    except mysql.connector.Error:
        conn.rollback()
        print("Cannot delete this product because stock history exists.")
    finally:
        cursor.close()
        conn.close()

def stock_change(transaction_type):
    if transaction_type == "PURCHASE":
        print("\n========== STOCK IN ==========")
    else:
        print("\n========== STOCK OUT ==========")
    pid = get_int("Product ID: ", 1)
    product = get_product(pid)
    if not product:
        print("Product Not Found!")
        return
    quantity = get_int("Enter Quantity: ", 1)
    supplier_id = None
    if transaction_type == "PURCHASE":
        supplier_text = input("Supplier ID (Enter to skip): ").strip()
        if supplier_text:
            try:
                supplier_id = int(supplier_text)
                if supplier_id <= 0:
                    print("Invalid Supplier ID!")
                    return
            except ValueError:
                print("Invalid Supplier ID!")
                return
    remarks = input("Remarks: ").strip()
    if transaction_type == "SALE" and quantity > product[4]:
        print("Insufficient Stock!")
        print("Available Quantity:", product[4])
        return
    conn = connect_db()
    if conn is None:
        return
    cursor = conn.cursor()
    try:
        if transaction_type == "PURCHASE":
            cursor.execute(
                "UPDATE products SET quantity=quantity+%s WHERE product_id=%s",
                (quantity, pid)
            )
        else:
            cursor.execute(
                "UPDATE products SET quantity=quantity-%s WHERE product_id=%s",
                (quantity, pid)
            )
        cursor.execute("""
            INSERT INTO stock_transactions
            (product_id, supplier_id, transaction_type, quantity, remarks)
            VALUES (%s, %s, %s, %s, %s)
        """, (pid, supplier_id, transaction_type, quantity, remarks))
        conn.commit()
        print("Stock Updated Successfully!")
        print("New Quantity:", product[4] + quantity if transaction_type == "PURCHASE" else product[4] - quantity)
    except mysql.connector.Error as e:
        conn.rollback()
        print("Error:", e)
    finally:
        cursor.close()
        conn.close()

def low_stock():
    print("\n========== LOW STOCK ALERT ==========")
    limit = get_int("Enter Stock Limit (Default 5): ", 0)
    conn = connect_db()
    if conn is None:
        return
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT product_id, product_name, quantity FROM products WHERE quantity <= %s ORDER BY quantity",
            (limit,)
        )
        records = cursor.fetchall()
        if not records:
            print("No Low Stock Products!")
        else:
            for row in records:
                print(
                    f"ID: {row[0]} | Name: {row[1]} | "
                    f"Quantity: {row[2]} | LOW STOCK WARNING!"
                )
    except mysql.connector.Error as e:
        print("Error:", e)
    finally:
        cursor.close()
        conn.close()

def category_management():
    while True:
        os.system("cls")
        print("\n========== CATEGORY MANAGEMENT ==========")
        print("1. Add Category")
        print("2. Show Categories")
        print("3. Back")
        choice = input("Enter Choice: ")
        conn = connect_db()
        if conn is None:
            return
        cursor = conn.cursor()
        try:
            if choice == "1":
                name = input("Category Name: ").strip()
                if not name:
                    print("Category name is required!")
                else:
                    cursor.execute(
                        "INSERT INTO categories (category_name) VALUES (%s)",
                        (name,)
                    )
                    conn.commit()
                    print("Category Added Successfully!")
            elif choice == "2":
                cursor.execute("SELECT * FROM categories")
                rows = cursor.fetchall()
                if not rows:
                    print("No Categories Found!")
                for row in rows:
                    print("ID:", row[0], "| Name:", row[1])
            elif choice == "3":
                return
            else:
                print("Invalid Choice!")
            if choice != "3":
                input("\nPress Enter to continue...")
        except mysql.connector.Error as e:
            print("Error:", e)
            input("\nPress Enter to continue...")
        finally:
            cursor.close()
            conn.close()

def supplier_management():
    while True:
        os.system("cls")
        print("\n========== SUPPLIER MANAGEMENT ==========")
        print("1. Add Supplier")
        print("2. Show Suppliers")
        print("3. Update Supplier")
        print("4. Delete Supplier")
        print("5. Back")
        choice = input("Enter Choice: ")
        conn = connect_db()
        if conn is None:
            return
        cursor = conn.cursor()
        try:
            if choice == "1":
                name = input("Supplier Name: ").strip()
                phone = input("Phone: ").strip()
                address = input("Address: ").strip()
                if not name:
                    print("Supplier name is required!")
                else:
                    cursor.execute("""
                        INSERT INTO suppliers
                        (supplier_name, phone, address)
                        VALUES (%s, %s, %s)
                    """, (name, phone, address))

                    conn.commit()
                    print("Supplier Added Successfully!")
                    print("Supplier ID:", cursor.lastrowid)
            elif choice == "2":
                cursor.execute("SELECT * FROM suppliers")
                rows = cursor.fetchall()
                if not rows:
                    print("No Suppliers Found!")
                for row in rows:
                    print(row)
            elif choice == "3":
                sid = get_int("Supplier ID: ", 1)
                cursor.execute(
                    "SELECT * FROM suppliers WHERE supplier_id=%s",
                    (sid,)
                )
                old = cursor.fetchone()
                if not old:
                    print("Supplier Not Found!")
                else:
                    name = input(f"Name [{old[1]}]: ").strip() or old[1]
                    phone = input(f"Phone [{old[2]}]: ").strip() or old[2]
                    address = input(f"Address [{old[3]}]: ").strip() or old[3]
                    cursor.execute("""
                        UPDATE suppliers
                        SET supplier_name=%s, phone=%s, address=%s
                        WHERE supplier_id=%s
                    """, (name, phone, address, sid))
                    conn.commit()
                    print("Supplier Updated!")
            elif choice == "4":
                sid = get_int("Supplier ID: ", 1)
                cursor.execute(
                    "DELETE FROM suppliers WHERE supplier_id=%s",
                    (sid,)
                )
                conn.commit()
                if cursor.rowcount:
                    print("Supplier Deleted!")
                else:
                    print("Supplier Not Found!")
            elif choice == "5":
                return
            else:
                print("Invalid Choice!")
            if choice != "5":
                input("\nPress Enter to continue...")
        except mysql.connector.Error as e:
            conn.rollback()
            print("Error:", e)
            input("\nPress Enter to continue...")
        finally:
            cursor.close()
            conn.close()

def inventory_report():
    print("\n========== INVENTORY REPORT ==========")
    conn = connect_db()
    if conn is None:
        return
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT COUNT(*) FROM products")
        total_products = cursor.fetchone()[0]
        cursor.execute("SELECT COALESCE(SUM(quantity), 0) FROM products")
        total_quantity = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM categories")
        total_categories = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM suppliers")
        total_suppliers = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM products WHERE quantity=0")
        out_of_stock = cursor.fetchone()[0]
        cursor.execute("SELECT COALESCE(SUM(price * quantity), 0) FROM products")
        total_value = cursor.fetchone()[0]
        print("Total Products:", total_products)
        print("Total Stock Quantity:", total_quantity)
        print("Total Categories:", total_categories)
        print("Total Suppliers:", total_suppliers)
        print("Out of Stock Products:", out_of_stock)
        print("Total Inventory Value: Rs.", total_value)
    except mysql.connector.Error as e:
        print("Error:", e)
    finally:
        cursor.close()
        conn.close()

def stock_history():
    print("\n========== STOCK HISTORY ==========")
    conn = connect_db()
    if conn is None:
        return
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT
                t.transaction_id,
                p.product_name,
                t.transaction_type,
                t.quantity,
                s.supplier_name,
                t.transaction_date,
                t.remarks
            FROM stock_transactions t
            JOIN products p ON t.product_id=p.product_id
            LEFT JOIN suppliers s ON t.supplier_id=s.supplier_id
            ORDER BY t.transaction_date DESC
        """)
        rows = cursor.fetchall()
        if not rows:
            print("No Stock History Found!")
        for row in rows:
            print("-" * 60)
            print("Transaction ID:", row[0])
            print("Product:", row[1])
            print("Type:", row[2])
            print("Quantity:", row[3])
            print("Supplier:", row[4] or "N/A")
            print("Date:", row[5])
            print("Remarks:", row[6])
    except mysql.connector.Error as e:
        print("Error:", e)
    finally:
        cursor.close()
        conn.close()
def inventory_value():
    conn = connect_db()
    if conn is None:
        return
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT COALESCE(SUM(price * quantity), 0)
            FROM products
        """)
        value = cursor.fetchone()[0]
        print("\n========== INVENTORY VALUE ==========")
        print("Total Inventory Value: Rs.", value)
    except mysql.connector.Error as e:
        print("Error:", e)
    finally:
        cursor.close()
        conn.close()
        
def sort_products():
    print("\n========== SORT PRODUCTS ==========")
    print("1. Sort By Name")
    print("2. Sort By Price")
    print("3. Sort By Quantity")
    choice = input("Enter Choice: ")
    columns = {
        "1": "product_name",
        "2": "price",
        "3": "quantity"
    }
    if choice not in columns:
        print("Invalid Choice!")
        return
    direction = input("1. Ascending  2. Descending: ")
    if direction not in ("1", "2"):
        print("Invalid Choice!")
        return
    order = "ASC" if direction == "1" else "DESC"
    conn = connect_db()
    if conn is None:
        return
    cursor = conn.cursor()
    try:
        query = "SELECT * FROM products ORDER BY " + columns[choice] + " " + order
        cursor.execute(query)
        rows = cursor.fetchall()
        for row in rows:
            print(row)
        if not rows:
            print("No Products Found!")
    except mysql.connector.Error as e:
        print("Error:", e)
    finally:
        cursor.close()
        conn.close()

def expiry_alert():
    print("\n========== EXPIRY ALERT ==========")
    conn = connect_db()
    if conn is None:
        return
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT product_id, product_name, expiry_date
            FROM products
            WHERE expiry_date IS NOT NULL
              AND expiry_date <= DATE_ADD(CURDATE(), INTERVAL 30 DAY)
            ORDER BY expiry_date
        """)
        rows = cursor.fetchall()
        if not rows:
            print("No Expiring Products Found!")
        else:
            for row in rows:
                status = "EXPIRED" if row[2] < datetime.now().date() else "EXPIRING SOON"
                print(
                    "ID:", row[0],
                    "| Product:", row[1],
                    "| Expiry:", row[2],
                    "|", status
                )
    except mysql.connector.Error as e:
        print("Error:", e)
    finally:
        cursor.close()
        conn.close()

def main():
    print("=" * 50)
    print("       INVENTORY MANAGEMENT SYSTEM")
    print("=" * 50)
    if not admin_login():
        print("Login Failed. Program Closed.")
        return

    while True:
        os.system("cls")
        print("\n" + "=" * 50)
        print("       INVENTORY MANAGEMENT SYSTEM")
        print("=" * 50)
        print("1.  Add Product")
        print("2.  Show All Products")
        print("3.  Search Product")
        print("4.  Update Product")
        print("5.  Delete Product")
        print("6.  Stock In")
        print("7.  Stock Out")
        print("8.  Low Stock Alert")
        print("9.  Category Management")
        print("10. Supplier Management")
        print("11. Inventory Report")
        print("12. Stock History")
        print("13. Total Inventory Value")
        print("14. Sort Products")
        print("15. Expiry Alert")
        print("16. Exit")
        choice = input("\nEnter Your Choice: ").strip()
        if choice == "1":
            add_product()
        elif choice == "2":
            show_products()
        elif choice == "3":
            search_product()
        elif choice == "4":
            update_product()
        elif choice == "5":
            delete_product()
        elif choice == "6":
            stock_change("PURCHASE")
        elif choice == "7":
            stock_change("SALE")
        elif choice == "8":
            low_stock()
        elif choice == "9":
            category_management()
        elif choice == "10":
            supplier_management()
        elif choice == "11":
            inventory_report()
        elif choice == "12":
            stock_history()
        elif choice == "13":
            inventory_value()
        elif choice == "14":
            sort_products()
        elif choice == "15":
            expiry_alert()
        elif choice == "16":
            print("\nThank You For Using Inventory Management System!")
            break
        else:
            print("Invalid Choice! Please Try Again.")
        if choice != "16":
            input("\nPress Enter to return to Main Menu...")
if __name__ == "__main__":
    main()
