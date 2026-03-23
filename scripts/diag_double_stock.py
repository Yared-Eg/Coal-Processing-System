
import logging
from odoo import api, SUPERUSER_ID

def check_duplicate_quants(env):
    lots_to_check = ['P00003-20260217', 'P00006-20260217']
    print("=" * 120)
    print(f"{'LOT NAME':<20} | {'LOCATION':<40} | {'QTY':<10} | {'RESERVED':<10} | {'XML_ID':<30}")
    print("-" * 120)
    
    for lot_name in lots_to_check:
        lot = env['stock.lot'].search([('name', '=', lot_name)], limit=1)
        if not lot:
            print(f"Lot '{lot_name}' not found.")
            continue
            
        quants = env['stock.quant'].search([('lot_id', '=', lot.id)])
        for q in quants:
            # Try to find an XML ID for the location
            xml_id = "N/A"
            try:
                # This is a bit slow in a shell script but helpful for debugging
                model_data = env['ir.model.data'].search([
                    ('model', '=', 'stock.location'),
                    ('res_id', '=', q.location_id.id)
                ], limit=1)
                if model_data:
                    xml_id = f"{model_data.module}.{model_data.name}"
            except:
                pass
                
            print(f"{lot.name:<20} | {q.location_id.complete_name:<40} | {q.quantity:<10.2f} | {q.reserved_quantity:<10.2f} | {xml_id:<30}")

if __name__ == '__main__':
    check_duplicate_quants(env)
