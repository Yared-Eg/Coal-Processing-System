
import psycopg2
import os

# Database Connection Details
DB_NAME = "Coal_pro"
DB_USER = "Etmine"
DB_PASS = "p@$$W0RD"
DB_HOST = "localhost"
DB_PORT = "5432"

def fix_missing_fields():
    print(f"Connecting to database {DB_NAME}...")
    try:
        conn = psycopg2.connect(
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASS,
            host=DB_HOST,
            port=DB_PORT
        )
        conn.autocommit = True
        cur = conn.cursor()

        # 1. Add missing columns to stock_production_lot (table for stock.lot)
        # Note: In newer Odoo versions the table is stock_lot
        table_name = "stock_lot"
        
        # Check if table exists
        cur.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = %s)", (table_name,))
        if not cur.fetchone()[0]:
            table_name = "stock_production_lot"
            print(f"Using table name: {table_name}")

        fields_to_add = [
            ('x_qc_state_coarse', 'VARCHAR'),
            ('x_qc_state_fine', 'VARCHAR')
        ]

        for field_name, field_type in fields_to_add:
            cur.execute(f"SELECT column_name FROM information_schema.columns WHERE table_name='{table_name}' AND column_name='{field_name}'")
            if not cur.fetchone():
                print(f"Adding column {field_name} to {table_name}...")
                cur.execute(f"ALTER TABLE {table_name} ADD COLUMN {field_name} {field_type}")
                print(f"Column {field_name} added.")
            else:
                print(f"Column {field_name} already exists.")

        # 2. Add description for the fields in ir_model_fields if they don't exist
        # This helps Odoo recognize them as "base" fields until the module upgrade completes
        cur.execute("SELECT id FROM ir_model WHERE model = 'stock.lot'")
        model_id = cur.fetchone()[0]

        for field_name, field_type in fields_to_add:
            cur.execute("SELECT id FROM ir_model_fields WHERE model = 'stock.lot' AND name = %s", (field_name,))
            if not cur.fetchone():
                print(f"Registering field {field_name} in ir_model_fields...")
                cur.execute("""
                    INSERT INTO ir_model_fields (name, model_id, model, field_description, ttype, state, required, readonly, store, translate)
                    VALUES (%s, %s, 'stock.lot', %s, 'selection', 'manual', false, false, true, false)
                """, (field_name, model_id, field_name.replace('x_','').replace('_',' ').title()))

        print("Finished successfully.")
        cur.close()
        conn.close()

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    fix_missing_fields()
