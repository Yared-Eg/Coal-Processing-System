import sys
import os

# Add Odoo server paths
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

# Configuration
DB_NAME = 'Coal_pro'
CONFIG_PATH = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"

def deep_sql_search():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        print("--- EXHAUSTIVE SQL SEARCH FOR GRADE B ---")
        
        # 1. Search product_product
        cr.execute("""
            SELECT id, product_tmpl_id, default_code, active, write_date 
            FROM product_product 
            WHERE default_code ILIKE '%GRADE-B%'
        """)
        pp = cr.fetchall()
        print(f"\nPRODUCT_PRODUCT TABLE ({len(pp)} records):")
        for row in pp:
            print(f"  ID: {row[0]} | Tmpl: {row[1]} | Code: {row[2]} | Active: {row[3]} | Last Mod: {row[4]}")

        # 2. Search product_template
        cr.execute("""
            SELECT id, name, default_code, active 
            FROM product_template 
            WHERE default_code ILIKE '%GRADE-B%' OR name ILIKE '%Grade B%'
        """)
        pt = cr.fetchall()
        print(f"\nPRODUCT_TEMPLATE TABLE ({len(pt)} records):")
        for row in pt:
            print(f"  ID: {row[0]} | Name: {row[1]} | Code: {row[2]} | Active: {row[3]}")
            
        # 3. Search stock_quant
        cr.execute("""
            SELECT q.id, q.product_id, q.location_id, q.quantity, p.default_code
            FROM stock_quant q
            JOIN product_product p ON q.product_id = p.id
            WHERE p.default_code ILIKE '%GRADE-B%'
        """)
        sq = cr.fetchall()
        print(f"\nSTOCK_QUANT TABLE ({len(sq)} records):")
        for row in sq:
            print(f"  ID: {row[0]} | Product: {row[1]} ({row[4]}) | Loc: {row[2]} | Qty: {row[3]}")

if __name__ == "__main__":
    deep_sql_search()
