from server.utils.tables import TableClass


fruits = TableClass(
        table_name="fruits", 
        table_parameters={
                "name": "VARCHAR(20)",
            },

        )

print(fruits.create({"name": "Apple"}))

