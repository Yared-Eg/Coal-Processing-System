
import logging
from odoo import api, SUPERUSER_ID

def check_quants_detailed(env):
    lot_name = 'P00003-20260217'
    lot = env['stock.lot'].search([('name', '=', lot_name)], limit=1)
    
    if not lot:
        print(f"Lot {lot_name} not found")
        return

    print(f"ANALYZING LOT: {lot.name} (ID: {lot.id})")
    print(f"Lot.product_qty (Native Odoo): {lot.product_qty}")
    
    quants = env['stock.quant'].search([('lot_id', '=', lot.id)])
    print(f"\n{'Quant ID':<10} | {'Location':<40} | {'Qty':<10} | {'Reserved':<10} | {'Package':<15} | {'Company':<15}")
    print("-" * 110)
    
    sum_qty = 0
    for q in quants:
        print(f"{q.id:<10} | {q.location_id.complete_name:<40} | {q.quantity:<10.2f} | {q.reserved_quantity:<10.2f} | {str(q.package_id.name):<15} | {q.company_id.name:<15}")
        if q.location_id.usage == 'internal':
             sum_qty += q.quantity
             
    print("-" * 110)
    print(f"Calculated Internal Sum: {sum_qty}")

if __name__ == '__main__':
    check_quants_detailed(env)
