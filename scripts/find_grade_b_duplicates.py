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

def find_duplicates():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Search for products matching Grade B
        products = env['product.product'].search([
            '|', 
            ('default_code', 'ilike', 'GRADE-B'),
            ('name', 'ilike', 'Grade B')
        ])
        
        print(f"--- Found {len(products)} Product Variants ---")
        for p in products:
            # Get XML ID if exists
            xml_id_data = env['ir.model.data'].search([
                ('model', '=', 'product.product'),
                ('res_id', '=', p.id)
            ])
            xml_id = f"{xml_id_data.module}.{xml_id_data.name}" if xml_id_data else "NO XML ID"
            
            # Check stock quants
            quants = env['stock.quant'].search([('product_id', '=', p.id), ('location_id.usage', '=', 'internal')])
            qty = sum(quants.mapped('quantity'))
            
            # Check moves
            moves_count = env['stock.move'].search_count([('product_id', '=', p.id)])
            
            print(f"ID: {p.id} | Code: {p.default_code} | Name: {p.name} | XML: {xml_id}")
            print(f"  Stock: {qty} | Moves: {moves_count} | Active: {p.active}")
            print("-" * 50)

if __name__ == "__main__":
    find_duplicates()
