from os.path import join
import sqlite3
import re


def CharField(max_lenght):
    return f'VARCHAR({max_lenght})'

def IntField():
    return f'INTEGER'

class TableClass:
    def __init__(self):
        self.table_name = ""
        self.table_parameters = {}
        self.allowed_filters = {}


    # This function is designed keep all the query execution logic inside one place
    def execute_command(self, sql_command, data={}):
        with sqlite3.connect("balkan.db") as connection:
            cursor = connection.cursor()
            if 'CREATE' in sql_command or 'INSERT' in sql_command or 'UPDATE' in sql_command:
                try:
                    cursor.execute(sql_command, data)
                except sqlite3.IntegrityError as e:
                    return f"Database constraint violated: {e}"

                if 'RETURNING' in sql_command:
                    returned_id = cursor.fetchone()
                    if returned_id:
                        return cursor.execute(f"SELECT * FROM {self.table_name} WHERE id = ?", returned_id).fetchone()
                    else:
                        return "The passed id doesn't exist!"
                
                connection.commit()

            elif 'SELECT' in sql_command:
                return cursor.execute(sql_command, data).fetchall()

    # Creates the table 
    def create_table(self):
        self.execute_command(f"""CREATE TABLE IF NOT EXISTS {self.table_name} ({', '.join([f"{field} {field_type}" for field, field_type in self.table_parameters.items()])}"""
                                """,id INTEGER PRIMARY KEY);""")

    # Creates an instance in the table by passed values and returns the created insatance
    def create(self, data):
        # This filters the passed data in case some filed that isn't defined in
        # the core model is present
        data = {i: data[i] for i in self.table_parameters}
        print(f"""INSERT INTO {self.table_name} ({', '.join(data.keys())}) VALUES ({', '.join(f":{val}"for val in data.keys())}) RETURNING id;""", data)
        self.execute_command(f"""INSERT INTO {self.table_name} ({', '.join(data.keys())}) VALUES ({', '.join(f":{val}"for val in data.keys())}) RETURNING id;""", data)
 

    # Filters the passed by the user allowed_filters by if they exist as table parameters
    def validate_filters(self, filters):
        return [i for i in filters if i in list(self.table_parameters.keys())]


    # This function translates the values so that an sqlite query can read them 
    # Syntax correcting
    # Float and int conversion
    def parse_value(self, val_str):
        if type(val_str) == str:
            val_str = val_str.strip()
            
            # 1. Booleans
            if val_str.lower() == "true":
                return True
            if val_str.lower() == "false":
                return False
                
            # 2. Null / None
            if val_str.lower() in ("none", "null"):
                return None
                
            # 3. Numbers (Ints & Floats)
            try:
                return float(val_str) if "." in val_str else int(val_str)
            except ValueError:
                pass

            if val_str.startswith("?"):
                val_str = f"%{val_str[1:]}%"
                
            # 4. Strip surrounding quotes if present ('Ben' or "Ben")
            if (val_str.startswith('"') and val_str.endswith('"')) or (val_str.startswith("'") and val_str.endswith("'")):
                return val_str[1:-1]
                
            # 5. Default to raw string
        return val_str



    # This function can return all items from the table or a portion picked by passed
    # filters. If you want to filter a given field you must include it in allowed_filters.

    # The filters themself share vary similarities with basic sqlite conditions

    # You can combine conditions with two operators & for AND and || for OR.

    # You can put a set of conditions inside (). That helps with the logical structure 
    # of your filter.

    # If you put ? In front of a string variable you access the sqlite's pattern search
    # and the given value will automatically be put inside %%

    # If you put the value inside [] the program will automatically think you want to 
    # use the IN condition and transform the condition
    # ! To use this the values inside the [] must be joined by , and not passed as type
    # array: example==[{','.join(['b','a'])}]"

    def list(self, filters=None):
        query = f"SELECT * FROM {self.table_name}"
        operators = {
                    "&": "AND",
                    "||": "OR"
                }
        data = []
        conditions = []

        if filters and self.allowed_filters:
            pattern = r'"[^"]*"|\'[^\']*\'|\|\||&&|&|\||=>|<=|==|!=|=|>|<|\(|\)|[^\s<>=!&|()]+'
            filter_tokens = re.findall(pattern, filters)
            print("Filter tokens: ", filter_tokens)
            
            for index ,token in enumerate(filter_tokens):
                condition = f"{token}"
                if token in ["=", "==", "!=", ">", "=>", "<", "<="]:
                    value_id = index + 1 
                    values = []
                    if filter_tokens[value_id].startswith("?"):
                        condition = "LIKE ?"
                    elif filter_tokens[value_id].startswith("[") and filter_tokens[value_id].endswith("]"):
                        values = filter_tokens[value_id][1:-1].split(",")
                        condition = f"IN ({", ".join(["?"] * len(values))})"
                        for value in values:
                            data.append(self.parse_value(value))

                        filter_tokens.pop(value_id)

                    else:
                        condition += " ?"

                    if not values:    
                        filter_tokens[value_id] = self.parse_value(filter_tokens[value_id])
                        data.append(filter_tokens.pop(value_id))

                elif token in operators:
                    condition = operators[token] 

                elif token not in ["(", ")"]:
                    if token not in self.allowed_filters:
                        print(f"{token} isn't allowed to be filtered")
                        conditions = None
                        break
                conditions.append(condition)

            
            if conditions:
                query += " WHERE " + " ".join(conditions)
            print("data: ", data)
            print("query: ", query)

        return self.execute_command(f"{query};", data)

    def update(self, insatance_id, data):
        data = {i: data[i] for i in data if i in list(self.table_parameters.keys())}
        query = f"""UPDATE {self.table_name} SET {', '.join(f"{i} = ?" for i in data)} WHERE id = ? RETURNING id;"""
        data["id"] = insatance_id
        return self.execute_command(query, tuple(data.values()))


        

class Test(TableClass):
    def __init__(self, table_name, table_parameters, allowed_filters):
        super().__init__()
        self.table_name = table_name
        self.table_parameters = table_parameters
        self.allowed_filters = self.validate_filters(allowed_filters) 

c = Test("filter_test", 
         {'name': CharField(20),
          'age': IntField(),
          'profasion': CharField(20),
          },
         ["name", "age", "profasion"]
         )


# print(c.list(f"name=?Mi&profasion==[{','.join(['b','a'])}]"))
# c.create({"name": "Ben", "age":15, "profasion": "Minar"})
print(c.update(1, {"name": "1", "age": 16}))
