
import logging
from odoo import api, SUPERUSER_ID

def check_quants(env):
    lots_to_check = ['P00003-20260217', 'P00006-20260217']
    print("=" * 100)
    print(f"{'LOT NAME':<20} | {'LOCATION':<30} | {'QTY':<10} | {'RESERVED':<10} | {'USAGE':<10}")
    print("-" * 100)
    
    for lot_name in lots_to_check:
        lot = env['stock.lot'].search([('name', '=', lot_name)], limit=1)
        if not lot:
            print(f"Lot '{lot_name}' not found.")
            continue
            
        quants = env['stock.quant'].search([('lot_id', '=', lot.id)])
        for q in quants:
            print(f"{lot.name:<20} | {q.location_id.complete_name:<30} | {q.quantity:<10.2f} | {q.reserved_quantity:<10.2f} | {q.location_id.usage:<10}")
            
    # Check what the MO compute would see
    qc_loc = env.ref('coal_operations_community.location_raw_qc', raise_if_not_found=False)
    if not qc_loc:
        qc_loc = env['stock.location'].search([('name', '=', 'Raw Coal (Under QC)')], limit=1)
    
    print("\nQC LOCATION DETECTED:", qc_loc.complete_name if qc_loc else "NONE")

if __name__ == '__main__':
    check_quants(env)
