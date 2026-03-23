
import logging
from odoo import api, SUPERUSER_ID

def check_stock_details(env):
    target_lots = ['P00003-20260217', 'P00006-20260217']
    output = []
    output.append("="*80)
    output.append("DETAILED STOCK QUANT ANALYSIS")
    output.append("="*80)
    
    for lot_name in target_lots:
        lot = env['stock.lot'].search([('name', '=', lot_name)], limit=1)
        if not lot:
            output.append(f"LOT NOT FOUND: {lot_name}")
            continue
            
        output.append(f"\nLOT: {lot.name} (ID: {lot.id}) Quality: {lot.quality_state}")
        
        quants = env['stock.quant'].search([('lot_id', '=', lot.id)])
        output.append(f"{'Location':<40} | {'Qty':<12} | {'Reserved':<12} | {'Usage':<10}")
        output.append("-" * 80)
        
        total_q = 0
        total_r = 0
        for q in quants:
            output.append(f"{q.location_id.complete_name:<40} | {q.quantity:<12.2f} | {q.reserved_quantity:<12.2f} | {q.location_id.usage:<10}")
            if q.location_id.usage == 'internal':
                total_q += q.quantity
                total_r += q.reserved_quantity
        
        output.append("-" * 80)
        output.append(f"{'TOTAL INTERNAL':<40} | {total_q:<12.2f} | {total_r:<12.2f}")
        output.append(f"{'NET AVAILABLE':<40} | {total_q - total_r:<12.2f}")

    # Write results to a log file
    with open(r'c:\Users\Bek-HamET\Documents\CoalCommunity\coal_operations_community\stock_diag_output.txt', 'w') as f:
        f.write("\n".join(output))

if __name__ == '__main__':
    check_stock_details(env)
