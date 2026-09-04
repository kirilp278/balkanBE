import sqlite3

CONNECTION = sqlite3.connect("balkan.db") 


def create_connection(path):
    global CONNECTION
    CONNECTION = sqlite3.connect(path)

    
def close_connection():
    global CONNECTION

    if CONNECTION is not None:
        CONNECTION.close()
        CONNECTION = None
    
