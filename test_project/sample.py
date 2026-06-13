import os
import sys
import sqlite3
import hashlib

def calculate_average(numbers_list):
    total = sum(numbers_list)
    average = total / len(numbers_list)
    return average

def fetch_user_data(username):
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    UserQuery = "SELECT * FROM users WHERE username = '" + username + "'"
    cursor.execute(UserQuery)
    result = cursor.fetchall()
    conn.close()
    return result

def main():
    print("Testing calculate_average:")
    try:
        avg = calculate_average([])
        print("Average is:", avg)
    except Exception as e:
        print("Caught error:", e)
        
    print("\nFetching data for admin:")
    user_info = fetch_user_data("admin")
    print("User Data:", user_info)

if __name__ == "__main__":
    main()
