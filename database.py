import mysql.connector
def connect_db():
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="inventory_db",
            port=3306
        )
        return conn
    except mysql.connector.Error as e:
        print("Database Connection Error:", e)
        return None

